"""Redistribute an existing opening across one shared, movable path.

The free state remains the representation. The pressure calculation here
is a construction direction. It cannot certify optical or physical support.
"""
import numpy as np

from elastic_edit import a,atlas,q,unit
from path_allocation import allocate


def samples(g,path):
    """Walk the inherited cubic path in its own orientation."""
    curves = list(a.curves(g))
    chunks = []
    for e,direct in zip(path.edges,path.forward,strict=True):
        p = curves[e][0]
        chunks.append((q.c.bezier(65)@(p if direct else p[::-1]))[:-1])
    return np.vstack(chunks)


def arcs(points,i,j):
    rolled = np.roll(points,-64*i,axis=0)
    mid = ((j-i)*64)%len(points)
    return rolled[:mid+1],np.vstack([rolled[mid:],rolled[0]])


def contacts(points,signal,load,blur):
    """Try both directions of every internal chord between non-adjacent knots."""
    n = len(points)//64
    out = []
    for i in range(n):
        for step in range(2,n-1):
            j = (i+step)%n
            sides = arcs(points,i,j)
            u,v = sides[0][[0,-1]]
            along = unit(v-u)
            normal = np.array([-along[1],along[0]])
            origin = .5*(u+v)
            if np.mean((sides[0]-origin)@normal)<0:
                normal *= -1.
            depths,clearance,lengths = [],[],[]
            for side,ray in zip(sides,(normal,-normal),strict=True):
                depth = ((side-origin)@ray).max()
                probe = origin+.5*depth*ray
                gap = min(.5*depth,np.linalg.norm(points-probe,axis=1).min())
                depths.append(depth)
                lengths.append(np.linalg.norm(np.diff(side,axis=0),axis=1).sum())
                clearance.append(gap)
            # Estimate room on both sides after adding the new wall. Also
            # account for movable length and incident pressure, including passes.
            merit = (min(clearance)+.16*sum(clearance)+.04*load["pressure"]*min(lengths)
                     +blur*(.11*(signal[:2]@normal)+.035*(signal[:2]@along)))
            out.append(dict(i=i,j=j,along=along,normal=normal,depths=depths,
                       lengths=lengths,clearance=clearance,merit=merit))
    return sorted(out,key=lambda r:(r["merit"],r["i"],r["j"]),reverse=True)


def press(sides,site,height,room,offset,blur,width):
    """Move actual arc samples away from two pressure centers, then remesh.

    Share interpolation sites at both contacts. Keep uneven lengths,
    tangents, displacements and curvature around the original contour.
    """
    u,v = sides[0][[0,-1]]
    origin = .5*(u+v)
    half = .5*np.linalg.norm(v-u)
    spans = []
    for i,p in enumerate(sides):
        sign = 1-2*i
        gap = room[i]
        x = (p-origin)@site["normal"]*((2*gap+.08*blur)/site["depths"][i])
        y = (p-origin)@site["along"]*(height/half)
        center = np.array([sign*(gap+.036*blur),offset[i]])
        xy = np.column_stack([x,y])
        delta = xy-center
        distance = np.linalg.norm(delta,axis=1)
        short = gap-distance
        push = .5*(short+np.hypot(short,.14*blur))
        xy += delta*(push/np.maximum(distance,1.e-8))[:,None]
        xy[[0,-1]] = [[0.,-sign*height],[0.,sign*height]]
        t = np.r_[0.,np.cumsum(np.linalg.norm(np.diff(xy,axis=0),axis=1))]
        count = max(3,int(t[-1]/(2.59*width)))
        spans.append(np.column_stack([np.interp(np.linspace(0.,t[-1],count+1)[:-1],t,w)
                                      for w in xy.T]))
    return np.vstack(spans),len(spans[0])


