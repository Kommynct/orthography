"""Frozen categorical-only development on opposite contour structures."""
import hashlib
import json
import sys
import tempfile
from pathlib import Path

import numpy as np
from scipy.optimize import minimize
from scipy.special import logsumexp

from contour_categorical_source import (preflight, acquire, acquire_eligible, build_pretest, read_test_choices,
    require, SCORES, DESIGN_NAMES, HISTORY_NAMES)
from hobj_learning import verify_npz

NAMES=("uniform","design","history")+SCORES
LEAD=len(NAMES)-1
DRAWS=2000
MIN_PAIR=50
SEVERE=.20


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def archive(dest,name,arrays):
    path=dest.parent/(name+".npz")
    np.savez_compressed(path,**arrays)
    return {"file":path.name,"sha256":sha(path),"arrays":{
        k:{"shape":list(v.shape),"dtype":v.dtype.str,
           "sha256":hashlib.sha256(np.ascontiguousarray(v).tobytes()).hexdigest()}
        for k,v in arrays.items()}}


def features(g,model):
    if model==0:
        return None
    if model==1:
        return g["features"][:,:,:len(DESIGN_NAMES)]
    if model==2:
        return g["features"]
    return np.concatenate((g["features"],g["scores"][:,:,model-3:model-2]),axis=2)


def fit_predict(x,y,train,test):
    if x is None:
        return np.full((len(test),3),1/3),{"fixed_uniform":True}
    z=x-x.mean(axis=1,keepdims=True)
    a=z[train].astype(np.float64)
    scale=np.sqrt(np.mean(a*a,axis=(0,1)))
    scale=np.where(scale>1e-12,scale,1.)
    a=a/scale
    b=z[test]/scale
    rows=np.arange(len(train))
    actual=y[train]
    picked=a[rows,actual]
    def objective(w):
        logits=a@w
        logp=logits-logsumexp(logits,axis=1,keepdims=True)
        loss=-logp[rows,actual].sum()+.5*(w@w)
        grad=np.einsum("nt,ntk->k",np.exp(logp),a)-picked.sum(axis=0)+w
        return float(loss),grad
    opt=minimize(objective,np.zeros(a.shape[2]),jac=True,method="L-BFGS-B",
                 options={"maxiter":1500,"gtol":1e-7,"ftol":1e-12})
    require(opt.success and np.isfinite(opt.x).all() and np.max(np.abs(opt.jac))<.03,
            "conditional multinomial convergence")
    logits=b@opt.x
    p=np.exp(logits-logsumexp(logits,axis=1,keepdims=True))
    require(np.isfinite(p).all() and np.all(p>0) and np.allclose(p.sum(axis=1),1,atol=1e-10),
            "conditional probability normalization")
    return p,{"contrast_rms":scale.tolist(),"coefficients":opt.x.tolist(),
              "objective":float(opt.fun),"max_gradient":float(np.max(np.abs(opt.jac)))}


def masks(g):
    s=g["studied"];b=g["blocked"].astype(bool);f=g["fold"]
    out={"all":np.ones(len(s),bool),"novel":~s,"studied":s,"blocked":b,"interleaved":~b,
         "high":f==0,"low":f==1}
    for name in ("high","low"):
        for condition in ("blocked","interleaved"):
            out[name+"_"+condition]=out[name]&out[condition]
    return out


def targets(g):
    rec=g["records"]
    is_target=rec[:,7:10]==rec[:,5,None]
    require(np.all(is_target.sum(axis=1)==1),"unique true alternative")
    return is_target.argmax(axis=1)


def loss_arrays(p,y,t):
    n=np.arange(len(y))
    correct=p[:,n,t]
    chosen=p[:,n,y]
    wrong=y!=t
    wrong_p=1-correct
    require(np.all((wrong_p>0)&(wrong_p<1)),"wrong probability range")
    return (-np.log(chosen),-np.log(np.where(wrong[None,:],wrong_p,correct)),
            -np.log(chosen/wrong_p),wrong_p,wrong)


