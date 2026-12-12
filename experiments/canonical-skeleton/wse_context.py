"""Frozen WSE development comparison. No protected data, raw records or identifiers exported."""
import hashlib
import json
import string
import tempfile
from collections import Counter
from pathlib import Path

import numpy as np
from scipy.optimize import minimize
from scipy.special import expit, logsumexp, softmax

from wse_admission import load

LETTERS=string.ascii_uppercase
K=len(LETTERS)
REJECT=K
MODELS=("identity", "context_error", "far", "adjacent", "adjacent_lexical")
CANDIDATES={"far":(0,), "adjacent":(1,2), "adjacent_lexical":(1,2,3)}
CONDITIONS=("single","nonword","word")
N_FOLDS=5
SEED=186


def fold(kind, x):
    return int.from_bytes(hashlib.sha256((kind+":"+str(x)).encode()).digest()[:8],"big")%N_FOLDS


def normalize(table,cohort):
    records=[]
    counts=Counter()
    for group,(key,blocks) in enumerate(cohort):
        gf=fold("wse-reader",key)
        for b in blocks:
            c=CONDITIONS.index(b["condition"])
            for i,v,side,spacing,stim,line in b["rows"]:
                # The C log ends with Correct Word# Response, not an inferred answer.
                parts=line.split()
                n=7 if c==0 else 8
                if len(parts) not in (n-1,n):
                    raise ValueError("unexpected raw column count")
                fields=parts[-4:] if len(parts)==n else parts[-3:]+[""]
                logged,correct,index,response=fields
                if logged!=stim or correct not in ("0","1") or int(index)!=i:
                    raise ValueError("raw response column mismatch")
                t=stim[0] if c==0 else stim[2]
                if t!=table[i][2+v] or t not in LETTERS:
                    raise ValueError("target mismatch")
                if len(response)==1 and response in LETTERS:
                    y=LETTERS.index(response)
                    counts["letter"]+=1
                elif response in ("!",""):
                    y=REJECT
                    counts["eye_movement" if response=="!" else "unrecorded"]+=1
                else:
                    raise ValueError("unsupported response encoding")
                if int(correct)!=int(y==LETTERS.index(t)):
                    raise ValueError("logged correctness contradicts response")
                fl=[LETTERS.index(stim[j]) for j in (0,1,3)] if c else [LETTERS.index(t)]*3
                alt=LETTERS.index(table[i][3-v])
                records.append((group,i,gf,fold("wse-index",i),c,int(side=="right"),
                                0 if c==0 else (spacing-.30)/.10,LETTERS.index(t),y,*fl,alt))
    data=np.array(records,dtype=float)
    if data.shape!=(5278,13) or len(cohort)!=25:
        raise ValueError("frozen cohort size changed")
    if len(set(data[:,0]))!=25 or len(set(data[:,1]))!=96:
        raise ValueError("frozen group/index support")
    return data,dict(counts)


def design(d, contextual):
    n=len(d)
    target=d[:,7].astype(int)
    x=np.column_stack((np.ones(n),np.eye(K)[target],d[:,5]))
    if contextual:
        word=d[:,4]==2
        x=np.column_stack((x,d[:,4]==1,word,d[:,6],word*d[:,6]))
    return x


def fit_error(d,contextual):
    valid=d[:,8]!=REJECT
    x=design(d[valid],contextual)
    y=(d[valid,7]!=d[valid,8]).astype(float)
    def objective(b):
        z=x@b
        loss=np.logaddexp(0,z).sum()-y@z+.5*(b[1:]@b[1:])
        g=x.T@(expit(z)-y)
        g[1:]+=b[1:]
        return loss,g
    fit=minimize(objective,np.zeros(x.shape[1]),jac=True,method="L-BFGS-B",
                 options={"maxiter":500,"ftol":1e-11})
    if not fit.success or not np.isfinite(fit.x).all():
        raise RuntimeError("error likelihood fit failed")
    return fit.x


def fit_reject(d):
    c=d[:,4].astype(int)
    n=np.bincount(c,minlength=3)
    r=np.bincount(c,weights=d[:,8]==REJECT,minlength=3)
    return (r+.5)/(n+1)


