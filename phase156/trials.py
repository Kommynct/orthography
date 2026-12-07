"""Trial/sequence scoring with explicit legal response sets and omissions.

No invented probabilities for unobserved labels. The caller supplies known response
semantics and complete normalized predictions, not arbitrary distances.
"""
import numpy as np
from phase156.metrics import require, logscore


def response_events(correct, identity, legal):
    n,m=legal.shape;one=np.zeros((n,m),bool);one[np.arange(n),correct]=True
    return np.stack((one,legal&identity&~one,legal&~identity),axis=1)


def score_trials(correct,response,probability,legal,identity,reader,target_group):
    p=np.asarray(probability,dtype=float);c=np.asarray(correct);r=np.asarray(response);legal=np.asarray(legal);identity=np.asarray(identity)
    require(p.ndim==2 and len(p)>0,'trial response predictions required');n,m=p.shape
    require(c.shape==r.shape==(n,) and np.issubdtype(c.dtype,np.integer) and np.issubdtype(r.dtype,np.integer) and np.all((c>=0)&(c<m)&(r>=0)&(r<m)),'response codes')
    require(legal.shape==identity.shape==p.shape and legal.dtype==identity.dtype==bool,'explicit trial-specific masks')
    require(np.isfinite(p).all() and np.all(p>=0) and np.allclose(p.sum(1),1,atol=1e-12,rtol=0),'invalid prediction')
    require(np.all(p[~legal]==0),'probability on unavailable response')
    ix=np.arange(n);require(np.all(legal[ix,c]&identity[ix,c]&legal[ix,r]),'observed/correct response not allowed')
    reader=np.asarray(reader);target_group=np.asarray(target_group);require(reader.shape==target_group.shape==(n,), 'trial groups')
    for a in (reader,target_group):require(all(x is not None and str(x)!='' for x in a),'missing group')
    evt=response_events(c,identity,legal);pr=np.einsum('nkm,nm->nk',evt,p);y=np.argmax(evt[ix,:,r],axis=1)
    require(np.all(evt[ix,:,r].sum(1)==1) and np.allclose(pr.sum(1),1,atol=1e-12,rtol=0),'response partition')
    def loss(v):return None if np.any(v<=0) else float(-np.log(v).mean()) if len(v) else None
    lp=loss(p[ix,r]);ep=loss(pr[ix,y]);cr=np.full(n,np.nan);rank=np.full(n,np.nan);top=np.full((n,2),np.nan)
    conditional={}
    for event,label in [(1,'wrong_identity'),(2,'other_or_abstention')]:
        ii=np.flatnonzero(y==event);q=pr[ii,event];ok=q>0
        v=np.zeros(len(ii));v[ok]=p[ii[ok],r[ii[ok]]]/q[ok];cr[ii]=v
        conditional[label]={'n':len(ii),'nll':loss(v),'status':'untested' if not len(ii) else 'finite' if np.all(v>0) else 'infinite_impossible_observed_response'}
        if event==1:
            for i in ii:
                a=p[i,evt[i,1]];k=len(a)
                if k<2 or pr[i,1]==0:continue
                observed=p[i,r[i]];greater=(a>observed).sum();ties=(a==observed).sum();rank[i]=(k-greater-(ties+1)/2)/(k-1)
                for j,limit in enumerate((1,min(3,k))):top[i,j]=np.clip((limit-greater)/ties,0,1)
    if lp is not None and ep is not None:
        residual=sum(z['n']*(z['nll'] or 0) for z in conditional.values())/n
        require(abs(lp-ep-residual)<1e-11,'full/event/conditional chain rule')
    informative=np.isfinite(rank);groups=[]
    for g in np.unique(target_group):
        k=target_group==g;v=k&informative;groups.append({'target':str(g),'trials':int(k.sum()),'wrong_identity':int((k&(y==1)).sum()),'rank_informative_errors':int(v.sum()),'rank':float(rank[v].mean()) if v.any() else None})
    tested=[z['rank'] for z in groups if z['rank'] is not None]
    return dict(trials=n,readers=len(np.unique(reader)),full_nll=lp,full_nll_status='finite' if lp is not None else 'infinite_impossible_observed_response',event_nll=ep,event_observed=np.bincount(y,minlength=3).tolist(),event_predicted=pr.sum(0).tolist(),event_brier=float(np.mean(np.sum((pr-np.eye(3)[y])**2,axis=1))),conditional=conditional,informative_wrong_identity_count=int(informative.sum()),unrankable_wrong_identity_count=int(((y==1)&~informative).sum()),rank=float(rank[informative].mean()) if informative.any() else None,top_capture=top[informative].mean(0).tolist() if informative.any() else None,macro_target_rank=float(np.mean(tested)) if tested else None,worst_target_rank=float(min(tested)) if tested else None,target_rows=groups)


def pattern_distribution(marginals):
    """Independent Bernoulli wrong-slot pattern probability in binary index order."""
    p=np.asarray(marginals,dtype=float);n=len(p);require(n>=1 and np.all((p>=0)&(p<=1)),'marginals')
    b=((np.arange(1<<n)[:,None]>>np.arange(n))&1).astype(bool)
    return np.prod(np.where(b,p,1-p),axis=1)


def sequence_score(counts,p,target_labels,response_labels,position_alphabets):
    """Finite joint response distribution. Never multiply marginal scores implicitly.

    Labels are tuples of identity codes, or distinct sentinel tuples for omitted/other
    responses. Exact positions and ordered identities must be explicit. The caller
    chooses the complete legal joint outcome set (or includes an OTHER category).
    """
    from phase156.metrics import full_score, validate, probcheck
    target_labels=list(map(tuple,target_labels));response_labels=list(map(tuple,response_labels))
    require(len(set(target_labels))==len(target_labels) and len(set(response_labels))==len(response_labels),'duplicate sequence labels')
    require(all(x in response_labels for x in target_labels),'missing exact-response sequence')
    k=np.array([response_labels.index(x) for x in target_labels]);c,k=validate(counts,k);n,m=c.shape[1:];require((n,m)==(len(target_labels),len(response_labels)),'sequence labels and counts')
    p=probcheck(p,(n,m));tot=c.sum(0);v=tot.sum();out=full_score(c,p,k);N=len(target_labels[0]);require(all(len(t)==N for t in target_labels),'mixed lengths must be stratified')
    # Hamming error count is meaningful only for full positional responses of the same length.
    require(len(position_alphabets)==N and all(len(z)>0 for z in position_alphabets),'declared response alphabets per position')
    positional=lambda y:len(y)==N and all(z in a for z,a in zip(y,position_alphabets))
    require(all(positional(t) for t in target_labels),'target not in declared position alphabets')
    same=np.array([positional(y) for y in response_labels]);bins=np.zeros((n,m),int)
    for i,t in enumerate(target_labels):
        for j,y in enumerate(response_labels):bins[i,j]=sum(x!=z for x,z in zip(t,y)) if same[j] else N+1
    pred=p*tot.sum(1,keepdims=True);out['error_count_observed']=np.bincount(bins.ravel(),weights=tot.ravel(),minlength=N+2).tolist();out['error_count_predicted']=np.bincount(bins.ravel(),weights=pred.ravel(),minlength=N+2).tolist();out['error_count_labels']=[*map(str,range(N+1)),'nonpositional_or_other'];out['joint_support_size']=m
    return out