def group_ci(delta,groups,seed,draws=DRAWS):
    ids,ix=np.unique(groups,return_inverse=True)
    if len(ids)<2:
        return None
    count=np.bincount(ix);sums=np.bincount(ix,weights=delta)
    rng=np.random.default_rng(seed)
    draw=rng.integers(0,len(ids),size=(draws,len(ids)))
    return np.quantile(sums[draw].sum(axis=1)/count[draw].sum(axis=1),[.025,.975]).tolist()


def directed_cells(p,y,g,mask):
    rec=g["records"][mask]
    f=g["fold"][mask];b=g["blocked"][mask]
    # Opportunity includes a particular wrong alternative only if it is offered.
    cell=np.column_stack((np.repeat(f,3),np.repeat(b,3),np.repeat(rec[:,5],3),
                          rec[:,7:10].reshape(-1)))
    wrong=cell[:,2]!=cell[:,3]
    vals,ix=np.unique(cell[wrong],axis=0,return_inverse=True)
    count=np.bincount(ix)
    chosen=(np.arange(3)[None,:]==y[mask,None]).reshape(-1)[wrong]
    obs=np.bincount(ix,weights=chosen)/count
    pred=np.bincount(ix,weights=p[mask].reshape(-1)[wrong])/count
    keep=count>=MIN_PAIR
    rows=[{"structure":("high","low")[v[0]],"schedule":("interleaved","blocked")[v[1]],
           "target":chr(97+v[2]),"wrong_choice":chr(97+v[3]),"opportunities":int(n),
           "observed":float(a),"predicted":float(z),"supported":bool(k)}
          for v,n,a,z,k in zip(vals,count,obs,pred,keep)]
    severe=(obs>=SEVERE)&keep;called=(pred>=SEVERE)&keep;both=severe&called
    return {"cells":rows,"supported_pairs":int(keep.sum()),
            "max_directed_error":float(np.max(np.abs(obs[keep]-pred[keep]))) if keep.any() else None,
            "mean_directed_error":float(np.mean(np.abs(obs[keep]-pred[keep]))) if keep.any() else None,
            "severe_actual":int(severe.sum()),"severe_predicted":int(called.sum()),"severe_recalled":int(both.sum()),
            "severe_recall":float(both.sum()/severe.sum()) if severe.any() else None,
            "severe_precision":float(both.sum()/called.sum()) if called.any() else None}


def reliability(pred,actual):
    bins=np.minimum(9,np.floor(10*pred).astype(int))
    result=[]
    for i in range(10):
        m=bins==i
        if m.any():
            result.append({"bin":i,"count":int(m.sum()),"predicted":float(pred[m].mean()),
                           "observed":float(actual[m].mean())})
    ece=sum(r["count"]*abs(r["predicted"]-r["observed"]) for r in result)/len(actual)
    return {"bins":result,"ece":float(ece)}


