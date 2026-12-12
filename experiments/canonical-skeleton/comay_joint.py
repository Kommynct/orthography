"""Actual-response-linked second-guess confidence; development only."""
import csv
import json
import math
import tempfile
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
from numpy.polynomial.hermite import hermgauss
from scipy.optimize import minimize_scalar
from scipy.special import ndtr, ndtri
from scipy.stats import qmc

from decision_context_audit import jget
from rtnet_source_audit import download

ROOT=Path(__file__).resolve().parent
META=ROOT/"results/grammar-candidate/grammar-candidate-20261212-02/source.json"
RHOS=np.array([0,.125,.25,.5,.75,1,1.5,2,3,4,6,8])
MODELS=("summary","intact","noisy","clean_max","clean_chosen","empirical")
REQUIRED={"nsubj","trial","stimDiff","correct","correct2","Confidence"}
NODES,WEIGHTS=hermgauss(64)
Z=NODES*math.sqrt(2)
W=WEIGHTS/math.sqrt(math.pi)
SEED=186


def selected_files():
    """Resolve documented exact source filenames, not CSV body previews."""
    prior={v["public_file_id"]:v for v in json.loads(META.read_text())["comay"]["file_metadata"]}
    start="https://api.osf.io/v2/nodes/d5qyp/files/osfstorage/?page[size]=100"
    todo=[(start,())];seen=set();result={}
    wanted={("sizediscriminationtask","data","dataexp1.csv"):"exp1",
            ("sizediscriminationtask","data","dataexp2.csv"):"exp2",
            ("mclean2020","data.csv"):"mclean"}
    while todo and len(seen)<24:
        url,parts=todo.pop()
        if url in seen:
            continue
        seen.add(url);j=jget(url)
        for v in j.get("data",[]):
            a=v["attributes"];name=a["name"];path=parts+(name.lower(),)
            if a["kind"]=="folder":
                link=v.get("relationships",{}).get("files",{}).get("links",{}).get("related",{})
                href=link.get("href") if isinstance(link,dict) else link
                if not isinstance(href,str):
                    raise ValueError("missing public folder link")
                todo.append((href,path))
            elif a["kind"]=="file" and path in wanted:
                key=wanted[path]
                ident=v["links"]["download"].rstrip("/").split("/")[-1]
                if key in result or ident not in prior:
                    raise ValueError("unverified or duplicate source")
                spec=prior[ident]
                sha=a.get("extra",{}).get("hashes",{}).get("sha256")
                if spec["extension"]!=".csv" or spec["size"]!=a["size"] or sha!=spec["sha256"]:
                    raise ValueError("source manifest mismatch")
                result[key]={"id":ident,"size":spec["size"],"sha256":sha,"role":key}
        nxt=j.get("links",{}).get("next")
        if isinstance(nxt,str) and nxt:
            todo.append((nxt,parts))
    if todo or not {"exp1","exp2"}.issubset(result):
        raise ValueError("incomplete exact source paths")
    return result


def integer(s):
    x=float(s)
    if not math.isfinite(x) or x!=int(x):
        raise ValueError("invalid integer")
    return int(x)


def boolean(s):
    if s in ("TRUE","1","True"):
        return True
    if s in ("FALSE","0","False"):
        return False
    raise ValueError("unrecognized binary encoding")


def missing(s):
    return s in ("","NA")


def load_size(path):
    """Only documented design/outcome fields; ignore other columns."""
    by=defaultdict(list)
    with path.open(encoding="utf-8-sig",newline="") as f:
        reader=csv.DictReader(f)
        header=reader.fieldnames or []
        if not REQUIRED.issubset(header) or len(header)!=len(set(header)):
            raise ValueError("source header mismatch")
        for row in reader:
            if None in row or any(row[k] is None for k in REQUIRED):
                raise ValueError("malformed CSV row")
            g=integer(row["nsubj"])
            trial=integer(row["trial"])
            ratio=float(row["stimDiff"])
            if not 0<=trial<=720 or not 0<ratio<=1:
                raise ValueError("design domain")
            by[g].append((trial,ratio,row["correct"],row["correct2"],row["Confidence"]))
    if len(by)!=18:
        raise ValueError("published cohort cardinality mismatch")
    for rows in by.values():
        if not 0<len(rows)<=720 or max(Counter(r[0] for r in rows).values())>2:
            raise ValueError("trial schedule mismatch")
    # Only now interpret outcome values. Membership is not altered by responses.
    groups=[]
    for g in sorted(by):
        rows=by[g]
        ratios=np.array([r[1] for r in rows])
        y=np.zeros(9,dtype=int)
        for _,_,first,second,conf in rows:
            if boolean(first):
                if not missing(second) or not missing(conf):
                    raise ValueError("second response after correct first")
                y[0]+=1
            else:
                if missing(second) or missing(conf):
                    raise ValueError("missing conditional second response")
                c=integer(conf)
                if not 1<=c<=4:
                    raise ValueError("confidence outside ordinal scale")
                y[(4 if boolean(second) else 0)+c]+=1
        groups.append({"n":len(rows),"ratio":float(ratios.mean()),"ratio_span":float(np.ptp(ratios)),
                       "counts":y,"repeat_trials":len(rows)-len(set(r[0] for r in rows))})
    return groups,{"columns":header,"groups":len(groups),"rows":sum(g["n"] for g in groups),
                   "rows_per_group_min":min(g["n"] for g in groups),
                   "rows_per_group_max":max(g["n"] for g in groups),
                   "ratio_span_max":max(g["ratio_span"] for g in groups),
                   "repeat_trial_numbers":sum(g["repeat_trials"] for g in groups),
                   "retained_opportunities_only":True}