def fit_wrong(d):
    mask=(d[:,8]!=REJECT)&(d[:,7]!=d[:,8])
    counts=np.zeros((K,K))
    np.add.at(counts,(d[mask,7].astype(int),d[mask,8].astype(int)),1)
    out=np.empty_like(counts)
    for t in range(K):
        prior=counts.sum(axis=0)-counts[t]+.5
        prior[t]=0
        prior/=prior.sum()
        out[t]=counts[t]+10*prior
        out[t,t]=0
        out[t]/=out[t].sum()
    return out


def weight_design(d):
    return np.column_stack((np.ones(len(d)),d[:,6],d[:,4]==2))


def components(d,q,which):
    target=d[:,7].astype(int)
    base=q[target]
    a=[base]
    for c in which:
        letter=d[:,9+c].astype(int)
        comp=np.eye(K)[letter]
        fallback=(letter==target)|(d[:,4]==0)
        comp[fallback]=base[fallback]
        a.append(comp)
    return np.stack(a,axis=1)


def mixture_weights(x,b):
    return softmax(np.column_stack((np.zeros(len(x)),x@b)),axis=1)


def fit_mix(d,q,which):
    mask=(d[:,8]!=REJECT)&(d[:,7]!=d[:,8])&(d[:,4]!=0)
    d=d[mask]
    x=weight_design(d)
    a=components(d,q,which)
    obs=a[np.arange(len(d)),:,d[:,8].astype(int)]
    if not len(d):
        raise ValueError("missing training contextual errors")
    shape=(x.shape[1],len(which))
    def objective(flat):
        b=flat.reshape(shape)
        w=mixture_weights(x,b)
        p=(w*obs).sum(axis=1)
        loss=-np.log(p).sum()+.5*(flat@flat)
        post=w*obs/p[:,None]
        g=x.T@(w[:,1:]-post[:,1:])+b
        return loss,g.ravel()
    fit=minimize(objective,np.zeros(np.prod(shape)),jac=True,method="L-BFGS-B",
                 options={"maxiter":500,"ftol":1e-11})
    if not fit.success or not np.isfinite(fit.x).all():
        raise RuntimeError("conditional wrong mixture fit failed")
    return fit.x.reshape(shape)


def predict(d,error,contextual,reject,q,which=(),coef=None):
    t=d[:,7].astype(int)
    rows=np.arange(len(d))
    r=reject[d[:,4].astype(int)]
    e=expit(design(d,contextual)@error)
    wrong=q[t].copy()
    if which:
        a=components(d,q,which)
        w=mixture_weights(weight_design(d),coef)
        wrong=np.einsum("nk,nkj->nj",w,a)
    full=np.column_stack((wrong*((1-r)*e)[:,None],r))
    full[rows,t]=(1-r)*(1-e)
    if not np.allclose(full.sum(axis=1),1) or not np.allclose(wrong.sum(axis=1),1):
        raise ValueError("non-normalized prediction")
    if not np.all(wrong[rows,t]==0) or np.any(full<=0):
        raise ValueError("invalid response support")
    return full,wrong


def crossed(d):
    full={m:np.full((len(d),K+1),np.nan) for m in MODELS}
    wrong={m:np.full((len(d),K),np.nan) for m in MODELS}
    assigned=np.zeros(len(d),dtype=int)
    diagnostics=[]
    for a in range(N_FOLDS):
        for b in range(N_FOLDS):
            train=(d[:,2]!=a)&(d[:,3]!=b)
            test=(d[:,2]==a)&(d[:,3]==b)
            if not np.any(test) or not np.any(train):
                raise ValueError("empty crossed fold")
            tr,te=d[train],d[test]
            if set(tr[:,0])&set(te[:,0]) or set(tr[:,1])&set(te[:,1]):
                raise ValueError("crossed leakage")
            assigned[test]+=1
            q=fit_wrong(tr)
            reject=fit_reject(tr)
            ei,ec=fit_error(tr,False),fit_error(tr,True)
            diag={"group_fold":a,"index_fold":b,"train":len(tr),"test":len(te),
                  "test_targets":len(set(te[:,7])),"train_targets":len(set(tr[:,7])),
                  "test_targets_absent_from_training":len(set(te[:,7])-set(tr[:,7])),
                  "error_context_coefficients":ec[-4:].tolist(),"mixture_coefficients":{}}
            for m in MODELS:
                which=CANDIDATES.get(m,())
                coef=fit_mix(tr,q,which) if which else None
                if which:
                    diag["mixture_coefficients"][m]=coef.tolist()
                f,w=predict(te,ei if m=="identity" else ec,m!="identity",reject,q,which,coef)
                full[m][test]=f
                wrong[m][test]=w
            diagnostics.append(diag)
    if not np.all(assigned==1) or not all(np.isfinite(x).all() for x in (*full.values(),*wrong.values())):
        raise ValueError("incomplete out-of-fold predictions")
    return full,wrong,diagnostics


