"""Transport turning demand jointly through the measured conflict graph."""
from itertools import combinations
from math import fsum, pi

import numpy as np

from elastic_edit import a, atlas, q, unit
from shared_wall import fit_network


def stress(current,table):
    """Reuse every already available nominal channel between two members."""
    n = len(current)
    pairs = {tuple(sorted((u[0],v[0]))) for u,v in table.forward}
    weight = np.zeros((n,n))
    samples = np.zeros((n,n),int)
    before = table.units
    for i,j in combinations(range(n),2):
        values = [p for p in pairs if {k%n for k in p}=={i,j}]
        live = tuple(sorted((current[i],current[j])))
        assert live in values
        load = {p:fsum(float(x)**12 for x in table.rows(*p)) for p in values}
        samples[i,j] = samples[j,i] = len(values)
        weight[i,j] = weight[j,i] = load[live]+fsum(load.values())/len(values)
    assert table.units==before
    return weight,samples


def spread_load(signal,weight):
    """Synchronous repulsion. The full neighborhood, including passes, matters."""
    initial = signal[:,2]+.21*signal[:,0]-.15*signal[:,1]
    history = [np.tanh(initial)]
    for _ in range(6):
        now = history[-1]
        impulse = []
        for i,w in enumerate(weight):
            d = now[i]-now
            v = fsum(w*d/(.09+d*d))
            impulse.append(v/max(1.e-12,fsum(w)))
        history.append(.5*(now+np.tanh(1.45*initial+.95*np.asarray(impulse))))
    return np.asarray(history)


def bend(state,signal,amount):
    """Vary travel at existing knots of a single open chain with either traversal."""
    g = state.graph
    path, = atlas(g).paths
    ids = np.asarray(path.vertices)
    n = len(path.edges)
    if ids[0]==ids[-1] or n<2:
        raise ValueError("need an open path with a movable knot")
    source = g.nodes[ids,:2]
    chord = unit(source[-1]-source[0])
    normal = np.asarray([-chord[1],chord[0]])
    depth = (source-source[0])@normal
    side = -np.sign(depth[np.argmax(abs(depth))]) or (1. if signal[0]>=0 else -1.)
    # Each knot can borrow reach from both incident spans. Retain variation
    # in their lengths and in how much turning they previously carried.
    segment = np.diff(source,axis=0)
    old = a.arc_data(g)[1].reshape(-1,64).sum(1)[list(path.edges)]
    blur = max(24.*b/s for b,s in zip(q.c.CFG["simplification_blurs"],q.sr.SIZES,strict=True))
    width = .955+.026*signal[0]+.042*(1.-amount)
    length = old.sum()*(1.+.95*amount)
    shares = np.sqrt(old)
    steps = length*shares/shares.sum()
    tangent = segment/np.linalg.norm(segment,axis=1)[:,None]
    change = np.linalg.norm(np.diff(tangent,axis=0),axis=1)
    room = np.minimum(steps[:-1],steps[1:])
    capacity = 2.*np.arctan(room/(blur+width))
    loads = capacity*(1.+.15*change)
    loads /= loads.sum()
    coord = np.r_[0.,np.cumsum(loads)]-.5
    # Positive axial travel keeps the two terminal neighborhoods apart
    # before the common projection. Report the achieved gap after projection.
    gap = min(.85*length,2*(width+1.+blur))
    lo,hi = 0.,min(2*pi,float(np.min(capacity/loads)))
    for _ in range(24):
        trial = .5*(lo+hi)
        if steps@np.cos(trial*coord)>=gap:
            lo = trial
        else:
            hi = trial
    turn = float(amount*side*lo)
    angles = turn*coord
    directions = np.cos(angles)[:,None]*chord+np.sin(angles)[:,None]*normal
    xy = np.vstack((np.zeros(2),np.cumsum(steps[:,None]*directions,axis=0)))
    u = np.r_[0.,np.cumsum(steps)]/length
    radii = width+.041*signal[1]*(u-.5)
    radii[1:-1] -= .055*amount*loads
    nodes = g.nodes.copy()
    nodes[ids,:2] = xy
    nodes[ids,2] = radii
    handles = g.handles.copy()
    # Share the position and radius. Vary tangent continuity according to
    # the physical length available on the two sides of each joint.
    soft = blur/(blur+room)
    offset = soft*np.diff(angles)*.5
    headings = np.column_stack((angles+np.r_[0.,-offset],angles+np.r_[offset,0.]))
    for k,(edge,direct) in enumerate(zip(path.edges,path.forward,strict=True)):
        head = headings[k]
        slopes = (np.cos(head)[:,None]*chord+np.sin(head)[:,None]*normal)*steps[k]/3.
        x,y = xy[k:k+2]
        control = np.stack([x,x+slopes[0],y-slopes[1],y])
        handles[edge] = a.as_handle(control if direct else control[::-1])
    fitted,factor,mass,rim = fit_network(a.Graph(nodes,g.edges,handles))
    result = q.center(state.replace_graph(fitted))
    return result,dict(mode="joint bend",amount=amount,vertices=ids,old=old,blur=blur,
        steps=steps,width=width,loads=loads,capacity=capacity,gap=gap,limit=lo,
        turn=turn,soft=soft,factor=factor,predicted_mass=mass,predicted_peripheral=rim,
        travel=factor*float(xy[-1]@chord),separation=factor*np.linalg.norm(xy[-1]))


def plan(signal,start,current,log):
    weight,samples = stress(current,log.table)
    history = spread_load(signal,weight)
    result = []
    for i,k in enumerate(start):
        s,info = bend(log.items[k]["s"],signal[i],.5*(1.+history[-1,i]))
        info.update(weights=weight[i],samples=samples[i],history=history[:,i])
        result.append((s,info))
    return result
