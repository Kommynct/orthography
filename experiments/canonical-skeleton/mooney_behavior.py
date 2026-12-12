"""Fixed, crossed Mooney recognition-state evaluation; never interpret verbal labels."""
import csv
import itertools
import json
import re
import sys
import tempfile
from pathlib import Path

import numpy as np
from scipy.optimize import minimize
from scipy.special import logsumexp
from mooney_precheck import (ROOT,META,META_BLOB,DESIGN,DESIGN_BLOB,CSV_IDS,MODELS,FEATURES,
                             PRESCORE_BLOB,require,sha,verify_prescore,selected_design,read_pinned)
from recognition_source_followup import download

INPUT=ROOT/"mooney-behavior-input.json"
NAMES=("condition_prior",)+tuple(m+"_"+f for m in MODELS for f in FEATURES)
LEAD=NAMES.index("dinov2_local_symmetric_mean")
DRAWS=2000

def preflight():
    q=json.loads(INPUT.read_text())
    require(set(q)=={"precheck_id","source_blob","design_sha256","response_coding_evidence"},"input manifest")
    require(re.fullmatch(r"mooney-precheck-[a-z0-9_-]{4,40}",q["precheck_id"]),"precheck id")
    folder=ROOT/"results/mooney-precheck"/q["precheck_id"]
    d=read_pinned(folder/"source.json",q["source_blob"])
    require(d["status"]=="FROZEN_DESIGN_ONLY" and d["array_hashes_verified"] and
            not d["human_outcome_values_read"] and not d["protected_outcomes_read"] and
            d["prescore_blob"]==PRESCORE_BLOB,"precheck status")
    evidence=q["response_coding_evidence"]
    require(isinstance(evidence,list) and len(evidence)>0,"response coding not certified")
    allowed={(doc["id"],x["line"],x["expression"]) for doc in d["author_semantics"] for x in doc["expressions"]}
    require(all(set(x)=={"id","line","expression"} and (x["id"],x["line"],x["expression"]) in allowed for x in evidence),"coding provenance")
    combined=" ".join(x["expression"] for x in evidence)
    require(re.search(r"\b0\b",combined) and re.search(r"\b1\b",combined),"binary coding evidence")
    p=folder/"design.npz"
    require(sha(p.read_bytes())==q["design_sha256"]==d["design"]["sha256"],"design archive hash")
    with np.load(p,allow_pickle=False) as z:
        require(set(z.files)==set(d["design"]["arrays"]),"design array inventory")
        arrays={}
        for k,v in d["design"]["arrays"].items():
            a=z[k]
            require(list(a.shape)==v["shape"] and a.dtype.str==v["dtype"] and np.isfinite(a).all() and
                    sha(np.ascontiguousarray(a).tobytes())==v["sha256"],"design array hash")
            arrays[k]=a
    concepts,assets,features,_=verify_prescore()
    require(np.array_equal(arrays["features"],features),"feature source linkage")
    source=read_pinned(META,META_BLOB)
    design=read_pinned(DESIGN,DESIGN_BLOB)
    manifest={m["public_file_id"]:m for m in source["sources"]["things_mooney_trials"]["files"]}
    require(d["source_files"]==[{"id":i,"sha256":manifest[i]["sha256"]} for i in CSV_IDS],"raw source linkage")
    return q,d,arrays,concepts,assets,design,manifest

def code(value):
    # Author binary recognition coding; literal empty recorded field is separate,
    # not a claim that the participant omitted an attempted response.
    if value in ("0","0.0"):return 0
    if value in ("1","1.0"):return 1
    if value=="":return 2
    raise ValueError("undocumented subjective recognition encoding")

def read_recognition(paths,records,triplets):
    wanted=np.sort(triplets.ravel())
    values=np.full(len(records),-1,np.int8)
    for fi,path in enumerate(paths):
        subset=wanted[records[wanted,0]==fi]
        locations={int(records[i,1]):int(i) for i in subset}
        require(len(locations)==len(subset),"row locator collision")
        with path.open(encoding="utf-8-sig",newline="") as f:
            rd=csv.reader(f,strict=True);header=next(rd)
            require(header.count("subj_recog")==1,"recognition header")
            col=header.index("subj_recog")
            for rownum,row in enumerate(rd):
                if rownum in locations:
                    require(len(row)==len(header),"recognition CSV width")
                    values[locations[rownum]]=code(row[col])
    require(np.all(values[wanted]>=0) and np.all(values[np.setdiff1d(np.arange(len(records)),wanted)]<0),"outcome coverage")
    y=values[triplets]
    require(y.shape==(len(triplets),3),"triplet state shape")
    return y[:,0]*3+y[:,2],y[:,1]

