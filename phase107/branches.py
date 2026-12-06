"""Coherent three-arm correspondence; separate shape and support evidence."""
import sys,itertools
from pathlib import Path
import numpy as np
from scipy.spatial.distance import cdist
from scipy.sparse.csgraph import shortest_path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'phase106'))
from native_graph import graph
PERMS=np.asarray(list(itertools.permutations(range(3))))
INDEX=np.concatenate([np.zeros((6,1),int),(1+3*PERMS[:,:,None]+np.arange(3)).reshape(6,9)],axis=1)
TRI=np.triu_indices(10,1)

def describe(shape,spacing=.3):
    pts,g,info=graph(shape,spacing);n=len(pts);deg=np.diff(g.indptr)
    roots=np.flatnonzero(deg>=3);targets=np.flatnonzero(deg!=2)
    if not len(roots):return {'signature':np.empty((0,6,45)),'mass':np.empty(0),'witness':[],'graph':info}
    chosen=targets.tolist();nearest=cdist(pts,pts[chosen]).min(1)
    for _ in range(max(0,min(n,24)-len(chosen))):
        i=int(nearest.argmax());chosen.append(i);nearest=np.minimum(nearest,np.linalg.norm(pts-pts[i],axis=1))
    d,p=shortest_path(g,directed=False,indices=roots,return_predecessors=True)
    sig=[];mass=[];witness=[]
    for row,r in enumerate(roots):
        groups={}
        for j in chosen:
            L=d[row,j]
            if not np.isfinite(L) or L<=spacing:continue
            ids=[int(j)]
            while ids[-1]!=r:
                k=int(p[row,ids[-1]])
                if k<0 or len(ids)>n:raise ValueError('invalid shortest path')
                ids.append(k)
            ids=ids[::-1];coords=pts[ids];t=np.r_[0,np.cumsum(np.linalg.norm(np.diff(coords,axis=0),axis=1))]
            sample=np.stack([np.interp(np.array([1/3,2/3,1])*L,t,coords[:,k]) for k in range(2)],1)
            groups.setdefault(ids[1],[]).append((float(L),sample,ids))
        for k,v in groups.items():
            v.sort(key=lambda x:x[0]);groups[k]=[v[i] for i in np.unique(np.rint(np.linspace(0,len(v)-1,min(4,len(v)))).astype(int))]
        for k in itertools.combinations(groups,3):
            for arms in itertools.product(*(groups[i] for i in k)):
                length=sum(a[0] for a in arms)
                if length<=0:continue
                if any(set(a[2][1:])&set(b[2][1:]) for a,b in itertools.combinations(arms,2)):raise ValueError('arms overlap')
                coords=np.vstack([pts[r],*[a[1] for a in arms]]);dd=cdist(coords,coords)/length
                sig.append(dd[INDEX[:,:,None],INDEX[:,None,:]][:,TRI[0],TRI[1]])
                mass.append(min(1.,length/info['total_length']));witness.append([int(r),[a[2][-1] for a in arms], [a[0] for a in arms]])
    return {'signature':np.asarray(sig).reshape(-1,6,45),'mass':np.asarray(mass),'witness':witness,'graph':info}

def compare(a,b):
    if not len(a['mass']) or not len(b['mass']):return (None,None,None)
    best=-1.;bestshape=-1.;ids=None
    # Blocked exact search over sampled witnesses, with one arm permutation.
    B=b['signature'].reshape(-1,45)
    for start in range(0,len(a['mass']),32):
        end=min(start+32,len(a['mass']));d=cdist(a['signature'][start:end,0],B).reshape(end-start,-1,6).min(2)/np.sqrt(45)
        s=np.exp(-.5*(d/.055)**2);bestshape=max(bestshape,float(s.max()));v=s*np.sqrt(np.minimum(a['mass'][start:end,None],b['mass'][None,:]));i,j=np.unravel_index(v.argmax(),v.shape)
        if v[i,j]>best:best=float(v[i,j]);ids=(int(start+i),int(j))
    return best,bestshape,ids
