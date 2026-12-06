"""Topology-checked medial representation and conservative clearance reduction.

Reduction is a derived view, never evidence that deleted paths do not exist.
Only unsupported leaves are removed; one vertex in every component is retained.
Raw graph and native regions remain authoritative for attenuation evidence.
"""
from collections import deque
import sys
from pathlib import Path
import numpy as np
import shapely as S
from scipy.sparse.csgraph import connected_components

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'phase107'))
from native_graph import graph


def polygon_topology(p):
    q=list(p.geoms) if p.geom_type=='MultiPolygon' else [p]
    return len(q),sum(len(x.interiors) for x in q)


def describe(p,spacing,extractor=graph):
    x,g,meta=extractor(p,spacing,filter_ridges=False)
    n=len(x);c,labels=connected_components(g,directed=False)
    i,j=g.nonzero();keep=i<j;edges=np.column_stack((i[keep],j[keep]))
    if (c,len(edges)-n+c)!=polygon_topology(p) or meta['unavailable_reasons']:
        return {'status':'unavailable','reason':'native topology mismatch','meta':meta}
    x=x+np.array(p.bounds).reshape(2,2).mean(0)
    radius=S.distance(S.points(x),p.boundary)
    length=np.linalg.norm(x[edges[:,0]]-x[edges[:,1]],axis=1)
    mid=(x[edges[:,0]]+x[edges[:,1]])*.5
    mid_radius=S.distance(S.points(mid),p.boundary)
    # Clearance is 1-Lipschitz; this upper bound is conservative along each edge.
    upper=np.maximum.reduce((radius[edges[:,0]],radius[edges[:,1]],mid_radius))+length*.25
    roots=[int(np.flatnonzero(labels==k)[np.argmax(radius[labels==k])]) for k in range(c)]
    return {'status':'ok','points':x,'edges':edges,'length':length,'upper':upper,'radius':radius,'roots':roots,'topology':(c,len(edges)-n+c),'meta':meta}


def reduce(desc,clearance):
    if desc['status']!='ok':return desc
    x,e=desc['points'],desc['edges'];n=len(x)
    adj=[set() for _ in range(n)]
    for k,(i,j) in enumerate(e):adj[i].add(k);adj[j].add(k)
    live=np.ones(len(e),bool);vertices=np.ones(n,bool);protected=set(desc['roots'])
    queue=deque(i for i,a in enumerate(adj) if len(a)==1 and i not in protected)
    while queue:
        i=queue.popleft()
        if len(adj[i])!=1 or i in protected:continue
        k=next(iter(adj[i]))
        if desc['upper'][k]>=clearance:continue
        a,b=e[k];j=int(b if i==a else a)
        live[k]=False;vertices[i]=False;adj[i].remove(k);adj[j].remove(k)
        if len(adj[j])==1 and j not in protected:queue.append(j)
    remap=np.cumsum(vertices)-1
    return {'status':'ok','points':x[vertices],'edges':remap[e[live]],'removed_edges':e[~live],
            'removed_length':float(desc['length'][~live].sum()),'retained_vertices':vertices,
            'retained_length':float(desc['length'][live].sum()),'roots':remap[desc['roots']].tolist()}


def directed_bounds(a,b,tolerances,step):
    """Bound unmatched arc-length using midpoint samples and 1-Lipschitz distance.

    Bounds are geometric support only; no coherent incidence assignment claimed.
    Point-only/absent paths are explicitly unavailable.
    """
    if step<=0 or not len(a['edges']) or not len(b['edges']):return None
    aa=a['points'][a['edges']];bb=b['points'][b['edges']]
    length=np.linalg.norm(aa[:,1]-aa[:,0],axis=1);counts=np.maximum(1,np.ceil(length/step).astype(int));weights=np.repeat(length/counts,counts)
    index=np.repeat(np.arange(len(aa)),counts);k=np.arange(len(index))-np.repeat(np.cumsum(counts)-counts,counts)
    t=(k+.5)/counts[index];samples=aa[index,0]+(aa[index,1]-aa[index,0])*t[:,None]
    pairs,d=S.STRtree(S.linestrings(bb)).query_nearest(S.points(samples),return_distance=True,all_matches=False)
    if len(d)!=len(samples):raise ValueError('missing distance')
    dist=np.empty(len(samples));dist[pairs[0]]=d
    return [[float(weights[dist-weights/2>r].sum()/length.sum()),float(weights[dist+weights/2>r].sum()/length.sum())] for r in tolerances]
