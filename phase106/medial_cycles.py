"""Independent closed-ridge evidence for the boundary-native diagnostic.
Shortest open paths cannot describe an entire cycle. A DFS fundamental
cycle basis is incomplete for multi-cycle graphs; keep it diagnostic.
"""
import numpy as np
import shapely as S
from shapely.affinity import translate
from scipy.spatial.distance import cdist
from boundary_medial import graph

N=24
TRI=np.triu_indices(N,1)

def cycles(points,g,info):
    parent={};depth={};out=[]
    for root in range(len(points)):
        if root in parent:continue
        parent[root]=-1;depth[root]=0
        stack=[(root,iter(g.indices[g.indptr[root]:g.indptr[root+1]]))]
        while stack:
            u,it=stack[-1]
            try:v=int(next(it))
            except StopIteration:stack.pop();continue
            if v==parent[u]:continue
            if v not in parent:
                parent[v]=u;depth[v]=depth[u]+1
                stack.append((v,iter(g.indices[g.indptr[v]:g.indptr[v+1]])))
            elif depth[v]<depth[u]:
                ids=[u]
                while ids[-1]!=v and parent[ids[-1]]>=0:ids.append(parent[ids[-1]])
                if ids[-1]!=v:raise ValueError('incoherent DFS cycle')
                ids.append(u);coords=points[ids]
                t=np.r_[0.,np.cumsum(np.linalg.norm(np.diff(coords,axis=0),axis=1))]
                length=float(t[-1]);q=np.stack([np.interp(np.arange(N)*length/N,t,coords[:,k]) for k in range(2)],1)
                d=cdist(q,q)/length;indices=(np.arange(N)[:,None]+np.arange(N))%N
                signatures=np.stack([d[ix[:,None],ix[None,:]][TRI] for ix in np.vstack([indices,indices[:,::-1]])])
                out.append({'signature':signatures,'length':length,'mass':length/info['total_length'],'coordinates':coords.tolist()})
    if len(out)!=info['edges']-info['nodes']+info['components']:raise ValueError('cycle rank mismatch')
    return out

def describe_cycles(shape,spacing):
    # Topology evidence must not inherit the open-path angular filter.
    # Preserve only cycles with unambiguous native-hole witnesses.
    raw=cycles(*graph(shape,spacing,filter_ridges=False))
    origin=np.array(shape.bounds).reshape(2,2).mean(0)
    p=translate(shape,*(-origin))
    parts=list(p.geoms) if p.geom_type=='MultiPolygon' else [p]
    holes=[S.Polygon(r).representative_point() for part in parts for r in part.interiors]
    candidates=[]
    for q in raw:
        loop=S.Polygon(q['coordinates'])
        if not loop.is_valid:continue
        matches=[i for i,h in enumerate(holes) if loop.covers(h)]
        if len(matches)==1:candidates.append((matches[0],q))
    return [dict(q,native_hole=i) for i,q in candidates if sum(j==i for j,_ in candidates)==1]

def compare(a,b):
    if not a or not b:return {'shape_similarity':None,'unfiltered_ridge_mass_diagnostic':None,'available':False}
    vals=[]
    for i,x in enumerate(a):
        for j,y in enumerate(b):
            d=cdist(x['signature'][:1],y['signature']).min()/np.sqrt(len(TRI[0]))
            shape=float(np.exp(-.5*(d/.055)**2));mass=float(np.sqrt(min(x['mass'],y['mass'])))
            vals.append((shape,mass,i,j))
    x=max(vals,key=lambda q:q[0]);y=max(vals,key=lambda q:q[1]);
    # Do not combine or reward absent cycles. Shape and matched mass stay separate.
    return {'shape_similarity':x[0],'unfiltered_ridge_mass_diagnostic':y[1],'shape_witness':list(x[2:]),'mass_witness':list(y[2:]),'available':True}
