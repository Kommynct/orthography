"""Experimental geometry-native medial-path observer, not an acceptance gate.

Boundary sites approximate continuous boundary contacts. Raster thresholding
is absent. Discrete Voronoi construction and ridge filtering remain uncertain.
"""
import json
from pathlib import Path
import sys
import numpy as np
import shapely as S
from shapely.affinity import translate
from scipy.spatial import Voronoi, QhullError
from scipy.spatial.distance import cdist
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import shortest_path, connected_components
from envelope import Evaluator, ROOT, T
from registered_paths import _signature


def graph(shape, spacing, filter_ridges=True):
    if spacing <= 0 or not np.isfinite(spacing): raise ValueError('invalid boundary spacing')
    if not shape.is_valid or shape.is_empty: raise ValueError('invalid native polygon')
    # Use a local geometric origin; no pixel phase. Rounding suppresses only
    # floating-point translation noise, not a perceptual quantization rule.
    origin=np.array(shape.bounds).reshape(2,2).mean(0)
    shape=translate(shape,*(-origin))
    parts=list(shape.geoms) if shape.geom_type=='MultiPolygon' else [shape]
    nodes=[]; edges=[]; reasons=[]
    for p in parts:
        sites=[]
        for ring in (p.exterior,*p.interiors):
            n=max(4,int(np.ceil(ring.length/spacing)))
            sample=S.line_interpolate_point(ring,np.arange(n)*ring.length/n)
            sites.append(S.get_coordinates(sample))
        sites=np.unique(np.round(np.concatenate(sites),10),axis=0)
        try: v=Voronoi(sites)
        except QhullError:
            reasons.append('voronoi degeneracy');continue
        kept=[]
        for (a,b),ids in zip(v.ridge_points,v.ridge_vertices):
            if len(ids)!=2 or min(ids)<0: continue
            u,w=v.vertices[ids]; mid=(u+w)/2
            if np.linalg.norm(u-w)<1e-9:continue
            if not S.contains_xy(p,mid[0],mid[1]):continue
            seg=S.LineString([u,w]);
            if not p.covers(seg): continue
            clearance=p.boundary.distance(S.Point(mid))
            # Diagnostic numerical/angle filter, not a validated human cutoff.
            radius=np.linalg.norm(mid-sites[a]); opposing=np.linalg.norm(sites[a]-sites[b])/(2*radius) if radius else 0
            if filter_ridges and (clearance<spacing or opposing<.5):continue
            kept.append(ids)
        if not kept:continue
        used=np.unique(kept); remap={int(u):i+len(nodes) for i,u in enumerate(used)}
        nodes.extend(v.vertices[used].tolist()); edges.extend([[remap[int(a)],remap[int(b)]] for a,b in kept])
    points=np.asarray(nodes,float).reshape(-1,2); edges=np.asarray(edges,int).reshape(-1,2)
    lengths=np.linalg.norm(points[edges[:,0]]-points[edges[:,1]],axis=1) if len(edges) else np.empty(0)
    n=len(points)
    g=csr_matrix((np.r_[lengths,lengths],(np.r_[edges[:,0],edges[:,1]],np.r_[edges[:,1],edges[:,0]])),shape=(n,n))
    return points,g,{'nodes':n,'edges':len(edges),'total_length':float(lengths.sum()),'components':int(connected_components(g,directed=False,return_labels=False)) if n else 0,'unavailable_reasons':reasons}


def describe(shape,spacing):
    points,g,info=graph(shape,spacing); n=len(points); paths=[]; sig=[]; mass=[]
    if n<2 or info['total_length']<=0:return {'info':info,'signatures':np.empty((0,2,55)),'masses':np.empty(0),'paths':[]}
    # Retain all branch/end nodes, plus a bounded farthest-point diagnostic
    # sample along degree-two chains. This is not complete correspondence.
    degree=np.diff(g.indptr); chosen=list(np.flatnonzero(degree!=2));
    if not chosen:chosen=[int(np.argmax(np.linalg.norm(points-points.mean(0),axis=1)))]
    nearest=cdist(points,points[chosen]).min(1)
    for _ in range(min(n,max(24,len(chosen)))-len(chosen)):
        i=int(nearest.argmax()); chosen.append(i); nearest=np.minimum(nearest,np.linalg.norm(points-points[i],axis=1))
    chosen=np.array(sorted(set(chosen))); d,p=shortest_path(g,directed=False,indices=chosen,return_predecessors=True)
    for row,i in enumerate(chosen):
        for j in chosen[row+1:]:
            length=d[row,j]
            if not np.isfinite(length) or length<=1e-9:continue
            ids=[int(j)]
            while ids[-1]!=i:
                k=int(p[row,ids[-1]])
                if k<0 or len(ids)>n:raise ValueError('invalid native ridge path')
                ids.append(k)
            coords=points[ids]; sig.append(_signature(coords,float(length)));mass.append(float(length/info['total_length']));paths.append(coords.tolist())
    return {'info':info,'signatures':np.asarray(sig).reshape(-1,2,55),'masses':np.array(mass),'paths':paths}


def pair(a,b):
    if not len(a['masses']) or not len(b['masses']): return {'score':None,'available':False}
    best=-1.;witness=None
    for i in np.argsort(-a['masses']):
        upper=np.sqrt(np.minimum(a['masses'][i],b['masses']))
        if upper.max()<=best:break
        k=np.flatnonzero(upper>best)
        d=cdist(a['signatures'][i,:1],b['signatures'][k].reshape(-1,55)).reshape(-1,2).min(1)/np.sqrt(55)
        v=np.exp(-.5*(d/.055)**2)*upper[k];j=int(v.argmax())
        if v[j]>best:
            best=float(v[j]);witness=[int(i),int(k[j])]
    return {'score':best,'available':True,'witness':witness}


def audit():
    e=Evaluator();e.native.assign(np.load(ROOT/'phase104/restored/native_checkpoint.npz')['parameters']);shapes,_=e.native.m.native()
    rows=[]
    for spacing in (.6,.3,.15):
        d=[describe(s,spacing) for s in shapes]
        shifted=[describe(translate(s,.125,-.25),spacing) for s in shapes]
        r=pair(d[1],d[3]);q=pair(shifted[1],shifted[3])
        rows.append({'spacing':spacing,'graphs':[z['info'] for z in d],'pair_1_3':r,'translated_pair_1_3':q,'translation_error':abs(r['score']-q['score']) if r['available'] and q['available'] else None})
    result={'scope':'native polygon Voronoi ridge diagnostic, no blur model, sampled landmarks and experimental filters','rows':rows,'qualified':False}
    (ROOT/'phase106/boundary_medial.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
if __name__=='__main__':
    T.set_num_threads(1)
    try:audit()
    except Exception as error:
        print('boundary medial: '+str(error).replace('\n',' '),file=sys.stderr);raise SystemExit(2)