def network(points,end,site,width,bend,taper):
    """Hermite interpolation on a moving mesh. Each junction exists once."""
    n = len(points)
    frame = np.stack([site["normal"],site["along"]])
    xy = points@frame
    radius = np.maximum(.854,width+.014*taper*points[:,1]/np.max(abs(points[:,1])))
    nodes = np.column_stack([xy,radius])
    chord = np.roll(xy,-1,axis=0)-xy
    lengths = np.linalg.norm(chord,axis=1)
    ray = chord/lengths[:,None]
    tangent = np.vstack([unit(ray[i-1]+ray[i]) for i in range(n)])
    edges,handles = [],[]
    for i in range(n):
        j = (i+1)%n
        p,r = xy[i],xy[j]
        scale = lengths[i]/3.
        edges.append((i,j))
        handles.append(a.as_handle(np.stack([p,p+scale*tangent[i],r-scale*tangent[j],r])))
    wall = np.asarray(q.c.line(xy[0],xy[end]))
    wall[1:3] += bend*frame[0]
    edges.append((0,end))
    handles.append(a.as_handle(wall))
    return a.Graph(nodes,tuple(edges),np.stack(handles))


def fit_network(g):
    """Project once for sweep and bisect for the peripheral ceiling."""
    p,w = a.arc_data(g)
    p -= np.average(p,axis=0,weights=w)
    r = np.linalg.norm(p/[9.,9.2],axis=1)
    length = w.reshape(-1,64)
    radii = g.nodes[np.array(g.edges),2]
    grid = (np.arange(64)+.5)/64
    mass = 2*np.sum(length*(radii[:,:1]*(1.-grid)+radii[:,1:]*grid))
    def rim(s):
        return np.average(np.maximum(s*r-.55,0.)**2,weights=w)
    lo,hi = 0.,min(1.045,72./mass)
    for _ in range(18):
        middle = .5*(lo+hi)
        if rim(middle)<=.94*q.LIMITS["generated_peripheral"][0]:
            lo = middle
        else:
            hi = middle
    nodes = g.nodes.copy()
    nodes[:,:2] = 12.+lo*nodes[:,:2]
    return a.Graph(nodes,g.edges,lo*g.handles),lo,float(lo*mass),float(rim(lo))


def redistribute(state,signal,load,missing):
    g = state.graph
    paths = atlas(g).paths
    loops = [p for p in paths if p.vertices[0]==p.vertices[-1]]
    if not loops:
        return allocate(state,signal,load,missing)
    path, = loops
    old = samples(g,path)
    blur = max(24.*b/s for b,s in zip(q.c.CFG["simplification_blurs"],q.sr.SIZES,strict=True))
    options = contacts(old,signal,load,blur)
    site = options[0]
    assert min(site["depths"])>1.e-6
    sides = arcs(old,site["i"],site["j"])
    donor = sum(p.length for p in paths if p is not path)
    length = sum(site["lengths"])
    force = np.tanh(3.*(load["pressure"]-.25)+load["peak"]-.74+.5*bool(missing))
    width = float(np.clip(.875+.012*signal[2]-.013*force,.858,.91))
    reserve = 72./(2*width)-length-donor
    skew = np.tanh(.61*signal[0]+.32*force+
                   (site["lengths"][0]-site["lengths"][1])/length)
    tilt = np.tanh(.58*signal[1]-.37*signal[2]+.25*force)
    room = width+1.+blur*(1.12+.056*skew*np.array([1.,-1.]))
    offset = blur*np.array([.12*tilt,-.11*skew])
    height = room.mean()+blur*(.41+.14*tilt+.13*np.tanh(reserve/length))
    points,end = press(sides,site,height,room,offset,blur,width)
    raw = network(points,end,site,width,.11*blur*(tilt+.4*skew),tilt)
    graph,factor,mass,rim = fit_network(raw)
    trial = q.center(state.replace_graph(graph))
    return trial,dict(action="share wall",load=load,missing=missing,options=options,
        vertices=path.vertices[:-1],donor=donor,retained=length,blur=blur,
        width=width,room=room,offset=offset,height=height,factor=factor,
        predicted_mass=mass,predicted_peripheral=rim,contacts=[0,end])
