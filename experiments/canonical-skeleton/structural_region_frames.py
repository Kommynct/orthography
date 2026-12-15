"""Pairwise shared affine frames and embedded path observations.

Pre-extraction versus post-extraction registration is a diagnostic only.
Neither normalized rendering nor graph incidence replaces physical gates.
"""
from dataclasses import dataclass
from functools import lru_cache
import math

import numpy as np
import shapely as S
from shapely.geometry import MultiPoint, MultiLineString, GeometryCollection

import affine_region_exchange as affine
import skeleton_geometry as sk
import structural_segment_support as support

CENTER=np.array([12.,12.])
STEP=.10
NUMERICAL_TOL=1e-8
FRAME_TOL=1e-6
NODE_CAP=8192

def global_scale(regions):
    if not regions:raise ValueError("no fixed regions")
    radii=[]
    for g in regions:
        mean,_,W,_=affine.moments(g)
        radii.append(float(np.linalg.norm((S.get_coordinates(g)-mean)@W.T,axis=1).max()))
    return min(3.,8.5/max(radii))

@dataclass(frozen=True)
class Frame:
    matrix:np.ndarray
    offset:np.ndarray
    region:object

def shared_frames(target,source,witness,scale):
    """Use only the previously measured region witness, not skeleton fitting."""
    if not 0<scale<=3.:raise ValueError("invalid common scale")
    mean,cov,W,_=affine.moments(target)
    mu,cov_s,_,_=affine.moments(source)
    M=np.asarray(witness["matrix"],float);t=np.asarray(witness["offset"],float)
    original=affine.distance(target,affine.transform(source,M,t))
    if abs(original-witness["residual"])>FRAME_TOL:
        raise ValueError("stored region witness no longer agrees")
    A=scale*W;b=CENTER-A@mean
    B=A@M;u=A@t+b
    for mat,off,cent,C in ((A,b,mean,cov),(B,u,mu,cov_s)):
        if not np.allclose(mat@C@mat.T,scale**2*np.eye(2),atol=FRAME_TOL,rtol=FRAME_TOL):
            raise ValueError("region witness is not covariance preserving")
        if not np.allclose(mat@cent+off,CENTER,atol=FRAME_TOL,rtol=0):
            raise ValueError("region witness centroid mismatch")
    one=affine.transform(target,A,b);two=affine.transform(source,B,u)
    for g in (one,two):
        if not g.is_valid or g.is_empty or np.linalg.norm(S.get_coordinates(g)-CENTER,axis=1).max()>8.5+FRAME_TOL:
            raise ValueError("normalized region outside fixed frame")
    normalized=affine.distance(one,two)
    if abs(normalized-original)>FRAME_TOL:
        raise ValueError("common-frame region residual changed")
    return (Frame(A,b,one),Frame(B,u,two)),{"original_residual":original,"common_residual":normalized}

@dataclass(frozen=True)
class View:
    geometry:object
    samples:np.ndarray
    cover:float
    incidence:tuple
    features:dict

def embed(mask,physical,phase,scale,matrix=None,offset=None):
    """Embed the actual extracted pixel-edge graph in shared cell coordinates."""
    if not 0<scale:raise ValueError("invalid frame scale")
    mask=np.asarray(mask,bool)
    chains,points=sk._chains(mask)
    if not points:raise ValueError("empty path graph")
    ordered=sorted(points)
    xy=physical(np.asarray(ordered,float))-np.asarray(phase)
    if matrix is not None:xy=xy@np.asarray(matrix).T+np.asarray(offset)
    xy=(xy-CENTER)/scale
    lookup=dict(zip(ordered,xy,strict=True))
    degree={p:len(sk._neighbors(p,points)) for p in ordered}
    isolated=[p for p in ordered if degree[p]==0]
    nodes=sorted(set(isolated)|{p for chain in chains for p in (chain[0],chain[-1])})
    ids={p:i for i,p in enumerate(nodes)}
    adj=np.zeros((len(nodes),len(nodes)),dtype=int)
    lines=[];samples=[xy];cover=0.;lengths=[];path_nodes=[]
    for chain in chains:
        start,end=ids[chain[0]],ids[chain[-1]]
        adj[start,end]+=1
        if start!=end:adj[end,start]+=1
        path_nodes.append([start,end])
        line=np.asarray([lookup[p] for p in chain])
        lines.append(line)
        lengths.append(float(np.linalg.norm(np.diff(line,axis=0),axis=1).sum()))
        for a,b in zip(line[:-1],line[1:],strict=True):
            length=float(np.linalg.norm(b-a))
            if length<=0:raise ValueError("collapsed pixel edge")
            n=max(1,math.ceil(length/STEP))
            if n>1:samples.append(a+np.arange(1,n)[:,None]/n*(b-a))
            cover=max(cover,length/(2*n))
    parts=[]
    if lines:parts.append(MultiLineString(lines))
    if isolated:parts.append(MultiPoint([lookup[p] for p in isolated]))
    if not parts:raise ValueError("unrepresented support")
    features={"topology":list(sk.topology(mask)),"pixels":len(points),"paths":len(lines),
        "terminals":sum(d==1 for d in degree.values()),"junction_pixels":sum(d>=3 for d in degree.values()),
        "isolated":len(isolated),"path_nodes":path_nodes,
        "node_degrees":[degree[p] for p in nodes],"path_lengths":lengths}
    return View(GeometryCollection(parts),np.concatenate(samples),cover,
        tuple(tuple(int(x) for x in row) for row in adj),features)

