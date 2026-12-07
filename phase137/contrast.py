"""Continuous contrast evidence; Phase137 diagnostic, not a human probability model."""
from pathlib import Path
import sys
import functools
import numpy as np
from scipy.ndimage import gaussian_filter
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'phase132'))
import observer as old
from observer import Contour,Canvas,correspondence,group_masks,FAMILIES,summarize

@functools.lru_cache(maxsize=32)
def grid(shape,scale,pad):
    y,x=np.indices(shape,dtype=np.int64)
    order=np.zeros(shape,dtype=np.int64)
    for k in range(max(shape).bit_length()):
        order|=((x>>k)&1)<<(2*k)
        order|=((y>>k)&1)<<(2*k+1)
    idx=np.argsort(order.ravel())
    p=np.stack((x,y),-1).reshape(-1,2)[idx].astype(float)
    return idx,(p+.5-pad)/scale

def edge_field(a,scale,sigma=.55):
    """All gradient samples contribute their physical area times edge strength."""
    pad=int(np.ceil(4*sigma*scale))+2
    im=gaussian_filter(np.pad(np.asarray(a,dtype=float),pad),sigma*scale,mode='constant')
    gy,gx=np.gradient(im,1/scale)
    mass=np.hypot(gx,gy)/scale**2
    return mass,pad

def anchors(p,m,n):
    """Integrate exact mass and first moment of each ordered equal-mass stratum."""
    c=np.r_[0,np.cumsum(m)]
    u=np.linspace(0,c[-1],n+1)
    cs=np.vstack((np.zeros(2),np.cumsum(p*m[:,None],axis=0)))
    mom=np.stack([np.interp(u,c,cs[:,i]) for i in range(2)],axis=1)
    return np.diff(mom,axis=0)/np.diff(u)[:,None]

def contour(a,scale=2,n=24,sigma=.55,relative=False):
    mass,pad=edge_field(a,scale,sigma)
    idx,p=grid(mass.shape,scale,pad)
    m=mass.ravel()[idx];keep=m>0;p=p[keep];m=m[keep]
    total=float(m.sum())
    if total==0:return Contour(np.zeros((n,60)),np.zeros(n),np.zeros((n,2)),0.)
    m/=total
    # Drop only numerical increments below floating-point cumulative precision;
    # full uncompressed mass still contributes to every relational histogram.
    q=anchors(p,m,n)
    if not np.all(np.isfinite(q)):raise ValueError('invalid spatial quadrature')
    d=p[None,:,:]-q[:,None,:]
    r=np.linalg.norm(d,axis=2)
    extent=old.H*.25 if not relative else float((r*m[None,:]).sum()/n)
    # Soft transitions around the original physical radial and angular bins.
    # A single contribution is split, never counted at full weight in each bin.
    bounds=np.array([.25,.5,1.,2.])*max(extent,1e-12)
    half=.12*max(extent,1e-12)
    cum=np.clip((r[:,:,None]-bounds[None,None,:])/(2*half)+.5,0.,1.)
    radial=np.diff(np.concatenate([np.ones((*r.shape,1)),cum,np.zeros((*r.shape,1))],2),axis=2)*-1
    # y,x angle convention matches the original observer.
    ang=(np.arctan2(d[:,:,1],d[:,:,0])+np.pi)*12/(2*np.pi)-.5
    ai=np.floor(ang).astype(int);f=ang-ai
    hist=np.empty((n,60))
    for i in range(n):
        k=np.arange(5)[None,:]*12
        v=radial[i]*m[:,None]
        h=np.bincount((k+ai[i,:,None]%12).ravel(),weights=(v*(1-f[i,:,None])).ravel(),minlength=60)
        h+=np.bincount((k+(ai[i,:,None]+1)%12).ravel(),weights=(v*f[i,:,None]).ravel(),minlength=60)
        hist[i]=h
    if not np.allclose(hist.sum(1),1,rtol=0,atol=2e-12):raise ValueError('relational mass not conserved')
    signal=1. if relative else total/(2*old.H)
    return Contour(hist,np.full(n,signal/n),q,signal)

def observe(g,c,n=24,full=True,transforms=True):
    """Reuse frozen variants and geometry; swap only extraction in this call."""
    # Build variants explicitly rather than modifying the frozen module's global.
    from scipy.ndimage import shift
    a=c.raster(g);s=c.scale
    def make(name,x,sigma=.55):return name,x,contour(x,s,n,sigma)
    variants=tuple(make(name,x,sigma) for name,x,sigma in (
        ('blur',a,.95),('shiftx',shift(a,(0,.65*s),order=1,mode='constant'),.55),
        ('shifty',shift(a,(.65*s,0),order=1,mode='constant'),.55),('contrast',a*.75,.55),
        ('erosion',c.raster(g.buffer(-.4)),.55),('dilation',c.raster(g.buffer(.4).intersection(c.domain)),.55)))
    groups=[]
    if full:
        for m in group_masks(g,c):
            groups.extend([make('half_group',np.clip(a-.5*m,0,1)),make('lost_group',np.clip(a-m,0,1)),make('shift_group',np.clip(a-m+shift(m,(0,1.1*s),order=1,mode='constant'),0,1))])
    tr=[]
    if transforms:
        k=max(a.shape);b=np.zeros((k,k));y=(k-a.shape[0])//2;x=(k-a.shape[1])//2;b[y:y+a.shape[0],x:x+a.shape[1]]=a
        for f in (False,True):
            for r in range(4):tr.append(contour(np.rot90(b[:,::-1] if f else b,r),s,n,relative=True))
    return old.Observed(a,contour(a,s,n),variants,tuple(groups),tuple(tr))

class SetObserver(old.SetObserver):
    def descriptor(self,g):
        key=old.S.to_wkb(g)
        if key not in self.cache:self.cache[key]=observe(g,self.c,self.n,self.groups,self.transforms)
        return key,self.cache[key]
