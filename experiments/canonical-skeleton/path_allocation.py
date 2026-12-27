"""Transfer material to an exposed path, reserving space for a new return.

One construction coordinate for a connected network. This is an intervention,
not a geometry restriction or a certificate. Neither audit panels nor answers
enter these calculations.
"""
from math import floor, pi

import numpy as np

from elastic_edit import a, atlas, q, unit


def sites(g,signal,pressure,blur):
    """Consider both orientations of a free chain, or every knot if tipless."""
    deg = np.bincount(np.ravel(g.edges))
    xy = g.nodes[:,:2]
    p,w = a.arc_data(g)
    center = np.average(p,axis=0,weights=w)
    options = []
    for path in atlas(g).paths:
        for ids in (path.vertices,path.vertices[::-1]):
            i,j = ids[0],ids[-1]
            if deg[j]==1:
                options.append((i,j,list(map(int,path.edges)),path.length))
    if not options:
        options.extend((i,i,[],0.) for i in range(len(xy)))
    out = []
    for i,j,edges,length in options:
        x,y = xy[[i,j]]
        ray = y-x if edges else y-center
        if np.linalg.norm(ray)<1.e-8:
            continue
        d = unit(ray)
        v = np.array([-d[1],d[0]])
        other = np.delete(p.reshape(-1,64,2),edges,axis=0).reshape(-1,2) if edges else p
        # Clearance along the exposed side, ignoring the reallocatable part.
        size = g.nodes[j,2]+1.+blur
        target = x+(2*blur+size)*d
        clear = np.linalg.norm(other-target,axis=1).min() if len(other) else 2*size
        bend = float(np.mean((p.reshape(-1,64,2)[edges]-x)@v)/length) if edges else 0.
        merit = clear+(pressure+.25)*length+blur*(signal[:2]@d+.25*bend)
        out.append(dict(root=i,end=j,edges=edges,length=length,direction=d,
                        clearance=clear,bend=bend,merit=merit))
    return sorted(out,key=lambda z:(z["merit"],z["end"]),reverse=True)


def reroute(state,root,center,d,span,width,bias,tilt,old=None):
    """Hermite interpolation of a periodic displacement around a moving gap.

    The number of integration intervals follows physical length. Store the
    seam once, including the tangent. Vary the two sides and radii continuously.
    """
    u,v = span
    side = np.array([-d[1],d[0]])
    n = max(4,floor(pi*(u+v)/(2.9*width)))
    theta = 2*pi*np.arange(n)/n
    c,s = np.cos(theta),np.sin(theta)
    # Maximum required clearance lies inside the aperture. Carry signed
    # transverse displacement from the donor into the new return.
    x = u*(1-c+.075*bias*s*s)
    y = v*(s+.065*tilt*(1-c)+.035*bias*s*s)
    dx = u*(s+.15*bias*s*c)
    dy = v*(c+.065*tilt*s+.07*bias*s*c)
    points = center+x[:,None]*d+y[:,None]*side
    vel = (2*pi/n)*(dx[:,None]*d+dy[:,None]*side)
    if old is not None:
        # Preserve a continuous part of the old contour after the new
        # attachment and common size have been imposed.
        a0,t = old
        arc = np.column_stack([np.interp(t[-1]*np.arange(n)/n,t,z) for z in a0.T])
        dist = np.mean(np.linalg.norm(arc-arc.mean(0),axis=1))
        if np.dot(arc[1]-arc[-1],side)<0:
            arc = arc[(-np.arange(n))%n]
        arc = center+(arc-arc[0])*(.5*(u+v)/dist)
        delta = .16*(arc-points)
        points += delta
        vel += .5*(np.roll(delta,-1,axis=0)-np.roll(delta,1,axis=0))
    points[0] = center
    radii = np.maximum(.855,width+.016*tilt*s-.007*(1-c))
    radii[0] = state.graph.nodes[root,2] if root is not None else width
    first = root
    prev = root
    for i in range(n):
        j = (i+1)%n
        p,r = points[[i,j]]
        controls = np.stack([p,p+vel[i]/3,r-vel[j]/3,r])
        state,(start,prev) = state.insert(controls,radii[[i,j]],(prev,first if not j else None))
        if not i:
            first = start
    assert first==prev
    return state,first


def contour(g,root):
    path, = atlas(g).paths
    curves = list(a.curves(g))
    h = path.vertices.index(root)
    samples = []
    for i in range(len(path.edges)):
        k = (i+h)%len(path.edges)
        curve = curves[path.edges[k]][0]
        samples.extend((q.c.bezier(65)@(curve if path.forward[k] else curve[::-1]))[:-1])
    xy = np.asarray([*samples,samples[0]])
    return xy,np.r_[0.,np.cumsum(np.linalg.norm(np.diff(xy,axis=0),axis=1))]


