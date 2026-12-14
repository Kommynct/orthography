"""Frozen class-conditional covariance of visual training exemplars."""
import numpy as np
from scipy.special import logsumexp
from rtnet_choice import K
from rtnet_noise import shift, background
from rtnet_density import blocks, pooled_sd, OFFSETS, GAINS

KINDS=("class","shared","class_trace","isotropic","mismatched")

def eig(C):
    C=np.asarray(C,dtype=np.float64)
    if C.ndim!=2 or C.shape[0]!=C.shape[1] or not np.isfinite(C).all() or not np.allclose(C,C.T,rtol=0,atol=1e-12):
        raise ValueError("invalid covariance")
    val,vec=np.linalg.eigh(C)
    if val.min() < -1e-10:
        raise ValueError("non-PSD covariance")
    return np.maximum(val,0),vec

def state_statistics(train,labels):
    train=np.asarray(train,dtype=np.float64)
    labels=np.asarray(labels)
    if train.ndim!=2 or len(train)!=len(labels) or set(labels.tolist())!=set(range(K)) or not np.isfinite(train).all():
        raise ValueError("invalid training field or labels")
    means=[]; cov=[]
    for k in range(K):
        a=train[labels==k]
        if len(a)<2: raise ValueError("insufficient class exemplars")
        mu=a.mean(axis=0); delta=a-mu
        means.append(mu); cov.append(delta.T@delta/len(a))
    return np.asarray(means),np.asarray(cov)

def spectra(covs,kind):
    covs=np.asarray(covs,dtype=np.float64)
    if covs.ndim!=3 or covs.shape[0]!=K or covs.shape[1]!=covs.shape[2] or kind not in KINDS:
        raise ValueError("invalid covariance family")
    D=covs.shape[1]
    if kind=="class": return [eig(C) for C in covs]
    if kind=="mismatched": return [eig(covs[(k+1)%K]) for k in range(K)]
    if kind=="shared":
        shared=eig(covs.mean(axis=0))
        return [shared]*K
    I=np.eye(D)
    if kind=="class_trace": return [(np.full(D,np.trace(C)/D),I) for C in covs]
    pooled=np.trace(covs.mean(axis=0))/D
    return [(np.full(D,pooled),I)]*K

def gaussian(q,mu,variance,values,vectors,gain):
    # Noise in recovered stored-pixel space; class covariance scales as gain squared.
    q=np.asarray(q,dtype=np.float64); variance=np.asarray(variance,dtype=np.float64)
    if q.ndim!=2 or variance.shape!=(len(q),) or np.any(variance<=0) or not np.isfinite(variance).all() or not np.isfinite(q).all():
        raise ValueError("invalid query noise")
    delta=(q-gain*mu)@vectors
    lam=variance[:,None]+gain**2*values[None,:]
    if np.any(lam<=0): raise ValueError("nonpositive Gaussian variance")
    return -.5*(np.sum(delta*delta/lam,axis=1)+np.log(lam).sum(axis=1))

def score_fields(clean,labels,query,mean,span,sd,side=14):
    clean=np.asarray(clean); query=np.asarray(query)
    mean,span,sd=map(lambda x:np.asarray(x,dtype=np.float64),(mean,span,sd))
    if clean.ndim!=3 or clean.shape[1:]!=(28,28) or query.ndim!=3 or query.shape[1:]!=(84,84):
        raise ValueError("invalid registered geometry")
    if any(a.shape!=(len(query),) or not np.isfinite(a).all() for a in (mean,span,sd)) or np.any(sd<=0):
        raise ValueError("invalid exterior noise")
    head=np.maximum(1-span,.05)
    q=((blocks(query,side)-mean[:,None,None])/head[:,None,None]).reshape(len(query),-1)
    variance=(sd/head)**2
    result={k:np.full((len(q),K),-np.inf) for k in KINDS}
    for dy,dx in OFFSETS:
        train=blocks(shift(clean,dy,dx),side).reshape(len(clean),-1)
        means,covs=state_statistics(train,labels)
        for kind in KINDS:
            spec=spectra(covs,kind)
            for k,(values,vectors) in enumerate(spec):
                for gain in GAINS:
                    result[kind][:,k]=np.logaddexp(result[kind][:,k],gaussian(q,means[k],variance,values,vectors,gain))
    for k,z in result.items():
        z-=np.log(len(OFFSETS)*len(GAINS))
        if not np.isfinite(z).all(): raise ValueError("nonfinite covariance likelihood")
    return result

def scores(clean,labels,query,flat):
    mean,span,_=background(flat)
    z=score_fields(clean,labels,query,mean,span,pooled_sd(flat,14))
    return {**{"cov_"+k+"_bias":v for k,v in z.items()},"cov_class":z["class"]}