def vectors(d,full,wrong):
    t,y=d[:,7].astype(int),d[:,8].astype(int)
    row=np.arange(len(d))
    iswrong=(y!=REJECT)&(y!=t)
    nll=-np.log(full[row,y])
    brier=np.square(full).sum(axis=1)-2*full[row,y]+1
    wnll=np.zeros(len(d))
    wbrier=np.zeros(len(d))
    wnll[iswrong]=-np.log(wrong[iswrong,y[iswrong]])
    wbrier[iswrong]=np.square(wrong[iswrong]).sum(axis=1)-2*wrong[iswrong,y[iswrong]]+1
    pred=1-full[row,t]-full[:,REJECT]
    return nll,brier,wnll,wbrier,iswrong,pred


def directed(d,full):
    t,y=d[:,7].astype(int),d[:,8].astype(int)
    n=np.bincount(t,minlength=K)
    obs=np.zeros((K,K))
    valid=(y!=REJECT)&(y!=t)
    np.add.at(obs,(t[valid],y[valid]),1)
    pr=np.zeros((K,K))
    np.add.at(pr,t,full[:,:K])
    np.fill_diagonal(pr,0)
    eligible=(n[:,None]>=20)&~np.eye(K,dtype=bool)
    both=eligible&eligible.T
    actual=obs/np.maximum(n[:,None],1)
    pred=pr/np.maximum(n[:,None],1)
    if not np.any(eligible):
        return {"supported_targets":0,"max_directed_error":None,"severe_recall":None}
    pairs=np.argwhere(eligible)
    supported=np.argwhere(eligible&(obs>=5))
    order=lambda p,x: sorted(map(tuple,p),key=lambda z:(-x[z],z))
    predicted=order(pairs,pred)[:10]
    strongest=order(supported,actual)[:10]
    delta=np.abs(pred-actual)
    def describe(z):
        a,b=z
        return {"target":LETTERS[a],"wrong":LETTERS[b],"opportunities":int(n[a]),
                "observed_count":int(obs[z]),"observed":float(actual[z]),
                "predicted":float(pred[z]),"absolute_error":float(delta[z])}
    worst=tuple(pairs[np.argmax(delta[eligible])])
    return {"supported_targets":int(np.sum(n>=20)),
            "max_directed_error":float(delta[eligible].max()),
            "max_error_pair":describe(worst),
            "observed_strongest_pair":describe(strongest[0]) if strongest else None,
            "severe_recall":len(set(strongest)&set(predicted))/len(strongest) if strongest else None,
            "severe_supported_pairs":len(supported),
            "predicted_top10_without_five_observed_errors":int(sum(obs[z]<5 for z in predicted)),
            "directional_asymmetry_max_error":float(np.max(np.abs((pred-pred.T)-(actual-actual.T))[both])) if np.any(both) else None}


def metrics(d,full,wrong):
    n,b,wn,wb,w,p=vectors(d,full,wrong)
    reject=d[:,8]==REJECT
    return {"n":len(d),"wrong_letter_count":int(w.sum()),"full_nll":float(n.mean()),
            "full_brier":float(b.mean()),"wrong_nll":float(wn[w].mean()) if np.any(w) else None,
            "wrong_brier":float(wb[w].mean()) if np.any(w) else None,
            "observed_wrong_probability":float(w.mean()),"predicted_wrong_probability":float(p.mean()),
            "absolute_wrong_bias":float(abs(w.mean()-p.mean())),
            "observed_reject_probability":float(reject.mean()),
            "predicted_reject_probability":float(full[:,REJECT].mean()),**directed(d,full)}


