"""Independent native loop and attachment families, not synthesis seeds."""
import numpy as np
import shapely as S
from shapely import affinity as A


def families(seed,n=12):
    rng=np.random.default_rng(seed)
    for i in range(n):
        t=np.arange(9)*2*np.pi/9;r=rng.uniform(6.,8.,len(t));p=np.column_stack((r*np.cos(t),r*np.sin(t)*rng.uniform(.7,1.05)));p=np.vstack((p,p[0]));q=p[:-1]+rng.uniform(-.12,.12,p[:-1].shape);q=np.vstack((q,q[0]));w=float(rng.uniform(.6,.9))
        a=S.LineString(p).buffer(w,quad_segs=16)
        near=S.LineString(q).buffer(w*rng.uniform(1.25,1.5),quad_segs=16)
        k=int(rng.integers(0,len(p)-1));direction=p[k]/np.linalg.norm(p[k]);branch=S.LineString([p[k],p[k]+direction*rng.uniform(6,8)]).buffer(w,quad_segs=16)
        attached=a.union(branch)
        extra=A.translate(a,24,0)
        # Bridge joins the actual ring at its extreme left vertex.
        bridge=S.LineString([p[np.argmax(p[:,0])],p[np.argmin(p[:,0])]+[24,0]]).buffer(w,quad_segs=16)
        double=a.union(extra).union(bridge)
        # Different gross loop geometry with similar local curvature.
        z=p.copy();z[:,0]*=rng.uniform(1.9,2.5);z[:,1]*=rng.uniform(.55,.7);distinct=S.LineString(z).buffer(w,quad_segs=16)
        dot=S.Point(-12,-10).buffer(w*1.2,quad_segs=16);detached=a.union(dot)
        angle=float(rng.uniform(-np.pi,np.pi));s=float(rng.uniform(.8,1.3));f=int(rng.choice([-1,1]));c,d=np.cos(angle)*s,np.sin(angle)*s;m=[c,-f*d,d,f*c,*rng.uniform(-5,5,2)]
        yield {'id':f'{seed}-{i:02d}','a':a,'near':A.affine_transform(near,m),'attached':A.affine_transform(attached,m),'double':A.affine_transform(double,m),'distinct':A.affine_transform(distinct,m),'detached':A.affine_transform(detached,m),'exact':A.affine_transform(a,m),'transform':m,'p':p,'q':q}
