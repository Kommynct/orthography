"""Scoring metamorphic and statistical oracle tests (synthetic only)."""
import numpy as np
from phase156.metrics import *


def test():
    c=np.array([[[100,12,2,1],[1,100,14,3],[2,3,100,9],[11,1,2,100]]]*4)
    w=wrong(c).sum(0);p=w/w.sum(1,keepdims=True);n=len(w);u=uniform(n);s=score(c,-p,p)
    assert np.allclose(score(c,-u,u)['micro'],[.5,1/3,1])
    assert np.allclose(score(c,-u,u)['macro'],[.5,1/3,1])
    assert s['micro'][0]>score(c,p,u)['micro'][0]
    d=c.copy();d[:,np.arange(n),np.arange(n)]+=10**6
    assert score(d,-p,p)==s
    z=np.array([2,0,3,1]);t=score(c[:,z][:,:,z],-p[z][:,z],p[z][:,z]);assert np.allclose(t['micro'],s['micro']);assert np.isclose(t['wrong_nll'],s['wrong_nll'])
    diag=np.eye(n,dtype=int)[None]*100;assert score(diag,-p,p)['status']=='untested_no_errors'
    missing=c.copy();missing[:,2,:]=0;assert score(missing,-p,p)['target_rows_with_trials']==3 and 2 in score(missing,-p,p)['unobserved_error_targets']
    bad=p.copy();bad[0,1]=0;bad[0]/=bad[0].sum();assert score(c,-bad,bad)['wrong_nll_status']=='infinite_impossible_observed_error'
    assert score(c,-u,u)['wrong_nll']>s['wrong_nll'] and score(c,-u,u)['wrong_brier']>s['wrong_brier']
    over=p**8;over/=over.sum(1,keepdims=True);assert score(c,-over,over)['wrong_nll']>s['wrong_nll'] and score(c,-over,over)['wrong_brier']>s['wrong_brier']
    for cost,probs in [(np.full((n,n),np.nan),p),(-p,p[:3]),(-p,p*.5),(-p,np.eye(n))]:
        try:score(c,cost,probs)
        except ValueError:pass
        else:raise AssertionError('missing or invalid prediction admitted')
    balanced=np.zeros((4,4,4),int);balanced[:,0,1]=1000;balanced[:,1,2]=100;balanced[:,2,3]=100;balanced[:,3,0]=1
    pred=np.array([[0,.8,.1,.1],[.1,0,.8,.1],[.1,.1,0,.8],[.001,.9,.099,0]])
    b=score(balanced,-pred,pred);assert b['micro'][0]>.99 and b['macro'][0]==.75 and b['worst_target_rank']==0
    # Directional data cannot be symmetrized without penalty.
    sym=w+w.T;ps=sym/sym.sum(1,keepdims=True);assert score(c,-ps,ps)['wrong_nll']>s['wrong_nll']
    f=.2*p+.8*np.eye(n);a=full_score(c,f);assert abs(a['full_nll']-a['correct_event_nll']-a['conditional_all_wrong_nll']*a['wrong']/a['trials'])<1e-12
    # Full outcome with a separate abstention channel.
    full=np.column_stack((.9*f,np.full(n,.1)));cc=np.concatenate((c,np.ones((4,n,1),int)),axis=2);assert full_score(cc,full)['wrong']==int(w.sum()+16)
    assert np.allclose(conditional(f),p)
    assert paired_bootstrap(c,-p,-u,p,u)==paired_bootstrap(c,-p,-u,p,u)
    ref=reference_splits(c,{'oracle':(-p,p),'uniform':(-u,u)},splits=4);assert ref['valid_halves']==8 and ref['models']['oracle']['rank_capture']['mean'][0]>.5
    print('PASS: uniform/ties, diagonal invariance, permutation, empty and missing coverage, impossible outcomes, proper log/Brier, rare-target tail, directionality, full-response chain rule, abstention, reader bootstrap and split reference')

if __name__=='__main__':test()