def metrics(p,y,g):
    t=targets(g)
    full,wrong_nll,conditional,pw,wrong=loss_arrays(p,y,t)
    ms=masks(g);results={}
    for j,name in enumerate(NAMES):
        results[name]={}
        for label,m in ms.items():
            require(m.any(),"endpoint support")
            cond=m&wrong
            a=float(wrong[m].mean());b=float(pw[j,m].mean())
            results[name][label]={"opportunities":int(m.sum()),"wrong_trials":int(cond.sum()),
                "full_nll":float(full[j,m].mean()),"wrong_nll":float(wrong_nll[j,m].mean()),
                "conditional_wrong_nll":float(conditional[j,cond].mean()) if cond.any() else None,
                "actual_wrong":a,"predicted_wrong":b,"absolute_wrong_bias":abs(a-b),
                "wrong_calibration":reliability(pw[j,m],wrong[m]),
                **directed_cells(p[j],y,g,m)}
    checks={};intervals={}
    lead=results[NAMES[LEAD]]
    for j,name in enumerate(NAMES[:-1]):
        cis={}
        other=results[name]
        for e,label in enumerate(("all","novel")):
            for h,(loss,kind,mask) in enumerate(((full,"full",ms[label]),
                                               (conditional,"conditional_wrong",ms[label]&wrong))):
                for cluster,seed,col in (("reader",6311,0),("target_image",6411,4)):
                    cis[f"{label}_{kind}_{cluster}"]=group_ci(
                        loss[LEAD,mask]-loss[j,mask],g["records"][mask,col],seed+10*e+h)
        intervals[name]=cis
        labels=("all","novel","studied","blocked","interleaved","high","low")
        checks[name]={
            "likelihood_superiority":all(v is not None and v[1]<0 for v in cis.values()),
            "absolute_wrong_bias_noninferior":all(lead[k]["absolute_wrong_bias"]<=other[k]["absolute_wrong_bias"]
                                                 for k in labels),
            "directed_tail_noninferior":all(lead[k]["max_directed_error"] is not None
                and other[k]["max_directed_error"] is not None and
                lead[k]["max_directed_error"]<=other[k]["max_directed_error"] for k in labels),
            "severe_recall_noninferior":all(lead[k]["severe_recall"] is not None
                and other[k]["severe_recall"] is not None and lead[k]["severe_recall"]>=other[k]["severe_recall"]
                for k in ("all","novel"))}
    return {"models":results,"lead":NAMES[LEAD],"paired_intervals":intervals,"checks":checks,
            "developmental_admission":all(all(c.values()) for c in checks.values())}


def pinned_pretest(inputs):
    root=Path(__file__).parent
    q=json.loads((root/"contour-categorical-input.json").read_text())
    require(set(q)=={"id","report_blob","pretest_sha256"} and
            q["id"] in ("contour-categorical-pretest-20261212-01","contour-categorical-pretest-20261212-02"),"explicit frozen pretest request")
    folder=root/"results/contour-categorical"/q["id"]
    raw=(folder/"results.json").read_bytes()
    require(hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()==q["report_blob"],
            "frozen pretest report blob")
    report=json.loads(raw)
    require(report["status"]=="FROZEN_PRETEST" and not report["test_outcome_values_read"]
            and not report["protected_outcomes_read"] and report["original_full_source_gate"]=="FAILED_UNCHANGED"
            and report["model_order"]==list(NAMES) and report["design_features"]==list(DESIGN_NAMES)
            and report["history_features"]==list(HISTORY_NAMES)
            and report["stages"]["pretest"]["sha256"]==q["pretest_sha256"],"frozen pretest provenance")
    g=verify_npz(folder,report["stages"]["pretest"])
    require(set(g)=={"records","features","scores","studied","blocked","fold","eligible","offer_codes"},
            "frozen array membership")
    r=g["records"];eligible=g["eligible"];tests=inputs[-1];take=np.isin(tests["records"][:,0],eligible)
    require(r.shape==(5760,10) and len(eligible)==len(set(eligible))==60
            and np.array_equal(r,tests["records"][take])
            and np.array_equal(g["scores"],tests["scores"][take])
            and g["features"].shape==(5760,3,len(DESIGN_NAMES)+len(HISTORY_NAMES))
            and g["offer_codes"].shape==(5760,3)
            and np.all(np.sort(g["offer_codes"],axis=1)[:,1:]!=np.sort(g["offer_codes"],axis=1)[:,:-1])
            and np.array_equal(g["fold"],inputs[3][r[:,4]])
            and np.array_equal(np.bincount(g["fold"]),[2688,3072])
            and g["studied"].shape==g["blocked"].shape==(5760,)
            and g["studied"].dtype==np.dtype(bool) and np.isin(g["blocked"],[0,1]).all(),
            "frozen eligible predictions and folds")
    return g,q


