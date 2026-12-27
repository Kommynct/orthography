"""Fit the two parts of an inherited boundary with distinct interior clearance.

All knots and both interior sites move. A line-density estimate of filtered
occupancy guides this direction only. No image or audit location is sampled.
"""
from math import pi
import numpy as np

from elastic_edit import a,atlas,q
from path_allocation import allocate
from shared_wall import samples,contacts,arcs,fit_network


def mesh(sides,site,donor,signal,load,blur,missing):
    """Unwrap the two arcs of a cut into separate returns with a common gap."""
    force = np.tanh(3.*(load["pressure"]-.25)+load["peak"]-.74+.5*bool(missing))
    width = float(.863+.005*signal[2]-.004*force)
    lengths = np.asarray(site["lengths"])
    slack = np.tanh((72./(2*width)-lengths.sum()-donor)/(8*blur))
    gap = float(2.*width+blur*(.19+.09*force+.07*signal[0]+.035*slack))
    base = width+1.+.82*blur
    origin = np.mean(sides[0][[0,-1]],axis=0)
    radii,loops,sites,counts,flare = [],[],[],[],[]
    for i,points in enumerate(sides):
        outward = (1-2*i)*site["normal"]
        across = (1-2*i)*site["along"]
        foot = .5*gap*outward
        size = lengths[i]/lengths.sum()
        skew = np.tanh(2*(size-.5)+.32*signal[i]-.19*force)
        u = base+blur*.065*skew
        v = u+blur*(.43+.16*slack+.09*signal[1-i])
        # Density follows available length. The quadrature below is separate.
        budget = .7*pi*(u+v)+.3*size*(72./(2*width)-gap)
        n = max(5,int(budget/(2.58*width)))
        counts.append(n)
        centers = foot+u*outward+.12*blur*skew*across
        sites.append(centers)
        t = np.r_[0.,np.cumsum(np.linalg.norm(np.diff(points,axis=0),axis=1))]
        f = np.arange(n)/n
        arc = np.column_stack([np.interp(t[-1]*f,t,coord) for coord in points.T])-origin
        bearing = np.arctan2(np.maximum(0.,arc@outward),-arc@across)
        bearing[0] = 0.
        theta = 2*(.76*pi*f+.24*bearing)
        r = np.linalg.norm(arc,axis=1)
        scale = 1.+.13*np.tanh(r/r.mean()-1.)
        xy = centers-(scale*u*np.cos(theta))[:,None]*outward
        xy += (scale*v*np.sin(theta))[:,None]*across
        xy[0] = foot
        loops.append(xy)
        radii.append(width+.008*(1.+signal[1-i]*np.sin(theta)+.14*skew))
        flare.append(.26+.065*skew+.04*force)
    return (np.vstack([*loops,sites]),np.concatenate(radii),dict(counts=counts,
            gap=gap,flare=flare,width=width,slack=slack,force=force))


def maps(counts,flare):
    """Linear maps from mobile knots to free cubic controls.

    At a three-way contact let both incident sides turn away from the connector.
    The junction itself and its radius occur only once.
    """
    n = sum(counts)
    eye = np.eye(n+2)
    edges,curves = [],[]
    for side,(start,size) in enumerate(zip((0,counts[0]),counts,strict=True)):
        seq = np.arange(start,start+size)
        following,previous = np.roll(seq,-1),np.roll(seq,1)
        tangent = .55*(eye[following]-eye[previous])
        leave,arrive = tangent.copy(),tangent.copy()
        delta = flare[side]*(eye[start]-eye[counts[0]-start])
        leave[0] += delta
        arrive[0] -= delta
        for k,(i,j) in enumerate(zip(seq,following,strict=True)):
            edges.append((int(i),int(j)))
            curves.append([eye[i],eye[i]+leave[k]/3,
                           eye[j]-arrive[(k+1)%size]/3,eye[j]])
    i,j = 0,counts[0]
    edges.append((i,j))
    curves.append([eye[i],(2*eye[i]+eye[j])/3,(eye[i]+2*eye[j])/3,eye[j]])
    return tuple(edges),np.asarray(curves)


