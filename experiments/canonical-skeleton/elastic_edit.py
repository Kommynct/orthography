"""Set-relative finite directions on an existing graph. No letter or template inputs."""
import math

import numpy as np

from adaptive_axes import chains
import autonomous_free_geometry as q
import block_search as blocks
import path_response as curve

# The same numerical sources use injected library bindings in the recovery isolate.
curve.np,curve.math = np,math
blocks.np,blocks.math,blocks.coupled_chart = np,math,curve.coupled_chart
a = q.a


def unit(v):
    length = np.linalg.norm(v)
    if length<1e-9:
        raise ValueError("indeterminate direction")
    return v/length


def fit(s,requested=1.):
    """Project axis extent and estimated sweep mass. Only export can check feasibility."""
    g = s.graph
    p,w = a.arc_data(g)
    p = p-np.average(p,axis=0,weights=w)
    r = np.linalg.norm(p/[9.,9.2],axis=1)
    extent = np.ptp(a.dense(g),axis=0).max()
    target = max(requested,(9.3-2*min(g.nodes[:,2]))/extent)
    lo,hi = 0.,target
    limit = .80*q.LIMITS["generated_peripheral"][0]
    for _ in range(20):
        factor = (lo+hi)/2
        if np.average(np.maximum(factor*r-.55,0.)**2,weights=w)<=limit:
            lo = factor
        else:
            hi = factor
    factor = min(target,lo,72./(2*.88*w.sum()))
    nodes = g.nodes.copy()
    nodes[:,:2] = 12.+factor*(nodes[:,:2]-np.average(g.nodes[:,:2],axis=0))
    scale = min(1.,70./(2*factor*w.sum()*np.mean(nodes[:,2])))
    nodes[:,2] = np.clip(nodes[:,2]*scale,.875,1.48)
    state = s.replace_graph(a.Graph(nodes,g.edges,factor*g.handles))
    return q.center(state)


def atlas(g):
    return chains(g.nodes[:,:2],g.edges)


def bend(s,drive):
    """Slide knots and handles with a continuous normal displacement along each open chain."""
    g = s.graph
    nodes = g.nodes.copy()
    handles = g.handles.copy()
    for p in atlas(g).paths:
        if p.vertices[0]==p.vertices[-1]:
            continue
        xy = p.points
        u = unit(xy[-1]-xy[0])
        normal = np.array([-u[1],u[0]])
        h = p.knots
        t = xy[0]+h[:,None]*(xy[-1]-xy[0])
        target = t+(.24*p.length*drive*np.sin(np.pi*h))[:,None]*normal
        interior = np.asarray(p.vertices[1:-1],int)
        nodes[interior,:2] += .85*(target[1:-1]-xy[1:-1])
        handles[p.edges] *= .15
        if len(p.edges)==1:
            handles[p.edges] += .32*p.length*drive*normal
    nodes[:,2] += .06*drive
    return s.replace_graph(a.Graph(nodes,g.edges,handles))


def spread(s,drive):
    """Insert at an angular void. Relax all free incident rays to share the displacement."""
    g = s.graph
    xy = g.nodes[:,:2]
    degree = np.bincount(np.ravel(g.edges))
    candidates = np.flatnonzero(degree>=2)
    if not len(candidates):
        s,_ = s.split(0,.5)
        return spread(s,drive)
    arms = [set() for _ in xy]
    for i,j in g.edges:
        arms[i].add(j)
        arms[j].add(i)
    free = np.flatnonzero(degree==1)
    arcs = atlas(g).paths
    if len(arcs)==1 and len(free)==2:
        path = arcs[0]
        h = min(range(1,len(path.knots)-1),key=lambda k:abs(path.knots[k]-.5))
        root = path.vertices[h]
        lengths = (path.length*path.knots[h],path.length*(1.-path.knots[h]))
        legs = [path.vertices[h::-1],path.vertices[h:]]
        ends = np.array([xy[v[-1]] for v in legs])
    else:
        # General knot access. Break ties by coordinates, never identity labels.
        def opening(i):
            rays = xy[sorted(arms[i])]-xy[i]
            angles = np.sort(np.arctan2(rays[:,1],rays[:,0]))
            return max(np.diff(np.r_[angles,angles[0]+2*np.pi]))
        root = max(candidates,key=lambda i:(opening(i),drive*(xy[i,0]-12.),xy[i,1]))
        ends = xy[sorted(arms[root])]
        legs = None
    hub = xy[root]
    rays = ends-hub
    phi = np.arctan2(rays[:,1],rays[:,0])
    ids = np.argsort(phi)
    values = phi[ids]
    gaps = np.diff(np.r_[values,values[0]+2*np.pi])
    cut = int(np.argmax(gaps))
    angle = values[cut]+(.5+.04*drive)*gaps[cut]
    nodes,handles = g.nodes.copy(),g.handles.copy()
    width = nodes[root,2]
    length = min(6.*width,np.linalg.norm(xy-12.,axis=1).max())*(1.+.08*drive)
    if legs:
        angles = np.r_[phi,angle]
        order = np.argsort(angles)
        arc = 2*np.pi*np.arange(len(order))/len(order)
        target = arc+np.mean(angles[order]-arc)
        angles[order] += .78*(target-angles[order])
        angle = angles[-1]
        handles *= .15
        length = np.mean(lengths)*(1.+.10*drive)
        for k,v in enumerate(legs):
            d = np.array([np.cos(angles[k]),np.sin(angles[k])])
            points = xy[list(v)]
            ds = np.linalg.norm(np.diff(points,axis=0),axis=1)
            fractions = np.cumsum(ds)/ds.sum()
            fresh = hub+fractions[:,None]*(.65*lengths[k]+.35*length)*d
            nodes[list(v[1:]),:2] = .90*fresh+.10*points[1:]
    updated = s.replace_graph(a.Graph(nodes,g.edges,handles))
    end = hub+length*np.array([np.cos(angle),np.sin(angle)])
    return updated.insert(q.c.line(hub,end),[width,width*(1.-.06*drive)],(int(root),None))[0]