def allocate(state,signal,load,missing):
    """Slide a junction, financing its reach and thickness from the whole network."""
    g = state.graph
    blur = max(24.*b/s for b,s in zip(q.c.CFG["simplification_blurs"],q.sr.SIZES,strict=True))
    options = sites(g,signal,load["pressure"],blur)
    choice = options[0]
    cut = choice["edges"]
    base = state.delete(cut) if cut else state
    x = g.nodes[choice["root"],:2]
    d = choice["direction"]
    root = None
    old = None
    if base.graph.edges:
        k, = np.flatnonzero(np.all(base.graph.nodes[:,:2]==x,axis=1))
        root = int(k)
        p,w = a.arc_data(base.graph)
        outer = x-np.average(p,axis=0,weights=w)
        if np.linalg.norm(outer)>1.e-6:
            d = unit(unit(outer)+.18*d)
        if (np.bincount(np.ravel(base.graph.edges))==2).all():
            old = contour(base.graph,root)
    force = float(np.tanh(3*(load["pressure"]-.25)+load["peak"]-.74+.5*bool(missing)))
    bias = float(np.tanh(2*choice["bend"]+.47*signal[0]+.4*force))
    tilt = float(np.tanh(signal[1]-.32*signal[2]+choice["bend"]))
    width = float(np.clip(.884+.019*signal[2]-.024*force-.012*bool(missing),.858,.941))
    # Free length, retained length and a blurred margin around a unit void
    # determine the budget. Avoid compressing a junction after sizing the gap.
    donor = choice["length"]
    prior = 0. if root is None else w.sum()
    allowance = 72./(2*width)
    slack = np.clip((allowance-prior-2*pi*(width+1.+blur))/allowance,0.,1.)
    span = np.array([width+1.+.73*blur,width+1.+1.26*blur])
    span += slack*np.array([1.34+.25*bias,.90+.22*tilt])
    gap = 2.32*blur+.15*width+.14*force+.12*tilt
    gap += min(.36*donor+blur,slack*(7.2+.6*signal[0]))
    if not cut:
        gap += .12*np.tanh(choice["clearance"]-np.mean([z["clearance"] for z in options]))
    side = np.array([-d[1],d[0]])
    def make(factor):
        size = span*factor
        length = max(1.56,gap*factor)
        body,origin = base,root
        if old is not None:
            # Move the existing attachment without adding a second root.
            empty = base.delete(range(len(base.graph.edges)))
            shift = .024*np.tanh(.4*tilt+bias)
            body,origin = reroute(empty,None,x,-d,size*(1.-shift),width,-bias,-tilt,old)
            size = size*(1.+shift)
        elif root is not None:
            b = base.graph
            nodes = b.nodes.copy()
            scale = factor*min(1.,max(.71,(allowance-gap-pi*sum(span))/prior))
            nodes[:,:2] = x+scale*(nodes[:,:2]-x)
            nodes[:,2] = np.clip(width+.13*(nodes[:,2]-nodes[:,2].mean()),.855,1.45)
            nodes[origin,2] = width
            body = base.replace_graph(a.Graph(nodes,b.edges,scale*b.handles))
        tip = x+length*d
        controls = np.asarray(q.c.line(x,tip))
        controls[1:3] += side*(.036*bias*length)
        body,(_,node) = body.insert(controls,[width,width],(origin,None))
        body,_ = reroute(body,node,tip,d,size,width,bias,tilt)
        return body
    def cost(trial):
        p,w = a.arc_data(trial.graph)
        p -= np.average(p,axis=0,weights=w)
        r = np.linalg.norm(p/[9.,9.2],axis=1)
        arc = w.reshape(-1,64)
        radii = trial.graph.nodes[np.array(trial.graph.edges),2]
        grid = (np.arange(64)+.5)/64
        sweep = 2*np.sum(arc*(radii[:,:1]*(1.-grid)+radii[:,1:]*grid))
        return float(sweep),float(np.average(np.maximum(r-.55,0.)**2,weights=w))
    lo,hi = .64,1.10
    for _ in range(18):
        mid = .5*(lo+hi)
        mass,rim = cost(make(mid))
        if mass<=72. and rim<=.955*q.LIMITS["generated_peripheral"][0]:
            lo = mid
        else:
            hi = mid
    candidate = make(lo)
    mass,rim = cost(candidate)
    return q.center(candidate),dict(action="path allocation",load=load,missing=missing,
        options=options,blur=blur,donor=donor,retained=prior,old_return=old is not None,
        tilt=tilt,bias=bias,width=width,span=span,gap=gap,factor=lo,
        predicted_mass=mass,predicted_peripheral=rim)
