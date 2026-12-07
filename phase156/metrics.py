"""Observer-independent directional confusion scoring. No fitting to held labels."""
import numpy as np
from scipy.special import logsumexp
from scipy.stats import rankdata
from scipy.optimize import minimize


def require(ok, message):
    if not ok:
        raise ValueError(message)


def validate(counts, correct=None):
    c=np.asarray(counts)
    require(c.ndim==3 and min(c.shape)>=1 and c.shape[1]>=3, 'reader x target x response required')
    require(np.issubdtype(c.dtype,np.integer) and np.all(c>=0), 'nonnegative integer counts required')
    n,m=c.shape[1:]
    correct=np.arange(n) if correct is None else np.asarray(correct)
    require(correct.shape==(n,) and np.issubdtype(correct.dtype,np.integer) and np.all((0<=correct)&(correct<m)) and len(set(correct))==n,'correct response mapping')
    require(c.sum()>0,'no observations')
    return c,correct


def wrong(counts):
    c,k=validate(counts)
    require(c.shape[1]==c.shape[2],'conditional identity track requires same target and rival labels')
    w=c.copy();w[:,k,k]=0
    return w


def probcheck(p,shape,mask=None):
    p=np.asarray(p,dtype=float)
    require(p.shape==shape and np.all(np.isfinite(p)) and np.all(p>=0), 'invalid/missing probabilities')
    require(np.allclose(p.sum(-1),1,atol=1e-12,rtol=0), 'probabilities not normalized')
    if mask is not None:require(np.all(p[mask]==0),'forbidden response probability')
    return p


def conditional(full):
    p=np.asarray(full,dtype=float);n=len(p)
    p=probcheck(p,(n,n));p=p.copy();np.fill_diagonal(p,0)
    require(np.all(p.sum(1)>0),'no wrong-response probability: conditional rival model undefined')
    return p/p.sum(1,keepdims=True)


def uniform(n):
    require(n>=3,'at least two competing rivals')
    return (1-np.eye(n))/(n-1)


def rankings(cost):
    a=np.asarray(cost,dtype=float);n=len(a)
    require(a.shape==(n,n) and n>=3 and np.all(np.isfinite(a)), 'complete finite score matrix required')
    mask=~np.eye(n,dtype=bool);x=a[mask].reshape(n,n-1)
    r=(n-1-rankdata(x,method='average',axis=1))/(n-2)
    out=[]
    for z in (r,):
        t=np.zeros((n,n));t[mask]=z.ravel();out.append(t)
    for k in (1,min(3,n-1)):
        q=np.sort(x,axis=1)[:,k-1,None];better=x<q;ties=x==q
        t=np.zeros((n,n));t[mask]=(better+ties*((k-better.sum(1))/ties.sum(1))[:,None]).ravel();out.append(t)
    return np.stack(out)


def logscore(c,p):
    active=c>0
    if np.any(active & (p==0)):
        return None
    return float(-np.sum(c[active]*np.log(p[active]))/c.sum()) if c.sum() else None


def rowmetrics(c,p):
    total=c.sum(1);valid=total>0
    log=[];brier=[]
    for i in np.flatnonzero(valid):
        log.append(logscore(c[i],p[i]));brier.append(float(1+p[i]@p[i]-2*(c[i]@p[i])/total[i]))
    return log,brier


