"""Class-neutral local correspondence and latent missing-feature observation."""
import numpy as np
from scipy.special import softmax,expit
from scipy.optimize import minimize
from rtnet_noise import pool,recover,positive,unit,shift,exemplar
from rtnet_choice import K,design

OFFSETS=((0,0),(-1,0),(1,0),(0,-1),(0,1))
PATCHES=((0,0),(0,10),(10,0),(10,10))

def unit_image(x):
    return unit(x).reshape(-1,28,28).astype(np.float32)

def sqdist(a,b):
    return np.maximum((a*a).sum(axis=1)[:,None]+(b*b).sum(axis=1)[None,:]-2*(a@b.T),0)

def local_states(train,y,query):
    a=unit_image(train)
    qs=[unit_image(shift(query,dy,dx)) for dy,dx in OFFSETS]
    qpatch=[[q[:,i:i+18,j:j+18].reshape(len(q),-1).copy() for q in qs] for i,j in PATCHES]
    out=np.empty((len(query),5,K))
    for k in range(K):
        ak=a[y==k]
        if len(ak)<16: raise ValueError("insufficient class exemplars")
        costs=[]
        for (i,j),patch in zip(PATCHES,qpatch):
            block=ak[:,i:i+18,j:j+18].reshape(len(ak),-1).copy()
            cost=sqdist(patch[0],block)
            for z in patch[1:]:
                np.minimum(cost,sqdist(z,block),out=cost)
            costs.append(cost)
        total=sum(costs)
        for m in range(5):
            cost=total/4 if m==0 else (total-costs[m-1])/3
            out[:,m,k]=-np.partition(cost,15,axis=1)[:,:16].mean(axis=1)
    if not np.isfinite(out).all(): raise ValueError("invalid local states")
    return out

def scores(clean,y,query,mean,span):
    a=positive(clean); q=positive(recover(pool(query),mean,span))
    state=local_states(a,y,q)
    return {"deformation_exemplar":exemplar(a,y,q,True),
            "local_full":state[:,0],
            "local_mean":state.mean(axis=1),
            "local_mask_mixture":state,
            "permuted_local":state[:,0,np.random.default_rng(186214).permutation(K)]}

def normalize(z,scale=None):
    z=np.asarray(z,dtype=float)
    if z.ndim!=3 or z.shape[1:]!=(5,K) or not np.isfinite(z).all():
        raise ValueError("invalid latent sensory scores")
    z=z-z.mean(axis=2,keepdims=True)
    if scale is None: scale=float(np.sqrt(np.mean(z*z)))
    if not np.isfinite(scale) or scale<=0: raise ValueError("degenerate latent score scale")
    return z/scale,scale

def pgrad(params,z,X,d):
    gain=np.exp(X@params[:3])
    logits=z*gain[:,None,None]
    q=softmax(logits,axis=2)
    dq=q*(logits-(q*logits).sum(axis=2,keepdims=True))
    g=expit(params[3]+params[4]*d)
    lapse=expit(params[5])
    part=q[:,1:].mean(axis=1)
    base=(1-g[:,None])*q[:,0]+g[:,None]*part
    p=(1-lapse)*base+lapse/K
    gain_grad=(1-lapse)*((1-g[:,None])*dq[:,0]+g[:,None]*dq[:,1:].mean(axis=1))
    gate_grad=(1-lapse)*g[:,None]*(1-g[:,None])*(part-q[:,0])
    dP=np.concatenate((gain_grad[:,:,None]*X[:,None,:],
        gate_grad[:,:,None]*np.stack((np.ones(len(d)),d),axis=1)[:,None,:],
        ((1/K-base)*lapse*(1-lapse))[:,:,None]),axis=2)
    return p,dP

def objective(params,z,X,d,counts):
    p,dp=pgrad(params,z,X,d)
    n=counts.sum()
    return float(-(counts*np.log(p)).sum()/n), -(dp*(counts/p)[:,:,None]).sum(axis=(0,1))/n

def fit_mixture(scores,d,s,counts):
    z,scale=normalize(scores)
    d=np.asarray(d,dtype=float); X=design(d,s,"factorial")
    counts=np.asarray(counts,dtype=float)
    if counts.shape!=(len(z),K) or counts.sum()<=0 or np.any(counts<0):
        raise ValueError("invalid latent calibration counts")
    bounds=[(-6,6)]*3+[(-10,10)]*2+[(-14,8)]
    attempts=[]
    for start in (-2.,0.):
        res=minimize(objective,[0,0,0,start,0,-3],args=(z,X,d,counts),jac=True,
                     method="L-BFGS-B",bounds=bounds,options={"maxiter":500,"ftol":1e-12})
        if res.success and np.isfinite(res.fun): attempts.append(res)
    if not attempts: raise RuntimeError("latent readout failed")
    res=min(attempts,key=lambda v:v.fun)
    p,dp=pgrad(res.x,z,X,d)
    J=(dp*np.sqrt(counts.sum(axis=1)[:,None,None]/p[:,:,None])).reshape(-1,6)
    return {"readout":"local_mask_mixture","scale":scale,"parameters":res.x.tolist(),
            "train_nll":float(res.fun),"train_count":int(counts.sum()),"design_rank":int(np.linalg.matrix_rank(X)),
            "fisher_eigenvalues":np.linalg.eigvalsh(J.T@J/counts.sum()).tolist(),
            "boundary":bool(any(min(abs(v-lo),abs(v-hi))<1e-4 for v,(lo,hi) in zip(res.x,bounds))),
            "converged_starts":len(attempts),"gate_easy":float(expit(res.x[3])),
            "gate_difficult":float(expit(res.x[3]+res.x[4]))}

def predict_mixture(scores,d,s,fit):
    z,_=normalize(scores,fit["scale"])
    d=np.asarray(d,dtype=float)
    return pgrad(np.array(fit["parameters"]),z,design(d,s,"factorial"),d)[0]
