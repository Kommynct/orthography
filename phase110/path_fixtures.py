"""Frozen development families with known centerline relations, not glyph seeds."""
import numpy as np
import shapely as S
from shapely import affinity as A


def families(seed,n=16):
    rng=np.random.default_rng(seed)
    for i in range(n):
        # Long curved main path, irregular geometry and independently varied width.
        x=np.linspace(0,18,7)
        y=np.cumsum(rng.uniform(-2.,2.,len(x)));y+=rng.uniform(1.5,3.5)*np.sin(np.linspace(0,np.pi,len(x)))
        p=np.column_stack((x,y));q=p+rng.uniform(-.18,.18,p.shape)
        r=float(rng.uniform(.6,1.1));w=float(rng.uniform(1.35,1.7))*r
        a=S.LineString(p).buffer(r,quad_segs=16)
        near=S.LineString(q).buffer(w,quad_segs=16)
        # Same main path plus a large attached branch; need more than main-path match.
        k=int(rng.integers(2,5));branch=np.array([p[k],p[k]+[rng.uniform(-1.,1.),rng.uniform(6.,9.)]])
        attached=S.union(a,S.LineString(branch).buffer(r,quad_segs=16))
        # Preserve initial local segment, replace later trajectory by a pronounced V.
        v=p.copy();v[3:,1]+=np.array([5.,10.,5.,-1.])*rng.uniform(.9,1.2)
        distinct=S.LineString(v).buffer(r,quad_segs=16)
        # A closed return creates genuinely different topology, not just changed width.
        closed=S.LineString(np.vstack([p,[18,-9],[0,-9],p[0]])).buffer(r,quad_segs=16)
        angle=float(rng.uniform(-np.pi,np.pi));s=float(rng.uniform(.8,1.3));reflect=int(rng.choice([-1,1]));shift=rng.uniform(-5,5,2)
        c,d=np.cos(angle)*s,np.sin(angle)*s;matrix=[reflect*c,-d,reflect*d,c,*shift]
        def transform(z):return A.affine_transform(z,matrix)
        yield {'id':f'{seed}-{i:02d}','a':a,'near':transform(near),'attached':transform(attached),'distinct':transform(distinct),'closed':transform(closed),'centerline_a':p,'centerline_b':q,'transform':matrix,'widths':[r,w],'branch':branch}
