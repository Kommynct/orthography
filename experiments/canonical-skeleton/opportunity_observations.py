"""Recover geometric obligations from one state, without its problem generator."""
from fractions import Fraction as F
from itertools import combinations

import numpy as np

from branch_observations import diagnose
from counter_observations import linkage
import feasibility_observations as base
from feasibility_observations import a, b, q, t
from fork_observations import dependence
from response_audit import check


def diff(u,v):
    return (u[0]-v[0],u[1]-v[1])


def dot(u,v):
    return u[0]*v[0]+u[1]*v[1]


def separate(p,q):
    """Prove disjoint interiors, including endpoints against the other interior.

    A nonconstant projection of a Bezier curve lies strictly between the
    extreme projected controls at every interior parameter. In the flat
    case each contact endpoint of the other curve must itself be shared.
    """
    shared = {p[0],p[-1]} & {q[0],q[-1]}
    normals = [(1,0),(0,1)]
    for curve in (p,q):
        for x,y in combinations(curve,2):
            u,v = diff(x,y)
            normals.extend([(u,v),(-v,u)])
    for n in normals:
        if n==(0,0):
            continue
        l,r = ([dot(x,n) for x in w] for w in (p,q))
        if max(l)<min(r) or max(r)<min(l):
            return True
        for x,y,u,v in ((l,r,p,q),(r,l,q,p)):
            if max(x)!=min(y):
                continue
            if min(x)<max(x) and min(y)<max(y):
                return True
            if min(x)==max(x) and min(y)<max(y):
                if all(v[i] in shared or y[i]>min(y) for i in (0,-1)):
                    return True
            if min(y)==max(y) and min(x)<max(x):
                if all(u[i] in shared or x[i]<max(x) for i in (0,-1)):
                    return True
    return False


def embedding(graph):
    pts = [tuple(map(F,p)) for p in graph.nodes[:,:2]]
    curves = [tuple(tuple(map(F,z)) for z in p) for p,_ in a.curves(graph)]
    failures = []
    if len(set(pts))!=len(pts):
        failures.append(["coincident nodes"])
    for i,p in enumerate(curves):
        axis = diff(p[3],p[0])
        if axis==(0,0) or any(dot(diff(p[h+1],p[h]),axis)<0 for h in range(3)):
            failures.append(["injectivity",i])
    for i,h in combinations(range(len(curves)),2):
        if not separate(curves[i],curves[h]):
            failures.append(["contact",i,h])
    return curves,failures


def symmetry(curves):
    """Unique extrema constrain the center, including for uneven parameterizations."""
    points = [v for p in curves for v in p]
    sums = []
    for j in range(2):
        ends = []
        for which in (min,max):
            m = which(x[j] for x in points)
            poles = {x for p in curves for x in (p[0],p[-1]) if x[j]==m}
            if len(poles)!=1 or any(all(x[j]==m for x in p) for p in curves):
                return None
            ends.append(poles.pop())
        sums.append(tuple(x+y for x,y in zip(*ends,strict=True)))
    if sums[0]!=sums[1]:
        return False
    bank = set(curves)|{p[::-1] for p in curves}
    if all(tuple(diff(sums[0],v) for v in p) in bank for p in curves):
        return True
    return None


