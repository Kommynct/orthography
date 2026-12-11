"""Exposed-only regional evidence uncertainty; no generator or protected readers."""
from __future__ import annotations
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
from scipy.ndimage import gaussian_filter
from scipy.optimize import minimize
from scipy.special import logsumexp

import task_fusion_v1 as v1
import task_fusion_transfer_v2 as v2
import task_fusion_matched_v3 as v3
import collins_observer as collins
import geometry_observer as optical

HERE = Path(__file__).resolve().parent
PROTOCOL = HERE / "STRUCTURED_CHOICE_PROTOCOL.md"
BETAS = np.array([.125,.25,.5,1,2,4,8,16,32,64,128,256,512])
REGIONS = tuple(tuple((y+dy)*4+x+dx for dy in range(2) for dx in range(2))
                for y in range(3) for x in range(3))
EDGES = tuple((y*4+x, y*4+x+1) for y in range(4) for x in range(3)) + tuple(
              (y*4+x,(y+1)*4+x) for y in range(3) for x in range(4))
STATES = {"intact":(0,3),"erasure":(0,1,3),"binding":(0,2,3),
          "complete":(0,1,2,3),"permuted":(0,1,2,3),
          "optical_full":(0,3),"dino_full":(0,3)}
CAP = .022018368865420287
V3_RESULT = HERE / "results/task-fusion-v3/fusion-v3-matched-20261211/results.json"
V3_BLOB = "e353d8c6d247552c5c66cb7f017a72576fb7add5"


def feature(mask):
    a=np.asarray(mask,dtype=float)
    if a.shape!=(128,128) or not np.isfinite(a).all() or a.min()<0 or a.max()>1 or not a.any():
        raise ValueError("invalid registered raster")
    channels=[]
    for sigma in optical.FROZEN_BLURS_PX:
        b=v3.area_pool(gaussian_filter(a,sigma),32)
        norm=np.linalg.norm(b)
        if norm<=0:
            raise ValueError("empty perceptual channel")
        channels.append(b.reshape(4,8,4,8).transpose(0,2,1,3).reshape(16,64)/norm/np.sqrt(3))
    return np.concatenate(channels,axis=1)


def distances(query, candidates, scale):
    """Return raw state costs for arbitrary query evidence and all candidate images."""
    q=np.asarray(query,dtype=float)
    c=np.asarray(candidates,dtype=float)
    if (q.ndim!=2 or q.shape[0]!=16 or c.ndim!=3 or c.shape[1:]!=q.shape
            or len(c)<2 or not np.isfinite(q).all() or not np.isfinite(c).all()
            or not np.isfinite(scale) or scale<=0):
        raise ValueError("invalid query/candidates/scale")
    tile=np.square(c-q).sum(axis=2)
    base=tile.sum(axis=1)
    erased=np.stack([np.maximum(0,base-tile[:,list(r)].sum(axis=1)) for r in REGIONS])
    swapped=np.stack([np.maximum(0,base-tile[:,i]-tile[:,j]
                        +np.square(c[:,i]-q[j]).sum(axis=1)
                        +np.square(c[:,j]-q[i]).sum(axis=1)) for i,j in EDGES])
    return base/scale,erased/scale,swapped/scale


def components(costs, beta):
    """State-conditional decision then state average; last axis is candidates."""
    base,erased,swapped=costs
    def norm(z):
        return np.exp(z-logsumexp(z,axis=-1,keepdims=True))
    if not np.isfinite(beta) or beta<0:
        raise ValueError("invalid inverse temperature")
    clean=norm(-beta*base)
    erase=norm(-beta*erased).mean(axis=0)
    bind=norm(np.logaddexp(-beta*base[None,...],-beta*swapped)-np.log(2)).mean(axis=0)
    return np.stack([clean,erase,bind,np.full_like(clean,1/clean.shape[-1])],axis=-1)


def feature_scale(f):
    d=np.square(f[:,None]-f[None,:]).sum(axis=(2,3))
    s=float(np.median(d[np.triu_indices(len(f),1)]))
    if not np.isfinite(s) or s<=1e-12:
        raise ValueError("degenerate geometry")
    return s


def candidate_components(f, query_indices, offers, scale):
    # Cache only image-derived cost states. Normalization occurs over actual offers.
    cs=[distances(q,f,scale) for q in f]
    base=np.stack([c[0] for c in cs])
    erased=np.stack([c[1] for c in cs],axis=1)
    swapped=np.stack([c[2] for c in cs],axis=1)
    idx=query_indices[:,None]
    costs=(base[idx,offers],erased[:,idx,offers],swapped[:,idx,offers])
    return np.stack([components(costs,b) for b in BETAS])


