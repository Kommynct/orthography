"""Intrinsic per-segment boundary sites and topology-checked native spine.

Numerically collinear subdivision is removed for sampling only; the original
native polygon remains the containment/clearance authority. No ridge pruning
by clearance or opposing-contact score. Degeneracy is explicit.
"""
import numpy as np
import shapely as S
from shapely import affinity as A
from scipy.spatial import Voronoi,QhullError
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import connected_components


def sample_ring(ring,spacing):
    x=S.get_coordinates(ring)[:-1]
    x=x[np.any(x!=np.roll(x,1,axis=0),axis=1)]
    u=x-np.roll(x,1,axis=0);v=np.roll(x,-1,axis=0)-x
    cross=u[:,0]*v[:,1]-u[:,1]*v[:,0];norm=np.linalg.norm(u,axis=1)*np.linalg.norm(v,axis=1)
    straight=(np.abs(cross)<=1e-12*norm)&((u*v).sum(1)>0)
    x=x[~straight]
    if len(x)<3:raise ValueError('degenerate boundary')
    delta=np.roll(x,-1,axis=0)-x;length=np.linalg.norm(delta,axis=1)
    n=np.maximum(1,np.ceil(length/spacing-1e-10).astype(int))
    if n.sum()<4:n=np.maximum(n,2)
    i=np.repeat(np.arange(len(x)),n);k=np.arange(len(i))-np.repeat(np.cumsum(n)-n,n)
    return x[i]+delta[i]*(k/n[i])[:,None]


def graph(shape,spacing,filter_ridges=False):
    if filter_ridges:raise ValueError('intrinsic extractor does not filter ridges')
    if spacing<=0 or not np.isfinite(spacing) or not shape.is_valid or shape.is_empty:raise ValueError('invalid native geometry or spacing')
    origin=np.array(shape.bounds).reshape(2,2).mean(0);shape=A.translate(shape,*(-origin));parts=list(shape.geoms) if shape.geom_type=='MultiPolygon' else [shape]
    nodes=[];edges=[];reasons=[];collapsed=0;sites_count=0;point_components=0
    for p in parts:
        sites=np.unique(np.round(np.concatenate([sample_ring(r,spacing) for r in (p.exterior,*p.interiors)]),12),axis=0);sites_count+=len(sites)
        try:v=Voronoi(sites)
        except QhullError:
            reasons.append('voronoi degeneracy');continue
        parent=np.arange(len(v.vertices))
        def root(i):
            while parent[i]!=i:parent[i]=parent[parent[i]];i=parent[i]
            return i
        kept=[]
        for ids in v.ridge_vertices:
            if len(ids)!=2 or min(ids)<0:continue
            a,b=v.vertices[ids];mid=(a+b)/2;length=np.linalg.norm(a-b)
            if not S.contains_xy(p,*mid) or not p.covers(S.Point(mid) if length==0 else S.LineString([a,b])):continue
            if length<1e-9:
                i,j=map(root,ids)
                if i!=j:parent[max(i,j)]=min(i,j);collapsed+=1
            else:kept.append(ids)
        kept={tuple(sorted((root(a),root(b)))) for a,b in kept};kept=sorted((a,b) for a,b in kept if a!=b)
        if not kept:
            if p.interiors:reasons.append('counter without graph');continue
            # Compact component remains explicit. Its native region, not a
            # point or absent path length, supplies the ink evidence.
            q=S.maximum_inscribed_circle(p);nodes.append(list(q.coords[0]));point_components+=1;continue
        used=np.unique(kept);remap={int(i):k+len(nodes) for k,i in enumerate(used)};nodes.extend(v.vertices[used].tolist());edges.extend([[remap[int(a)],remap[int(b)]] for a,b in kept])
    points=np.asarray(nodes,float).reshape(-1,2);e=np.asarray(edges,int).reshape(-1,2);lengths=np.linalg.norm(points[e[:,0]]-points[e[:,1]],axis=1);n=len(points)
    if np.any(lengths<=0):raise ValueError('nonpositive retained ridge length')
    g=csr_matrix((np.r_[lengths,lengths],(np.r_[e[:,0],e[:,1]],np.r_[e[:,1],e[:,0]])),shape=(n,n))
    return points,g,{'nodes':n,'edges':len(e),'total_length':float(lengths.sum()),'components':int(connected_components(g,directed=False,return_labels=False)) if n else 0,'unavailable_reasons':reasons,'contracted_edges':collapsed,'sites':sites_count,'point_components':point_components}
