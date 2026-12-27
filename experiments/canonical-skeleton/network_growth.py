"""Joint redistribution when a terminal becomes a junction.

All edits act on existing incidence. Enlarge the network by growing two
outlets, either free or joined. The common displacement is solved on the
whole axis before export. Only the physical evaluations decide eligibility.
"""
from math import floor, pi

import numpy as np

from elastic_edit import a, atlas, curve, fit, q, spread, unit


def normal(d):
    return np.array([-d[1],d[0]])


def project(state,d,width):
    """Contract along the new link first, keeping transverse clearance if possible."""
    g = state.graph
    xy,_ = a.arc_data(g)
    # arc_data uses equal parameter intervals on every edge. Rebuild each
    # interval velocity so its length changes with the candidate contraction.
    vel = np.vstack([np.diff(q.c.bezier(65)@p,axis=0) for p,_ in a.curves(g)])
    def shift(u,k):
        return u+(k-1.)*(u@d)[...,None]*d
    def feasible(k):
        p = shift(xy-12.,k)
        weight = np.linalg.norm(shift(vel,k),axis=1)
        p -= np.average(p,axis=0,weights=weight)
        r = np.linalg.norm(p/[9.,9.2],axis=1)
        return (np.average(np.maximum(r-.55,0.)**2,weights=weight)
                <=.80*q.LIMITS["generated_peripheral"][0] and
                2*weight.sum()*width<=69.9)
    lo,hi = .68,1.
    if feasible(hi):
        lo = hi
    else:
        for _ in range(20):
            k = (lo+hi)/2
            if feasible(k):
                lo = k
            else:
                hi = k
    pts = g.nodes.copy()
    pts[:,:2] = 12.+shift(pts[:,:2]-12.,lo)
    moved = state.replace_graph(a.Graph(pts,g.edges,shift(g.handles,lo)))
    return fit(moved),lo


def returning(state,root,d,width,radius,drive):
    """Open a new return on the existing endpoint with the anchored path solver."""
    x = state.graph.nodes[root].copy()
    y = x.copy()
    # Use the transverse aperture to set width across the chord. Resolve
    # the number of spans from radius and thickness before stretching.
    base = min(radius,3.5*width)
    y[:2] += 2*base*d
    make,n,_,_ = curve.coupled_chart(x,y)
    load = .20*drive*np.cos(np.arange(1,n+1))/np.sqrt(n)
    cubics,knots,_ = make(load)
    h = radius/base
    idx = len(knots)//2
    at = root
    for k in range(len(knots)):
        z = cubics[(k+idx)%len(knots)]
        pts = x[:2]+h*(z-x[:2])
        dest = root if k==len(knots)-1 else None
        state,(_,at) = state.insert(pts,[x[2],x[2]],(at,dest))
    return state


def resize(state,root,width,radius):
    """Resample a retained free return at physical spacing, anchored at root.

    Interpolate actual arc coordinates with a small, periodic smoothing.
    No cycle count or regularity judgment relies on the interpolation.
    """
    g = state.graph
    p, = atlas(g).paths
    curves = list(a.curves(g))
    begin = p.vertices.index(root)
    samples = []
    for h in range(len(p.edges)):
        k = (begin+h)%len(p.edges)
        cubic = curves[p.edges[k]][0]
        samples.extend((q.c.bezier(65)@(cubic if p.forward[k] else cubic[::-1]))[:-1])
    xy = np.asarray([*samples,samples[0]])
    t = np.r_[0.,np.cumsum(np.linalg.norm(np.diff(xy,axis=0),axis=1))]
    count = max(5,floor(2*pi*radius/(3.*width)))
    u = t[-1]*np.arange(count)/count
    y = np.column_stack([np.interp(u,t,c) for c in xy.T])
    y = .76*y+.12*(np.roll(y,1,axis=0)+np.roll(y,-1,axis=0))
    origin = y.mean(0)
    d = unit(y[0]-origin)
    y = xy[0]+radius*(y-y[0])/np.mean(np.linalg.norm(y-origin,axis=1))
    tangent = np.roll(y,-1,axis=0)-np.roll(y,1,axis=0)
    tangent *= (2*pi*radius/(3*count))/np.linalg.norm(tangent,axis=1)[:,None]
    nodes = np.column_stack([y,np.full(count,width)])
    edges = tuple((k,(k+1)%count) for k in range(count))
    handles = np.array([a.as_handle(np.array([y[j],y[j]+tangent[j],y[k]-tangent[k],y[k]]))
                        for j,k in edges])
    return state.replace_graph(a.Graph(nodes,edges,handles)),0,d