def score(counts,cost,p=None,labels=None):
    w=wrong(counts);c=w.sum(0);n=len(c);mask=np.eye(n,dtype=bool)
    r=rankings(cost);s=c.sum(1);tested=s>0;den=int(s.sum())
    labels=list(range(n)) if labels is None else list(labels)
    require(len(labels)==n and len(set(labels))==n,'label mapping')
    out={'targets':n,'target_rows_with_errors':int(tested.sum()),'target_rows_with_trials':int((np.asarray(counts).sum((0,2))>0).sum()),'unobserved_error_targets':[labels[i] for i in np.flatnonzero(~tested)],'errors':den,'status':('untested_no_errors' if not den else 'incomplete_target_coverage' if not np.all(np.asarray(counts).sum((0,2))>0) else 'partial_error_coverage' if not np.all(tested) else 'scored')}
    if p is not None:p=probcheck(p,c.shape,mask)
    if not den:return out
    t=np.einsum('kij,ij->ki',r,c)[:,tested]/s[tested]
    out.update(micro=(np.einsum('kij,ij->k',r,c)/den).tolist(),macro=t.mean(1).tolist(),worst_target_rank=float(t[0].min()))
    rows=[]
    for i in np.flatnonzero(tested):
        j=np.flatnonzero((~mask[i])&(c[i]==c[i,~mask[i]].max()))
        rows.append(dict(target=labels[i],errors=int(s[i]),rank=float((r[0,i]*c[i]).sum()/s[i]),most_confused=[labels[z] for z in j],most_confused_model_rank_percentile=float(r[0,i,j].mean()),observed_confusion_rate=float(c[i,j].sum()/s[i]),predicted_mass_on_most_confused=None if p is None else float(p[i,j].sum())))
    out['rows']=rows
    if p is not None:
        logs,bs=rowmetrics(c,p);q=logscore(c,p)
        out['wrong_nll']=q;out['wrong_nll_status']='finite' if q is not None else 'infinite_impossible_observed_error'
        out['macro_wrong_nll']=float(np.mean(logs)) if all(x is not None for x in logs) else None
        out['wrong_brier']=float(np.average(bs,weights=s[tested]));out['macro_wrong_brier']=float(np.mean(bs))
        diff=c-p*s[:,None];np.fill_diagonal(diff,-np.inf)
        order=np.argsort(-diff,axis=None,kind='stable')[:min(10,n*(n-1))]
        out['underpredicted_pairs']=[dict(target=labels[i],rival=labels[j],observed=int(c[i,j]),expected=float(p[i,j]*s[i]),gap=float(diff[i,j])) for i,j in (np.unravel_index(k,c.shape) for k in order)]
    return out


def full_score(counts,p,correct=None):
    c,k=validate(counts,correct);c=c.sum(0);p=probcheck(p,c.shape);n=len(c);s=c.sum(1);i=np.arange(n)
    pc=p[i,k];cc=c[i,k];w=s-cc;binary=np.column_stack((cc,w));b=np.column_stack((pc,1-pc))
    f=logscore(c,p);g=logscore(binary,b);q=p.copy();q[i,k]=0;cw=c.copy();cw[i,k]=0
    r=None
    if w.sum() and np.all(q.sum(1)[w>0]>0):
        q[w>0]/=q.sum(1)[w>0,None];r=logscore(cw,q)
    if f is not None and g is not None and r is not None:
        require(abs(f-g-r*w.sum()/s.sum())<1e-11,'log loss chain rule')
    return dict(trials=int(s.sum()),correct=int(cc.sum()),accuracy=float(cc.sum()/s.sum()),predicted_accuracy=float((pc*s).sum()/s.sum()),full_nll=f,correct_event_nll=g,correct_event_brier=float((cc*(1-pc)**2+w*pc**2).sum()/s.sum()),conditional_all_wrong_nll=r,wrong=int(w.sum()),correct_rate_by_target=[dict(target=int(j),trials=int(s[j]),observed=float(cc[j]/s[j]) if s[j] else None,predicted=float(pc[j])) for j in i],full_nll_status='finite' if f is not None else 'infinite_impossible_observation')


