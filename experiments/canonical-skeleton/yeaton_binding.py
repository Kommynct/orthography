"""Locked development-only position/identity mixture. No raw source access."""
import numpy as np

IDENTITIES="BCDFGHKLMNPRST"
R=29
I=len(IDENTITIES)
DIAG=np.array([ord(c)-65 for c in IDENTITIES])
MODELS=("identity","cue_identity","simple","cue","displacement","joint","far_control")
CUES=("ordinal_pre","mask_post","mask_pre","absolute_pre")

def response_code(raw):
    s=raw.strip(" \t\r\n\v\f")
    if not s: return 27
    if len(s)>1: return 26
    if "a"<=s<="z": s=s.upper()
    if "A"<=s<="Z": return ord(s)-65
    return 28

def cue_kind(exp,task):
    if exp=="3": return 3
    if exp=="2": return 0 if task.endswith("Ord") else 2
    return 0 if task.endswith("Pre") else 1

def design(cells):
    # cells: experiment, task, string, position (zero based), offset
    letters=np.array([[IDENTITIES.index(c) for c in s] for _,_,s,_,_ in cells])
    j=np.array([v[3] for v in cells])
    offset=np.array([v[4] for v in cells])
    cue=np.array([cue_kind(e,t) for e,t,_,_,_ in cells])
    variable=np.array([t.startswith("var") for _,t,_,_,_ in cells],dtype=int)
    context=4*cue+2*variable+(offset!=0)
    return letters,j,offset,cue,context

def structure(data,model):
    letters,j,offset,cue,context=data
    qgroup=cue if model in ("cue_identity","joint") else np.zeros_like(j)
    nq=4 if model in ("cue_identity","joint") else 1
    gg=cue if model=="cue" else context if model in ("displacement","joint","far_control") else np.zeros_like(j)
    ng=4 if model=="cue" else 16 if model in ("displacement","joint","far_control") else 1
    distance=np.abs(np.arange(5)[None,:]-j[:,None])
    logk=distance.astype(float) if model=="far_control" else -distance.astype(float)
    if model in ("displacement","joint","far_control"):
        logk-=.5*np.abs(np.arange(5)[None,:]-2+offset[:,None])
    kernel=np.exp(logk)
    kernel[np.arange(len(j)),j]=0
    kernel/=kernel.sum(axis=1,keepdims=True)
    target=np.eye(5)[j]
    return qgroup,nq,gg,ng,kernel,target

def likelihood(data,model,Q,g,latent=False):
    letters,j,_,_,_=data
    qgroup,_,gg,_,kernel,target=structure(data,model)
    w=(1-g[gg,None])*target+g[gg,None]*kernel
    components=w[:,:,None]*Q[qgroup[:,None],letters]
    p=components.sum(axis=1)
    if latent:
        return p,(components*(1-target[:,:,None])).sum(axis=1)
    return p

def prior(nq):
    a=np.full((nq,I,R),.25)
    a[:,np.arange(I),DIAG]+=1
    return a

def fit(data,counts,model,fixed_g=None,maxiter=80):
    if model not in MODELS: raise ValueError("invalid model")
    keep=counts.sum(axis=1)>0
    if not keep.any(): raise ValueError("empty training sample")
    data=tuple(x[keep] for x in data); counts=counts[keep].astype(float)
    letters,j,_,_,_=data
    qgroup,nq,gg,ng,kernel,target=structure(data,model)
    pseudo=prior(nq)
    Q=np.full((nq,I,R),.3/(R-1))
    Q[:,np.arange(I),DIAG]=.7
    g=np.full(ng,.15)
    locked=model in ("identity","cue_identity") or fixed_g is not None
    if locked: g[:]=0 if fixed_g is None else fixed_g
    # Response counts aggregated within identical task design cells.
    idx=(qgroup[:,None]*I+letters)*R
    indices=[(idx[:,k,None]+np.arange(R)).ravel() for k in range(5)]
    total=counts.sum()
    gate_total=np.bincount(gg,weights=counts.sum(axis=1),minlength=ng)
    last=np.inf; converged=False
    for it in range(maxiter):
        w=(1-g[gg,None])*target+g[gg,None]*kernel
        comp=w[:,:,None]*Q[qgroup[:,None],letters]
        p=comp.sum(axis=1)
        mass=comp*(counts/p)[:,None,:]
        qcounts=pseudo.copy().ravel()
        for k in range(5):
            qcounts+=np.bincount(indices[k],weights=mass[:,k,:].ravel(),minlength=nq*I*R)
        qcounts=qcounts.reshape(nq,I,R)
        Q=qcounts/qcounts.sum(axis=2,keepdims=True)
        if not locked:
            slip=(mass*(1-target[:,:,None])).sum(axis=(1,2))
            g=(np.bincount(gg,weights=slip,minlength=ng)+1)/(gate_total+2)
        prob=likelihood(data,model,Q,g)
        nll=float(-(counts*np.log(prob)).sum()/total)
        objective=nll-float((pseudo*np.log(Q)).sum()/total)
        if not locked:
            active=gate_total>0
            objective-=float((np.log(g[active])+np.log1p(-g[active])).sum()/total)
        if abs(last-objective)<1e-7*max(1.,abs(objective)):
            converged=True; break
        last=objective
    if not np.isfinite(Q).all() or not np.isfinite(g).all(): raise ValueError("nonfinite mixture")
    return Q,g,{"iterations":it+1,"converged":converged,"train_nll":nll,
                "penalized_nll":objective,"gates":g.tolist(),"gate_support":gate_total.astype(int).tolist(),
                "active_gate_groups":int((gate_total>0).sum()),
                "active_q_groups":int(len(np.unique(qgroup)))}

def recovery(data):
    rng=np.random.default_rng(186211)
    Q=np.full((1,I,R),.3/R)
    Q[:,np.arange(I),DIAG]+=.7
    out=[]
    for gate in (.05,.2,.45):
        p=likelihood(data,"simple",Q,np.array([gate]))
        counts=np.array([rng.multinomial(30,v) for v in p])
        est,g,diag=fit(data,counts,"simple")
        out.append({"true_gate":gate,"fitted_gate":float(g[0]),
                    "absolute_gate_error":float(abs(g[0]-gate)),
                    "q_rmse":float(np.sqrt(np.mean((Q-est)**2))),"fit":diag})
    same=np.full((1,I,R),1/R)
    p1=likelihood(data,"simple",same,np.array([.05]))
    p2=likelihood(data,"simple",same,np.array([.7]))
    return {"recovery":out,"identical_q_negative_control_max_difference":float(np.max(abs(p1-p2)))}
