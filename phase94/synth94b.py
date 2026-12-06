"""Counter correspondence and richer direct region construction. Fresh joint search."""
import argparse,sys,copy
import numpy as np
from scipy.ndimage import label,gaussian_filter
from scipy.spatial import distance,ConvexHull,Delaunay
from skimage.measure import find_contours
from skimage.morphology import skeletonize
from shapely.geometry import Polygon
from shapely.ops import unary_union
import synth94 as Q
S=Q.S
base_shape=Q.shape;base_fresh=Q.fresh;base_rewrite=Q.rewrite;base_features=Q.features;base_matrices=Q.matrices
Q.FLOORS=np.array([.080,.105,.055,.080,.028,.065],np.float32)
Q.CHANNELS+=['counter chord','thin skeleton silhouette']
T=np.triu_indices(16,1)

def face_poly(p,roundness):
    if roundness<=.01:return Polygon(p)
    out=[];t=np.linspace(0,1,13)[:,None]
    for i,q in enumerate(p):
        a=q+roundness*(p[i-1]-q);b=q+roundness*(p[(i+1)%len(p)]-q);out.extend((1-t)**2*a+2*t*(1-t)*q+t*t*b)
    return Polygon(out)

def shape(g):
    z=base_shape(dict(g,faces=[]));out=[z] if z is not None else []
    p=np.array(g['p'])
    for f in g['faces']:
        if 'smooth' not in f:
            z=base_shape(dict(g,e=[],faces=[f]))
            if z is None:return None
        else:
            z=face_poly(p[f['ids']],f['smooth']);
            if not z.is_valid or z.is_empty:return None
            if f['wall']:
                inner=z.buffer(-f['wall']);
                if len(Q.parts(inner))!=1:return None
                z=z.difference(inner)
        out.append(z)
    if not out:return None
    z=unary_union(out);return z if z.is_valid and Q.parts(z) else None

def fresh(r):
    g=base_fresh(r)
    if g is None:return None
    p=np.array(g['p']);n=len(p)
    if n>=3 and r.random()<.48:
        # A simple cyclic ordering can be concave; smoothness is continuous.
        ids=np.argsort(np.arctan2(*(p-p.mean(0))[:,::-1].T)).tolist()
        g['faces']=[{'ids':ids,'round':0.,'smooth':float(r.choice([0.,r.uniform(.12,.50),r.uniform(.32,.50)])),'wall':float(r.uniform(1.1,2.6)) if r.random()<.64 else 0.}]
        if r.random()<.35:g['e']=[]
        if n>=5 and r.random()<.36:
            # Two cycles sharing a vertex/edge or region. No fixed glyph shapes.
            k=int(r.integers(2,n-1));a=ids[:k+1];b=ids[k:]+ids[:1];g['faces']=[dict(g['faces'][0],ids=q) for q in (a,b) if len(q)>=3]
    elif n>=3 and r.random()<.33:
        # Generate attached paths from graph vertices with correlated axes.
        es=Q.planar(p);g['e']=[]
        for e in es:
            if r.random()<.48:g['e'].append(list(e))
        if not g['e']:g['e']=[list(es[0])]
        g['round']=float(r.uniform(.18,.49))
    return g

def rewrite(g,r,rad,structural):
    if structural and r.random()<.25:return fresh(r)
    q=base_rewrite(g,r,rad,structural)
    if q is None:return None
    if q['faces'] and r.random()<.35:
        f=q['faces'][int(r.integers(len(q['faces'])))];f['smooth']=float(np.clip(f.get('smooth',0)+r.normal(0,.13*rad),0,.5))
    return q

def cycle(a):
    n=S.normalized(a);mask=gaussian_filter(n,.45)>.39;labs,k=label(~mask);mass=np.bincount(labs.ravel());mass[0]=0;mass[labs[0,0]]=0;holes=np.flatnonzero(mass);sig=np.zeros((32,len(T[0])),np.float32)
    if len(holes)!=1:return sig,False
    h=labs==holes[0];cs=find_contours(h.astype(float),.5)
    if not cs:return sig,False
    p=max(cs,key=len);t=np.r_[0,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))];u=np.arange(16)*t[-1]/16;v=np.stack([np.interp(u,t,p[:,j]) for j in range(2)],1);d=distance.cdist(v,v)/max(t[-1],1)
    for j in range(16):
        z=np.roll(np.roll(d,j,axis=0),j,axis=1);sig[j]=z[T];sig[j+16]=z[::-1,::-1][T]
    # A lone closed contour, not a graph with a substantial external branch.
    sk=skeletonize(mask);from scipy.ndimage import distance_transform_edt
    dist=distance_transform_edt(~h);ds=dist[sk];pure=bool(len(ds)>0 and np.quantile(ds,.9)<max(2.5,2.1*np.median(ds)))
    return sig,pure

def features(a):
    f=base_features(a);lab,_=label(a>.38);m=np.bincount(lab.ravel());m[0]=0;core=S.normalized(a*(lab==m.argmax()));sk=skeletonize(gaussian_filter(core,.45)>.39).astype(np.float32);rot=np.stack([S.transform(sk,t) for t in Q.ANGLES]+[S.transform(sk[:,::-1],t) for t in Q.ANGLES]);cy,pure=cycle(a);return (*f,cy,pure,S.feat(rot))

def matrices(f):
    dd,ctx,ink=base_matrices([x[:-3] for x in f]);cy,pure,sk=map(np.stack,zip(*[x[-3:] for x in f]));n=len(f);stat=np.stack([x[5] for x in f]);ids=np.flatnonzero(pure);dist=np.ones((n,n));k=len(ids);
    if k:
        v=cy[ids];u=np.sqrt(distance.cdist(v.reshape(-1,v.shape[-1]),v[:,0],'sqeuclidean')/v.shape[-1]).reshape(k,32,k).min(1);dist[np.ix_(ids,ids)]=np.minimum(u,u.T)
    d=(1-(sk.reshape(-1,sk.shape[-1])@sk[:,0].T).reshape(n,24,n)).min(1);d=np.maximum(0,np.minimum(d,d.T));thin=(stat[:,5]<.17)&((stat[:,0]>.12)|(stat[:,2]>0));d=np.where(thin[:,None]&thin[None,:]&(stat[:,2,None]==stat[None,:,2]),d,1.)
    return np.concatenate([dd,dist[None],d[None]]),ctx,ink
Q.shape=shape;Q.fresh=fresh;Q.rewrite=rewrite;Q.features=features;Q.matrices=matrices
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--seed',type=int,default=94002);p.add_argument('--rounds',type=int,default=85);p.add_argument('--export',type=Q.Path);a=p.parse_args();Q.export(a.export) if a.export else Q.main(a.seed,a.rounds)
