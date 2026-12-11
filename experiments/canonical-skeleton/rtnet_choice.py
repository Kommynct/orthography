"""RTNet development-only visual evidence and population decision models.

Inputs are registered images and stimulus-labelled TRAINING exemplars.
Predictors never receive the true query identity or human response.
No data acquisition, glyph synthesis, or protected-source access here.
"""
import hashlib
import numpy as np
from scipy.ndimage import gaussian_filter
from scipy.spatial.distance import cdist, pdist
from scipy.special import expit, logsumexp, softmax
from scipy.optimize import minimize

K = 8
READOUTS = ("common", "factorial", "interaction", "factorial_no_lapse")
REPRESENTATIONS = ("pixel_centroid", "multiscale_centroid", "multiscale_kernel",
                   "multiscale_ridge", "permuted_kernel")
EPS = 1e-15

def balanced_folds(ids, domain, n=5):
    """Independent deterministic fold allocation, stable across input order."""
    ids = np.asarray(ids)
    unique = sorted(set(ids.tolist()), key=lambda v: hashlib.sha256(
        f"RTNet-v1|{domain}|{v}".encode()).digest())
    if len(unique) < n:
        raise ValueError("insufficient groups")
    groups = {v:i % n for i,v in enumerate(unique)}
    return np.array([groups[v] for v in ids], dtype=int)

def visual_features(images, multiscale):
    """84px registered central field, fixed 3x area pooling. No label input."""
    x = np.asarray(images, dtype=float)
    if (x.ndim != 3 or x.shape[1:] != (84,84) or not np.isfinite(x).all()
            or np.min(x) < 0 or np.max(x) > 1):
        raise ValueError("expected registered 84x84 unit intensities")
    channels = []
    for sigma in ((0.,1.,2.) if multiscale else (0.,)):
        blurred = gaussian_filter(x, (0.,sigma,sigma)) if sigma else x
        pooled = blurred.reshape(len(x),28,3,28,3).mean(axis=(2,4)).reshape(len(x),-1)
        channels.append(pooled - pooled.mean(axis=1, keepdims=True))
    return np.concatenate(channels, axis=1) / np.sqrt(len(channels))

def visual_scores(train, labels, query, model):
    """Eight class evidence values per query. All templates are training-only."""
    a = np.asarray(train, dtype=float)
    b = np.asarray(query, dtype=float)
    y = np.asarray(labels, dtype=int)
    if (a.ndim!=2 or b.ndim!=2 or a.shape[1]!=b.shape[1]
            or len(a)!=len(y) or set(y.tolist())!=set(range(K))
            or not np.isfinite(a).all() or not np.isfinite(b).all()):
        raise ValueError("invalid or incomplete training exemplars")
    if model not in REPRESENTATIONS:
        raise ValueError("unknown visual representation")
    if model == "permuted_kernel":
        y = y[np.random.default_rng(18611).permutation(len(y))]
    scale = float(np.median(pdist(a, "sqeuclidean")))
    if not np.isfinite(scale) or scale<=0:
        raise ValueError("degenerate training geometry")
    if model.endswith("kernel"):
        cost = cdist(b,a,"sqeuclidean")/scale
        return np.stack([logsumexp(-cost[:,y==k],axis=1)-np.log(np.sum(y==k))
                         for k in range(K)],axis=1)
    if model.endswith("centroid"):
        centers = np.stack([a[y==k].mean(axis=0) for k in range(K)])
        residual = a-centers[y]
        var = np.mean(residual**2,axis=0)
        # Fixed shrinkage prevents poorly observed features dominating.
        var = .5*var+.5*var.mean()
        if not np.all(var>0):
            raise ValueError("degenerate centroid variance")
        return -cdist(b,centers,"seuclidean",V=var)**2/(2*a.shape[1])
    # Conventional regularized discriminative baseline: dual ridge on
    # one-hot class targets, balanced class weights, fixed unit ridge after
    # geometry-only feature scaling. Query does not supply its identity.
    mean = a.mean(axis=0)
    a = (a-mean)/np.sqrt(scale)
    b = (b-mean)/np.sqrt(scale)
    weights = np.sqrt(len(y)/(K*np.bincount(y,minlength=K)[y]))
    aw = a*weights[:,None]
    target = (np.eye(K)[y]-1/K)*weights[:,None]
    coeff = np.linalg.solve(aw@aw.T+np.eye(len(y)),target)
    return b@aw.T@coeff

