"""Move a whole group using the observed alignment fields.

Differentiate the actual normalized splat for a fixed observed point cloud.
Transport through a smooth displacement of the physical plane is a model.
No derivative is claimed through rasterization, thinning or minimization.
"""
from itertools import combinations, product
import warnings

import numpy as np
from scipy.ndimage import gaussian_filter
from scipy import optimize

from development_journal import PHASES
from elastic_edit import a,fit

BOX = 1.25


def gradient(points,matrix,image,opponent,value):
    """Pull a scalar cosine derivative through the two normalizations.

    The reflecting Gaussian convolution is self-adjoint. The image is the
    cached unit column. Its inner product with its unnormalized version
    gives the missing length without a new score or forward transform.
    """
    x = np.einsum("ij,nj->ni",matrix,points-points.mean(0))
    radii = np.linalg.norm(x,axis=1)
    r = radii.max()
    u = x/r*11.75+15.75
    ij = np.floor(u).astype(int)
    i,j = ij.T
    f,g = (u-ij).T
    # No derivative of integer cell selection. Use the outgoing cell at
    # a boundary and the mean subgradient at a tied outer radius.
    def corners(field):
        v = gaussian_filter(field.reshape(32,32),1.15,mode="reflect")
        return v[j,i],v[j,i+1],v[j+1,i],v[j+1,i+1]
    ll,rl,lh,rh = corners(image)
    length = np.sum((1-g)*((1-f)*ll+f*rl)+g*((1-f)*lh+f*rh))
    if length<=0 or not np.isfinite(length):
        raise ValueError("normalized splat")
    ll,rl,lh,rh = corners(opponent-value*image)
    grad = np.column_stack(((1-g)*(rl-ll)+g*(rh-lh),(1-f)*(lh-ll)+f*(rh-rl)))/length
    rim = radii==r
    pull = grad.copy()
    pull[rim] -= np.sum(grad*x)*x[rim]/(rim.sum()*r*r)
    pull = (pull*(11.75/r))@matrix
    return pull-pull.mean(0)


def weights(graph,x):
    z = graph.nodes[:,:2]
    sigma = 2.4*np.mean(graph.nodes[:,2])
    q0 = -np.sum((x[:,None,:]-z[None,:,:])**2,axis=2)/(2*sigma*sigma)
    w = np.exp(q0-q0.max(1,keepdims=True))
    return w/w.sum(1,keepdims=True)


def displace(state,field):
    """Move all knots with one smooth map and transport both endpoint tangents."""
    graph = state.graph
    z = graph.nodes[:,:2]
    scale = 2.4*np.mean(graph.nodes[:,2])
    w = weights(graph,z)
    nodes = graph.nodes.copy()
    nodes[:,:2] += w@field
    jac = np.eye(2)+np.einsum("ij,ijk,jl->ikl",w,z[None,:,:]-(w@z)[:,None,:],field)/scale**2
    handles = graph.handles.copy()
    for k,((i,j),(p,_)) in enumerate(zip(graph.edges,a.curves(graph),strict=True)):
        b,c = nodes[[i,j],:2]
        handles[k] = a.as_handle(np.stack([b,b+(p[1]-p[0])@jac[i],c+(p[2]-p[3])@jac[j],c]))
    trial = state.replace_graph(a.Graph(nodes,graph.edges,handles))
    return fit(trial) if np.any(field) else state