def open_path(s,drive,share):
    """Inflate all or part of a terminal path. Retain any remaining graph and signed material."""
    g = s.graph
    degree = np.bincount(np.ravel(g.edges))
    options = [p for p in atlas(g).paths if 1 in (degree[p.vertices[0]],degree[p.vertices[-1]])]
    if not options:
        raise ValueError("no free end")
    p = max(options,key=lambda x:x.length)
    i,j = p.vertices[0],p.vertices[-1]
    if degree[i]==1 and (degree[j]!=1 or drive<0):
        i,j = j,i
    x,y = g.nodes[[i,j]]
    # Use a movable pole in the old end direction. New spans depend on current physical reach.
    tangent = unit(y[:2]-x[:2])
    measured = p.length
    total = max(measured,1.65*np.linalg.norm(x[:2]-12.))
    body = share*total
    neck = total-body
    if neck<1.55:
        body,neck = total,0.
    root = x.copy()
    root[:2] += neck*tangent
    end = y.copy()
    end[:2] = root[:2]+body*tangent
    grow,dim,_,_ = curve.coupled_chart(root,end)
    z = drive*np.cos(np.arange(1,dim+1))/math.sqrt(dim)
    controls,nodes,_ = grow(z)
    state = s.delete(p.edges)
    attach = None
    if degree[i]>1:
        matches = np.flatnonzero((state.graph.nodes==x).all(axis=1))
        if len(matches)!=1:
            raise ValueError("ambiguous shared endpoint")
        attach = int(matches[0])
    if neck:
        state,(_,attach) = state.insert(q.c.line(x[:2],root[:2]),[x[2],root[2]],(attach,None))
    start = len(nodes)//2
    origin = attach
    for h in range(len(nodes)):
        k = (start+h)%len(nodes)
        u = (k+1)%len(nodes)
        dest = origin if u==start else None
        state,(src,attach) = state.insert(controls[k],nodes[[k,u],2],(attach,dest))
        if h==0:
            origin = src
    return state


def cleave(s,drive):
    """An additional cycle direction for a returning component with no attachments."""
    g = s.graph
    if not (np.bincount(np.ravel(g.edges))==2).all():
        raise ValueError("attached return")
    xy = g.nodes[:,:2]
    distances = np.linalg.norm(xy[:,None,:]-xy[None,:,:],axis=2)
    i,j = np.unravel_index(distances.argmax(),distances.shape)
    center = (xy[i]+xy[j])/2
    direction = unit(xy[i]-xy[j])
    width = max(.875,min(np.mean(g.nodes[:,2]),75./(2*np.pi*13.)))
    # Reserve at least two regular bends and one connector at the new thickness.
    distance = max(distances[i,j],(12.+.5*drive)*width)
    left = np.r_[center-direction*distance/2,width]
    right = np.r_[center+direction*distance/2,width]
    decoder,_ = blocks.variation((True,left,right),s.region(q.v.FINE_TOL).area)
    program = decoder(np.array([drive,.15*drive,-.35*drive]))
    controls = np.array(program["controls"])
    graph = a.Graph(np.array(program["nodes"]),tuple(map(tuple,program["edges"])),
                    np.stack([a.as_handle(p) for p in controls]))
    return s.replace_graph(graph)


def redistribute(s,drive):
    """Relax widths and displace the nodes together, including shared knots."""
    g = s.graph
    nodes = g.nodes.copy()
    phase = np.arctan2(*(nodes[:,:2]-12.).T[::-1])
    field = np.sin(3*phase+drive)
    nodes[:,:2] += (.11*drive*field[:,None])*(nodes[:,:2]-12.)
    nodes[:,2] = np.clip(nodes[:,2]+.12*drive*(1.+field),.875,1.45)
    return s.replace_graph(a.Graph(nodes,g.edges,g.handles.copy()))


def motion(s,axis,index,pressure):
    """One finite poll. Choose its site-local frame from the measured joint pressure."""
    g = s.graph
    degree = np.bincount(np.ravel(g.edges))
    # No absolute positions, orientation tags, slot ID or assigned topology.
    drive = float(np.tanh(axis+pressure))
    phase = 1. if index<3 else -1.
    drive *= phase
    if (degree==2).all():
        sequence = ("cleave","spread","redistribute")
    elif (degree==1).any():
        sequence = ("open","spread","bend")
    else:
        sequence = ("spread","redistribute")
    name = sequence[index%len(sequence)]
    share = float(np.clip(.82+.36*drive,.49,1.))
    meta = dict(coordinate=name,drive=drive,portion=share,pressure=pressure)
    try:
        if name=="open":
            trial = open_path(s,drive,share)
        elif name=="spread":
            trial = spread(s,drive)
        elif name=="cleave":
            trial = cleave(s,drive)
        elif name=="bend":
            trial = bend(s,drive)
        else:
            trial = redistribute(s,drive)
    except ValueError as exc:
        meta.update(unavailable=str(exc),substitute="redistribute")
        trial = redistribute(s,drive)
    return fit(trial),meta
