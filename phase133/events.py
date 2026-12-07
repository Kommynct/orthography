"""Phase133 engineering structural event observer; not a human recognition model."""
from functools import lru_cache
from pathlib import Path
import sys
import numpy as np
import shapely as S
from shapely.geometry import Polygon
from shapely.affinity import affine_transform
from scipy.ndimage import gaussian_filter1d
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'phase132'))
from invariant import Equivalent


def moments(g):
    """Exact area moments by Green's theorem, holes carry negative orientation."""
    v=np.zeros(6)
    for p in S.get_parts(S.orient_polygons(g)):
        if p.is_empty:continue
        for ring in (p.exterior,*p.interiors):
            q=np.asarray(ring.coords);x,y=q[:-1].T;u,w=q[1:].T
            a=x*w-y*u
            v+=np.array([a.sum()/2,((x+u)*a).sum()/6,((y+w)*a).sum()/6,((x*x+x*u+u*u)*a).sum()/12,((2*x*y+x*w+u*y+2*u*w)*a).sum()/24,((y*y+y*w+w*w)*a).sum()/12])
    A=v[0];assert A>0 and np.isclose(A,g.area,rtol=1e-8,atol=1e-10)
    mu=v[1:3]/A;cov=np.array([[v[3],v[4]],[v[4],v[5]]])/A-np.outer(mu,mu)
    return A,mu,cov


def whiten(g):
    if g.is_empty:return g
    _,mu,cov=moments(g);e,U=np.linalg.eigh(cov)
    if e.min()<=1e-10:raise ValueError('degenerate area covariance')
    T=(U*(1/np.sqrt(e)))@U.T;t=-T@mu
    q=affine_transform(g,[*T.ravel(),*t])
    _,m,c=moments(q)
    assert np.max(abs(m))<1e-7 and np.max(abs(c-np.eye(2)))<1e-7
    return q


def complex_of(g):
    if g.is_empty:return np.zeros((0,2)),np.zeros((0,2),int),np.zeros((0,3),int)
    triangles=S.get_parts(S.constrained_delaunay_triangles(g))
    assert len(triangles)>0 and np.isclose(S.area(triangles).sum(),g.area,rtol=1e-8,atol=1e-10)
    vs=np.stack([np.asarray(p.exterior.coords)[:3] for p in triangles])
    v,inv=np.unique(vs.reshape(-1,2),axis=0,return_inverse=True);t=inv.reshape(-1,3)
    e=np.unique(np.sort(np.concatenate([t[:,[0,1]],t[:,[1,2]],t[:,[2,0]]]),axis=1),axis=0)
    expected=sum(1-len(p.interiors) for p in S.get_parts(g))
    assert len(v)-len(e)+len(t)==expected
    return v,e,t


def euler(g,directions,thresholds):
    """Exact lower-star Euler curve away from critical levels."""
    v,e,t=complex_of(g);p=v@directions.T;n=len(directions);m=len(thresholds)
    vals=(p,p[e].max(1),p[t].max(1));out=np.zeros((n,m),dtype=np.int32)
    for arr,sign in zip(vals,(1,-1,1)):
        k=np.searchsorted(thresholds,arr,side='left');idx=k+np.arange(n)[None,:]*(m+1)
        out+=sign*np.bincount(idx.ravel(),minlength=n*(m+1)).reshape(n,m+1)[:,:m].cumsum(1)
    return out


class EventObserver:
    def __init__(self,angles=24,bins=64,offsets=(0.,-.16,.16),extent=5.):
        assert angles%4==0 and offsets[0]==0
        self.angles=angles;self.offsets=offsets;self.th=np.linspace(-extent,extent,bins)
        theta=np.arange(angles)*2*np.pi/angles;self.directions=np.stack((np.cos(theta),np.sin(theta)),1)
        self.cache={};self.pairs={};self.own={};self.eq=Equivalent()
    def descriptor(self,g):
        k=S.to_wkb(g)
        if k not in self.cache:
            z=whiten(g);a=[]
            for r in self.offsets:
                h=z.buffer(r,quad_segs=12) if r else z
                # Simplification is only numerical acceleration of the event profile.
                h=whiten(h) if r and not h.is_empty else h
                h=h.simplify(.008,preserve_topology=True)
                a.append(gaussian_filter1d(euler(h,self.directions,self.th).astype(float),.7,axis=-1,mode='nearest').astype(np.float32))
            a=np.stack(a);rev=(-np.arange(self.angles))%self.angles
            b=a[0];variants=np.stack([np.roll(z,j,axis=0) for z in (b,b[rev]) for j in range(self.angles)])
            self.cache[k]=(z,a,variants)
            self.own[k]=self.distance(a,variants)
        return k,self.cache[k]
    @staticmethod
    def distance(a,variants):
        # Bound each sample discrepancy; no raw reward proportional to Betti count.
        return np.minimum(abs(a[:,None]-variants[None]),1.).mean((2,3)).min(1)
    def pair(self,g,h):
        k,(z,a,av)=self.descriptor(g);l,(w,b,bv)=self.descriptor(h)
        if (k,l) not in self.pairs:
            d=self.distance(a,bv);self.pairs[k,l]=(float(d[0]),float(np.min(d-self.own[k])))
        return self.pairs[k,l]
    def matrix(self,gs):
        n=len(gs);m=np.full((2,n,n),np.inf)
        for i in range(n):
            for j in range(n):
                if i!=j:m[:,i,j]=self.pair(gs[i],gs[j])
        return m
    def affine_overlap(self,gs):
        return self.eq.matrix([self.descriptor(g)[1][0] for g in gs])