def conventional_components(d,query_indices,offers):
    raw=d[query_indices[:,None],offers]
    out=[]
    for b in BETAS:
        z=-b*raw
        p=np.exp(z-logsumexp(z,axis=1,keepdims=True))
        out.append(np.stack([p,p,p,np.full_like(p,1/p.shape[1])],axis=-1))
    return np.stack(out)


def fit(grid, counts, train, active):
    n=float(counts[train].sum())
    if n<=0:
        raise ValueError("empty fit")
    c=counts[train].ravel()/n
    nz=c>0
    c=c[nz]
    profile=[]
    for bi,beta in enumerate(BETAS):
        x=grid[bi,train][:,:,list(active)].reshape(-1,len(active))[nz]
        def loss(w):
            q=np.maximum(x@w,1e-300)
            return float(-c@np.log(q)), -(c/q)@x
        bounds=[(0.,1.)]*(len(active)-1)+[(1e-6,1.)]
        res=minimize(loss,np.full(len(active),1/len(active)),jac=True,
                     method="SLSQP",bounds=bounds,
                     constraints=[{"type":"eq","fun":lambda w:w.sum()-1,
                                   "jac":lambda w:np.ones_like(w)}],
                     options={"ftol":1e-11,"maxiter":200})
        if not res.success or not np.isfinite(res.fun) or abs(res.x.sum()-1)>1e-7:
            raise ValueError("mixture fit failed: "+str(res.message))
        w=np.maximum(res.x,0)
        w/=w.sum()
        q=np.maximum(x@w,1e-300)
        # Observed information on mixture simplex; boundary fits not regular.
        delta=(x[:,:-1]-x[:,-1,None])/q[:,None]
        h=(delta.T*c)@delta
        full=np.zeros(4)
        full[list(active)]=w
        profile.append({"beta":float(beta),"weights":full.tolist(),"train_nll":loss(w)[0],
                        "observed_information_eigenvalues":np.linalg.eigvalsh(h).tolist()})
    best=min(range(len(profile)),key=lambda i:profile[i]["train_nll"])
    return {"selected":best,"profile":profile}


def apply(grid, fit_result, rows):
    i=fit_result["selected"]
    w=np.asarray(fit_result["profile"][i]["weights"])
    p=grid[i,rows]@w
    if not np.isfinite(p).all() or (p<=0).any() or not np.allclose(p.sum(axis=1),1.,atol=1e-9):
        raise ValueError("invalid full-choice prediction")
    return p