def design(difficult, speed, readout):
    d,s = np.asarray(difficult,dtype=float),np.asarray(speed,dtype=float)
    if d.shape!=s.shape or d.ndim!=1 or not np.isin(d,[0,1]).all() or not np.isin(s,[0,1]).all():
        raise ValueError("invalid factorial conditions")
    if readout not in READOUTS:
        raise ValueError("unknown readout")
    columns = [np.ones(len(d))]
    if readout!="common": columns.extend([d,s])
    if readout=="interaction": columns.append(d*s)
    return np.stack(columns,axis=1)

def normalize_scores(scores, scale=None):
    x=np.asarray(scores,dtype=float)
    if x.ndim!=2 or x.shape[1]!=K or not np.isfinite(x).all():
        raise ValueError("invalid class evidence")
    x=x-x.mean(axis=1,keepdims=True)
    if scale is None: scale=float(np.sqrt(np.mean(x*x)))
    if not np.isfinite(scale) or scale<=0:
        raise ValueError("degenerate class evidence")
    return x/scale,scale

def probabilities(scores, X, params, lapse_enabled):
    scores,X,params=np.asarray(scores),np.asarray(X),np.asarray(params)
    n=len(scores)
    if X.ndim!=2 or X.shape[0]!=n or len(params)!=X.shape[1]+int(lapse_enabled):
        raise ValueError("invalid readout parameter shape")
    gain=np.exp(X@params[:X.shape[1]])
    q=softmax(scores*gain[:,None],axis=1)
    lapse=float(expit(params[-1])) if lapse_enabled else 0.
    return (1-lapse)*q+lapse/K

def loss_gradient(params, scores, X, counts, lapse_enabled):
    gain=np.exp(X@params[:X.shape[1]])
    logits=scores*gain[:,None]
    q=softmax(logits,axis=1)
    lapse=float(expit(params[-1])) if lapse_enabled else 0.
    p=(1-lapse)*q+lapse/K
    n=counts.sum()
    denom=np.maximum(p,EPS)
    loss=-np.sum(counts*np.log(denom))/n
    dloggain=q*(logits-np.sum(q*logits,axis=1,keepdims=True))
    # Clamp derivative of the explicitly floored log likelihood.
    ratio=np.where(p>EPS,counts/denom,0.)
    grad=-(X.T@np.sum(ratio*(1-lapse)*dloggain,axis=1))/n
    if lapse_enabled:
        grad=np.r_[grad,-np.sum(ratio*(1/K-q))*lapse*(1-lapse)/n]
    return float(loss),grad

def fit_readout(scores, difficult, speed, counts, readout):
    counts=np.asarray(counts,dtype=float)
    if counts.shape!=np.asarray(scores).shape or np.any(counts<0) or counts.sum()<=0:
        raise ValueError("invalid training response counts")
    x,scale=normalize_scores(scores)
    X=design(difficult,speed,readout)
    enabled=readout!="factorial_no_lapse"
    if np.linalg.matrix_rank(X[counts.sum(axis=1)>0])!=X.shape[1]:
        raise ValueError("condition design not identifiable")
    start=np.zeros(X.shape[1]+int(enabled))
    if enabled: start[-1]=-3.
    bounds=[(-6.,6.)]*X.shape[1]+([(-14.,8.)] if enabled else [])
    res=minimize(loss_gradient,start,args=(x,X,counts,enabled),jac=True,
                 method="L-BFGS-B",bounds=bounds,options={"maxiter":500,"ftol":1e-12})
    if not res.success or not np.isfinite(res.fun):
        raise RuntimeError("choice calibration failed: "+str(res.message))
    params=res.x
    p=probabilities(x,X,params,enabled)
    # Expected Fisher information for population choice, per observation.
    step=1e-4
    dp=np.stack([(probabilities(x,X,params+step*e,enabled)
                  -probabilities(x,X,params-step*e,enabled))/(2*step)
                 for e in np.eye(len(params))],axis=-1)
    weighted=dp*np.sqrt(counts.sum(axis=1)[:,None,None]/np.maximum(p,EPS)[:,:,None])
    J=weighted.reshape(-1,len(params))
    eig=np.linalg.eigvalsh(J.T@J/counts.sum())
    return {"readout":readout,"scale":scale,"parameters":params.tolist(),
            "train_nll":float(res.fun),"train_count":int(counts.sum()),
            "design_rank":int(np.linalg.matrix_rank(X)),
            "fisher_eigenvalues":eig.tolist(),
            "boundary":bool(any(min(abs(v-lo),abs(v-hi))<1e-4
                                for v,(lo,hi) in zip(params,bounds)))}

def predict_readout(scores, difficult, speed, fit):
    x,_=normalize_scores(scores,fit["scale"])
    r=fit["readout"]
    return probabilities(x,design(difficult,speed,r),fit["parameters"],r!="factorial_no_lapse")

