"""Shared medial structure with coherent alignment and unmatched mass.
Experimental, not a human-calibrated observer."""
import sys
from pathlib import Path
import numpy as np
from scipy.ndimage import gaussian_filter,binary_fill_holes
from scipy.spatial.distance import cdist
from scipy.optimize import linear_sum_assignment
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'phase97'))
from latent import graph
CHANNELS=('common_medial','common_cycle','cycle_dominance')
SCALES=(0.,.6,1.2)
def core(g):
    adj=g>0;degree=adj.sum(1);alive=np.ones(len(g),bool)
    while True:
        drop=alive&(degree<2)
        if not drop.any():return alive
        degree-=adj[:,drop].sum(1);alive[drop]=False

def cloud(p,g):
    i,j=np.where(np.triu(g,1)>0)
    if not len(i):return None
    return (p[i]+p[j])/2,g[i,j]

def sample(p,w,n=24):
    if len(p)<=n:return p,w/w.sum()
    idx=[int(np.argmax(w*np.sum((p-np.average(p,axis=0,weights=w))**2,axis=1)))];d=cdist(p,p[idx])[:,0]**2
    for _ in range(n-1):
        i=int(np.argmax(d));idx.append(i);d=np.minimum(d,cdist(p,p[i:i+1])[:,0]**2)
    q=p[idx];a=cdist(p,q).argmin(1);mass=np.bincount(a,weights=w,minlength=n);return q,mass/mass.sum()

def normalize(p,w):
    p=p-np.average(p,axis=0,weights=w);r=np.sqrt(np.sum(w*np.sum(p*p,axis=1)));return p/max(r,1e-8),r
ANGLES=np.arange(16)*np.pi/8
ROT=np.array([[[np.cos(t),-np.sin(t)],[np.sin(t),np.cos(t)]] for t in ANGLES])
def describe(a):
    out=[]
    for s in SCALES:
        z=gaussian_filter(np.pad(a,8),2*s);m=z>.5;p,g,_=graph(m);c=cloud(p,g)
        if c is None:out.append(None);continue
        q,w=sample(*c);q,r=normalize(q,w);keep=core(g);sub=cloud(p[keep],g[np.ix_(keep,keep)]);cy=None
        if sub is not None and (binary_fill_holes(m)&~m).sum()>=4:
            x,v=sample(*sub);x,cr=normalize(x,v);cy=(x,v,float(sub[1].sum()/c[1].sum()),cr/max(r,1e-8))
        out.append((q,w,cy))
    return out

def correspondence(a,b):
    p,w=a;q,v=b
    variants=np.concatenate((q[None]@ROT,(q*np.array([-1,1]))[None]@ROT))
    d=np.sum((p[None,:,None,:]-variants[:,None,:,:])**2,axis=-1)
    k=np.exp(-d/(2*.24**2));proxy=.5*((k.max(1)*v).sum(1)+(k.max(2)*w).sum(1));best=0.
    for ix in np.argsort(proxy)[-3:]:
        x=k[ix];ii,jj=linear_sum_assignment(-x*np.minimum(w[:,None],v[None,:]));assigned=(x[ii,jj]*np.minimum(w[ii],v[jj])).sum()
        best=max(best,float(.7*proxy[ix]+.3*assigned))
    return best

def pair(a,b):
    vals=[[],[],[]]
    for x,y in zip(a,b):
        if x is None or y is None:continue
        vals[0].append(correspondence(x[:2],y[:2]))
        if x[2] is not None and y[2] is not None:
            p,w,m,r=x[2];q,v,n,s=y[2];dominance=np.sqrt(m*n);extent=min(r,s,1.)
            vals[1].append(correspondence((p,w),(q,v))*dominance)
            vals[2].append(dominance*extent)
    return np.array([max(v) if v else 0. for v in vals]),np.array([bool(v) for v in vals])
