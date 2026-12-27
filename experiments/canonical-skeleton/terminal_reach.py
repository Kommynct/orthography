"""Continuous redistribution along terminal paths, guided by the active edge.

Work in physical tangent and length coordinates. A trial is one edit to the
current network. No rendered stencil, reference geometry or inventory roles.
"""
from math import pi

import numpy as np

from elastic_edit import a, atlas, fit, spread, unit


def integrate(count,direction,length,turn,taper=0.,bias=0.,skew=0.):
    """A smooth velocity field with variable turn density up to zero at the tips."""
    if count<1 or not (length>0 and 0<=taper<=1 and abs(skew)<1):
        raise ValueError("invalid field")
    u = np.linspace(0.,1.,2*count+1)
    phase = u-.5-taper*np.sin(2*pi*u)/(2*pi)
    angle = turn*phase+bias
    speed = length*(1.+skew*(2*u-1.))/count
    normal = np.array([-direction[1],direction[0]])
    step = speed[:,None]*(np.cos(angle)[:,None]*direction+np.sin(angle)[:,None]*normal)
    chords = (step[:-1:2]+4*step[1::2]+step[2::2])/6
    return chords,step[::2]


def aperture(count,direction,ratio,taper,skew):
    """Invert the projected displacement, monotone up to a complete turn."""
    if count<2 or not 0.<ratio<1.:
        raise ValueError("aperture")
    lo,hi = 0.,2*pi
    for _ in range(28):
        v = (lo+hi)/2
        chords,_ = integrate(count,direction,1.,v,taper,skew=skew)
        if chords.sum(0)@direction>ratio:
            lo = v
        else:
            hi = v
    return (lo+hi)/2


def place(nodes,handles,p,reverse,chords,tangent):
    ids = list(p.vertices[::-1] if reverse else p.vertices)
    edges = p.edges[::-1] if reverse else p.edges
    forward = ~p.forward[::-1] if reverse else p.forward
    nodes[ids[1:],:2] = nodes[ids[0],:2]+np.cumsum(chords,axis=0)
    for k,(edge,direct) in enumerate(zip(edges,forward,strict=True)):
        x,y = nodes[ids[k:k+2],:2]
        controls = np.stack([x,x+tangent[k]/3,y-tangent[k+1]/3,y])
        handles[edge] = a.as_handle(controls if direct else controls[::-1])


def restore(state,value,coeff,loss,pressure):
    """Allocate path length to separate tips or to restore links from shared nodes."""
    x,y,z = coeff
    g = state.graph
    degree = np.bincount(np.ravel(g.edges))
    created = not np.any(degree==1)
    if created:
        # No terminal degree of freedom. Open one in the widest available void.
        state = spread(state,float(.6*x+.4*pressure))
        g = state.graph
        degree = np.bincount(np.ravel(g.edges))
    nodes = g.nodes.copy()
    handles = g.handles.copy()
    # Allow some width variation while reserving room for blur and erosion.
    mean = np.mean(nodes[:,2])
    nominal = .93+.03*y-.03*loss
    nodes[:,2] = np.clip(nominal+.18*(nodes[:,2]-mean),.875,1.45)
    paths = atlas(g).paths
    detail = []
    for p in paths:
        i,j = p.vertices[0],p.vertices[-1]
        if min(degree[i],degree[j])!=1:
            continue
        rev = degree[j]!=1
        if rev:
            i,j = j,i
        d = unit(nodes[j,:2]-nodes[i,:2])
        m = len(p.edges)
        if degree[i]==1:
            # Preserve signed orientation of the largest excursion about the chord.
            normal = np.array([-d[1],d[0]])
            depth = (p.points-p.points[0])@normal
            sign = -np.sign(depth[np.argmax(abs(depth))]) or (1. if x>=0 else -1.)
            skew = .055*y
            taper = float(np.clip(.51+.14*z+.22*loss-.14*value,0.,1.))
            ratio = .405-.15*value+.035*x-.025*pressure
            length = max(p.length,24.*nominal)
            turn = sign*aperture(m,d,ratio,taper,skew)
            bias = 0.
        else:
            # All attached terminal links share the same reach change. The root,
            # incidence, and any closed part stay fixed before common projection.
            target = (6.1+1.75*value+.3*pressure+.4*loss)*nominal
            length = .26*p.length+.74*target
            # Smooth fan displacement respects the current branch directions.
            moment = d@np.array([x,y])
            turn = (.48*value+.09*z)*moment
            bias = .13*(x*d[1]-y*d[0])*(1.+.5*value)
            taper,skew = .25,.045*z
            ratio = None
        chords,steps = integrate(m,d,length,turn,taper,bias,skew)
        place(nodes,handles,p,rev,chords,steps)
        detail.append(dict(edges=p.edges,root=i,tip=j,ratio=ratio,length=length,
                      turn=turn,taper=taper,bias=bias,skew=skew))
    if not detail:
        raise ValueError("unavailable terminal displacement")
    changed = state.replace_graph(a.Graph(nodes,g.edges,handles))
    trial = fit(changed,1.18)
    return trial,dict(step=value,inserted=created,observed_loss=loss,
                      pressure=pressure,width=nominal,paths=detail)
