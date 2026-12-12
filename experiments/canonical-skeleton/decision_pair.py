"""Experiment 2: actual post-cued alternatives, held-reader binary predictions."""
import hashlib,json,tempfile
from pathlib import Path
import numpy as np
from scipy.io import loadmat
from scipy.special import ndtr
from decision_rank import fit_first,K,MASK,SIGMA,SEED
from rtnet_source_audit import download
HERE=Path(__file__).resolve().parent
AUDIT=HERE/"results/decision-rank/decision-rank-20261212-01/source-followup.json"
AUDIT_SHA="f5c66175f3e553e67d8fdd6c803e784d018ca9f356fffbb8506c62a930bbfc0b"
SOURCE=("z84xs",1281,"c53948e8798da511384b9c490526a613f6c011ee967c8f569adc936edb1793c5")
LEAD="summary_random"

def counts(path):
    d=loadmat(path,variable_names=["data"],simplify_cells=True)["data"]
    f=np.asarray(d["respPattern_cond1"]); b=np.asarray(d["respPattern_cond2"]); a=np.asarray(d["acc"])
    if f.shape!=(10,K,K) or b.shape!=(10,K,K,2) or a.shape!=(10,2): raise ValueError("locked pair shape")
    if not all(x.dtype.kind in "iu" and np.all(x>=0) for x in (f,b)): raise ValueError("count types")
    f=f.astype(int);b=b.astype(int)
    if np.any(b[:,~MASK]) or not np.all(f.sum(axis=(1,2))==1500) or not np.all(b.sum(axis=(1,2,3))==1500):
        raise ValueError("pair schedule")
    ac=np.c_[np.trace(f,axis1=1,axis2=2)/1500,b[:,:,:,0].sum(axis=(1,2))/1500]
    if not np.allclose(ac,a,atol=1e-8,rtol=1e-7): raise ValueError("author accuracy mismatch")
    return f,b,{"readers":10,"six_choice_trials":int(f.sum()),"two_choice_trials":int(b.sum()),
                "six_choice_accuracy":float(ac[:,0].mean()),"two_choice_accuracy":float(ac[:,1].mean()),
                "author_accuracy_agrees":True,"offered_alternatives_verified":True}

def predict(means,first,train):
    t=np.diag(first)[:,None];remaining=1-t-first
    delta=np.diag(means)[:,None]-means
    grid=np.stack([ndtr(delta/np.sqrt(2*(1+s*s))) for s in SIGMA])
    for g in grid: g[~MASK]=.5
    losses=[nll(x,train) for x in grid];ix=int(np.argmin(losses))
    models={"population":grid[0],"summary_random":t+.5*remaining,
            "summary_strategic_diagnostic":t+(2/3)*remaining,
            "restricted_first_probability":t/(t+first),
            "exp3_sigma2_frozen_diagnostic":grid[list(SIGMA).index(2.)],
            "fitted_postcue_noise":grid[ix],
            "empirical_pair":(train[:,:,0]+.5)/(train.sum(axis=2)+1)}
    for p in models.values(): p[~MASK]=.5
    return models,{"selected_sigma":float(SIGMA[ix]),"training_nll_curve":losses}

def nll(p,c):
    return float(-(c[...,0]*np.log(np.clip(p,1e-12,1))+c[...,1]*np.log(np.clip(1-p,1e-12,1))).sum()/c.sum())

def metrics(p,c):
    n=c.sum(axis=3);err=c[...,1];obs=err.sum(axis=0)/np.maximum(n.sum(axis=0),1)
    pre=((1-p)*n).sum(axis=0)/np.maximum(n.sum(axis=0),1)
    mask=MASK&(n.sum(axis=0)>0)
    diff=np.abs(obs-pre);worst=np.unravel_index(np.argmax(np.where(mask,diff,-1)),diff.shape)
    eligible=np.flatnonzero(mask.ravel());ids=eligible[np.argsort(-obs.ravel()[eligible],kind="stable")[:10]]
    chosen=eligible[np.argsort(-pre.ravel()[eligible],kind="stable")[:10]]
    return {"binary_nll":nll(p,c),"binary_brier":float((c[...,0]*(1-p)**2+c[...,1]*p*p).sum()/c.sum()),
            "observed_accuracy":float(c[...,0].sum()/c.sum()),"predicted_accuracy":float((p*n).sum()/c.sum()),
            "max_directed_error":float(diff[mask].max()),"top10_recall":len(set(ids)&set(chosen))/10,
            "worst_pair":{"target":int(worst[0]+1),"offered_rival":int(worst[1]+1),"observed_error":float(obs[worst]),"predicted_error":float(pre[worst])},
            "observed_wrong_given_pair":obs.tolist(),"predicted_wrong_given_pair":pre.tolist()}

