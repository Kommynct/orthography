"""Affine-normalized continuous segment support diagnostic, not an admission gate.

Uniform convex-hull area moments are affine covariant. Exact rational
preconditioning prevents extreme anisotropy from breaking float whitening.
Near distances are bounded only for the moment-normalized orthogonal orbit,
not the minimum over unrestricted approximate affine correspondences.
"""
from dataclasses import dataclass
from fractions import Fraction as F
from itertools import combinations
import math

import numpy as np
import shapely as S
from shapely.geometry import MultiPoint, MultiLineString, GeometryCollection
from scipy.optimize import minimize_scalar

import affine_region_exchange as affine
import structural_identity_orbits as orbit

STEP=.10
ANGLES=72
NUMERICAL_TOL=1e-8

@dataclass(frozen=True)
class Support:
    rank:int
    points:np.ndarray
    geometry:object
    samples:np.ndarray
    mids:np.ndarray
    weights:np.ndarray
    isolated:np.ndarray
    cover:float
    radius:float

def normalize(g,step=STEP):
    if not 0<step<=1:raise ValueError("invalid quadrature step")
    g=orbit.reduce(g)
    exact=orbit.integers(g.points)
    h=orbit.hull(exact)
    rank=0 if len(h)==1 else 1 if len(h)==2 else 2
    if rank==0:
        p=np.zeros((1,2))
    elif rank==1:
        i,j=h
        d=orbit.sub(g.points[j],g.points[i])
        k=0 if d[0] else 1
        # Uniform interval has variance 1/3; normalize it to unit variance.
        p=np.array([[math.sqrt(3)*(2*float((x[k]-g.points[i][k])/d[k])-1),0.]
                    for x in g.points])
    else:
        # Choose any maximal area frame, NOT the matching frame from an
        # exact-equivalence witness. Frame changes induce only orthogonal
        # changes after hull whitening. Coordinates stay bounded before float.
        ids=max(combinations(h,3),key=lambda z:abs(orbit.turn(*(exact[i] for i in z))))
        frame=tuple(g.points[i] for i in ids)
        standard=((F(0),F(0)),(F(1),F(0)),(F(0),F(1)))
        M,t=orbit.frame_map(frame,standard)
        pre=np.asarray([orbit.add(orbit.mv(M,x),t) for x in g.points],float)
        mean,_,W,_=affine.moments(MultiPoint(pre).convex_hull)
        p=(pre-mean)@W.T
    if not np.isfinite(p).all():raise ValueError("nonfinite normalized support")
    segments=[];samples=[p];mids=[];weights=[];cover=0.;used=set()
    for i,j in g.edges:
        a,b=p[i],p[j];length=float(np.linalg.norm(b-a))
        if length<=0:raise ValueError("degenerate normalized segment")
        n=max(1,math.ceil(length/step))
        samples.append(a+np.arange(1,n)[:,None]/n*(b-a))
        mids.append(a+(np.arange(n)[:,None]+.5)/n*(b-a))
        weights.append(np.full(n,length/n))
        cover=max(cover,length/(2*n));segments.append((a,b));used.update((i,j))
    isolated=p[[i for i in range(len(p)) if i not in used]]
    parts=[]
    if segments:parts.append(MultiLineString(segments))
    if len(isolated):parts.append(MultiPoint(isolated))
    geometry=GeometryCollection(parts)
    return Support(rank,p,geometry,np.concatenate(samples),
        np.concatenate(mids) if mids else np.empty((0,2)),
        np.concatenate(weights) if weights else np.empty(0),
        isolated,cover,float(np.linalg.norm(p,axis=1).max()))

def distances(points,target,M):
    if not len(points):return np.empty(0)
    return S.distance(S.points(points@M.T),target.geometry)

def directions(source,target,M):
    forward=distances(source.samples,target,M)
    reverse=distances(target.samples,source,M.T)
    return float(forward.max()),float(reverse.max())

def describe_at(source,target,M):
    ds=distances(source.mids,target,M);dt=distances(target.mids,source,M.T)
    def mean(d,w):return float(np.average(d,weights=w)) if len(w) else None
    def maximum(d):return float(d.max()) if len(d) else None
    return {"directed_sampled_Hausdorff":list(directions(source,target,M)),
            "directed_arc_mean_midpoint":[mean(ds,source.weights),mean(dt,target.weights)],
            "directed_arc_mean_error_bound":[source.cover if len(ds) else None,target.cover if len(dt) else None],
            "directed_isolated_max":[maximum(distances(source.isolated,target,M)),
                                     maximum(distances(target.isolated,source,M.T))]}

def compare(source,target,angles=ANGLES):
    ranks=[source.rank,target.rank]
    if source.rank!=target.rank:
        return {"available":False,"ranks":ranks,"reason":"different affine rank; no cross-stratum distance"}
    if angles<4:raise ValueError("insufficient angular samples")
    def objective(M):return max(directions(source,target,M))
    fits=[];coarse=[]
    if source.rank<2:
        # Rank-zero or collinear support, exact residual group is trivial/O(1).
        for flip in (False,True):
            M=np.diag([-1. if flip else 1.,1.])
            value=objective(M);coarse.append(value);fits.append((value,0.,flip))
        angular_error=0.
    else:
        delta=2*math.pi/angles
        for flip in (False,True):
            Fm=np.diag([-1. if flip else 1.,1.])
            def fun(t):return objective(affine.rotation(t)@Fm)
            vals=np.asarray([fun(k*delta) for k in range(angles)])
            k=int(vals.argmin());coarse.append(float(vals[k]))
            minima=[i for i in range(angles) if vals[i]<=vals[i-1] and
                    vals[i]<=vals[(i+1)%angles] and
                    (vals[i]<vals[i-1] or vals[i]<vals[(i+1)%angles])]
            for i in sorted(set(minima+[k])):
                t=i*delta
                opt=minimize_scalar(fun,bounds=(t-delta,t+delta),method="bounded",
                                    options={"xatol":1e-11})
                fits.extend(((float(vals[i]),t,flip),(float(opt.fun),float(opt.x),flip)))
        # The objective is Lipschitz in angle: rotating points moves them
        # by at most R times angular displacement, in both directions.
        angular_error=max(source.radius,target.radius)*delta/2
    best,t,flip=min(fits,key=lambda z:z[0])
    M=affine.rotation(t)@np.diag([-1. if flip else 1.,1.])
    cover=max(source.cover,target.cover)
    # Sampled distance <= continuous Hausdorff <= sampled + cover.
    # Coarse grid Lipschitz lower bound covers the entire orthogonal group.
    lower=max(0.,min(coarse)-angular_error-NUMERICAL_TOL)
    upper=best+cover+NUMERICAL_TOL
    if lower>upper+NUMERICAL_TOL:raise RuntimeError("inconsistent support bounds")
    return {"available":True,"ranks":ranks,"sampled":best,"lower":lower,"upper":upper,
            "quadrature_cover":cover,"angular_lower_bound_error":angular_error,
            "coarse_sampled":min(coarse),"theta":t,"reflection":flip,
            "angles_per_reflection":angles if source.rank==2 else 0,
            **describe_at(source,target,M)}