def first_p(d,k):
    d=np.asarray(d)
    return np.sum(W*ndtr(d[...,None]+Z)**(k-1),axis=-1)


def sample(k,power,seed):
    u=qmc.Sobol(d=2*k,scramble=True,seed=seed).random_base2(power)
    z=ndtri(np.clip(u,1e-12,1-1e-12))
    return z[:,:k],z[:,k:]


def remaining(d,draws):
    x,z=draws
    a=x.copy()
    a[:,0]+=d
    win=a.argmax(axis=1)
    keep=win!=0
    a=a[keep]
    z=z[keep]
    win=win[keep]
    if len(a)==0:
        raise ValueError("no simulated first errors")
    ids=np.arange(len(a))
    mask=np.ones(a.shape,dtype=bool)
    mask[ids,win]=False
    return a[mask].reshape(len(a),a.shape[1]-1),z[mask].reshape(len(a),a.shape[1]-1)


def retrieval(a,z,rho):
    b=a+rho*z
    chosen=b.argmax(axis=1)
    clean=a.argmax(axis=1)
    r=np.arange(len(a))
    def margin(values,choice):
        s=values[r,choice]
        return s-(values.sum(axis=1)-s)/(values.shape[1]-1)
    # The target stays column zero because the first choice is known incorrect.
    return chosen==0,{"noisy":margin(b,chosen),
                       "clean_max":margin(a,clean),
                       "clean_chosen":margin(a,chosen)},clean==0


def second_prob(a,z,rho):
    if len(a)==0:
        raise ValueError("no first errors")
    return (np.sum((a+rho*z).argmax(axis=1)==0)+.5)/(len(a)+1)


def nll_binary(p,n,s):
    p=np.clip(p,1e-12,1-1e-12)
    return -float(s*np.log(p)+(n-s)*np.log1p(-p))


def fit(groups,k,draws):
    ratios=np.array([g["ratio"] for g in groups])
    n=np.array([g["n"] for g in groups])
    y=np.stack([g["counts"] for g in groups])
    def obj(logsigma):
        ps=first_p((1-ratios)/np.exp(logsigma),k)
        return sum(nll_binary(p,ni,yi) for p,ni,yi in zip(ps,n,y[:,0]))
    fit=minimize_scalar(obj,bounds=(np.log(.001),np.log(2)),method="bounded",
                        options={"xatol":1e-8})
    if not fit.success:
        raise RuntimeError("sensory likelihood fit")
    sigma=float(np.exp(fit.x))
    arrays=[remaining((1-r)/sigma,draws) for r in ratios]
    totals=y[:,1:].sum(axis=1);s=y[:,5:].sum(axis=1)
    profile=[]
    for rho in RHOS:
        profile.append(sum(nll_binary(second_prob(a,z,rho),ni,si)
                           for (a,z),ni,si in zip(arrays,totals,s)))
    rho=float(RHOS[np.argmin(profile)])
    return sigma,rho,profile,arrays


def thresholds(scores,weights,marginal):
    # Weighted simulated conditional distribution of the training designs.
    x=np.concatenate(scores)
    weight=np.concatenate([np.full(len(s),w/len(s)) for s,w in zip(scores,weights)])
    order=np.argsort(x,kind="stable")
    c=np.cumsum(weight[order]);c/=c[-1]
    return x[order[np.searchsorted(c,np.cumsum(marginal)[:3],side="left")]]


def auc(table):
    # 2 x 4 counts: actual correctness vs ordinal confidence.
    tab=np.asarray(table,float)
    if min(tab.sum(axis=1))<=0:
        return None
    x=tab[0]/tab[0].sum();y=tab[1]/tab[1].sum()
    return float(y@(np.cumsum(x)-x/2))