def intervals(d,full,wrong):
    rng=np.random.default_rng(SEED)
    group,idx=d[:,0].astype(int),d[:,1].astype(int)
    ng,ni=group.max()+1,idx.max()+1
    v={m:vectors(d,full[m],wrong[m]) for m in MODELS}
    lead=MODELS[-1]
    comparisons={m:[] for m in MODELS[:-1]}
    w=v[lead][4]
    for _ in range(400):
        a=rng.multinomial(ng,np.full(ng,1/ng))
        b=rng.multinomial(ni,np.full(ni,1/ni))
        weight=a[group]*b[idx]
        total=weight.sum()
        tw=weight@w
        if total==0 or tw==0:
            continue
        for m,values in comparisons.items():
            l,r=v[lead],v[m]
            values.append([weight@(l[0]-r[0])/total,weight@(l[2]-r[2])/tw,
                           weight@(l[1]-r[1])/total,weight@(l[3]-r[3])/tw,
                           abs(weight@(l[5]-w)/total)-abs(weight@(r[5]-w)/total)])
    keys=("full_nll","wrong_nll","full_brier","wrong_brier","absolute_wrong_bias")
    return {m:{k:np.quantile(np.asarray(values)[:,i],[.025,.975]).tolist() for i,k in enumerate(keys)}
            for m,values in comparisons.items()}


def gate(overall,ci):
    lead=overall[MODELS[-1]]
    out={}
    for m in MODELS[:-1]:
        base=overall[m]
        keys=("full_nll","wrong_nll","full_brier","wrong_brier","max_directed_error")
        checks={k:bool(lead[k] is not None and base[k] is not None and lead[k]<base[k]) for k in keys}
        # Context models share the identical absolute-error mechanism by construction.
        # Verify equality, not an impossible strict improvement against that component.
        checks["absolute_wrong_bias"]=bool(lead["absolute_wrong_bias"]<base["absolute_wrong_bias"] if m=="identity" else abs(lead["absolute_wrong_bias"]-base["absolute_wrong_bias"])<=1e-12)
        checks["severe_recall"]=bool(lead["severe_recall"] is not None and base["severe_recall"] is not None and lead["severe_recall"]>=base["severe_recall"])
        checks["full_nll_ci"]=ci[m]["full_nll"][1]<0
        checks["wrong_nll_ci"]=ci[m]["wrong_nll"][1]<0
        out[m]={"checks":checks,"passed":all(checks.values())}
    return out


def main(output):
    with tempfile.TemporaryDirectory() as t:
        table,cohort,source=load(Path(t))
        d,counts=normalize(table,cohort)
    f,w,folds=crossed(d)
    overall={m:metrics(d,f[m],w[m]) for m in MODELS}
    by_condition={}
    for c,name in enumerate(CONDITIONS):
        mask=d[:,4]==c
        by_condition[name]={m:metrics(d[mask],f[m][mask],w[m][mask]) for m in MODELS}
    empirical=[]
    for c,name in enumerate(CONDITIONS):
        for s in sorted(set(d[d[:,4]==c,6])):
            for side in (0,1):
                x=d[(d[:,4]==c)&(d[:,6]==s)&(d[:,5]==side)]
                if len(x):
                    empirical.append({"condition":name,"spacing":None if c==0 else round(float(.30+.10*s),2),
                                      "side":"right" if side else "left","n":len(x),
                                      "wrong_letter":int(np.sum((x[:,7]!=x[:,8])&(x[:,8]!=REJECT))),
                                      "reject":int(np.sum(x[:,8]==REJECT))})
    ci=intervals(d,f,w)
    checks=gate(overall,ci)
    obj={"status":"WSE_CONTEXTUAL_DEVELOPMENT_EXPOSED","source":source,
         "response_counts":counts,"raw_response_values_interpreted":True,"protected_outcomes_read":False,
         "independent_qualified":False,"conditioned_on_recorded_opportunities":True,
         "folds":folds,"overall":overall,"by_condition":by_condition,"empirical":empirical,
         "crossed_intervals":ci,"lead_checks":checks,
         "development_lead_admitted":all(v["passed"] for v in checks.values())}
    Path(output).write_text(json.dumps(obj,indent=2,allow_nan=False)+"\n")


if __name__=="__main__":
    import sys
    main(sys.argv[1])
