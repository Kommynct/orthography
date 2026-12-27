"""Open a contiguous arc of an existing return, retaining its measured contour.

The released length finances tip clearance and a broader middle. No raster,
orientation target, assignment or held observation enters the operation.
"""
from math import floor

import numpy as np

from elastic_edit import a,atlas,q,unit
from path_allocation import allocate
from shared_wall import arcs,fit_network,samples


def measure(points,i,j):
    part = arcs(points,i,j)[0]
    delta = np.diff(part,axis=0)
    length = np.linalg.norm(delta,axis=1)
    along = unit(part[-1]-part[0])
    side = np.array([-along[1],along[0]])
    chord = np.linalg.norm(part[-1]-part[0])
    height = (part-part[0])@side
    if height[np.argmax(abs(height))]<0:
        side *= -1.
        height *= -1.
    slope = (delta@along)/length
    return dict(i=i,j=j,along=along,side=side,chord=chord,depth=height.max(),
                low=height.min(),length=length.sum(),advance=slope.min())


def options(points,span,rise,load,signal):
    """Clearance on both coordinates with a penalty for a backward turn."""
    choices = []
    n = len(points)//64
    for i in range(n):
        for h in range(2,n-1):
            m = measure(points,i,(i+h)%n)
            x,y = m["chord"]/span,m["depth"]/rise
            merit = min(x,y)-(.21+load["pressure"])*abs(x-y)
            merit += .34*min(0.,m["advance"])+.2*m["low"]/rise
            merit += .11*np.dot(signal[:2],m["side"])+.04*signal[2]*np.dot(signal[:2],m["along"])
            choices.append(dict(**m,merit=merit))
    return sorted(choices,key=lambda z:(z["merit"],z["i"],z["j"]),reverse=True)


def remesh(part,site,span,rise,reserve,skew,width):
    """Give every subarc positive chordwise travel. Reduce turn near its crest."""
    axis = np.stack([site["along"],site["side"]])
    t = np.r_[0.,np.cumsum(np.linalg.norm(np.diff(part,axis=0),axis=1))]
    t /= t[-1]
    x,y = ((part-part[0])@axis.T).T
    x = x/site["chord"]
    y = y/site["depth"]
    slowest = min(0.,float(np.min(np.diff(x)/np.diff(t))))
    blend = (.18-slowest)/(1.-slowest)
    u = x+blend*(t-x)
    v = y+reserve*y*(1.-abs(y))
    # The extra shear vanishes at both tips and follows the arc's own frame.
    v *= 1.+skew*(2*u-1.)
    target = np.column_stack([span*(u-.5),rise*v])
    s = np.r_[0.,np.cumsum(np.linalg.norm(np.diff(target,axis=0),axis=1))]
    count = max(2,floor(s[-1]/(2.73*width)))
    knots = np.linspace(0.,s[-1],count+1)
    mapped = np.column_stack([np.interp(knots,s,c) for c in target.T])
    return mapped,np.interp(knots,s,t),blend,s[-1]


def interpolate(knots,frame,radii):
    """Slope-limited Hermite interpolation with a single tangent per knot."""
    steps = np.diff(knots,axis=0)
    left,right = steps[:-1],steps[1:]
    interior = np.zeros_like(left)
    np.divide(2.*left*right,left+right,out=interior,where=left*right>0.)
    # A harmonic mean alone can approach twice the smaller step on
    # either side. Keep the two inner controls ordered even in that case.
    limit = 1.45*np.minimum(np.abs(left),np.abs(right))
    interior = np.clip(interior,-limit,limit)
    velocity = np.vstack([steps[0],interior,steps[-1]])@frame
    xy = knots@frame
    edges,handles = [],[]
    for i in range(len(steps)):
        p,r = xy[i:i+2]
        controls = np.stack([p,p+velocity[i]/3.,r-velocity[i+1]/3.,r])
        handles.append(a.as_handle(controls))
        edges.append((i,i+1))
    return a.Graph(np.column_stack([xy,radii]),tuple(edges),np.asarray(handles))


def redistribute(state,signal,load,missing,*,adjust=None):
    g = state.graph
    cycles = [p for p in atlas(g).paths if p.vertices[0]==p.vertices[-1]]
    if not cycles:
        return allocate(state,signal,load,missing)
    path, = cycles
    points = samples(g,path)
    lengths = a.arc_data(g)[1].reshape(-1,64).sum(1)
    donor = sum(lengths[k] for k in range(len(lengths)) if k not in path.edges)
    total = float(sum(lengths))
    blur = max(24.*b/s for b,s in zip(q.c.CFG["simplification_blurs"],q.sr.SIZES,strict=True))
    force = np.tanh(3.*(load["pressure"]-.25)+load["peak"]-.74+.5*bool(missing))
    width = .95+.025*signal[2]-.02*force
    room = width+1.+blur
    span = 4.*room+.36*blur*signal[0]
    rise = 2.*room-width+blur*(.22*force+.19*signal[1])
    choices = options(points,span,rise,load,signal)
    site = choices[0]
    retained = site["length"]
    released = total-retained
    assert site["depth"]>1.e-6 and min(retained,released)>0.
    # Keep residual variation in the original chord and excursion. Trade a
    # fraction of released material for reach if a side runs short.
    boost = 1.+.08*np.tanh((released-retained)/room)
    span = boost*(span+.45*np.tanh((site["chord"]-span)/room))
    rise = boost*(rise+.32*np.tanh((site["depth"]-rise)/room))
    reserve = .36+.14*np.tanh(force+donor/room+.6*signal[0])
    skew = .067*np.tanh(signal[1]+.5*force-.25*signal[0])
    part = arcs(points,site["i"],site["j"])[0]
    xy,fractions,blend,length = remesh(part,site,span,rise,reserve,skew,width)
    change = {}
    if adjust is not None:
        xy,change["relaxation"] = adjust(xy)
    radius = width+.028*signal[0]*(fractions-.5)+.024*np.sin(np.pi*fractions)*force
    frame = np.stack([site["along"],site["side"]])
    graph = interpolate(xy,frame,radius)
    graph,factor,mass,rim = fit_network(graph)
    trial = q.center(state.replace_graph(graph))
    return trial,dict(action="open sweep",load=load,missing=missing,options=choices,**change,
        vertices=path.vertices[:-1],donor=donor,total=total,retained=retained,
        released=released,blur=blur,width=width,span=span,rise=rise,reserve=reserve,
        skew=skew,blend=blend,knots=xy,progress=fractions,remeshed_length=length,
        factor=factor,predicted_mass=mass,predicted_peripheral=rim)