def conditional_table(actual,score,cut):
    bins=np.searchsorted(cut,score,side="right")
    cnt=np.bincount(actual.astype(int)*4+bins,minlength=8).reshape(2,4)
    return (cnt+.5)/(cnt.sum()+4)


def full(p,conditional):
    return np.r_[p,(1-p)*np.asarray(conditional).ravel()]


def train_confidence(groups,k,sigma,rho,arrays):
    counts=np.stack([g["counts"] for g in groups]).sum(axis=0)
    marginal=counts[1:5]+counts[5:9]+.5
    marginal=marginal/marginal.sum()
    weights=[g["n"]*(1-float(first_p((1-g["ratio"])/sigma,k))) for g in groups]
    ss={m:[] for m in ("intact","noisy","clean_max","clean_chosen")}
    for a,z in arrays:
        _,s,_=retrieval(a,z,rho)
        for m in ("noisy","clean_max","clean_chosen"):
            ss[m].append(s[m])
        _,s0,_=retrieval(a,z,0)
        ss["intact"].append(s0["noisy"])
    cuts={m:thresholds(v,weights,marginal) for m,v in ss.items()}
    return cuts,marginal,(counts+.5)/(counts.sum()+4.5)


def predict(k,ratio,sigma,rho,cuts,marginal,emp,draws):
    d=(1-ratio)/sigma
    p=float(first_p(d,k))
    a,z=remaining(d,draws)
    actual,scores,cf= retrieval(a,z,rho)
    actual0,scores0,_=retrieval(a,z,0)
    summary=np.outer([1-1/(k-1),1/(k-1)],marginal)
    out={"summary":full(p,summary),"intact":full(p,conditional_table(actual0,scores0["noisy"],cuts["intact"])),
         "empirical":emp}
    for m in ("noisy","clean_max","clean_chosen"):
        out[m]=full(p,conditional_table(actual,scores[m],cuts[m]))
    cf_auc=auc(conditional_table(cf,scores["clean_max"],cuts["clean_max"]))
    if any(not np.allclose(v.sum(),1) or np.any(v<=0) for v in out.values()):
        raise ValueError("invalid joint probability")
    return out,cf_auc


def metrics(y,p):
    n=y.sum();wrong=y[:,1:].sum();pr=p[:,1:]/(1-p[:,:1])
    yn=y.sum(axis=1)
    ycond=y[:,1:].sum(axis=1)
    full_nll=-float(np.sum(y*np.log(p)))/n
    full_brier=float(np.sum(yn*np.sum(p*p,axis=1)-2*np.sum(y*p,axis=1)+yn))/n
    joint_nll=-float(np.sum(y[:,1:]*np.log(pr)))/wrong
    joint_brier=float(np.sum(ycond*np.sum(pr*pr,axis=1)-2*np.sum(y[:,1:]*pr,axis=1)+ycond))/wrong
    obs=y[:,1:].sum(axis=0).reshape(2,4)/wrong
    pred=(pr*ycond[:,None]).sum(axis=0).reshape(2,4)/wrong
    s=pr[:,4:].sum(axis=1)
    sc=y[:,5:].sum(axis=1)
    second_nll=sum(nll_binary(v,t,c) for v,t,c in zip(s,ycond,sc))/wrong
    return {"trials":int(n),"first_wrong":int(wrong),"second_correct":int(sc.sum()),
            "first_correct_observed":float(y[:,0].sum()/n),"first_correct_predicted":float((yn*p[:,0]).sum()/n),
            "full_nll":full_nll,"full_brier":full_brier,"joint_nll":joint_nll,"joint_brier":joint_brier,
            "second_nll":second_nll,"second_accuracy_observed":float(sc.sum()/wrong),
            "second_accuracy_predicted":float(pred[1].sum()),"actual_confidence_auc":auc(obs),
            "predicted_actual_confidence_auc":auc(pred),
            "max_joint_cell_error":float(np.abs(obs-pred).max()),
            "confidence_marginal_mae":float(np.abs(obs.sum(axis=0)-pred.sum(axis=0)).mean()),
            "observed_joint":obs.tolist(),"predicted_joint":pred.tolist()}