def folds(arrays):
    rec=arrays["records"];tr=arrays["triplets"]
    require(np.array_equal(rec[tr,4],np.tile(np.arange(3),(len(tr),1))),"triplet condition order")
    require(np.all(rec[tr,2]==rec[tr[:,0],2,None]) and np.all(rec[tr,3]==rec[tr[:,0],3,None]),"triplet linkage")
    first=rec[tr[:,0]]
    readers=first[:,2];concepts=first[:,3]
    r=arrays["reader_parity"][readers];c=arrays["concept_parity"][concepts]
    seen=np.zeros(len(tr),np.int8)
    out=[]
    for rp,cp in itertools.product(range(2),repeat=2):
        train=np.flatnonzero((r!=rp)&(c!=cp));test=np.flatnonzero((r==rp)&(c==cp))
        require(len(train)>100 and len(test)>100 and not set(readers[train])&set(readers[test]) and
                not set(concepts[train])&set(concepts[test]),"crossed fold")
        seen[test]+=1
        out.append((rp,cp,train,test))
    require(np.all(seen==1),"held coverage")
    return readers,concepts,out

def probabilities(y,features,concept,train,test,k):
    train_y=y[train]
    require(np.all((train_y>=0)&(train_y<k)),"training states")
    prior=(np.bincount(train_y,minlength=k)+.5)/(len(train)+.5*k)
    pred=[np.tile(prior,(len(test),1))]
    fits=[{"prior":prior.tolist()}]
    for j in range(features.shape[1]):
        x=features[concept[train],j].astype(np.float64)
        mean=float(x.mean());sd=float(x.std())
        require(np.isfinite(sd) and sd>1e-12,"training feature spread")
        # Aggregate repeated concepts without changing the trial-weighted likelihood.
        unique,ix=np.unique(concept[train],return_inverse=True)
        counts=np.zeros((len(unique),k),np.float64)
        np.add.at(counts,(ix,train_y),1)
        x0=(features[unique,j].astype(np.float64)-mean)/sd
        X=np.column_stack((np.ones(len(unique)+1),np.r_[x0,0.]))
        C=np.vstack((counts,np.full((1,k),.5)))
        n=C.sum(axis=1)
        def objective(w):
            w=w.reshape(2,k)
            logits=X@w
            logp=logits-logsumexp(logits,axis=1,keepdims=True)
            loss=-np.sum(C*logp)+.5*np.sum(w[1]**2)
            grad=X.T@(np.exp(logp)*n[:,None]-C)
            grad[1]+=w[1]
            return float(loss),grad.ravel()
        init=np.vstack((np.log(prior)-np.log(prior).mean(),np.zeros(k)))
        opt=minimize(objective,init.ravel(),jac=True,method="L-BFGS-B",
                     options={"maxiter":1000,"gtol":1e-7,"ftol":1e-12})
        require(opt.success and np.isfinite(opt.x).all() and np.max(np.abs(opt.jac))<.01,"optimizer convergence")
        w=opt.x.reshape(2,k)
        xt=(features[concept[test],j].astype(np.float64)-mean)/sd
        logits=w[0]+xt[:,None]*w[1]
        p=np.exp(logits-logsumexp(logits,axis=1,keepdims=True))
        pred.append(p)
        fits.append({"training_mean":mean,"training_sd":sd,"coefficients":w.tolist(),"objective":float(opt.fun),
                     "max_gradient":float(np.max(np.abs(opt.jac)))})
    p=np.stack(pred)
    require(p.shape==(len(NAMES),len(test),k) and np.isfinite(p).all() and np.all(p>0) and
            np.allclose(p.sum(axis=-1),1,atol=1e-9),"prediction normalization")
    return p,fits

def full_loss(p,y):
    return -np.log(p[:,np.arange(len(y)),y])

def event_loss(p,y):
    # State index 1 = pre=0, post=1; missing fields are not positive events.
    return -np.log(np.where(y[None,:]==1,p[:,:,1],p.sum(axis=-1)-p[:,:,1]))

def group_ci(delta,groups,seed):
    ids,ix=np.unique(groups,return_inverse=True)
    n=np.bincount(ix)
    sums=np.bincount(ix,weights=delta)
    require(len(ids)>1,"bootstrap group count")
    rng=np.random.default_rng(seed)
    values=np.empty(DRAWS,np.float64)
    # Resample clusters, retaining all observations in each sampled group.
    for i in range(DRAWS):
        draw=rng.integers(0,len(ids),size=len(ids))
        values[i]=sums[draw].sum()/n[draw].sum()
    return np.quantile(values,[.025,.975]).tolist()