def fork(state,root,d,width,drive,tilt):
    """Allocate separated angular sectors on the outward side of a terminal."""
    x = state.graph.nodes[root,:2]
    for sign in (-1.,1.):
        angle = sign*(pi/3+.18*drive)+.09*tilt
        v = np.cos(angle)*d+np.sin(angle)*normal(d)
        length = (5.6+.45*sign*tilt+.3*drive)*width
        pts = np.asarray(q.c.line(x,x+length*v))
        pts[1:3] += (.065*sign*drive*length)*normal(v)
        state,_ = state.insert(pts,[width,max(.875,width*(1.+.04*sign*tilt))],(root,None))
    return state


def grow(state,join,coeff,loss,pressure):
    """Reallocate the longest terminal chain and grow from its exposed ends."""
    x,y,z = coeff
    drive = float(np.tanh(x+.35*y+pressure))
    tilt = float(np.tanh(z-.3*x))
    degree = np.bincount(np.ravel(state.graph.edges))
    created = not np.any(degree==1)
    if created:
        state = spread(state,drive)
    g = state.graph
    degree = np.bincount(np.ravel(g.edges))
    options = [p for p in atlas(g).paths if min(degree[p.vertices[0]],degree[p.vertices[-1]])==1]
    p = max(options,key=lambda u:u.length)
    i,j = p.vertices[0],p.vertices[-1]
    if degree[j]!=1:
        i,j = j,i
    start,end = g.nodes[[i,j],:2]
    d = unit(end-start)
    old = float(np.mean((p.points-start)@normal(d))/p.length)
    free = bool(degree[i]==1)
    body = state.delete(p.edges)
    root = None
    # Use the existing optical scale. Leave a radius of open space after blur.
    sigma = max(24.*b/s for b,s in zip(q.c.CFG["simplification_blurs"],q.sr.SIZES,strict=True))
    width = (.90 if join else .96)+.022*tilt-.024*loss
    width = float(max(.875,width))
    radius = width+1.+1.31*sigma
    returning_body = False
    if not free:
        root, = np.flatnonzero(np.all(body.graph.nodes[:,:2]==start,axis=1))
        root = int(root)
        remaining = body.graph
        returning_body = bool((np.bincount(np.ravel(remaining.edges))==2).all())
        if returning_body:
            body,root,d = resize(body,root,width,radius*(1.+.04*old))
        else:
            # Existing junctions stay shared. Retain nonparticipating links.
            nodes = remaining.nodes.copy()
            nodes[:,2] = np.clip(width+.13*(nodes[:,2]-np.mean(nodes[:,2])),.875,1.48)
            nodes[root,2] = width
            body = body.replace_graph(a.Graph(nodes,remaining.edges,remaining.handles.copy()))
        start = body.graph.nodes[root,:2]
    gap = (2.5+.24*drive if join and (free or returning_body) else 4.6+.35*drive)
    length = float(gap*width+.15*sigma+.07*min(3.,p.length))
    points = np.asarray(q.c.line(start,start+length*d))
    points[1:3] += (length*(.18*old+.035*tilt))*normal(d)
    body,(u,v) = body.insert(points,[width,width],(root,None))
    sites = [(v,d,1.)]
    if free:
        sites.append((u,-d,-1.))
    for node,ray,sign in sites:
        if join:
            size = radius*(1.+sign*.028*tilt)
            body = returning(body,node,ray,width,size,sign*drive)
        else:
            body = fork(body,node,ray,width,sign*drive,tilt)
    result,scale = project(body,d,width)
    return result,dict(action="join" if join else "branch",pressure=pressure,observed_loss=loss,
        inserted=created,link=p.edges,outlets=len(sites),retained_return=returning_body,
        drive=drive,tilt=tilt,width=width,radius=radius,reach=length,contraction=scale)