def ci(p,q,c):
    a=-c[...,0]*(np.log(np.clip(p,1e-12,1))-np.log(np.clip(q,1e-12,1)))-c[...,1]*(np.log(np.clip(1-p,1e-12,1))-np.log(np.clip(1-q,1e-12,1)))
    d=a.sum(axis=(1,2));n=c.sum(axis=(1,2,3))
    w=np.random.default_rng(SEED).multinomial(len(c),np.full(len(c),1/len(c)),size=4000)
    return np.quantile((w@d)/(w@n),[.025,.975]).tolist()

def evaluate(f,c):
    p={};fits=[]
    for r in range(10):
        keep=np.arange(10)!=r;means,first,fit=fit_first(f[keep].sum(axis=0))
        m,z=predict(means,first,c[keep].sum(axis=0))
        for name,x in m.items(): p.setdefault(name,[]).append(x)
        fits.append({"first_fit":fit,**z})
    p={n:np.stack(v) for n,v in p.items()}
    out={n:metrics(x,c) for n,x in p.items()}
    primary={}
    for n in ("population","restricted_first_probability","fitted_postcue_noise","empirical_pair"):
        a,b=out[LEAD],out[n];i=ci(p[LEAD],p[n],c)
        primary[n]={"nll":a["binary_nll"]<b["binary_nll"],"brier":a["binary_brier"]<=b["binary_brier"],
                    "max_directed_error":a["max_directed_error"]<=b["max_directed_error"],
                    "recall":a["top10_recall"]>=b["top10_recall"],"favorable_ci":i[1]<0,"reader_bootstrap_ci":i}
    return {"models":out,"fits":fits,"reader_folds":10,"lead":LEAD,"criteria":primary,
            "fixed_lead_success":all(all(v for k,v in z.items() if k!="reader_bootstrap_ci") for z in primary.values())}

def main(output):
    if hashlib.sha256(AUDIT.read_bytes()).hexdigest()!=AUDIT_SHA: raise ValueError("audit hash")
    a=json.loads(AUDIT.read_text())["sources"]["decision_cleanup"]["sources"]
    x=[v for v in a if v["folder"].startswith("Experiment 2/")]
    if len(x)!=1 or x[0]["provenance"]["sha256"]!="aed5484a0edb7aab39536c2b7aa400d9442cc145da24103fcf1e4741c93fa52d": raise ValueError("offer mapping provenance")
    with tempfile.TemporaryDirectory() as t:
        p,source=download(Path(t),"exp2",*SOURCE)
        f,c,admission=counts(p);result=evaluate(f,c)
    obj={"status":"YEON_RAHNEV_EXPERIMENT2_DEVELOPMENT_ONLY","protected_outcomes_read":False,
         "alphabet_synthesis_paused":True,"independent_qualified":False,"source":source,"admission":admission,"result":result,
         "limitations":["Only offered target/rival pair; conditional wrong-choice NLL is trivially zero in binary task.",
                        "First-choice model fit only other readers; sigma2 diagnostic fixed from failed Exp3 contrast, not admitted parameter.",
                        "Postcue task cannot by itself identify noise vs loss/retrieval mechanisms. No numerical transfer to RTNet."]}
    out=Path(output);out.write_text(json.dumps(obj,indent=2,allow_nan=False)+"\n")
    lines=["# Experiment 2 post-cued pair choices","",f"Full SHA256: {hashlib.sha256(out.read_bytes()).hexdigest()}",
           f"Observed pair accuracy {admission['two_choice_accuracy']:.6f}; 15000 first and 15000 binary choices, ten held-reader folds.",
           "","| Model | Binary NLL | Brier | Max pair error | Accuracy |","|---|---:|---:|---:|---:|"]
    for n,m in result["models"].items(): lines.append(f"| {n} | {m['binary_nll']:.6f} | {m['binary_brier']:.6f} | {m['max_directed_error']:.6f} | {m['predicted_accuracy']:.6f} |")
    lines.extend(["","Fixed lead success: "+str(result["fixed_lead_success"]),"","No independent qualification."])
    out.with_name("REPORT.md").write_text("\n".join(lines)+"\n")
if __name__=="__main__":
    import sys
    main(sys.argv[1])
