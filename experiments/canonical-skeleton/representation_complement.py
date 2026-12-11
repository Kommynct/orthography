"""Exposed Sable representation diagnostic, no new evidence or image inference."""
from __future__ import annotations
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
from scipy.special import logsumexp
import task_fusion_v1 as v1
import task_fusion_transfer_v2 as v2
import structured_choice as sc

HERE=Path(__file__).resolve().parent
PROTOCOL=HERE/"REPRESENTATION_COMPLEMENT_PROTOCOL.md"
TEMPS=(0.,.005,.01,.02,.04,.08,.16,.32,.64,1.28)
LAPSES=(0.,.001,.003,.01,.02,.04,.08)
WEIGHTS=(0.,.25,.5,.75,1.)
FLOOR=1e-15
SEED=18604
MODELS={"pixel":("pixel64",),"dino":("dinov3",),"credit":("credit",),"spatial":("spatial",),
        "energy_credit":("dinov3","credit","energy"),
        "energy_spatial":("dinov3","spatial","energy"),
        "probability_credit":("dinov3","credit","probability"),
        "probability_spatial":("dinov3","spatial","probability"),
        "energy_pixel":("dinov3","pixel64","energy"),
        "energy_permuted":("dinov3","permuted","energy")}


def choice(d,t):
    d=np.asarray(d,dtype=float)
    if d.ndim<1 or d.shape[-1]<2 or not np.isfinite(d).all() or (d<0).any() or not np.isfinite(t) or t<0:
        raise ValueError("invalid offered distances/temperature")
    if t==0:
        minimum=d.min(axis=-1,keepdims=True)
        tie=np.abs(d-minimum)<=1e-12*np.maximum(1.,np.maximum(np.abs(d),np.abs(minimum)))
        return tie/tie.sum(axis=-1,keepdims=True)
    z=-d/t
    return np.exp(z-logsumexp(z,axis=-1,keepdims=True))


def interpolate(a,b,t,w,mode):
    if not 0<=w<=1 or mode not in ("energy","probability"):
        raise ValueError("invalid interpolation")
    if w==0:return choice(a,t)
    if w==1:return choice(b,t)
    if mode=="energy":return choice((1-w)*a+w*b,t)
    return (1-w)*choice(a,t)+w*choice(b,t)


def bank(offers,spec):
    a=offers[spec[0]]
    for w in (WEIGHTS if len(spec)>1 else (0.,)):
        for t in TEMPS:
            p=choice(a,t) if len(spec)==1 else interpolate(a,offers[spec[1]],t,w,spec[2])
            for lapse in LAPSES:
                yield (w,t,lapse),(1-lapse)*p+lapse/p.shape[-1]


