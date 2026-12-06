"""Approximate common-cause path evidence, not a fitted Bayesian model."""
import numpy as np
from scipy.ndimage import gaussian_filter,zoom
from scipy.spatial.distance import cdist
from scipy.sparse.csgraph import shortest_path
from skimage.morphology import skeletonize
from skimage.measure import approximate_polygon
TRI=np.triu_indices(11,1)
def normal(a,size=44):
    y,x=np.where(a>.35)
    if not len(x):return np.zeros((size,size),np.float32)
    b=a[y.min():y.max()+1,x.min():x.max()+1];z=zoom(b,(size-6)/max(b.shape),order=1)
    o=np.zeros((size,size),np.float32);i,j=(size-np.array(z.shape))//2;o[i:i+z.shape[0],j:j+z.shape[1]]=z
    return o

def graph(mask):
    p=np.argwhere(skeletonize(mask));n=len(p)
    if n<2:return p,np.zeros((n,n)),np.zeros(n,int)
    d=cdist(p,p);g=np.where((d>0)&(d<1.43),d,0);loc={tuple(q) for q in p}
    for i,j in zip(*np.where(g>1.1)):
        a,b=p[i],p[j]
        if (a[0],b[1]) in loc or (b[0],a[1]) in loc:g[i,j]=0
    return p,g,(g>0).sum(1)

def path_features(mask):
    p,g,deg=graph(mask);n=len(p);total=g.sum()/2
    if n<3 or total<1:return np.empty((0,55),np.float32),np.empty(0,np.float32)
    ds,prev=shortest_path(g,directed=False,return_predecessors=True)
    ids=np.unique(np.r_[np.flatnonzero(deg!=2),np.arange(0,n,max(1,n//13))]);v=[];w=[]
    for i in ids:
        for j in ids[ids>i]:
            length=ds[i,j]
            if not np.isfinite(length) or length<max(5.,.20*total):continue
            seq=[int(j)]
            while seq[-1]!=i:
                k=int(prev[i,seq[-1]])
                if k<0 or len(seq)>n:break
                seq.append(k)
            if seq[-1]!=i:continue
            q=approximate_polygon(p[seq],1.0);t=np.r_[0,np.cumsum(np.linalg.norm(np.diff(q,axis=0),axis=1))]
            if t[-1]<1:continue
            z=np.stack([np.interp(np.linspace(0,t[-1],11),t,q[:,k]) for k in range(2)],1);d=cdist(z,z)/t[-1]
            v.extend([d[TRI],d[::-1,::-1][TRI]]);w.extend([length/total]*2)
    return np.asarray(v,np.float32).reshape(-1,55),np.asarray(w,np.float32)

def describe(a):
    b=normal(a);return [path_features(gaussian_filter(b,s)>.42) for s in (.45,1.15)]

def pair(a,b):
    scores=[]
    for (p,w),(q,v) in zip(a,b):
        if not len(p) or not len(q):continue
        d=cdist(p,q,'euclidean')/np.sqrt(p.shape[1]);mass=np.sqrt(w[:,None]*v[None,:]);coverage=np.minimum(w[:,None],v[None,:]);k=np.exp(-.5*(d/.035)**2)
        scores.append([float((k*mass).max()),float((k*coverage).max()),float((k*mass**.5).max())])
    if not scores:return np.full(3,np.nan)
    return 1-np.mean(scores,axis=0)
CHANNELS=['shared_path_mass','shared_min_path_mass','shared_partial_path']
def matrices(f):
    n=len(f);out=np.zeros((3,n,n))
    for i in range(n):
        for j in range(i):out[:,i,j]=out[:,j,i]=pair(f[i],f[j])
    return out
