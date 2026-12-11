"""Approximate class likelihood under observed physical background; query-ID blind."""
import numpy as np
from scipy.special import logsumexp,softmax,expit
from scipy.optimize import minimize
from rtnet_choice import K,design,normalize_scores
from rtnet_noise import background,pool,recover,positive,exemplar,shift

OFFSETS=((0,0),(-1,0),(1,0),(0,-1),(0,1))
GAINS=(.5,1.,1.5)

def blocks(x,side):
    a=np.asarray(x,dtype=np.float32)
    if a.ndim!=3 or a.shape[1]!=a.shape[2] or a.shape[1]%side:
        raise ValueError("invalid pooled field")
    w=a.shape[1]//side
    return a.reshape(len(a),side,w,side,w).mean(axis=(2,4))

def pooled_sd(flat,side):
    w=84//side
    # Verified exterior, same pooling block size as central field.
    x=flat.reshape(-1,256,256)[:,:72,:252].astype(np.float32)/255
    a=x.reshape(len(x),72//w,w,252//w,w).mean(axis=(2,4))
    return np.maximum(a.std(axis=(1,2)),1/255)

def density_scores(clean,y,query,mean,span,sd,side):
    head=np.maximum(1-np.asarray(span,dtype=np.float32),.05)
    q=(blocks(query,side)-np.asarray(mean,dtype=np.float32)[:,None,None])/head[:,None,None]
    q=q.reshape(len(q),-1)
    var=(np.asarray(sd,dtype=np.float32)/head)**2
    qnorm=(q*q).sum(axis=1)[:,None]
    out=np.empty((len(q),K),dtype=float)
    for k in range(K):
        ak=clean[y==k]
        if not len(ak): raise ValueError("empty class prior")
        acc=np.full(len(q),-np.inf)
        for dy,dx in OFFSETS:
            a=blocks(shift(ak,dy,dx),side).reshape(len(ak),-1)
            anorm=(a*a).sum(axis=1)[None,:]
            dot=q@a.T
            for gain in GAINS:
                dist=np.maximum(qnorm+gain**2*anorm-2*gain*dot,0)
                z=logsumexp(-.5*dist/var[:,None],axis=1)
                acc=np.logaddexp(acc,z)
        out[:,k]=acc-np.log(len(ak)*len(OFFSETS)*len(GAINS))
    if not np.isfinite(out).all(): raise ValueError("nonfinite class likelihood")
    return out

def scores(clean,y,query,flat):
    mean,span,diag=background(flat)
    rec=positive(recover(pool(query),mean,span))
    deform=exemplar(positive(clean),y,rec,True)
    v={"deformation_exemplar":deform,"deformation_bias":deform}
    stats={}
    for side in (14,7):
        sd=pooled_sd(flat,side)
        z=density_scores(clean,y,query,mean,span,sd,side)
        v[f"density_{side}"]=z
        v[f"density_{side}_bias"]=z
        stats[str(side)]={"pooled_background_sd_quantiles":np.quantile(sd,[0,.25,.5,.75,1]).tolist()}
    v["prior_only"]=np.zeros_like(deform)
    return v,stats

def basis():
    B=np.zeros((K,K-1))
    for j in range(K-1):
        den=np.sqrt((j+1)*(j+2))
        B[:j+1,j]=1/den
        B[j+1,j]=-(j+1)/den
    return B

B=basis()

def pgrad(params,z,X):
    gain=np.exp(X@params[:3])
    bias=B@params[4:]
    visual=z*gain[:,None]
    q=softmax(visual+bias,axis=1)
    lapse=expit(params[3])
    p=(1-lapse)*q+lapse/K
    gd=(1-lapse)*q*(visual-(q*visual).sum(axis=1,keepdims=True))
    ld=(1/K-q)*lapse*(1-lapse)
    bd=(1-lapse)*q[:,:,None]*(B[None,:,:]-(q@B)[:,None,:])
    dp=np.concatenate((gd[:,:,None]*X[:,None,:],ld[:,:,None],bd),axis=2)
    return p,dp

def objective(params,z,X,counts):
    p,dp=pgrad(params,z,X)
    n=counts.sum()
    # Standard-normal prior on orthonormal logit contrast coordinates.
    penalty=.5*np.dot(params[4:],params[4:])
    grad=-(dp*(counts/p)[:,:,None]).sum(axis=(0,1))
    grad[4:]+=params[4:]
    return float((-(counts*np.log(p)).sum()+penalty)/n),grad/n

def fit_bias(scores,d,s,counts):
    z,scale=normalize_scores(scores)
    X=design(d,s,"factorial")
    counts=np.asarray(counts,dtype=float)
    if counts.shape!=z.shape or counts.sum()<=0 or np.any(counts<0):
        raise ValueError("invalid choice counts")
    bounds=[(-6,6)]*3+[(-14,8)]+[(-6,6)]*(K-1)
    attempts=[]
    for gain in (0.,1.):
        start=np.zeros(K+3); start[0]=gain; start[3]=-3
        res=minimize(objective,start,args=(z,X,counts),jac=True,method="L-BFGS-B",
                     bounds=bounds,options={"maxiter":500,"ftol":1e-12})
        if res.success and np.isfinite(res.fun): attempts.append(res)
    if not attempts: raise RuntimeError("response-bias fit failed")
    res=min(attempts,key=lambda v:v.fun)
    p,dp=pgrad(res.x,z,X)
    J=(dp*np.sqrt(counts.sum(axis=1)[:,None,None]/p[:,:,None])).reshape(-1,len(res.x))
    return {"readout":"response_bias","scale":scale,"parameters":res.x.tolist(),
            "train_nll":float(-(counts*np.log(p)).sum()/counts.sum()),
            "penalized_train_nll":float(res.fun),"train_count":int(counts.sum()),
            "design_rank":int(np.linalg.matrix_rank(X)),
            "fisher_eigenvalues":np.linalg.eigvalsh(J.T@J/counts.sum()).tolist(),
            "boundary":bool(any(min(abs(v-lo),abs(v-hi))<1e-4 for v,(lo,hi) in zip(res.x,bounds))),
            "response_bias":(B@res.x[4:]).tolist(),"converged_starts":len(attempts)}

def predict_bias(scores,d,s,fit):
    z,_=normalize_scores(scores,fit["scale"])
    return pgrad(np.asarray(fit["parameters"]),z,design(d,s,"factorial"))[0]

def fit_prior(counts):
    freq=np.asarray(counts,dtype=float).sum(axis=0)+1
    return freq/freq.sum()