def facts(state):
    g = state.graph
    curves,unknown = embedding(g)
    info = b.incidence(g)
    k,n = int(info["cycles"]),int(info["terminals"])
    xy = g.nodes[:,:2]
    degree = info["degrees"]
    hubs = sorted(np.flatnonzero(degree>=3),key=lambda i:xy[i,0])
    tips = list(np.flatnonzero(degree==1))
    check(info["components"]==1 and k in (0,1,2) and np.all((degree>0)&(degree<=3)),
          "outside connected observation domain")
    key = [n,k]
    probes = {f"node_{i}":[xy[i].tolist(),True] for i in range(len(xy)) if degree[i]>=2}
    sites,poles,rays = xy[hubs],[],[]
    if k==0:
        check(not g.handles.any() and n in (2,3),"linear control required")
        if n==3:
            check(len(hubs)==1 and len(xy)==4,"one junction")
            key.extend(map(str,dependence(xy[hubs+tips])))
            r = xy[tips]-sites[0]
            rays = (r/np.linalg.norm(r,axis=1)[:,None]).tolist()
        else:
            check(np.ptp(xy[:,1])==0,"chord orientation")
            probes["middle"] = [xy[tips].mean(0).tolist(),True]
    elif n==0 and not hubs:
        check(k==1,"closed path")
        # A polynomial cubic contains a nontrivial straight interval iff
        # all its controls are collinear. Any invertible affine map preserves this.
        def linear(p):
            x,y = diff(p[-1],p[0])
            return all(dot((-y,x),diff(v,p[0]))==0 for v in p[1:3])
        if any(linear(p) for p in curves):
            key.append("contains segment")
        else:
            result = symmetry(curves)
            if result is None:
                unknown.append(["central symmetry"])
            key.append(result)
    else:
        check(len(hubs)==k and n+k==2,"attachment domain")
        order = np.argsort(xy[:,0])
        if n:
            check(xy[tips[0],0]>sites[0,0],"outward tip")
        poles = xy[[order[0],order[-1]][:k]].tolist()
        probes["link"] = [xy[hubs+tips].mean(0).tolist(),True]
    return dict(key=key,incidence=info,sites=sites.tolist(),poles=poles,rays=rays,
                probes=probes,uncertified=unknown)


def landmarks(ax,switches):
    return dict(ax["probes"],**{f"switch_{j}":item for j,item in enumerate(switches)})


def observe(z,ax,switches):
    sites,rays = np.array(ax["sites"]),np.array(ax["rays"])
    terminals,holes = ax["key"][:2]
    expect = (terminals,list(sites))
    probes = landmarks(ax,switches)
    kept = np.empty((33,3,2),bool)
    rows = []
    for p,(delta,desc) in enumerate(zip(t.PHASES,z["phases"],strict=True)):
        ink = desc["ink"]
        for k,(size,stages) in enumerate(zip(q.sr.SIZES,b.d.optical(desc),strict=True)):
            frame = a.vc.inverse_frame(ink,size)
            def values(feature):
                return [b.observe(image,None if j<2 else frame,feature)
                        for j,image in enumerate((ink,*stages))]
            result = {label:dict(point=point,expected=want,values=values(np.asarray(point)+delta))
                      for label,(point,want) in probes.items()}
            extraction = []
            for mask in stages[-2:]:
                e = b.extracted(mask,frame,delta,expect)
                if len(rays):
                    e["link"] = t.c3.terminal_view(mask,frame,sites[0]+delta,rays)
                elif len(sites):
                    e["link"] = dict(linked=linkage(mask,frame,sites+delta,np.asarray(ax["poles"])+delta))
                elif terminals==2:
                    pts = set(map(tuple,np.argwhere(mask)))
                    tips = sorted(frame(v)[0] for v in pts if len(q.sr.sk._neighbors(v,pts))==1)
                    mid = probes["middle"][0][0]+delta[0]
                    e["straddle"] = bool(len(tips)==2 and tips[0]<mid<tips[1])
                extraction.append(e)
            row = dict(offset=delta,size=size,values=values("topology"),probes=result,extraction=extraction)
            kept[p,k] = diagnose(row,(1,holes))
            rows.append(row)
    return rows,kept


def guards(group,switches):
    axes = [facts(z["s"]) for z in group]
    result = base.guards(group,describe_axis=lambda s,i:axes[i],
                         observe=lambda z,i:observe(z,axes[i],switches[i]),
                         holes=tuple(a["key"][1] for a in axes))
    result["switches"] = switches
    for i,axis in enumerate(axes):
        if axis["uncertified"]:
            result["unresolved"].append([i,"axis"])
            result["passed"] = False
    return result