def energy(start,radii,edges,controls,site,blur):
    """Six midpoints per cubic. Differentiate both length and field location.

    The isotropic second moment approximation spreads a strip's mass along
    its centerline. It double counts overlap and is not an optical veto.
    """
    m = 6
    t = (np.arange(m)+.5)/m
    b = np.stack([(1-t)**3,3*t*(1-t)**2,3*t**2*(1-t),t**3],axis=1)
    d = np.stack([(1-t)**2,2*t*(1-t),t**2],axis=1)
    n = len(start)
    B = (b@controls).reshape(-1,n)
    D = ((3./m)*d@np.diff(controls,axis=1)).reshape(-1,n)
    rr = radii[np.asarray(edges)]
    r = (rr[:,:1]*(1.-t)+rr[:,1:]*t).ravel()
    var = blur**2+r*r/6.
    eye = np.eye(n)
    i,j = edges[-1]
    # Unit neighborhoods of both mobile sites. The two additional probes
    # encourage separation of the boundaries away from their short connector.
    angle = 2*pi*np.arange(16)/16
    unit_ring = np.stack([np.cos(angle),np.sin(angle)],axis=1)
    ring = unit_ring@np.stack([site["normal"],site["along"]])
    waist = np.outer([-1.,1.],site["along"])*(r.mean()+1.18*blur)
    delta = np.vstack([ring,ring,waist])
    F = np.repeat(eye[[-2,-1]],16,axis=0)
    F = np.vstack([F,.5*(eye[i]+eye[j]),.5*(eye[i]+eye[j])])
    aim = np.r_[np.full(32,q.c.CFG["threshold"]-.058),np.full(2,.43)]
    factors = np.r_[np.ones(32),np.full(2,.36)]
    # Penalize physical pressure on the generated-axis limit. A separate
    # final projection uses the actual 64-interval axes and sweep costs.
    limit = q.LIMITS["generated_peripheral"][0]
    def evaluate(x):
        pos = B@x
        velocity = D@x
        length = np.linalg.norm(velocity,axis=1)
        if length.min()<1.e-9:
            raise ValueError("zero speed")
        offsets = pos[None]-((F@x)+delta)[:,None]
        e = np.einsum("ijk,ijk->ij",offsets,offsets)
        kernel = np.exp(-.5*e/var)*(r/(pi*var))
        heat = kernel@length
        defect = np.maximum(heat-aim,0.)
        pull = factors*defect
        # Only relative motion deforms the program. The centering projection
        # is orthogonal and idempotent, so its gradient uses this same diff.
        diff = x-start
        diff -= diff.mean(axis=0)
        value = .5*(pull@defect+.019*np.sum(diff*diff))
        g = .019*diff
        dw = pull@kernel
        force = -((pull[:,None]*kernel)*(length/var))[:,:,None]*offsets
        dp = force.sum(0)
        g -= F.T@force.sum(1)
        mass = 2*(r@length)
        excess = max(0.,(mass-70.5)/72.)
        value += 1.5*excess**2
        dw += 3.*excess*2*r/72.
        w = length.sum()
        delta0 = pos-length@pos/w
        size = np.array([9.,9.2])
        radius = np.maximum(1.e-9,np.linalg.norm(delta0/size,axis=1))
        excess = np.maximum(radius-.55,0.)
        rim = length@(excess**2)/w
        over = max(0.,rim/limit-.89)
        value += .18*over**2
        strength = .36*over/limit
        radial = ((2.*excess/radius)[:,None]*delta0/(size**2))
        shift = length@radial/w
        dp += (strength/w)*length[:,None]*(radial-shift)
        dw += (strength/w)*(excess**2-rim-delta0@shift)
        gap = x[i]-x[j]
        distance = np.linalg.norm(gap)
        under = min(0.,distance-1.865)
        value += .55*under**2
        g[i] += 1.1*under*gap/distance
        g[j] -= 1.1*under*gap/distance
        g += B.T@dp+D.T@(velocity*(dw/length)[:,None])
        return float(value),g,dict(estimated=heat,estimated_mass=mass,estimated_rim=rim,
                                    gap=distance,energy=float(value))
    return evaluate


def relax(start,evaluate):
    """Deterministic bounded BFGS on construction coordinates only."""
    x = start.copy()
    value,grad,initial = evaluate(x)
    trace = [initial]
    k = grad.size
    H = 1.6*np.eye(k)
    visits = 1
    for _ in range(28):
        v = -(H@grad.ravel()).reshape(x.shape)
        v -= v.mean(axis=0)
        if np.max(abs(v))<1.e-8:
            break
        v *= min(1.,.14/np.max(abs(v)))
        for h in range(7):
            trial = x+(2.**(-h))*v
            if np.max(np.linalg.norm(trial-start,axis=1))>.52:
                continue
            err,g,z = evaluate(trial)
            visits += 1
            if err<value:
                break
        else:
            break
        step,y = (trial-x).ravel(),(g-grad).ravel()
        if step@y>1.e-12:
            rho = 1./(step@y)
            u = np.eye(k)-rho*np.outer(step,y)
            H = u@H@u.T+rho*np.outer(step,step)
        x,value,grad = trial,err,g
        trace.append(z)
    return x,dict(initial=initial,final=trace[-1],calls=visits,
                  objectives=[z["energy"] for z in trace])


def redistribute(state,signal,load,missing):
    paths = atlas(state.graph).paths
    loops = [p for p in paths if p.vertices[0]==p.vertices[-1]]
    if not loops:
        return allocate(state,signal,load,missing)
    path, = loops
    old = samples(state.graph,path)
    blur = max(24.*b/s for b,s in zip(q.c.CFG["simplification_blurs"],q.sr.SIZES,strict=True))
    options = contacts(old,signal,load,blur)
    site = options[0]
    sides = arcs(old,site["i"],site["j"])
    donor = sum(p.length for p in paths if p is not path)
    first,radii,setup = mesh(sides,site,donor,signal,load,blur,missing)
    edges,controls = maps(setup["counts"],setup["flare"])
    evaluate = energy(first,radii,edges,controls,site,blur)
    x,trace = relax(first,evaluate)
    handles = np.stack([a.as_handle(c) for c in controls@x])
    graph = a.Graph(np.column_stack([x[:-2],radii]),edges,handles)
    fitted,factor,mass,rim = fit_network(graph)
    trial = q.center(state.replace_graph(fitted))
    return trial,dict(action="aperture flow",load=load,missing=missing,options=options,
        vertices=path.vertices[:-1],donor=donor,retained=sum(site["lengths"]),blur=blur,
        **setup,initial_knots=first,knots=x,trace=trace,factor=factor,contacts=edges[-1],
        predicted_mass=mass,predicted_peripheral=rim)
