"""Non-perceptual algebraic fixtures; not glyphs, observer, or synthesis."""
import json
import numpy as np
from scipy.spatial.distance import pdist
from shapely.geometry import Polygon
from signed_region import Native
from joint_exchange import finite_trial,exchange


def toy(x):
    centered=x-x.mean(axis=0,keepdims=True)
    return -float(np.square(centered).sum()),-2*centered


def run():
    base=np.zeros((3,5,5))
    v,g=toy(base)
    assert v==0 and not g.any()
    dx=finite_trial(base,toy,112001)
    assert toy(base+dx)[0]<v and np.array_equal(dx,finite_trial(base,toy,112001)) and not base.any()
    native=Native(5,5)
    state=tuple(Polygon() for _ in range(3)); original=[x.wkb for x in state]
    calls=[]
    def score(gs):
        assert len(gs)==3
        d=pdist(np.stack([native.render(g).ravel() for g in gs]),metric='sqeuclidean')
        calls.append(len(d))
        return -float(d.min()),-float(d.mean())
    def guard(a,b):
        return all(g.is_valid and native.domain.covers(g) for g in b if not g.is_empty)
    before=score(state)
    after,merit=exchange(native,state,toy,score,guard,112001)
    again,other=exchange(native,state,toy,score,guard,112001)
    assert merit<before and merit[0]<before[0] and score(after)==merit and merit==other
    assert [g.wkb for g in after]==[g.wkb for g in again] and original==[g.wkb for g in state]
    assert all(n==3 for n in calls)
    assert not (-.1,-100.)<(-.2,-1.)
    rejected,rm=exchange(native,state,toy,score,lambda a,b:False,112001)
    assert [g.wkb for g in rejected]==original and rm==before
    return {'synthetic_only':True,'identities':3,'cells':[5,5],'zero_gradient':True,'proposal_before':v,'proposal_after':toy(base+dx)[0],'exact_merit_before':before,'exact_merit_after':merit,'repeat_wkb_exact':True,'guard_rejection':True,'all_pair_counts':sorted(set(calls)),'full_set_score_calls':len(calls),'lexicographic_regression_rejected':True}


if __name__=='__main__':
    report=run()
    print(json.dumps(report,indent=2))
