"""Continuous, mass-conserving boundary support plus capacity-limited matching.
A physical quadrature grid is not a shape or topology restriction. Unlike a
watershed partition, this support retains boundary evidence within one lobe.
"""
from functools import lru_cache
import numpy as np
from scipy.ndimage import gaussian_filter
from scipy.spatial.distance import cdist
from scipy.optimize import linprog
from scipy.sparse import coo_matrix
if __package__:
    from .observer import Parts
else:
    from observer import Parts

SPACING=(4.,8.)

def support(a,scale,height=24):
    a=np.pad(np.asarray(a,float),int(np.ceil(3*scale))+2);y,x=np.indices(a.shape);p=np.stack((x,y),-1)/scale;p-=(np.array(a.shape[::-1])-1)/2/scale
    u=gaussian_filter(a,.55*scale);gy,gx=np.gradient(u,1/scale);e=np.hypot(gx,gy)/scale**2/height
    # Preserve signed gradient direction and axial orientations; no contrast cutoff.
    live=e>0;p=p[live];v=e[live];ang=np.arctan2(gy[live],gx[live]);total=float(v.sum())
    f=np.column_stack([np.cos(ang),np.sin(ang),np.cos(2*ang),np.sin(2*ang),np.cos(4*ang),np.sin(4*ang)])
    levels=[]
    for stride in SPACING:
        if not len(v):break
        t=p/stride;i=np.floor(t).astype(int);q=t-i
        ids=np.concatenate([i+[dx,dy] for dx,dy in [(0,0),(1,0),(0,1),(1,1)]])
        _,j=np.unique(ids,axis=0,return_inverse=True);n=j.max()+1
        w=np.concatenate([v*(q[:,0] if dx else 1-q[:,0])*(q[:,1] if dy else 1-q[:,1]) for dx,dy in [(0,0),(1,0),(0,1),(1,1)]])
        xy=p/height;z=np.column_stack([xy,xy**2,xy[:,0]*xy[:,1],f]);m=np.bincount(j,weights=w,minlength=n)
        b=np.stack([np.bincount(j,weights=w*np.tile(z[:,k],4),minlength=n) for k in range(z.shape[1])],axis=1)
        keep=m>1e-12;m=m[keep];b=b[keep]/m[:,None];pos=b[:,:2];cov=b[:,2:4]-pos**2;local=np.column_stack([np.sqrt(np.maximum(cov,0))*4,(b[:,4]-pos[:,0]*pos[:,1])*16,b[:,5:]*.3]);assert abs(m.sum()-total)<1e-9
        d=pos[None,:,:]-pos[:,None,:];r=np.linalg.norm(d,axis=-1);a0=np.arctan2(d[:,:,1],d[:,:,0]);rad=np.exp(-.5*((r[:,:,None]-np.array([.12,.35,.7]))/.13)**2);an=np.exp(2*np.cos(a0[:,:,None]-np.arange(8)*np.pi/4));an/=an.sum(-1,keepdims=True)
        rel=np.einsum('ijr,ija,j,ij->ira',rad,an,m,~np.eye(len(m),dtype=bool)).reshape(len(m),-1)
        levels.append(Parts(m,pos,local,rel))
    return tuple(levels),total


def similarity(a,b,rel):
    d=cdist(a.pos,b.pos,'sqeuclidean')*24+cdist(a.local,b.local,'sqeuclidean')*3
    if rel:d+=cdist(a.relation,b.relation,'sqeuclidean')*2
    return np.exp(-d)

@lru_cache(maxsize=256)
def constraints(n,m):
    j=np.arange(n*m);return coo_matrix((np.ones(2*n*m),(np.r_[j//m,n+j%m],np.tile(j,2))),shape=(n+m,n*m)).tocsr()


def transport(a,b,rel=False):
    # An optional flow may leave either mass unmatched. Maximize credit under
    # both marginal capacities: one region can divide its mass, not duplicate it.
    s=similarity(a,b,rel);n,m=s.shape;cap=np.r_[a.mass,b.mass]
    r=linprog(-s.ravel(),A_ub=constraints(n,m),b_ub=cap,bounds=(0,None),method='highs',options={'primal_feasibility_tolerance':1e-9,'dual_feasibility_tolerance':1e-9})
    if not r.success:raise ValueError(r.message)
    return max(0.,float(cap.sum()+2*r.fun))


def boundary_distance(a,b):
    A,ma=a;B,mb=b
    if not A or not B:return np.array([abs(ma-mb)]*2)
    return np.mean([[transport(u,v),transport(u,v,True)] for u,v in zip(A,B)],axis=0)