def score_joint(p,y,reader,concept):
    L=full_loss(p,y);E=event_loss(p,y)
    indices=np.arange(9)
    state_events={"pre_nonrecognition":indices//3==0,"post_nonrecognition":indices%3==0,
                  "pre_missing_field":indices//3==2,"post_missing_field":indices%3==2,
                  "improvement":indices==1}
    group_ids,ci=np.unique(concept,return_inverse=True)
    n=np.bincount(ci);keep=n>=10
    require(keep.any(),"insufficient concept support for tail")
    actual_gain=np.bincount(ci,weights=(y==1))/n
    metrics={}
    for j,name in enumerate(NAMES):
        events={}
        for label,mask in state_events.items():
            actual=float(np.mean(mask[y]))
            predicted=float(np.mean(p[j][:,mask].sum(axis=1)))
            events[label]={"actual":actual,"predicted":predicted,"absolute_bias":abs(actual-predicted)}
        predicted_gain=np.bincount(ci,weights=p[j,:,1])/n
        metrics[name]={"full_nll":float(L[j].mean()),"improvement_nll":float(E[j].mean()),
                       "events":events,"max_supported_concept_gain_error":float(np.max(np.abs(actual_gain[keep]-predicted_gain[keep])))}
    lead=metrics[NAMES[LEAD]];checks={};intervals={}
    for j,name in enumerate(NAMES):
        if j==LEAD:continue
        m=metrics[name]
        intervals[name]={"full_reader":group_ci(L[LEAD]-L[j],reader,8101),
                         "full_concept":group_ci(L[LEAD]-L[j],concept,8102),
                         "gain_reader":group_ci(E[LEAD]-E[j],reader,8103),
                         "gain_concept":group_ci(E[LEAD]-E[j],concept,8104)}
        checks[name]={"likelihood_superiority":all(v[1]<0 for v in intervals[name].values()),
                      "bias_noninferior":all(lead["events"][k]["absolute_bias"]<=m["events"][k]["absolute_bias"] for k in state_events),
                      "tail_noninferior":lead["max_supported_concept_gain_error"]<=m["max_supported_concept_gain_error"]}
    return {"lead":NAMES[LEAD],"models":metrics,"paired_intervals":intervals,"checks":checks,
            "supported_concepts":int(keep.sum()),"state_counts":np.bincount(y,minlength=9).tolist(),
            "developmental_admission":all(all(x.values()) for x in checks.values())}

def score_gray(p,y):
    L=full_loss(p,y)
    return {"state_counts":np.bincount(y,minlength=3).tolist(),
            "models":{name:{"full_nll":float(L[j].mean()),
                            "actual_nonrecognition":float(np.mean(y==0)),
                            "predicted_nonrecognition":float(p[j,:,0].mean()),
                            "actual_missing_field":float(np.mean(y==2)),
                            "predicted_missing_field":float(p[j,:,2].mean())} for j,name in enumerate(NAMES)}}

def main(dest):
    dest=Path(dest)
    report={"status":"PRECHECK","human_outcome_values_read":False,"protected_outcomes_read":False,
            "independent_qualified":False,"verbal_values_interpreted":False,"developmental_admission":False,
            "models":list(NAMES),"folds":[]}
    def save():dest.write_text(json.dumps(report,indent=2,allow_nan=False)+"\n")
    try:
        q,d,arrays,concepts,assets,design,manifest=preflight()
        report["input"]=q
        with tempfile.TemporaryDirectory() as t:
            paths=[download(manifest[i],Path(t)) for i in CSV_IDS]
            fresh,stats=selected_design(paths,concepts,assets,design)
            require(stats==d["design"]["stats"] and all(np.array_equal(v,arrays[k]) for k,v in fresh.items()),"reproduced exact design")
            reader,concept,split=folds(arrays)
            report["design_stats"]=stats
            save()
            report["human_outcome_values_read"]=True
            report["status"]="DEVELOPMENT_EXPOSED"
            save()
            y,gray=read_recognition(paths,arrays["records"],arrays["triplets"])
            features=arrays["features"].reshape(512,-1)
            p=np.full((len(NAMES),len(y),9),np.nan,np.float64)
            pg=np.full((len(NAMES),len(y),3),np.nan,np.float64)
            for rp,cp,train,test in split:
                joint,fit=probabilities(y,features,concept,train,test,9)
                g,gfit=probabilities(gray,features,concept,train,test,3)
                p[:,test]=joint;pg[:,test]=g
                path=dest.parent/f"pred-{rp}-{cp}.npz"
                np.savez_compressed(path,triplet_index=test,joint=joint,gray=g)
                report["folds"].append({"reader_parity":rp,"concept_parity":cp,"train":len(train),"test":len(test),
                                        "prediction_file":path.name,"sha256":sha(path.read_bytes()),"joint_fits":fit,"gray_fits":gfit})
                save()
            require(np.isfinite(p).all() and np.isfinite(pg).all(),"complete held predictions")
            # The held predictions have been materialized before computing metrics.
            report["joint"]=score_joint(p,y,reader,concept)
            report["gray_auxiliary"]=score_gray(pg,gray)
            report["developmental_admission"]=report["joint"]["developmental_admission"]
    except Exception as e:
        report.update(status="FAILED_AFTER_RESPONSE_ACCESS" if report["human_outcome_values_read"] else "FAILED_BEFORE_RESPONSE_ACCESS",
                      exception=type(e).__name__,error=str(e)[:160],developmental_admission=False)
    save()

if __name__=="__main__":main(sys.argv[1])