@lru_cache(maxsize=65536)
def incidence_equivalent(a,b):
    """Exact multigraph incidence witness or explicit bounded-search unknown.

    Degree-two pixel subdivisions are already contracted by _chains.
    A pure cycle has an arbitrary degree-two anchor with a self-loop.
    This checks incidence only, not shape equivalence or feature identity.
    """
    n=len(a)
    if n!=len(b):return False
    if a==b:return True
    def signatures(g):
        degree=[sum(row)+row[i] for i,row in enumerate(g)]
        return [(degree[i],row[i],tuple(sorted((degree[j],m) for j,m in enumerate(row) if j!=i and m)))
                for i,row in enumerate(g)]
    A=signatures(a);B=signatures(b)
    if sorted(A)!=sorted(B):return False
    domains=[[j for j,x in enumerate(B) if x==sig] for sig in A]
    mapping={};used=set();visited=0
    def solve():
        nonlocal visited
        if len(mapping)==n:return True
        if visited>=NODE_CAP:return None
        visited+=1
        options=[]
        for i in range(n):
            if i in mapping:continue
            candidates=[j for j in domains[i] if j not in used and
                all(a[i][k]==b[j][l] for k,l in mapping.items())]
            if not candidates:return False
            options.append((len(candidates),i,candidates))
        _,i,choices=min(options,key=lambda x:(x[0],x[1]))
        for j in choices:
            mapping[i]=j;used.add(j)
            answer=solve()
            used.remove(j);del mapping[i]
            if answer is True:return True
            if answer is None:return None
        return False
    return solve()

def compare(a,b):
    """Fixed common-frame support distance; no new alignment or weighting."""
    if a is b:return [0.,0.,0.]
    ds,dt=support.directions(a,b,np.eye(2))
    value=max(ds,dt)
    return [max(0.,value-NUMERICAL_TOL),value+max(a.cover,b.cover)+NUMERICAL_TOL,value]

def matrices(left,right):
    n=len(left)
    if n!=len(right) or not n:raise ValueError("incomplete phase pair")
    between=np.empty((n,n,3));within=np.empty((2,n,n,3))
    between_iso=np.empty((n,n),dtype=np.int8)
    within_iso=np.empty((2,n,n),dtype=np.int8)
    def iso(a,b):
        value=incidence_equivalent(a.incidence,b.incidence)
        return -1 if value is None else int(value)
    for i,a in enumerate(left):
        for j,b in enumerate(right):
            between[i,j]=compare(a,b);between_iso[i,j]=iso(a,b)
    for side,views in enumerate((left,right)):
        for i,a in enumerate(views):
            for j in range(i,n):
                b=views[j];value=compare(a,b);same=iso(a,b)
                within[side,i,j]=within[side,j,i]=value
                within_iso[side,i,j]=within_iso[side,j,i]=same
    return between,within,between_iso,within_iso

def summarize(between,within,between_iso,within_iso):
    n=len(between);off=~np.eye(n,dtype=bool)
    noise=within[:,off]
    inoise=within_iso[:,off]
    def rates(z):
        return {"equal":int((z==1).sum()),"different":int((z==0).sum()),"unknown":int((z==-1).sum())}
    lower=float(between[:,:,0].min())
    upper=float(noise[:,:,1].max())
    return {"between_nominal_sampled":float(between[0,0,2]),
        "between_min_lower":lower,"between_max_upper":float(between[:,:,1].max()),
        "between_matched_phase_max_sampled":float(np.diag(between[:,:,2]).max()),
        "within_max_upper":upper,"within_median_sampled":float(np.median(noise[:,:,2])),
        "separation_margin":lower-upper,
        "between_incidence":rates(between_iso),"within_incidence":rates(inoise)}