def extra_metrics(e,p):
    counts=np.asarray([x.counts for x in e.episodes])
    q=np.asarray([x.target for x in e.episodes])
    offers=np.asarray([x.offered for x in e.episodes])
    nr=counts.sum(axis=1)
    wrong=offers!=q[:,None]
    n=len(e.labels)
    index=(q[:,None]*n+offers)[wrong]
    opportunity=np.broadcast_to(nr[:,None],p.shape)[wrong]
    obs=counts[wrong]
    pred=(nr[:,None]*p)[wrong]
    o=np.bincount(index,weights=obs,minlength=n*n)
    a=np.bincount(index,weights=opportunity,minlength=n*n)
    z=np.bincount(index,weights=pred,minlength=n*n)
    valid=a>0
    support=a>=10
    rate=np.divide(z,a,out=np.zeros_like(z),where=valid)
    actual=np.divide(o,a,out=np.zeros_like(o),where=valid)
    zero=support&(o==0)
    bins=np.array([0,.001,.005,.01,.025,.05,.1,.2,.4,.6,1.])
    calibration=[]
    for lo,hi in zip(bins[:-1],bins[1:]):
        ix=(p[wrong]>=lo)&((p[wrong]<hi) if hi<1 else (p[wrong]<=hi))
        calibration.append({"lo":lo,"hi":hi,"offers":int(opportunity[ix].sum()),
                            "actual":int(obs[ix].sum()),"expected":float(pred[ix].sum())})
    tw=np.sum(counts*wrong,axis=1)
    tp=np.sum(p*wrong,axis=1)*nr
    target=[{"target":e.labels[i],"responses":int(nr[q==i].sum()),
             "observed_wrong":int(tw[q==i].sum()),"expected_wrong":float(tp[q==i].sum())}
            for i in range(n)]
    asym=[]
    direction_loss=0.
    direction_n=0
    for i in range(n):
        for j in range(i+1,n):
            ij=i*n+j; ji=j*n+i
            if not(support[ij] and support[ji]):
                continue
            asym.append(abs((actual[ij]-actual[ji])-(rate[ij]-rate[ji])))
            # Compare exposure-adjusted directional rates, restoring unequal opportunity counts.
            pr=z[ij]/max(z[ij]+z[ji],1e-300)
            if o[ij]+o[ji]>0:
                direction_loss-=o[ij]*np.log(max(pr,1e-300))+o[ji]*np.log(max(1-pr,1e-300))
                direction_n+=o[ij]+o[ji]
    return {"target_calibration":target,
            "target_wrong_rate_mae":float(np.mean([abs(t["observed_wrong"]-t["expected_wrong"])/t["responses"] for t in target])),
            "wrong_choice_calibration_bins":calibration,
            "wrong_choice_binary_brier":float((opportunity*p[wrong]**2+obs*(1-2*p[wrong])).sum()/opportunity.sum()),
            "max_trial_wrong_probability":float(p[wrong].max()),
            "supported_pairs_above_old_ceiling":int((support&(rate>CAP)).sum()),
            "supported_zero_pairs":int(zero.sum()),
            "supported_zero_pairs_above_ceiling":int((zero&(rate>CAP)).sum()),
            "empirical_zero_pair_expected_errors":float(z[valid&(o==0)].sum()),
            "supported_pair_l1_per_response":float(np.abs(z[support]-o[support]).sum()/nr.sum()),
            "supported_reverse_pairs":len(asym),
            "directed_asymmetry_mae":float(np.mean(asym)) if asym else None,
            "conditional_direction_nll":float(direction_loss/direction_n) if direction_n else None,
            "pair_table":[{"target":int(k//n),"rival":int(k%n),"offers":int(a[k]),
                           "observed":int(o[k]),"expected":float(z[k])} for k in np.flatnonzero(valid)]}


def run():
    old=v1.pinned_json(V3_RESULT,V3_BLOB)
    if old["protected_outcomes_read"] or old["independent_qualified"]:
        raise ValueError("unexpected baseline provenance")
    es=[v1.collins_evidence(),v1.sable_evidence()]
    sm,source=v3.get_sable_masks()
    masks=[{name:collins.image_mask(name) for name in es[0].labels},sm]
    prepared={}
    for e,m in zip(es,masks,strict=True):
        g,provenance=v3.build_geometry(m,e)
        f=np.stack([feature(m[name]) for name in e.labels])
        scale=feature_scale(f)
        q=np.array([x.target for x in e.episodes])
        offers=np.array([x.offered for x in e.episodes])
        counts=np.array([x.counts for x in e.episodes],dtype=float)
        reader=np.array([x.reader for x in e.episodes])
        perm=np.random.default_rng(18603).permutation(len(f))
        main=candidate_components(f,q,offers,scale)
        grids={k:main for k in ("intact","erasure","binding","complete")}
        grids["permuted"]=candidate_components(f[perm],q,offers,scale)
        grids["optical_full"]=conventional_components(g["optical"].distances,q,offers)
        if e.name=="sable":
            d=v1.pinned_json(v1.ROOT/"phase164/DISTANCES.json",v1.DISTANCES_164_BLOB)
            grids["dino_full"]=conventional_components(np.asarray(d["M"]["dinov3"]),q,offers)
        provenance.update({"regional_scale":scale,"geometry_permutation":perm.tolist(),
                           "regional_feature_sha256":hashlib.sha256(f.astype("<f8").tobytes()).hexdigest()})
        if e.name=="sable":
            provenance.update(source)
        prepared[e.name]={"e":e,"g":g,"provenance":provenance,"grids":grids,
                          "counts":counts,"reader":reader,"fits":[],"prediction":{}}
        print("prepared",e.name,flush=True)
    for fold in range(5):
        for data in prepared.values():
            train=data["reader"]%5!=fold
            fits={name:fit(grid,data["counts"],train,STATES[name])
                  for name,grid in data["grids"].items()}
            data["fits"].append(fits)
        for name,data in prepared.items():
            e=data["e"]
            i=0 if name=="collins" else 1
            rows=np.flatnonzero(data["reader"]%5==fold)
            p=data["prediction"]
            for model,grid in data["grids"].items():
                p.setdefault(model,np.empty_like(data["counts"]))[rows]=apply(grid,data["fits"][fold][model],rows)
            other=prepared["sable" if name=="collins" else "collins"]
            # No target-family choice fitting for this transfer condition.
            p.setdefault("complete_transfer",np.empty_like(data["counts"]))[rows]=apply(
                data["grids"]["complete"],other["fits"][fold]["complete"],rows)
            p.setdefault("uniform",np.empty_like(data["counts"]))[rows]=1/data["counts"].shape[1]
            pars=old["fold_parameters"][fold]
            for model,geom in [("prior_separate","prior"),("optical_separate","optical")]:
                predictions=p.setdefault(model,np.empty_like(data["counts"]))
                for r in rows:
                    predictions[r]=v3.predict(e,data["g"][geom],e.episodes[r],pars["task_error"][i],
                        pars["betas"][model][i],data["provenance"]["features"][geom]["scale"])
        print("fit fold",fold,flush=True)
    result={}
    for name,data in prepared.items():
        e=data["e"]
        acc={model:v2.Accumulator(e) for model in data["prediction"]}
        for model,p in data["prediction"].items():
            for row,item in enumerate(e.episodes):
                fold=item.reader%5
                omission=old["fold_parameters"][fold]["task_omission"][0 if name=="collins" else 1]
                acc[model].observe(item,p[row],omission)
        metrics={}
        for model,p in data["prediction"].items():
            m=acc[model].summary()
            m["joint_presentation_nll"]=m["omission_nll_per_presentation"]+m["full_choice_nll"]*m["responses"]/m["presentations"]
            m.update(extra_metrics(e,p))
            m["paired_vs_optical"]=v2.reader_bootstrap(acc[model],acc["optical_separate"])
            m["paired_vs_intact"]=v2.reader_bootstrap(acc[model],acc["intact"])
            if model in ("prior_separate","optical_separate"):
                for key in ("full_choice_nll","conditional_wrong_nll","multiclass_brier","directed_pair_l1_per_response"):
                    if abs(m[key]-old["comparisons"][model][name][key])>5e-7:
                        raise ValueError("v3 baseline parity failed: "+model+"/"+name+"/"+key)
            metrics[model]=m
        result[name]={"labels":list(e.labels),"source":data["provenance"],"fits":data["fits"],"metrics":metrics}
    checks={}
    for name,res in result.items():
        m=res["metrics"]
        a=m["complete"]
        def gap(x):
            t=x["tail"]["worst_observed_pair"]
            return abs(t["observed_risk"]-t["predicted_risk"])
        checks[name]={b:{"full_nll_improved":a["full_choice_nll"]<m[b]["full_choice_nll"],
                         "wrong_nll_improved":a["conditional_wrong_nll"]<m[b]["conditional_wrong_nll"],
                         "tail_recall_not_worse":a["tail"]["top10_recall"]>=m[b]["tail"]["top10_recall"],
                         "worst_pair_error_not_worse":gap(a)<=gap(m[b]),
                         "supported_l1_not_worse":a["supported_pair_l1_per_response"]<=m[b]["supported_pair_l1_per_response"]}
                      for b in ("optical_separate","intact")}
    success=all(all(c.values()) for d in checks.values() for c in d.values())
    return {"status":"EXPOSED_STRUCTURED_CHOICE_DEVELOPMENT","protocol_sha256":hashlib.sha256(PROTOCOL.read_bytes()).hexdigest(),
            "baseline_blob":V3_BLOB,"sources":result,"development_checks":checks,
            "development_success":success,"protected_outcomes_read":False,
            "independent_qualified":False,"solver_qualified":False,"alphabet_synthesis_paused":True,
            "uncertainty":"Reader bootstrap conditional on fixed folds, no family population inference. Observed information is descriptive, boundary weights nonregular. Geometry approximate for Collins; no known retinal scale or observed erasure/binding states.",
            "omissions":"Separate response-conditional choice and beta-binomial omission estimate; no imputed choices."}


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--exposed-development",action="store_true")
    parser.add_argument("--output",type=Path,required=True)
    args=parser.parse_args()
    if not args.exposed_development:
        parser.error("explicit exposed-only request required")
    d=run()
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps(d,sort_keys=True,indent=2,allow_nan=False)+"\n")
    for name,s in d["sources"].items():
        for model,m in s["metrics"].items():
            print(name,model,m["full_choice_nll"],m["conditional_wrong_nll"],m["tail"]["top10_recall"],flush=True)


if __name__=="__main__":
    main()