def main(dest,mode):
    dest=Path(dest)
    report={"status":"PRETEST_INCOMPLETE" if mode=="pretest" else "EVALUATION_PREFLIGHT_INCOMPLETE",
            "original_full_source_gate":"FAILED_UNCHANGED",
            "training_outcomes_previously_exposed":True,"training_outcome_values_read":False,
            "test_outcome_values_read":False,"human_outcome_values_read":False,
            "protected_outcomes_read":False,"independent_qualified":False,
            "rt_used":False,"stages":{},"model_order":list(NAMES),
            "design_features":list(DESIGN_NAMES),"history_features":list(HISTORY_NAMES)}
    def save():
        dest.write_text(json.dumps(report,indent=2,allow_nan=False)+"\n")
    save()
    try:
        require(mode in ("pretest","evaluate"),"explicit categorical mode")
        inputs=preflight()
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            if mode=="pretest":
                paths,errors=acquire(root,inputs[0])
                report["source_errors"]=errors;report["verified_DAT_files"]=len(paths);save()
                require(not errors and len(paths)==77,"complete original corpus acquisition")
                report["training_outcome_values_read"]=report["human_outcome_values_read"]=True;save()
                g,_=build_pretest(root,inputs,paths)
                report["stages"]["pretest"]=archive(dest,"pretest",g)
                report["eligible_readers"]=len(g["eligible"])
                report["eligible_test_opportunities"]=len(g["records"])
                report["studied_opportunities"]=int(g["studied"].sum())
                report["novel_opportunities"]=int((~g["studied"]).sum())
                report["fold_test_counts"]=np.bincount(g["fold"]).tolist()
                report["exact_training_aggregate_matches"]=480
                report["status"]="FROZEN_PRETEST"
                save()
                return
            g,q=pinned_pretest(inputs)
            report["frozen_pretest"]=q
            report["eligible_readers"]=len(g["eligible"])
            report["eligible_test_opportunities"]=len(g["records"])
            report["fold_test_counts"]=np.bincount(g["fold"]).tolist()
            paths,errors=acquire_eligible(root,inputs[0],g["eligible"])
            report["source_errors"]=errors;report["verified_DAT_files"]=len(paths);save()
            require(not errors and len(paths)==60,"complete eligible acquisition")
            report["test_outcome_values_read"]=report["human_outcome_values_read"]=True
            report["retire_eligible_test_folds"]=True
            report["status"]="TEST_EXPOSED_INCOMPLETE"
            save()
            y=read_test_choices(paths,g,inputs[2])
            report["validated_categorical_test_choices"]=len(y)
            save()
        prediction=np.full((len(NAMES),len(y),3),np.nan)
        for fold in (0,1):
            train=np.flatnonzero(g["fold"]!=fold)
            test=np.flatnonzero(g["fold"]==fold)
            params={}
            for i,name in enumerate(NAMES):
                p,params[name]=fit_predict(features(g,i),y,train,test)
                prediction[i,test]=p
            report["stages"]["prediction_"+str(fold)]=archive(dest,"prediction-"+str(fold),
                {"records":g["records"][test],"probabilities":prediction[:,test,:]})
            report.setdefault("fold_parameters",{})[str(fold)]=params
            save()
        require(np.isfinite(prediction).all(),"complete held prediction coverage")
        report["evaluation"]=metrics(prediction,y,g)
        report["status"]="DEVELOPMENT_EVALUATED_NOT_INDEPENDENT"
    except Exception as exc:
        report["exception"]=type(exc).__name__
        # Only own short, fixed validation messages, never source token values.
        if isinstance(exc,ValueError) and len(str(exc))<100 and all(c.isascii() and (c.isalnum() or c in " -_/") for c in str(exc)):
            report["error"]=str(exc)
    save()


if __name__=="__main__":
    main(sys.argv[1],sys.argv[2])
