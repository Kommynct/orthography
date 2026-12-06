"""Intrinsic stroke-path similarity and cached joint geometric synthesis."""
import json
from functools import lru_cache
import numpy as np
from scipy.ndimage import label, gaussian_filter, distance_transform_edt
from scipy.spatial.distance import cdist
from scipy.sparse.csgraph import shortest_path
from skimage.morphology import skeletonize
import joint_network as N
import joint_regions as R
import joint as J
from joint import S,A,P,B,W
oldpoly=R.poly;oldshape=R.shape;oldraster=R.raster;oldfeat=N.features;olddist=N.distances

def key(g):return json.dumps(g,separators=(',',':'),sort_keys=True)
@lru_cache(maxsize=8192)
def poly_cache(s):return oldpoly(json.loads(s))
@lru_cache(maxsize=4096)
def shape_cache(s):return oldshape(json.loads(s))
@lru_cache(maxsize=2048)
def raster_cache(s):return oldraster(json.loads(s),A,2)
def raster(g,A=A,scale=2):return raster_cache(key(g)) if A==15. and scale==2 else oldraster(g,A,scale)
R.poly=lambda g:poly_cache(key(g));R.shape=lambda g:shape_cache(key(g));R.raster=raster;W.raster=raster;B.raster=raster;S.raster=raster

TRI=np.triu_indices(11,1)
def motif(a):
    lab,k=label(a>.4);mass=np.bincount(lab.ravel());mass[0]=0;core=S.normalized(a*(lab==mass.argmax()));mask=gaussian_filter(core,.55)>.39;sk=skeletonize(mask);yx=np.argwhere(sk)
    if len(yx)<2:return np.zeros(15),np.zeros(55),np.zeros(55)
    e=cdist(yx,yx);graph=np.where((e>0)&(e<1.43),e,0.);loc={tuple(p):i for i,p in enumerate(yx)}
    # A diagonal alongside an orthogonal connection is not an extra branch.
    for i,j in zip(*np.where((graph>1.1)&(graph<1.5))):
        p,q=yx[i],yx[j]
        if (p[0],q[1]) in loc or (q[0],p[1]) in loc:graph[i,j]=0
    deg=(graph>0).sum(1);ends=np.count_nonzero(deg==1);jn=np.zeros_like(sk);jn[tuple(yx[deg>2].T)]=True;junctions=label(jn,np.ones((3,3),int))[1];holes=label(~mask)[1]-1
    d,pred=shortest_path(graph,directed=False,return_predecessors=True);df=np.where(np.isfinite(d),d,0);i,j=np.unravel_index(np.argmax(df),df.shape);diam=df[i,j];length=graph.sum()/2
    path=[j]
    while path[-1]!=i and len(path)<=len(yx):
        k=int(pred[i,path[-1]])
        if k<0:break
        path.append(k)
    points=yx[path];t=np.r_[0,np.cumsum(np.linalg.norm(np.diff(points,axis=0),axis=1))];u=np.linspace(0,t[-1],11)
    coords=np.stack([np.interp(u,t,points[:,k]) for k in range(2)],1);chord=cdist(coords,coords)/max(t[-1],1);sig=chord[TRI];rev=chord[::-1,::-1][TRI]
    width=distance_transform_edt(mask)[sk];extent=max(np.ptp(yx,axis=0).max(),1);tri=np.triu_indices(len(yx),1);ee=e[tri]/extent;gg=df[tri]/max(diam,1);ratio=e[tri]/np.maximum(df[tri],1)
    ev=np.linalg.eigvalsh(np.cov(yx.T));covratio=ev[0]/max(ev[-1],1e-6)
    stats=np.array([np.tanh(ends/3),np.tanh(junctions/2),np.tanh(max(holes,0)),min(length/extent,4)/4,diam/max(length,1),covratio,mask.sum()/max(np.ptp(yx,axis=0).prod(),1)/4,width.mean()/8,width.std()/5,*np.quantile(ee,[.25,.5,.75]),*np.quantile(ratio,[.25,.5,.75])]);return stats,sig,rev

def features(a):return (*oldfeat(a),*motif(a))

def distances(f):
    d,cross,ink=olddist([x[:-3] for x in f]);stats,p,rev=map(np.stack,zip(*[x[-3:] for x in f]));weights=np.array([1.4,1.4,1.1,1.2,.8,.8,.65,.65,.55,.8,.8,.8,.7,.7,.7]);s=cdist(stats*weights,stats*weights,'sqeuclidean');path=np.minimum(cdist(p,p,'sqeuclidean'),cdist(p,rev,'sqeuclidean'))/55;path=np.minimum(path,path.T);rel=1-np.exp(-2.5*s-42*path)
    d=np.minimum(d,.42*d+.58*(.10+.65*rel));return d,cross,ink
J.features=features;J.distances=distances;J.WORST=.26;J.VIS_WEIGHT=.10;J.VIS_TARGET=83.;J.OPTIONS=1
if __name__=='__main__':J.main()
