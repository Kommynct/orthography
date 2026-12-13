"""Frozen Karami independent-feature and mixed-conjunction choice models."""
import numpy as np
from scipy.optimize import minimize
from scipy.special import logsumexp

SIGNED=np.array([-3.,-2.,-1.,1.,2.,3.])
BITS=np.column_stack((np.arange(4)&1,np.arange(4)>>1)).astype(float)
PENALTY=.001
MODELS=("independent","mixed")

def target(a):
    return (a[:,6]>=3).astype(np.int64)+2*(a[:,7]>=3).astype(np.int64)

def features(a,prior,mixed):
    if a.ndim!=2 or a.shape[1]!=11 or prior.shape!=(len(a),):
        raise ValueError("feature shape")
    if not (np.all(np.isin(a[:,0],[1,2])) and np.all((a[:,6:8]>=0)&(a[:,6:8]<6))
            and np.isfinite(prior).all() and np.all(prior>=0)):
        raise ValueError("feature support")
    x=SIGNED[a[:,6:8]]
    g=np.log1p(prior/144.)
    e=a[:,0].astype(float)-1
    one=np.ones(len(a))
    out=np.empty((len(a),4,28 if mixed else 16),dtype=float)
    for i in (0,1):
        z=x[:,i]
        base=np.column_stack((one,z,g,z*g,e,z*e,g*e,z*g*e))
        out[:,:,8*i:8*(i+1)]=base[:,None,:]*BITS[None,:,i,None]
        if mixed:
            cross=z*np.abs(x[:,1-i])
            add=np.column_stack((cross,cross*g,cross*e,cross*g*e))
            out[:,:,16+4*i:20+4*i]=add[:,None,:]*BITS[None,:,i,None]
    if mixed:
        rel=np.sign(x[:,0]*x[:,1])[:,None]*((2*BITS[:,0]-1)*(2*BITS[:,1]-1))[None,:]
        out[:,:,24:28]=rel[:,:,None]*np.column_stack((one,g,e,g*e))[:,None,:]
    return out

def logprobs(f,b):
    z=(f.reshape(-1,len(b))@b).reshape(len(f),4)
    return z-logsumexp(z,axis=1,keepdims=True)

def penalty_weights(p):
    w=np.ones(p)
    w[[0,8]]=0.
    if p==28:
        w[24]=0.
    return w

def loss_grad(b,f,y):
    lp=logprobs(f,b)
    w=penalty_weights(len(b))
    n=len(y)
    loss=-lp[np.arange(n),y].mean()+.5*PENALTY*np.dot(w*b,b)
    r=np.exp(lp)
    r[np.arange(n),y]-=1.
    grad=f.reshape(-1,len(b)).T@r.ravel()/n+PENALTY*w*b
    return float(loss),grad

def fit(a,prior,y,mixed,start=None):
    f=features(a,prior,mixed)
    if len(a)==0 or y.shape!=(len(a),) or not np.all(np.isin(y,np.arange(4))):
        raise ValueError("fit choice support")
    b=np.zeros(f.shape[-1]) if start is None else np.asarray(start,dtype=float)
    initial=loss_grad(b,f,y)[0]
    result=minimize(loss_grad,b,args=(f,y),jac=True,method="L-BFGS-B",
                    bounds=[(-12.,12.)]*len(b),options={"ftol":1e-12,"gtol":1e-8,"maxiter":2000,"maxls":50})
    theta=result.x
    grad=loss_grad(theta,f,y)[1]
    projected=theta-np.clip(theta-grad,-12,12)
    norm=float(np.max(np.abs(projected)))
    lp=logprobs(f,theta)
    info={"success":bool(result.success),"status":int(result.status),"iterations":int(result.nit),
          "objective":float(result.fun),"initial_objective":initial,"projected_gradient_inf":norm,
          "nll":float(-lp[np.arange(len(y)),y].mean()),"bound_parameters":int(np.sum(np.abs(theta)>=12-1e-8)),
          "theta":theta.tolist()}
    if not (result.success and np.isfinite(theta).all() and np.isfinite(result.fun)
            and norm<=1e-5 and result.fun<=initial+1e-10):
        raise ValueError("optimizer convergence")
    return theta,info

def freeze(a,scenarios,parameters):
    if scenarios.shape!=(3,len(a)) or len(parameters)!=2:
        raise ValueError("freeze shape")
    out=np.empty((3,2,len(a),4),dtype=np.float64)
    for s in range(3):
        for m,b in enumerate(parameters):
            for i in range(0,len(a),8192):
                j=min(i+8192,len(a))
                out[s,m,i:j]=logprobs(features(a[i:j],scenarios[s,i:j],bool(m)),b)
    if not (np.isfinite(out).all() and np.allclose(logsumexp(out,axis=-1),0,rtol=0,atol=1e-12)):
        raise ValueError("prediction normalization")
    return out