def blocks(r,q,kind):
    if kind=="crossed":
        groups=r%5*5+q%5
        return [(groups==k, (r%5!=k//5)&(q%5!=k%5)) for k in range(25)]
    if kind=="reader":
        return [(r%5==k,r%5!=k) for k in range(5)]
    raise ValueError("unknown fold protocol")


def select(offers,spec,counts,folds):
    """One training likelihood per fixed config/fold. No held responses in selection."""
    train=np.stack([tr for _,tr in folds]).astype(float)
    configs=[];loss=[]
    for config,p in bank(offers,spec):
        if not np.allclose(p.sum(axis=1),1.,atol=1e-12) or (p<0).any():
            raise ValueError("invalid choice bank")
        per=-np.sum(counts*np.log(np.maximum(p,FLOOR)),axis=1)
        configs.append(config)
        loss.append(train@per)
    loss=np.asarray(loss)
    selected=loss.argmin(axis=0)
    out=np.empty_like(counts)
    picked={i:p for i,(_,p) in enumerate(bank(offers,spec)) if i in set(selected)}
    coverage=np.zeros(len(out),dtype=int)
    for (test,_),i in zip(folds,selected,strict=True):
        out[test]=picked[i][test];coverage[test]+=1
    if not np.all(coverage==1):raise ValueError("incomplete test coverage")
    return out,{"configs":configs,"selected":selected.tolist(),
                "training_nll":(loss/(train@counts.sum(axis=1))[None,:]).T.tolist()}


def disagreement(e,offers,counts,reader,base,other):
    targets=np.asarray([x.target for x in e.episodes])
    opts=np.asarray([x.offered for x in e.episodes])
    wrong=opts!=targets[:,None]
    def nearest(d):
        x=np.where(wrong,d,np.inf)
        return wrong & np.isclose(x,x.min(axis=1,keepdims=True),rtol=0,atol=1e-12)
    a,b=nearest(offers[base]),nearest(offers[other])
    cat=2*a.astype(int)+b
    labels=("neither","structural_only","dino_only","both")
    n=counts.sum(axis=1)
    table=np.zeros((e.readers,4,2))
    for k in range(4):
        mask=wrong&(cat==k)
        table[:,k,0]=np.bincount(reader,weights=np.sum(mask*n[:,None],axis=1),minlength=e.readers)
        table[:,k,1]=np.bincount(reader,weights=np.sum(mask*counts,axis=1),minlength=e.readers)
    tot=table.sum(axis=0)
    rates=np.divide(tot[:,1],tot[:,0],out=np.zeros(4),where=tot[:,0]>0)
    rng=np.random.default_rng(SEED)
    idx=rng.integers(0,e.readers,size=(2000,e.readers))
    sampled=table[idx].sum(axis=1)
    result={k:{"opportunities":int(tot[i,0]),"errors":int(tot[i,1]),
                "risk":float(rates[i]) if tot[i,0] else None} for i,k in enumerate(labels)}
    for i,j in ((1,0),(2,0),(3,2),(3,1)):
        valid=(sampled[:,i,0]>0)&(sampled[:,j,0]>0)
        x=sampled[valid]
        result[labels[i]+"_minus_"+labels[j]]={
            "delta":float(rates[i]-rates[j]) if min(tot[i,0],tot[j,0]) else None,
            "ci95":np.quantile(x[:,i,1]/x[:,i,0]-x[:,j,1]/x[:,j,0],[.025,.975]).tolist() if len(x) else None,
            "bootstrap_valid":int(valid.sum())}
    return result


def summarize(e,counts,p,omissions):
    # Keep Phase164 conditional-zero convention explicitly. v2 Accumulator uses
    # positive probabilities, so pass machine-floor probabilities ONLY for its
    # likelihood accounting, and replace likelihoods with exact Phase164 convention.
    acc=v2.Accumulator(e)
    correct=np.asarray([x.offered.index(x.target) for x in e.episodes])
    right=np.arange(len(p))
    other=np.ones_like(p,dtype=bool);other[right,correct]=False
    w=(counts*other).sum(axis=1)
    mass=(p*other).sum(axis=1)
    cond=np.divide(p,mass[:,None],out=np.full_like(p,1/(p.shape[1]-1)),where=mass[:,None]>0)
    nll=-np.sum(counts*np.log(np.maximum(p,FLOOR)),axis=1)
    wrong_nll=-np.sum(counts*other*np.log(np.maximum(cond,FLOOR)),axis=1)
    # Prevent overflow in v2 internal division when correct p rounds to one.
    safe=np.maximum(p,1e-12);safe/=safe.sum(axis=1,keepdims=True)
    for k,x in enumerate(e.episodes):
        acc.observe(x,safe[k],omissions[k])
        rec=acc.reader[x.reader]
        rec["loss"]+=nll[k]+np.dot(counts[k],np.log(safe[k]))
        rec["expected_wrong"]+=counts[k].sum()*(safe[k,correct[k]]-p[k,correct[k]])
        for j,rival in enumerate(x.offered):
            if rival!=x.target:
                acc.expected[x.target,rival]+=counts[k].sum()*(p[k,j]-safe[k,j])
        if w[k]:
            rec["wrong_loss"]+=wrong_nll[k]+np.dot(counts[k]*other[k],np.log(safe[k]/(1-safe[k,correct[k]])))
    m=acc.summary()
    m.update(sc.extra_metrics(e,p))
    m["pair_table"]=[[x["target"],x["rival"],x["offers"],x["observed"],x["expected"]] for x in m["pair_table"]]
    m["zero_wrong_mass_wrong_trials"]=int(np.sum(w[mass==0]))
    m["multiclass_brier"]=float(np.sum(counts.sum(axis=1)*(1+(p*p).sum(axis=1))-2*(counts*p).sum(axis=1))/counts.sum())
    m["joint_presentation_nll"]=m["omission_nll_per_presentation"]+m["full_choice_nll"]
    return m,acc


def main_run():
    e=v1.sable_evidence()
    raw=v1.pinned_json(v1.ROOT/"phase164/DISTANCES.json",v1.DISTANCES_164_BLOB)
    old=v1.pinned_json(v1.ROOT/"phase164/results.json",v1.RESULTS_164_BLOB)
    if list(e.labels)!=raw["labels"] or len(e.episodes)!=3400 or sum(x.wrong for x in e.episodes)!=65:
        raise ValueError("source parity")
    matrices={k:np.asarray(raw["M"][k]) for k in ("pixel64","dinov3","credit","spatial")}
    for d in matrices.values():
        if d.shape!=(68,68) or not np.isfinite(d).all() or (d<0).any() or not np.allclose(d,d.T,atol=1e-10) or np.any(d.diagonal()!=0):
            raise ValueError("invalid pinned RDM")
    perm=np.random.default_rng(SEED).permutation(68)
    matrices["permuted"]=matrices["spatial"][np.ix_(perm,perm)]
    q=np.array([x.target for x in e.episodes]);opts=np.array([x.offered for x in e.episodes])
    reader=np.array([x.reader for x in e.episodes]);counts=np.array([x.counts for x in e.episodes],dtype=float)
    offers={k:d[q[:,None],opts] for k,d in matrices.items()}
    results={}
    for kind in ("crossed","reader"):
        folds=blocks(reader,q,kind)
        omissions=np.zeros(len(q))
        for te,tr in folds:
            if set(reader[te])&set(reader[tr]) or (kind=="crossed" and set(q[te])&set(q[tr])):
                raise ValueError("fold leakage")
            omissions[te]=v2.omission_from_train([e.episodes[i] for i in np.flatnonzero(tr)])
        models={};accs={};fits={}
        for name,spec in MODELS.items():
            p,f=select(offers,spec,counts,folds)
            fits[name]=f
            models[name],accs[name]=summarize(e,counts,p,omissions)
            print(kind,name,models[name]["full_choice_nll"],models[name]["conditional_wrong_nll"],flush=True)
        models["uniform"],accs["uniform"]=summarize(e,counts,np.full_like(counts,1/6),omissions)
        for name,m in models.items():
            m["paired_vs_dino"]=v2.reader_bootstrap(accs[name],accs["dino"])
        if kind=="crossed":
            for name,oldname in (("pixel","pixel64_softmax"),("dino","dinov3_softmax"),("credit","credit_softmax"),("spatial","spatial_softmax")):
                for k,o in (("full_choice_nll","full_nll"),("conditional_wrong_nll","wrong_nll"),("multiclass_brier","multiclass_brier"),("directed_pair_l1_per_response","absolute_pair_L1_per_trial")):
                    if abs(models[name][k]-old["results"][oldname][o])>5e-7:
                        raise ValueError("Phase164 baseline parity "+name+"/"+k+":"+str(models[name][k])+" vs "+str(old["results"][oldname][o]))
        results[kind]={"metrics":models,"fits":fits}
    m=results["crossed"]["metrics"]
    d=m["dino"]
    def gap(x):
        t=x["tail"]["worst_observed_pair"];return abs(t["observed_risk"]-t["predicted_risk"])
    checks={}
    for model in ("energy_credit","energy_spatial","probability_credit","probability_spatial"):
        a=m[model];ci=a["paired_vs_dino"]
        checks[model]={"full_nll":a["full_choice_nll"]<d["full_choice_nll"],
                       "wrong_nll":a["conditional_wrong_nll"]<d["conditional_wrong_nll"],
                       "brier":a["multiclass_brier"]<=d["multiclass_brier"],
                       "tail":a["tail"]["top10_recall"]>=d["tail"]["top10_recall"],
                       "worst":gap(a)<=gap(d),
                       "supported_l1":a["supported_pair_l1_per_response"]<=d["supported_pair_l1_per_response"],
                       "empirical_zero_mass":a["empirical_zero_pair_expected_errors"]<=d["empirical_zero_pair_expected_errors"],
                       "full_ci":ci["full_nll_delta_ci95"][1]<0,
                       "wrong_ci":ci["conditional_wrong_nll_delta_ci95"][1]<0}
    return {"status":"EXPOSED_REPRESENTATION_DIAGNOSTIC","protocol_sha256":hashlib.sha256(PROTOCOL.read_bytes()).hexdigest(),
            "distance_blob":v1.DISTANCES_164_BLOB,"phase164_result_blob":v1.RESULTS_164_BLOB,
            "source":"original 50 Sable DEV readers, 3400 responses, 65 wrong; pinned source only",
            "labels":list(e.labels),"permutation":perm.tolist(),"pair_table_columns":["target","rival","offers","observed","expected"],
            "disagreement":{k:disagreement(e,offers,counts,reader,"dinov3",k) for k in ("credit","spatial","pixel64")},
            "results":results,"development_checks":checks,
            "strong_lead":any(all(v.values()) for v in checks.values()),
            "protected_outcomes_read":False,"independent_qualified":False,"solver_qualified":False,"alphabet_synthesis_paused":True}


def json_scalar(value):
    if isinstance(value, (np.bool_, np.integer, np.floating)):
        return value.item()
    raise TypeError(f"unsupported result type: {type(value).__name__}")


def encode_result(result):
    return json.dumps(result,separators=(",",":"),allow_nan=False,default=json_scalar)+"\n"


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--exposed-development",action="store_true")
    parser.add_argument("--output",type=Path,required=True)
    args=parser.parse_args()
    if not args.exposed_development:parser.error("explicit exposed-only request required")
    d=main_run()
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(encode_result(d))