def compare(groups,k):
    train_draws=sample(k,14,SEED)
    eval_draws=sample(k,16,SEED+1)
    half=tuple(v[:2**15] for v in eval_draws)
    y=np.stack([g["counts"] for g in groups])
    out={m:np.zeros((len(groups),9)) for m in MODELS}
    diags=[]
    for f in range(5):
        train=[g for i,g in enumerate(groups) if i%5!=f]
        test=[i for i in range(len(groups)) if i%5==f]
        sigma,rho,profile,arrays=fit(train,k,train_draws)
        cuts,marginal,emp=train_confidence(train,k,sigma,rho,arrays)
        errors=[];cf_auc=[]
        for i in test:
            pred,cf=predict(k,groups[i]["ratio"],sigma,rho,cuts,marginal,emp,eval_draws)
            pred_half,_=predict(k,groups[i]["ratio"],sigma,rho,cuts,marginal,emp,half)
            cf_auc.append(cf)
            for m in MODELS:
                out[m][i]=pred[m]
                errors.append(float(np.abs(pred[m]-pred_half[m]).max()))
        diags.append({"fold":f,"train_groups":len(train),"test_groups":len(test),
                      "sigma":sigma,"rho":rho,"sigma_boundary":sigma<.00101 or sigma>1.999,
                      "rho_profile_nll":profile,"rho_boundary":rho in (0,8),
                      "qmc_max_half_full_difference":max(errors),
                      "counterfactual_clean_auc_mean":float(np.mean(cf_auc))})
    summary={m:metrics(y,p) for m,p in out.items()}
    rng=np.random.default_rng(SEED)
    keys=("full_nll","full_brier","joint_nll","joint_brier","max_joint_cell_error")
    intervals={}
    for m in MODELS:
        if m=="clean_chosen":
            continue
        vals=[]
        for _ in range(400):
            idx=rng.integers(0,len(y),size=len(y))
            l=metrics(y[idx],out["clean_chosen"][idx]);r=metrics(y[idx],out[m][idx])
            vals.append([l[k]-r[k] for k in keys])
        intervals[m]={k:np.quantile(np.asarray(vals)[:,i],[.025,.975]).tolist() for i,k in enumerate(keys)}
    l=summary["clean_chosen"]
    checks={}
    for m in ("noisy","clean_max"):
        r=summary[m]
        check={k:l[k]<r[k] for k in keys[:-1]}
        check["max_joint_cell_error"]=l["max_joint_cell_error"]<=r["max_joint_cell_error"]
        check["joint_nll_ci"]=intervals[m]["joint_nll"][1]<0
        check["same_first_second"]=bool(np.allclose(out["clean_chosen"][:,0],out[m][:,0],atol=1e-12)
              and np.allclose(out["clean_chosen"][:,5:].sum(axis=1),out[m][:,5:].sum(axis=1),atol=1e-12))
        checks[m]={"checks":check,"passed":all(check.values())}
    return {"models":summary,"folds":diags,"intervals":intervals,"lead_checks":checks,
            "development_lead_admitted":all(x["passed"] for x in checks.values())}


def recovery(k):
    a,z=remaining(1.,sample(k,16,SEED+2))
    n=len(a);s=int(np.sum((a+z).argmax(axis=1)==0))
    b,v=remaining(1.,sample(k,14,SEED+3))
    loss=[nll_binary(second_prob(b,v,r),n,s) for r in RHOS]
    chosen=float(RHOS[np.argmin(loss)])
    if chosen not in (.75,1.,1.5):
        raise ValueError("synthetic rho recovery failed")
    return {"k":k,"true_rho":1.,"recovered":chosen,"profile":loss}


def json_scalar(value):
    if isinstance(value,np.generic):
        return value.item()
    raise TypeError(f'unsupported JSON value: {type(value).__name__}')


def main(output):
    result={"status":"COMAY_DEVELOPMENT_EXPOSED","protected_outcomes_read":False,
            "independent_qualified":False,"no_glyph_identity_inference":True,
            "recovery":[recovery(k) for k in (4,12)],"experiments":{}}
    specs=selected_files()
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp)
        for key,k in (("exp1",4),("exp2",12)):
            v=specs[key]
            path,prov=download(root,key,v["id"],v["size"],v["sha256"])
            groups,audit=load_size(path)
            result["experiments"][key]={"alternatives":k,"source":{**v,**prov},"admission":audit,**compare(groups,k)}
        if "mclean" in specs:
            v=specs["mclean"]
            path,prov=download(root,"mclean",v["id"],v["size"],v["sha256"])
            with path.open(encoding="utf-8-sig",newline="") as f:
                header=next(csv.reader(f))
            result["mclean_source_only"]={"source":{**v,**prov},"columns":header,"outcome_values_interpreted":False}
    Path(output).write_text(json.dumps(result,indent=2,allow_nan=False,default=json_scalar)+"\n")


if __name__=="__main__":
    import sys
    main(sys.argv[1])
