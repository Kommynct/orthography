import numpy as np
from phase156.trials import score_trials, pattern_distribution, sequence_score

def test():
    p=np.array([[.6,.3,.1,0],[.1,.5,.1,.3],[.4,.6,0,0],[.1,.2,.6,.1]])
    c=np.array([0,1,0,2]);r=np.array([1,3,1,2]);legal=np.array([[1,1,1,0],[1,1,1,1],[1,1,0,0],[1,1,1,1]],bool);ident=np.broadcast_to(np.array([1,1,1,0],bool),(4,4)).copy();reader=np.array([0,0,1,1]);target=c.copy()
    v=score_trials(c,r,p,legal,ident,reader,target);assert v['event_observed']==[1,2,1] and v['informative_wrong_identity_count']==1 and v['unrankable_wrong_identity_count']==1 and v['rank']==1
    try:score_trials(c,r,p,np.ones_like(legal,dtype=float),ident,reader,target)
    except ValueError:pass
    else:raise AssertionError('mask not verified')
    q=p.copy();q[0,1]=0;q[0,0]+=.3;assert score_trials(c,r,q,legal,ident,reader,target)['full_nll_status']=='infinite_impossible_observed_response'
    assert np.isclose(pattern_distribution([.1,.3,.4]).sum(),1)
    labs=[(0,0),(0,1),(1,0),(1,1)];rsp=labs+ [('unknown',)];x=np.array([[[10,1,1,4,1],[1,10,4,1,1],[1,4,10,1,1],[4,1,1,10,1]]]);p=x[0]/x[0].sum(1,keepdims=True);q=sequence_score(x,p,labs,rsp,[(0,1),(0,1)]);assert q['error_count_observed']==[40,8,16,4] and np.allclose(q['error_count_observed'],q['error_count_predicted'])
    print('PASS: variable choices, explicit abstention, impossible predictions, degenerate choices, joint error counts and chain rule')
if __name__=='__main__':test()
