"""Embedded metric graph correspondence on native, noded PL skeletons.

All arc samples and landmarks are retained. Nearest projection is a fixed
diagnostic correspondence, not a globally optimal or bijective graph match.
Exact affine certificates and original physical guards are separate.
"""
from dataclasses import dataclass, replace
import math

import numpy as np

import skeleton_geometry as sk
import structural_identity_orbits as orbit

STEP=.20
TOL=1e-9
FIELDS=("position_max","geodesic_max","geodesic_arc_mean",
        "connectivity_mismatch_fraction","connectivity_arc_fraction",
        "ambiguous_projection_fraction")

def pixel_graph(mask):
    points=sorted(tuple(map(int,p)) for p in np.argwhere(np.asarray(mask,bool)))
    lookup={p:i for i,p in enumerate(points)}
    pixels=set(points)
    edges=[(i,lookup[q]) for i,p in enumerate(points) for q in sk._neighbors(p,pixels)
           if i<lookup[q]]
    return orbit.reduce(orbit.graph([(x,y) for y,x in points],edges))

def vertex_distances(x,edges):
    n=len(x)
    d=np.full((n,n),np.inf)
    np.fill_diagonal(d,0.)
    for u,v in edges:
        length=float(np.linalg.norm(x[u]-x[v]))
        if length<=0 or not np.isfinite(length):raise ValueError("invalid segment length")
        d[u,v]=d[v,u]=min(d[u,v],length)
    # Floyd-Warshall, exact graph shortest-path recurrence in float.
    for k in range(n):
        np.minimum(d,d[:,k,None]+d[k,None,:],out=d)
    return d

def pair_distances(D,edges,lengths,ids,t,i,j):
    """Exact PL geodesic formula at sampled positions, up to floating point."""
    u,v=edges[ids].T
    a=t*lengths[ids];b=(1-t)*lengths[ids]
    out=D[u[i],u[j]]+a[i]+a[j]
    np.minimum(out,D[u[i],v[j]]+a[i]+b[j],out=out)
    np.minimum(out,D[v[i],u[j]]+b[i]+a[j],out=out)
    np.minimum(out,D[v[i],v[j]]+b[i]+b[j],out=out)
    np.minimum(out,np.where(ids[i]==ids[j],abs(a[i]-a[j]),np.inf),out=out)
    return out

@dataclass(frozen=True)
class Graph:
    points:np.ndarray
    edges:np.ndarray
    lengths:np.ndarray
    starts:np.ndarray
    vectors:np.ndarray
    samples:np.ndarray
    sample_edges:np.ndarray
    sample_fractions:np.ndarray
    sample_weights:np.ndarray
    pairs:tuple
    pair_mass:np.ndarray
    vertex_geodesics:np.ndarray
    geodesics:np.ndarray
    cover:float

def build(x,edges,step=STEP):
    x=np.asarray(x,float)
    if x.ndim!=2 or x.shape[1]!=2 or not len(x) or not np.isfinite(x).all():
        raise ValueError("invalid graph coordinates")
    if not 0<step<=1:raise ValueError("invalid sampling step")
    edges=np.asarray(edges,dtype=int).reshape(-1,2)
    if len(edges) and (edges.min()<0 or edges.max()>=len(x) or np.any(edges[:,0]==edges[:,1])):
        raise ValueError("invalid incidence")
    D=vertex_distances(x,edges)
    used=set(edges.ravel().tolist())
    # Isolates are zero-length projection supports, not connecting edges.
    isolates=np.asarray([(i,i) for i in range(len(x)) if i not in used],int).reshape(-1,2)
    edges=np.concatenate((edges,isolates),axis=0)
    starts=x[edges[:,0]]
    vectors=x[edges[:,1]]-starts
    lengths=np.linalg.norm(vectors,axis=1)
    anchor=[None]*len(x)
    for k,(u,v) in enumerate(edges):
        if anchor[u] is None:anchor[u]=(k,0.)
        if anchor[v] is None:anchor[v]=(k,1.)
    ids=[z[0] for z in anchor];fractions=[z[1] for z in anchor];weights=[0.]*len(x)
    cover=0.
    for k,length in enumerate(lengths):
        if not length:continue
        n=max(1,math.ceil(length/step))
        ids.extend([k]*n);fractions.extend(((np.arange(n)+.5)/n).tolist())
        weights.extend([float(length/n)]*n)
        cover=max(cover,length/(2*n))
    ids=np.asarray(ids,int);t=np.asarray(fractions,float);w=np.asarray(weights,float)
    samples=starts[ids]+t[:,None]*vectors[ids]
    if not np.allclose(samples[:len(x)],x,atol=TOL,rtol=0):raise RuntimeError("landmark mismatch")
    i,j=np.triu_indices(len(samples),1)
    return Graph(x,edges,lengths,starts,vectors,samples,ids,t,w,(i,j),w[i]*w[j],D,
                 pair_distances(D,edges,lengths,ids,t,i,j),cover)

