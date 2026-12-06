"""Source-disjoint centered-core controls; never synthesis seeds."""
import numpy as np
import shapely as S
from shapely import affinity as A


def families(seed,n=24):
    rng=np.random.default_rng(seed)
    for k in range(n):
        w=float(rng.uniform(.8,1.2));points=np.array([[4,7],[10,10],[6,16],[12,22]],float)+rng.uniform(-.8,.8,(4,2));base=S.LineString(points).buffer(w,quad_segs=8)
        # A disconnected distinguishing satellite deliberately breaks the
        # full-shape transform; the core is an exact similarity copy.
        t=float(rng.uniform(.65,.85));core=A.translate(A.scale(base,t,t,origin=(8,14)),float(rng.uniform(-1,1)),float(rng.uniform(-1,1)));dot=S.Point(16,7).buffer(float(rng.uniform(.7,1.25)),quad_segs=8);weak=core.union(dot)
        # Different main shape with same satellite; shared detail should not
        # make the full template lose to the other core.
        radius=float(rng.uniform(3.7,4.8));ring=S.Point(8,14).buffer(radius+w,quad_segs=20).difference(S.Point(8,14).buffer(radius-w,quad_segs=20));strong=ring.union(dot)
        yield {'id':f'{seed}-{k:02d}','base':base,'weak':weak,'strong':strong,'core':core,'dot':dot}
