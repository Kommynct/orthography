"""Sufficient separation of embedded cubic axes by exact affine invariants.

These are necessary conditions for a copy, not a complete orbit test. Equal
keys, uncertain embeddings and omitted incidence cannot certify separation.
"""
from fractions import Fraction as F
from itertools import combinations
from types import SimpleNamespace

import numpy as np

from structural_identity_orbits import turn
from structural_path_correspondence import decompose


def chains(x,edges):
    """Use just the path incidence, without the metric graph's all-pair distances."""
    x = np.asarray(x,float)
    e = np.asarray(edges,int).reshape(-1,2)
    n = np.linalg.norm(x[e[:,1]]-x[e[:,0]],axis=1)
    if (not len(n) or min(n)<=0 or len(np.unique(e))!=len(x) or
            not np.isfinite(n).all()):
        raise ValueError("degenerate chain")
    return decompose(SimpleNamespace(points=x,edges=e,lengths=n,
                     sample_edges=np.array([],int),sample_fractions=np.array([],float)))


def power(xs):
    if len(xs)==2:
        return xs[0],xs[1]-xs[0]
    a,b,c,d = xs
    return a,3*(b-a),3*(c-2*b+a),d-3*c+3*b-a


def mul(p,q):
    out = [F(0)]*(len(p)+len(q)-1)
    for i,x in enumerate(p):
        for j,y in enumerate(q):
            out[i+j] += x*y
    return out


def integral(p):
    return sum(F(x,k+1) for k,x in enumerate(p))


def moments(path,dual=False):
    """Integrate oriented x^p y^q through degree two including the closing chord."""
    curves = list(path)
    start,end = curves[0][0],curves[-1][-1]
    if start!=end:
        curves.append((end,start))
    result = [F(0)]*6
    for seg in curves:
        x,y = map(power,zip(*seg))
        u,v = (y,x) if dual else (x,y)
        weight = mul(u,[i*b for i,b in enumerate(v) if i])
        for k,(p,q) in enumerate(((0,0),(1,0),(0,1),(2,0),(1,1),(0,2))):
            z = weight
            for _ in range(p):
                z = mul(z,x)
            for _ in range(q):
                z = mul(z,y)
            result[k] += -integral(z)/(q+1) if dual else integral(z)/(p+1)
    return tuple(result)


def invariant(path,dual=False):
    """The signed winding measure also handles a chord that crosses its path."""
    start,end = path[0][0],path[-1][-1]
    area,mx,my,xx,xy,yy = moments(path,dual)
    if not area:
        return ("zero",)
    center = mx/area,my/area
    xx,xy,yy = xx/area-center[0]**2,xy/area-center[0]*center[1],yy/area-center[1]**2
    return ("area",str((xx*yy-xy**2)/area**2),str(turn(start,end,center)/area))


def certificate(graph,dual=False):
    from opportunity_observations import embedding
    curves,failures = embedding(graph)
    if failures:
        return None,failures
    try:
        structure = chains(graph.nodes[:,:2],graph.edges)
    except ValueError:
        return None,[["incidence"]]
    degrees = np.bincount(np.ravel(graph.edges),minlength=len(graph.nodes))
    landmarks = [tuple(map(F,p)) for p,v in zip(graph.nodes[:,:2],degrees,strict=True) if v!=2]
    dets = sorted(abs(turn(*triple)) for triple in combinations(landmarks,3))
    norm = max(dets,default=F(0)) or F(1)
    parts = []
    for chain in structure.paths:
        path = [curves[i] if direct else curves[i][::-1] for i,direct in
                zip(chain.edges,chain.forward,strict=True)]
        i,k = chain.vertices[0],chain.vertices[-1]
        if dual:
            path = [p[::-1] for p in path[::-1]]
        parts.append((sorted((int(degrees[i]),int(degrees[k]))),bool(i==k),invariant(path,dual)))
    return [sorted(int(v) for v in degrees if v!=2),[str(z/norm) for z in dets],sorted(parts)],[]
