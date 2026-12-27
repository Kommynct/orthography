"""Coordinate a change in tangent velocity along an existing terminal path."""
from math import pi

import numpy as np

from elastic_edit import a, atlas, fit, open_path, spread, unit


def transport(state,turn,flex,skew,stretch):
    """Integrate length and tangent fields together. A shared root stays attached."""
    g = state.graph
    deg = np.bincount(np.ravel(g.edges))
    options = [p for p in atlas(g).paths if min(deg[p.vertices[0]],deg[p.vertices[-1]])==1]
    if not options:
        raise ValueError("no terminal path")
    p = max(options,key=lambda v:v.length)
    reverse = deg[p.vertices[-1]]!=1
    ids = list(p.vertices[::-1] if reverse else p.vertices)
    edges = p.edges[::-1] if reverse else p.edges
    along = ~p.forward[::-1] if reverse else p.forward
    x,y = g.nodes[ids[0],:2],g.nodes[ids[-1],:2]
    direction = unit(y-x)
    normal = np.array([-direction[1],direction[0]])
    # Give each span the same arclength parameter interval. Actual length density
    # and changes of heading are continuous. Both curvature signs can occur.
    count = len(edges)
    u = np.linspace(0.,1.,2*count+1)
    angle = turn*(u-.5)+flex*np.cos(2*pi*u)+skew*np.sin(pi*u)
    speed = stretch*p.length*(1.+.22*skew*(2*u-1.))
    tangent = np.cos(angle)[:,None]*direction+np.sin(angle)[:,None]*normal
    step = speed[:,None]*tangent/count
    chords = (step[:-1:2]+4*step[1::2]+step[2::2])/6
    nodes = g.nodes.copy()
    nodes[ids[1:],:2] = x+np.cumsum(chords,axis=0)
    nodes[ids[1:],2] = np.clip(nodes[ids[1:],2]+.10*skew*u[2::2],.875,1.48)
    handles = g.handles.copy()
    for n,(k,forward) in enumerate(zip(edges,along,strict=True)):
        start,end = nodes[ids[n:n+2],:2]
        cubic = np.stack([start,start+step[n*2]/3,end-step[n*2+2]/3,end])
        handles[k] = a.as_handle(cubic if forward else cubic[::-1])
    return state.replace_graph(a.Graph(nodes,g.edges,handles))


def displace(state,wave,coeff,pressure):
    """One direction of a collective finite poll about a shared linearization point."""
    z,t,h = np.roll(coeff,1-wave)
    drive = float(np.clip(z+.45*pressure,-1.,1.))
    meta = dict(drive=drive,pressure=pressure)
    if wave==1:
        # Permit a whole return or a return with remaining free path.
        share = min(1.,.94+.40*drive)
        if (1.-share)*atlas(state.graph).paths[0].length<2.8*state.graph.nodes[:,2].mean():
            share = 1.
        changed = open_path(state,.62*drive,share)
        meta.update(mode="inflate",share=share)
    elif wave==2:
        changed = spread(state,drive)
        meta.update(mode="insert")
    else:
        if wave==3:
            size = (1.+drive)/2.
            turn = 4.5*size
            flex = .16*t*size
            skew = .31*h*size
            stretch = 1.+.59*size
        elif wave==4:
            turn = .7*t
            flex = 1.37+.29*drive
            skew = .36*h
            stretch = 1.78+.13*drive
        else:
            raise ValueError("unknown wave")
        changed = transport(state,turn,flex,skew,stretch)
        meta.update(mode="transport",turn=turn,flex=flex,skew=skew,stretch=stretch)
    return fit(changed),meta