def metrics(p, target, response):
    """One row per genuine selected identity. All IDs internally 0..7."""
    p=np.asarray(p,dtype=float)
    y,r=np.asarray(target,dtype=int),np.asarray(response,dtype=int)
    if (p.shape!=(len(y),K) or r.shape!=y.shape or len(y)==0 or
            not np.isfinite(p).all() or np.any(p<0) or
            not np.allclose(p.sum(axis=1),1,atol=1e-9) or
            not np.isin(y,np.arange(K)).all() or not np.isin(r,np.arange(K)).all()):
        raise ValueError("invalid choice evaluation rows")
    i=np.arange(len(y))
    py=p[i,y]
    pr=p[i,r]
    wrong=y!=r
    wrong_cond=np.divide(pr[wrong],1-py[wrong],out=np.zeros(wrong.sum()),where=(1-py[wrong])>0)
    nll=-np.log(np.maximum(pr,EPS))
    wrong_nll=-np.log(np.maximum(wrong_cond,EPS))
    brier=(p*p).sum(axis=1)-2*pr+1
    supports=np.bincount(y,minlength=K)
    obs=np.zeros((K,K),dtype=int); pred=np.zeros((K,K))
    np.add.at(obs,(y,r),1); np.add.at(pred,y,p)
    pairs=[]
    for a in range(K):
        if not supports[a]: continue
        for b in range(K):
            if a!=b:
                o=obs[a,b]/supports[a]; q=pred[a,b]/supports[a]
                pairs.append({"target":a+1,"rival":b+1,"offers":int(supports[a]),
                              "observed_count":int(obs[a,b]),"expected_count":float(pred[a,b]),
                              "observed_risk":float(o),"predicted_risk":float(q),
                              "abs_error":float(abs(o-q))})
    if not pairs: raise ValueError("empty directed support")
    rank_o=sorted(pairs,key=lambda x:(-x["observed_risk"],x["target"],x["rival"]))
    rank_p=sorted(pairs,key=lambda x:(-x["predicted_risk"],x["target"],x["rival"]))
    top_o={(x["target"],x["rival"]) for x in rank_o[:10] if x["observed_count"]>0}
    top_p={(x["target"],x["rival"]) for x in rank_p[:10]}
    bins=[]
    risk=1-py
    edges=[0,.001,.005,.01,.025,.05,.1,.2,.4,.6,1.]
    for a,b in zip(edges,edges[1:]):
        ix=(risk>=a)&((risk<b) if b<1 else (risk<=b))
        if ix.any(): bins.append({"lower":a,"upper":b,"n":int(ix.sum()),
                                  "observed":float(wrong[ix].mean()),"predicted":float(risk[ix].mean())})
    asym=[]
    lookup={(x["target"],x["rival"]):x for x in pairs}
    for a in range(1,K+1):
        for b in range(a+1,K+1):
            if (a,b) not in lookup or (b,a) not in lookup: continue
            u,v=lookup[a,b],lookup[b,a]
            asym.append(abs((u["observed_risk"]-v["observed_risk"])-
                            (u["predicted_risk"]-v["predicted_risk"])))
    return {"n":len(y),"errors":int(wrong.sum()),"full_nll":float(nll.mean()),
            "wrong_nll":float(wrong_nll.mean()) if wrong.any() else None,
            "brier":float(brier.mean()),"observed_error":float(wrong.mean()),
            "predicted_error":float(risk.mean()),"calibration":bins,
            "top10_recall":len(top_o&top_p)/len(top_o) if top_o else None,
            "top10_error_coverage":sum(x["observed_count"] for x in rank_p[:10])/wrong.sum() if wrong.any() else None,
            "worst_observed_pair":rank_o[0],"max_pair_abs_error":max(x["abs_error"] for x in pairs),
            "pair_l1":float(np.mean([x["abs_error"] for x in pairs])),
            "zero_observed_expected_errors":float(sum(x["expected_count"] for x in pairs if x["observed_count"]==0)),
            "directional_asymmetry_mae":float(np.mean(asym)) if asym else None,
            "pairs":pairs}

def repeat_consistency(p1,p2,y,r1,r2):
    p1,p2=np.asarray(p1),np.asarray(p2)
    y,r1,r2=map(np.asarray,(y,r1,r2))
    i=np.arange(len(y))
    joint_correct=p1[i,y]*p2[i,y]
    agree=np.sum(p1*p2,axis=1)
    return {"pairs":len(y),"observed_agreement":float(np.mean(r1==r2)),
            "predicted_independent_agreement":float(agree.mean()),
            "observed_same_wrong":float(np.mean((r1==r2)&(r1!=y))),
            "predicted_independent_same_wrong":float(np.mean(agree-joint_correct))}