def paired_bootstrap(counts,cost,reference,p=None,pref=None,draws=2000,seed=15601):
    w=wrong(counts);n=len(w);s=w.sum((1,2));ix=np.random.default_rng(seed).integers(n,size=(draws,n));den=s[ix].sum(1);valid=den>0;ix=ix[valid];den=den[valid]
    if not len(ix):return {'status':'untested_no_errors'}
    d=np.einsum('aij,kij->ak',w,rankings(cost)-rankings(reference));v=d[ix].sum(1)/den[:,None]
    res=dict(valid_draws=len(ix),unit='reader',paired_rank_capture_gain_quantiles=np.quantile(v,[.025,.5,.975],axis=0).tolist())
    if p is not None and pref is not None:
        p=probcheck(p,w.shape[1:],np.eye(w.shape[1],dtype=bool));pref=probcheck(pref,w.shape[1:],np.eye(w.shape[1],dtype=bool));off=~np.eye(w.shape[1],dtype=bool)
        if np.all(p[off]>0) and np.all(pref[off]>0):
            d=w[:,off]@(np.log(p[off])-np.log(pref[off]));res['paired_nll_gain_quantiles']=np.quantile(d[ix].sum(1)/den,[.025,.5,.975]).tolist()
        else:res['paired_nll_gain_status']='undefined_infinite_loss_possible'
    return res


def response_bias(c):
    n=len(c);mask=np.eye(n,dtype=bool);w=np.asarray(c,dtype=float)+.5*(~mask);np.fill_diagonal(w,0);s=w.sum(1)
    def calc(z):
        a=np.broadcast_to(z,(n,n)).copy();a[mask]=-np.inf;lp=a-logsumexp(a,axis=1,keepdims=True);p=np.exp(lp)
        return -np.sum(w[~mask]*lp[~mask])+.5*z@z,(s[:,None]*p-w).sum(0)+z
    r=minimize(calc,np.zeros(n),jac=True,method='L-BFGS-B',options={'ftol':1e-11,'gtol':1e-7});require(r.success,'bias fit failed')
    a=np.broadcast_to(r.x,(n,n)).copy();a[mask]=-np.inf;return np.exp(a-logsumexp(a,axis=1,keepdims=True))


def top_observed(c,k=3):
    n=len(c);out=np.zeros_like(c,dtype=float)
    for i in range(n):
        a=c[i].copy();a[i]=0;v=a[a>0]
        if not len(v):continue
        if len(v)<=k:out[i]=a>0;continue
        q=np.sort(v)[-k];better=a>q;ties=a==q;out[i]=better+ties*((k-better.sum())/ties.sum())
    return out


def reference_splits(counts,models,splits=100,seed=15602):
    w=wrong(counts);n=w.shape[1];R=len(w);require(R>=4,'at least four readers for split reference')
    rng=np.random.default_rng(seed);mask=np.eye(n,dtype=bool);names=['empirical','response_bias',*models];rows={k:[] for k in names};tail={k:[] for k in names};cover=[]
    for _ in range(splits):
        a,b=np.array_split(rng.permutation(R),2)
        require(len(set(a)&set(b))==0,'split leakage')
        for train,test in ((a,b),(b,a)):
            tr=w[train].sum(0);te=w[test].sum(0);den=te.sum()
            if not den:continue
            empirical=tr+.5*(~mask);empirical=empirical/empirical.sum(1,keepdims=True);bias=response_bias(tr)
            models_now={'empirical':(-empirical,empirical),'response_bias':(-bias,bias),**models}
            selected=te*top_observed(tr);total=selected.sum();cover.append(float(total/den))
            for k,(cost,p) in models_now.items():
                r=rankings(cost);v=(r*te).sum((1,2))/den
                rows[k].append([*v,logscore(te,p) if p is not None else None])
                if total:tail[k].append((r*selected).sum((1,2))/total)
    def stats(x):
        x=np.asarray(x,dtype=float);return {'mean':x.mean(0).tolist(),'quantiles':np.quantile(x,[.025,.975],axis=0).tolist()} if len(x) else None
    out={}
    for k,x in rows.items():
        out[k]={'rank_capture':stats([q[:3] for q in x]),'wrong_nll':stats([q[3] for q in x]) if x and all(q[3] is not None for q in x) else None,'reference_tail_rank_capture':stats(tail[k])}
    return dict(valid_halves=len(cover),reference_tail_held_error_fraction=stats(cover),models=out)
