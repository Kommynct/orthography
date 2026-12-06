"""Open ink topology and adaptive topology-checked intrinsic graphs.

Contour ring count is not the complement-component count at touching rings.
Keep contacts and native offset events separately; a graph repair does not
make fragile geometry acceptable or imply perceptual stability.
"""
import numpy as np
import shapely as S
from scipy.sparse.csgraph import connected_components
from native_invariant import graph
from native_backbone import polygon_topology
from registration import describe as canonical
from persistence import prune
from general_graph import paths,samples

RADII=(.00001,.0001,.001,.0025,.005,.01,.025)
SPACINGS=tuple(.025/2**i for i in range(6))


def parts(p):
    if p.is_empty:return []
    if p.geom_type=='Polygon':return [p]
    if p.geom_type=='MultiPolygon':return list(p.geoms)
    raise ValueError('invalid polygon type')


def topology(p,tol=1e-12):
    polygons=parts(p);holes=0;contacts=[]
    for k,q in enumerate(polygons):
        rings=[q.exterior,*q.interiors];parent=list(range(len(rings)))
        def root(i):
            while parent[i]!=i:parent[i]=parent[parent[i]];i=parent[i]
            return i
        for i in range(len(rings)):
            for j in range(i):
                d=float(rings[i].distance(rings[j]))
                if d<=tol:
                    contacts.append({'part':k,'rings':[j,i],'distance':d,'intersects':bool(rings[i].intersects(rings[j]))});parent[root(i)]=root(j)
        holes+=len({root(i) for i in range(len(rings)) if root(i)!=root(0)})
    for i,a in enumerate(polygons):
        for j,b in enumerate(polygons[:i]):
            d=float(a.distance(b))
            if d<=tol:contacts.append({'parts':[j,i],'distance':d,'intersects':bool(a.intersects(b))})
    return {'interior':[len(polygons),holes],'contours':[len(polygons),sum(len(p.interiors) for p in polygons)],'contacts':contacts,'contact_tolerance':tol}


def adaptive_raw(p,spacings=SPACINGS):
    t=topology(p);attempts=[]
    if not p.is_valid:return {'status':'unavailable','reason':'invalid transformed native geometry','native_topology':t,'attempts':attempts}
    for spacing in spacings:
        x,g,meta=graph(p,spacing);n=len(x);c,labels=connected_components(g,directed=False);i,j=g.nonzero();keep=i<j;e=np.column_stack((i[keep],j[keep]));actual=[int(c),len(e)-n+int(c)];attempts.append({'spacing':spacing,'actual':actual,'meta':meta})
        if actual!=t['interior'] or meta['unavailable_reasons']:continue
        x=x+np.array(p.bounds).reshape(2,2).mean(0);radius=S.distance(S.points(x),p.boundary);length=np.linalg.norm(x[e[:,0]]-x[e[:,1]],axis=1);mid=(x[e[:,0]]+x[e[:,1]])*.5;mr=S.distance(S.points(mid),p.boundary);upper=np.maximum.reduce((radius[e[:,0]],radius[e[:,1]],mr))+length*.25;roots=[int(np.flatnonzero(labels==k)[np.argmax(radius[labels==k])]) for k in range(c)]
        return {'status':'ok','points':x,'edges':e,'radius':radius,'length':length,'upper':upper,'roots':roots,'topology':tuple(actual),'meta':meta,'native_topology':t,'attempts':attempts}
    return {'status':'unavailable','reason':'adaptive interior topology mismatch','native_topology':t,'attempts':attempts}


def descriptor(p):
    c=canonical(p);raw=adaptive_raw(c.p)
    if raw['status']!='ok':return raw
    g=prune(raw,.025);p,missing=paths(g);x,w=samples(g) if len(g['edges']) else (np.empty((0,2)),np.empty(0));isolated=np.setdiff1d(np.arange(len(g['points'])),np.unique(g['edges']))
    return {'status':'ok','canonical':c,'raw':raw,'graph':g,'paths':p,'path_missing':missing,'sample':x,'weights':w,'isolated':g['points'][isolated]}


def persistence(p,radii=RADII):
    p=canonical(p).p;t=topology(p);original=parts(p);rows=[]
    for r in radii:
        eroded=p.buffer(-r,quad_segs=32);dilated=p.buffer(r,quad_segs=32)
        et,dt=topology(eroded),topology(dilated);components=[]
        for a in original:
            q=a.buffer(-r,quad_segs=32);components.append({'native_mass':float(a.area/p.area),'remaining_mass':float(q.area/p.area),'original':topology(a)['interior'],'eroded':topology(q)['interior'],'lobes':sorted((float(b.area/p.area) for b in parts(q)),reverse=True)})
        rows.append({'radius':r,'eroded':et['interior'],'dilated':dt['interior'],'eroded_area_share':float(eroded.area/p.area),'dilated_area_ratio':float(dilated.area/p.area),'components':components})
    return {'native':t,'minimum_clearance':float(p.minimum_clearance),'rows':rows,'scope':'native polygon offsets, numerical circular-arc approximation; not human thresholds'}
