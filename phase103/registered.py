"""Registered hole/cycle evidence. Diagnostic only, no release thresholds."""
import sys
from pathlib import Path
import numpy as np
from scipy.ndimage import gaussian_filter, label, binary_fill_holes, distance_transform_edt
from scipy.spatial.distance import cdist
from scipy.sparse.csgraph import shortest_path
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'phase100'),str(ROOT/'phase97')]
import observer as O
from latent import graph
SCALES=O.SCALES

def holes(m):
    h,n=label(binary_fill_holes(m)&~m)
    return [h==i for i in range(1,n+1) if (h==i).sum()>=4]

def winding_cycle(p,g,h):
    # Find a shortest graph cycle crossing a ray from an interior hole pixel
    # exactly once. Other cycles and spur decorations are not needed.
    if len(p)<3:return None
    origin=np.array(np.unravel_index(distance_transform_edt(h).argmax(),h.shape),float)+.137
    a,b=np.where(np.triu(g,1)>0)
    u,v=p[a]-origin,p[b]-origin
    cross=(u[:,0]>0)!=(v[:,0]>0)
    k=np.flatnonzero(cross)
    k=k[(u[k,1]-u[k,0]*(v[k,1]-u[k,1])/(v[k,0]-u[k,0]))>0]
    if not len(k):return None
    z=g.copy();z[a[k],b[k]]=z[b[k],a[k]]=0
    ds,prev=shortest_path(z,directed=False,indices=a[k],return_predecessors=True)
    costs=ds[np.arange(len(k)),b[k]]+g[a[k],b[k]]
    q=int(costs.argmin())
    if not np.isfinite(costs[q]):return None
    end,start=int(b[k[q]]),int(a[k[q]]);path=[end]
    while path[-1]!=start:
        node=int(prev[q,path[-1]])
        if node<0 or len(path)>len(p):return None
        path.append(node)
    return p[path],float(costs[q])

def describe(a):
    views=[];a=np.pad(a,12);baseholes=None;baseline=None
    for sigma in SCALES:
        z=gaussian_filter(a,2*sigma);m=z>.5;hs=holes(m);p,g,_=graph(m)
        total=g.sum()/2
        if baseholes is None:baseholes=hs;baseline=total
        records=[]
        for idx,h in enumerate(baseholes):
            # Registration in the original physical coordinate frame; if a
            # hole disappears or merges ambiguously it contributes no track.
            matches=[q for q in hs if (q&h).sum()/max(1,(q|h).sum())>=.2]
            if len(matches)!=1:continue
            q=matches[0]
            if sum((q&r).sum()/max(1,(q|r).sum())>=.2 for r in baseholes)!=1:continue
            cycle=winding_cycle(p,g,q)
            if cycle is None:continue
            path,length=cycle
            if sigma==0:pass
            elif not any(r['id']==idx for r in views[0]):continue
            # Cap survival by original branch length, never renormalize to
            # the shortened blurred graph. Use cycle length as shape mass.
            orig=length if sigma==0 else next(r['length'] for r in views[0] if r['id']==idx)
            mass=min(orig,length)/max(baseline,1e-9)
            records.append({'id':idx,'length':length,'mass':mass,'sig':O.curve_signature(path),'center':q.nonzero(),'extent':float(np.sqrt(np.mean(np.sum((path-path.mean(0))**2,axis=1))))})
        views.append(records)
    return views

def pair(a,b):
    vals=np.zeros(4);available=False
    for x,y in zip(a,b):
        for p in x:
            for q in y:
                available=True
                d=np.sqrt(np.mean((p['sig'][0,None]-q['sig'])**2,axis=1)).min()
                mass=np.sqrt(min(p['mass'],q['mass']));k=np.exp(-.5*(d/.40)**2)
                vals=np.maximum(vals,[k*mass,k,mass,k*min(p['mass'],q['mass'])])
    return vals,available

def test():
    y,x=np.mgrid[:64,:64];r=np.hypot(y-32,x-32);a=(abs(r-15)<3).astype(float);b=a.copy();b[32:35,45:58]=1
    f,g=describe(a),describe(b);assert len(f[0])==len(g[0])==1
    assert pair(f,f)[0][0]>.95;assert pair(f,g)[0][1]>.9
    assert not pair(f,describe((r<15).astype(float)))[1]
    # Base hole absent: blur-induced closure of a broken ring cannot register.
    c=a.copy();c[29:36,32:]=0;assert not describe(c)[0];assert not any(describe(c))
    print('registered cycle fixtures passed')
if __name__=='__main__':test()
