"""Resolution-state observation and exchangeable repeated-choice likelihood."""
import numpy as np
from scipy.special import expit
from scipy.optimize import minimize
from rtnet_choice import K,design,normalize_scores
from rtnet_density import pgrad,B

MODES=("deformation_independent","fine_independent","coarse_independent",
       "deformation_exchangeable","resolution_independent","resolution_shared","resolution_exchangeable")

def config(mode):
    if mode not in MODES: raise ValueError("unknown pair mode")
    mixture=mode.startswith("resolution")
    dependence="shared" if mode=="resolution_shared" else "exchangeable" if mode.endswith("exchangeable") else "independent"
    return mixture,dependence

def outer(p,q):
    return p[:,:,None]*q[:,None,:]

def outergrad(p,dp):
    return dp[:,:,None,:]*p[:,None,:,None]+p[:,:,None,None]*dp[:,None,:,:]

def distribution(params,z,X,d,mode):
    mix,dep=config(mode)
    n=len(z); t=len(params)
    a,da0=pgrad(params[:11],z[:,0],X)
    da=np.zeros((n,K,t)); da[:,:,:11]=da0
    if mix:
        b,db0=pgrad(params[:11],z[:,1],X)
        db=np.zeros_like(da); db[:,:,:11]=db0
        g=expit(params[11]+params[12]*d)
        dg=np.zeros((n,t)); dg[:,11]=g*(1-g); dg[:,12]=dg[:,11]*d
        p=(1-g[:,None])*a+g[:,None]*b
        dp=(1-g[:,None,None])*da+g[:,None,None]*db+(b-a)[:,:,None]*dg[:,None,:]
    else:
        p,dp=a,da
    J=outer(p,p); dJ=outergrad(p,dp)
    if dep!="independent":
        rho=expit(params[-1])
        if dep=="shared":
            A=outer(a,a); C=outer(b,b)
            alt=(1-g[:,None,None])*A+g[:,None,None]*C
            dalt=(1-g[:,None,None,None])*outergrad(a,da)+g[:,None,None,None]*outergrad(b,db)+(C-A)[:,:,:,None]*dg[:,None,None,:]
        else:
            eye=np.eye(K)
            alt=p[:,:,None]*eye
            dalt=dp[:,:,None,:]*eye[None,:,:,None]
        dJ=(1-rho)*dJ+rho*dalt
        dJ[:,:,:,-1]+=(alt-J)*rho*(1-rho)
        J=(1-rho)*J+rho*alt
    return p,J,dJ

def prepare(states,scales=None):
    out=[]; vals=[]
    for k in range(states.shape[1]):
        z,s=normalize_scores(states[:,k],None if scales is None else scales[k])
        out.append(z); vals.append(s)
    return np.stack(out,axis=1),vals

def objective(params,z,X,d,counts,mode):
    _,J,dJ=distribution(params,z,X,d,mode)
    n=counts.sum()
    pen=.5*np.dot(params[4:11],params[4:11])
    grad=-(dJ*(counts/J)[:,:,:,None]).sum(axis=(0,1,2))
    grad[4:11]+=params[4:11]
    return float((-(counts*np.log(J)).sum()+pen)/n),grad/n

def fit(states,d,s,counts,mode):
    z,scales=prepare(states)
    d=np.asarray(d,dtype=float); X=design(d,s,"factorial")
    mix,dep=config(mode)
    if counts.shape!=(len(z),K,K) or np.any(counts<0) or counts.sum()<=0:
        raise ValueError("invalid pair counts")
    bounds=[(-6,6)]*3+[(-14,8)]+[(-6,6)]*7
    if mix: bounds += [(-8,8),(-8,8)]
    if dep!="independent": bounds += [(-10,10)]
    attempts=[]
    for start in (-1.,1.):
        init=np.zeros(len(bounds)); init[3]=-3
        if mix: init[11]=start
        if dep!="independent": init[-1]=start
        res=minimize(objective,init,args=(z,X,d,counts,mode),jac=True,method="L-BFGS-B",
                     bounds=bounds,options={"maxiter":350,"ftol":1e-10})
        if res.success and np.isfinite(res.fun): attempts.append(res)
    if not attempts: raise RuntimeError("pair calibration failed")
    res=min(attempts,key=lambda v:v.fun)
    p,J,dJ=distribution(res.x,z,X,d,mode)
    F=(dJ*np.sqrt(counts.sum(axis=(1,2))[:,None,None,None]/J[:,:,:,None])).reshape(-1,len(res.x))
    diag={"mode":mode,"scales":scales,"parameters":res.x.tolist(),
          "train_pair_nll":float(-(counts*np.log(J)).sum()/counts.sum()),
          "train_pairs":int(counts.sum()),"converged_starts":len(attempts),
          "fisher_eigenvalues":np.linalg.eigvalsh(F.T@F/counts.sum()).tolist(),
          "boundary":bool(any(min(abs(v-lo),abs(v-hi))<1e-4 for v,(lo,hi) in zip(res.x,bounds))),
          "response_bias":(B@res.x[4:11]).tolist()}
    if mix: diag.update(gate_easy=float(expit(res.x[11])),gate_difficult=float(expit(res.x[11]+res.x[12])))
    if dep!="independent": diag["rho"]=float(expit(res.x[-1]))
    return diag

def predict(states,d,s,fit_result):
    z,_=prepare(states,fit_result["scales"])
    p,J,_=distribution(np.asarray(fit_result["parameters"]),z,design(d,s,"factorial"),np.asarray(d,dtype=float),fit_result["mode"])
    if not np.allclose(J.sum(axis=1),p) or not np.allclose(J.sum(axis=2),p):
        raise ValueError("pair marginals do not match")
    return p,J

def states_for(visual,mode):
    if mode.startswith("resolution"):
        return np.stack((visual["density_14"],visual["density_7"]),axis=1)
    key="density_14" if mode.startswith("fine") else "density_7" if mode.startswith("coarse") else "deformation_exemplar"
    return visual[key][:,None,:]

def recovery(visual,d,s):
    states=states_for(visual,"resolution_shared")
    z,scales=prepare(states); X=design(d,s,"factorial")
    rng=np.random.default_rng(186223)
    params=np.zeros(14); params[:4]=[.6,-.2,.1,-2.5]; params[11:]=[-.7,1.1,.4]
    p,J,_=distribution(params,z,X,d,"resolution_shared")
    counts=np.stack([rng.multinomial(60,v.ravel()).reshape(K,K) for v in J])
    fitted=fit(states,d,s,counts,"resolution_shared")
    ph,Jh=predict(states,d,s,fitted)
    identical=np.repeat(z[:,:1],2,axis=1)
    _,a,_=distribution(params,identical,X,d,"resolution_shared")
    params0=params.copy(); params0[-1]=-9
    _,b,_=distribution(params0,identical,X,d,"resolution_shared")
    return {"true_gate_easy":float(expit(params[11])),"true_gate_difficult":float(expit(params[11]+params[12])),
            "true_rho":float(expit(params[-1])),"fit":fitted,
            "marginal_rmse":float(np.sqrt(np.mean((p-ph)**2))),"joint_rmse":float(np.sqrt(np.mean((J-Jh)**2))),
            "identical_state_negative_max_delta":float(np.max(abs(a-b)))}