def from_mask(mask,physical,phase,mean,whiten,cache):
    key=(mask.shape,np.packbits(mask).tobytes())
    if key not in cache:cache[key]=pixel_graph(mask)
    g=cache[key]
    xy=(physical(np.asarray(g.points,float)[:,::-1])-np.asarray(phase)-mean)@whiten.T
    return build(xy,g.edges)

def rotate(g,M):
    M=np.asarray(M,float)
    if M.shape!=(2,2) or not np.allclose(M@M.T,np.eye(2),atol=1e-7,rtol=0):
        raise ValueError("not an orthogonal residual map")
    # Rotating/reflection preserves sample geodesics and arc quadrature.
    return replace(g,points=g.points@M.T,starts=g.starts@M.T,
                   vectors=g.vectors@M.T,samples=g.samples@M.T)

def project(points,g):
    delta=points[:,None,:]-g.starts[None,:,:]
    den=np.sum(g.vectors*g.vectors,axis=1)
    t=np.einsum("nki,ki->nk",delta,g.vectors)/np.where(den>0,den,1.)
    np.clip(t,0.,1.,out=t)
    proj=g.starts[None,:,:]+t[:,:,None]*g.vectors[None,:,:]
    residual=points[:,None,:]-proj
    d2=np.einsum("nki,nki->nk",residual,residual)
    row=np.arange(len(points))
    nearest=np.sqrt(d2.min(axis=1))
    near=d2<=(nearest[:,None]+TOL)**2
    # Deterministic numerical ties, including after an orthogonal change.
    k=near.argmax(axis=1)
    closest=proj[row,k];distance=np.sqrt(d2[row,k])
    # Multiple incident edges projecting to the same embedded node are
    # not ambiguous. Distinct equally-near locations are reported.
    different=np.sum((proj-closest[:,None,:])**2,axis=2)>TOL**2
    ambiguous=np.any(near&different,axis=1)
    return k,t[row,k],distance,ambiguous

def directional(a,b,*,witness=False):
    k,t,distance,ambiguous=project(a.samples,b)
    i,j=a.pairs
    projected=pair_distances(b.vertex_geodesics,b.edges,b.lengths,k,t,i,j)
    original=a.geodesics
    fa=np.isfinite(original);fb=np.isfinite(projected)
    finite=fa&fb;mismatch=fa^fb
    distortion=abs(original[finite]-projected[finite])
    weights=a.pair_mass
    mass=float(weights.sum());valid_mass=float(weights[finite].sum())
    numbers=np.array([float(distance.max()),
        float(distortion.max()) if len(distortion) else np.nan,
        float(np.dot(weights[finite],distortion)/valid_mass) if valid_mass>0 else np.nan,
        float(mismatch.mean()) if len(mismatch) else np.nan,
        float(weights[mismatch].sum()/mass) if mass>0 else np.nan,
        float(ambiguous.mean())])
    detail=None
    if witness:
        detail={"projection_edges":k.tolist(),"projection_fractions":t.tolist(),
                "projection_distances":distance.tolist(),"ambiguous_indices":np.flatnonzero(ambiguous).tolist(),
                "landmark_count":len(a.points),"sample_count":len(a.samples),
                "total_pairs":len(i),"finite_both":int(finite.sum()),
                "lost_connection":int((fa&~fb).sum()),"gained_connection":int((~fa&fb).sum()),
                "finite_arc_pair_mass":valid_mass,"arc_pair_mass":mass}
    return numbers,detail

def compare(a,b,*,witness=False):
    x,w=directional(a,b,witness=witness)
    y,z=directional(b,a,witness=witness)
    return np.stack((x,y)),[w,z] if witness else None

def serialize(g):
    return {"points":g.points.tolist(),"edges":g.edges.tolist(),
            "sample_edges":g.sample_edges.tolist(),"sample_fractions":g.sample_fractions.tolist(),
            "sample_weights":g.sample_weights.tolist(),"cover":g.cover,
            "vertex_count":len(g.points),"sample_count":len(g.samples)}
