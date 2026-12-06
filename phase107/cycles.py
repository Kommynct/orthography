"""Planar ridge faces and cycle-specific reconstructed ink support."""
import numpy as np
import shapely as S
from shapely.affinity import translate
from shapely.ops import polygonize
from scipy.spatial.distance import cdist
from native_graph import graph
from medial_cycles import TRI,N

def _component(shape,spacing=.3):
    pts,g,info=graph(shape,spacing,filter_ridges=False)
    origin=np.array(shape.bounds).reshape(2,2).mean(0);p=translate(shape,*(-origin))
    parts=list(p.geoms) if p.geom_type=='MultiPolygon' else [p];holes=[S.Polygon(r) for part in parts for r in part.interiors]
    coo=g.tocoo();edges=[S.LineString(pts[[i,j]]) for i,j in zip(coo.row,coo.col) if i<j]
    faces=list(polygonize(edges)); candidates=[]
    for face in faces:
        # Interior representative point alone is insufficient if face encloses
        # multiple holes. Require full original hole containment up to numeric
        # tolerance, and reject nested/ambiguous assignments.
        hs=[i for i,h in enumerate(holes) if face.covers(h) or h.difference(face).area<=1e-8*max(1.,h.area)]
        if len(hs)!=1 or len(face.interiors):continue
        coords=S.get_coordinates(face.exterior);t=np.r_[0,np.cumsum(np.linalg.norm(np.diff(coords,axis=0),axis=1))];length=float(t[-1])
        if length<=0:continue
        q=np.stack([np.interp(np.arange(N)*length/N,t,coords[:,k]) for k in range(2)],1);d=cdist(q,q)/length;idx=(np.arange(N)[:,None]+np.arange(N))%N
        sig=np.stack([d[ix[:,None],ix[None,:]][TRI] for ix in np.vstack([idx,idx[:,::-1]])])
        # Approximate reconstruction of only the loop's medial disks. Use
        # physical spacing, not total ridge length as the denominator.
        n=max(4,int(np.ceil(length/(spacing/2))));xy=np.stack([np.interp(np.arange(n)*length/n,t,coords[:,k]) for k in range(2)],1)
        points=S.points(xy);r=S.distance(points,p.boundary);disks=S.buffer(points,r,quad_segs=12);ink=S.union_all(disks).intersection(p)
        support=float(ink.area/p.area);candidates.append({'hole':hs[0],'signature':sig,'ink_fraction':support,'length':length,'radius_mean':float(np.mean(r)),'face_area':float(face.area)})
    kept=[x for x in candidates if sum(y['hole']==x['hole'] for y in candidates)==1]
    return {'cycles':kept,'holes':len(holes),'missing':sorted(set(range(len(holes)))-{x['hole'] for x in kept}), 'faces':len(faces),'ridge_cycle_rank':info['edges']-info['nodes']+info['components']}

def describe(shape,spacing=.3):
    parts=list(shape.geoms) if shape.geom_type=='MultiPolygon' else [shape]
    records=[];missing=[];offset=0;faces=0;rank=0
    for p in parts:
        q=_component(p,spacing)
        for item in q['cycles']:
            records.append(dict(item,hole=item['hole']+offset,ink_fraction=item['ink_fraction']*p.area/shape.area))
        missing.extend(i+offset for i in q['missing']);offset+=q['holes'];faces+=q['faces'];rank+=q['ridge_cycle_rank']
    return {'cycles':records,'holes':offset,'missing':missing,'faces':faces,'ridge_cycle_rank':rank}

def compare(a,b):
    if not a['cycles'] or not b['cycles']:return None,None,None
    rows=[]
    for x in a['cycles']:
        for y in b['cycles']:
            d=cdist(x['signature'][:1],y['signature']).min()/np.sqrt(len(TRI[0]));s=float(np.exp(-.5*(d/.055)**2));m=float(np.sqrt(min(x['ink_fraction'],y['ink_fraction'])));rows.append((s,s*m,m,x['hole'],y['hole']))
    return max(rows,key=lambda r:r[0]),max(rows,key=lambda r:r[1]),max(rows,key=lambda r:r[2])
