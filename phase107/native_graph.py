"""Boundary-sampled medial graph with canonical contour starts and safe tiny-edge contraction.
Retains historical clearance and opposing-contact filters for comparison.
"""
import numpy as np
import shapely as S
from shapely.affinity import translate
from scipy.spatial import Voronoi,QhullError
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import connected_components


def canonical_ring(ring):
    pts=S.get_coordinates(ring)[:-1]
    # Canonical orientation and starting vertex. Not invariant to polygonization
    # changes or arbitrary rotation; invariant to reindexing an identical ring.
    a=np.lexsort((pts[:,1],pts[:,0]))[0];pts=np.roll(pts,-a,axis=0)
    rev=np.r_[0,np.arange(len(pts)-1,0,-1)]
    if tuple(pts[1])>tuple(pts[-1]):pts=pts[rev]
    return S.LinearRing(pts)


def graph(shape,spacing,filter_ridges=True):
    if spacing<=0 or not np.isfinite(spacing) or not shape.is_valid or shape.is_empty:raise ValueError('invalid native geometry or spacing')
    origin=np.array(shape.bounds).reshape(2,2).mean(0);shape=translate(shape,*(-origin));parts=list(shape.geoms) if shape.geom_type=='MultiPolygon' else [shape]
    nodes=[];edges=[];reasons=[];collapsed=0
    for p in parts:
        sites=[]
        for r in (p.exterior,*p.interiors):
            r=canonical_ring(r);n=max(4,int(np.ceil(r.length/spacing)));sites.append(S.get_coordinates(S.line_interpolate_point(r,np.arange(n)*r.length/n)))
        sites=np.unique(np.round(np.concatenate(sites),10),axis=0)
        try:v=Voronoi(sites)
        except QhullError:reasons.append('voronoi degeneracy');continue
        parent=np.arange(len(v.vertices))
        def root(i):
            while parent[i]!=i:parent[i]=parent[parent[i]];i=parent[i]
            return i
        kept=[]
        for (a,b),ids in zip(v.ridge_points,v.ridge_vertices):
            if len(ids)!=2 or min(ids)<0:continue
            u,w=v.vertices[ids];mid=(u+w)/2
            if not S.contains_xy(p,*mid):continue
            L=np.linalg.norm(u-w)
            if L==0:seg=S.Point(mid)
            else:seg=S.LineString([u,w])
            if not p.covers(seg):continue
            clearance=p.boundary.distance(S.Point(mid));radius=np.linalg.norm(mid-sites[a]);opposing=np.linalg.norm(sites[a]-sites[b])/(2*radius) if radius else 0
            if filter_ridges and (clearance<spacing or opposing<.5):continue
            if L<1e-9:
                i,j=map(root,ids)
                if i!=j:parent[max(i,j)]=min(i,j);collapsed+=1
            else:kept.append(ids)
        # Contract tiny interior edges, then remove duplicates. Never connect
        # unrelated vertices solely because they happen to be close.
        kept={tuple(sorted((root(a),root(b)))) for a,b in kept};kept=sorted((a,b) for a,b in kept if a!=b)
        if not kept:continue
        used=np.unique(kept);remap={int(u):i+len(nodes) for i,u in enumerate(used)};nodes.extend(v.vertices[used].tolist());edges.extend([[remap[int(a)],remap[int(b)]] for a,b in kept])
    points=np.asarray(nodes,float).reshape(-1,2);edges=np.asarray(edges,int).reshape(-1,2);lengths=np.linalg.norm(points[edges[:,0]]-points[edges[:,1]],axis=1) if len(edges) else np.empty(0);n=len(points)
    if np.any(lengths<=0):raise ValueError('nonpositive retained ridge length')
    g=csr_matrix((np.r_[lengths,lengths],(np.r_[edges[:,0],edges[:,1]],np.r_[edges[:,1],edges[:,0]])),shape=(n,n))
    return points,g,{'nodes':n,'edges':len(edges),'total_length':float(lengths.sum()),'components':int(connected_components(g,directed=False,return_labels=False)) if n else 0,'unavailable_reasons':reasons,'contracted_edges':collapsed}