def linearization(log,base,order,blocks):
    # Canonical slot order is necessary for equality under label permutation,
    # including when the LP has multiple equivalent optima.
    total = blocks[-1]
    t = log.table
    pullback = {}
    samples = []
    def observed(i,c,h):
        tag = base[order[i]]
        key = tag,c,h
        if key not in pullback:
            z = log.items[tag]
            coords,scale = z["phases"][h]["physical"][a.CHANNELS[c]]
            w = weights(z["s"].graph,coords-np.asarray(PHASES[h]))
            pullback[key] = w.T,scale
        return key
    def pull(k,matrix,unit,other,value):
        w,scale = pullback[k]
        return (w@(gradient(t.points[k],matrix,unit,other,value)*scale)).ravel()
    for i,j in combinations(range(len(base)),2):
        for c in range(len(a.CHANNELS)):
            for left,right in product(range(2 if c else 1),repeat=2):
                u,v = observed(i,c,left),observed(j,c,right)
                for h,k,r,s in ((i,j,u,v),(j,i,v,u)):
                    _,rotations = t.field(r)
                    target,_ = t.field(s)
                    for idx,value in t.near[r,s]:
                        moving = rotations[idx]
                        row = np.zeros(total)
                        row[blocks[h]:blocks[h+1]] = pull(r,a.MATRICES[idx],moving,target,value)
                        row[blocks[k]:blocks[k+1]] = pull(s,np.eye(2),target,moving,value)
                        samples.append((h,k,r,s,idx,value,row))
    return samples


def minimize(graphs,blocks,samples):
    """Minimize the global envelope plus a smaller mean of incident envelopes."""
    dim = int(blocks[-1])
    n = len(graphs)
    p = np.asarray([s[5] for s in samples])
    J = np.stack([s[-1] for s in samples])
    count = len(p)
    a0 = np.zeros((count,dim+n+1))
    a0[:,:dim] = J
    b = a0.copy()
    b[:,dim] = -1.
    parts = [b]
    targets = [-p]
    for site in range(n):
        active = np.array([site in s[:2] for s in samples])
        b = a0[active]
        b[:,dim+1+site] = -1.
        parts.append(b)
        targets.append(-p[active])
    passed = p<=.74
    parts.append(a0[passed])
    targets.append(.74-p[passed])

    # Bound physical shear and prevent a short chord from shrinking further.
    constraints = []
    caps = []
    for h,graph in enumerate(graphs):
        x = graph.nodes[:,:2]
        w = weights(graph,x)
        for i,j in graph.edges:
            chord = x[j]-x[i]
            length = np.linalg.norm(chord)
            rows = np.zeros((2,dim+n+1))
            rows[:,blocks[h]:blocks[h+1]] = np.kron(w[j]-w[i],np.eye(2))
            constraints.extend([*rows,*(-rows),-(chord/length)@rows])
            caps.extend([.27*length]*4+[max(0.,min(.22*length,length-1.56))])
    parts.append(np.stack(constraints))
    targets.append(np.asarray(caps))
    A,y = np.vstack(parts),np.concatenate(targets)
    cost = np.r_[np.zeros(dim),1.,np.full(n,.20/n)]
    limits = [(-BOX,BOX)]*dim+[(0.,None)]*(n+1)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore",optimize.OptimizeWarning)
        res = optimize.linprog(cost,A_ub=A,b_ub=y,bounds=limits,method="highs",
                               options={"threads":1})
    if not res.success or not np.isfinite(res.x).all() or (A@res.x-y).max()>1.e-7:
        raise ValueError("joint response solve",res.status,res.message)
    step = res.x[:dim]
    assert np.max(abs(step))<=BOX+1e-8
    return step,dict(peak=res.x[dim],incident=res.x[dim+1:],variables=dim,
                     inequalities=len(y),objective=res.fun)


def propose(log,base,priority):
    order = sorted(range(len(base)),key=priority.__getitem__)
    source = [log.items[base[i]]["s"] for i in order]
    graphs = [s.graph for s in source]
    blocks = np.cumsum([0]+[2*len(g.nodes) for g in graphs])
    samples = linearization(log,base,order,blocks)
    step,record = minimize(graphs,blocks,samples)
    fields = [step[a0:b].reshape(-1,2) for a0,b in zip(blocks,blocks[1:])]
    trials = [displace(s,z) for s,z in zip(source,fields,strict=True)]
    # Keep both partial contributions for every forecast. These are the
    # pre-projection predictions. Every actual move uses the full export.
    def part(i,row):
        span = slice(blocks[i],blocks[i+1])
        return float(row[span]@step[span])
    evidence = [[r,s,k,v,part(i,row),part(j,row)] for i,j,r,s,k,v,row in samples]
    return trials,dict(order=order,fields=fields,faces=evidence,**record)
