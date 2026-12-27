"""A simultaneous finite deformation from paid alignments and measured fitting drift."""
import numpy as np

from development_journal import PHASES
from development_stability import select
from elastic_edit import a,q
from shared_wall import fit_network
from terminal_reserve import reallocate as terminal


def winner(records,own,other):
    """All visible corners in both directions. Resolve ties in the local frame."""
    rows = []
    for r in records:
        x,y = r["left"],r["right"]
        if x[1] and {x[0],y[0]}=={own,other}:
            i = int(x[0]!=own)
            h,g = (x[2],y[2]) if not i else (y[2],x[2])
            for d in (0,1):
                rows.append((r["maxima"][d],x[1],h,g,d==i,r["transforms"][d]))
    assert len(rows)==48
    return max(rows)


def smooth(nodes,cloud):
    # Physical locality at the width of the stroke and a half.
    dx = nodes[:,None,:2]-cloud[None,:,:]
    exponent = -np.sum(dx*dx,axis=2)/(4.5*nodes[:,2:3]**2)
    z = np.exp(exponent-exponent.max(1,keepdims=True))
    return z/z.sum(1,keepdims=True)


def aligned(cloud,matrix):
    y = (cloud-cloud.mean(0))@matrix.T
    scale = 11.75/np.linalg.norm(y,axis=1).max()
    return y*scale,matrix*scale


def response(nodes,points,physical,other,move,transform):
    """Coincidence and signed residual in each actual winner's normalized frame."""
    matrix = a.MATRICES[transform]
    left,jac = aligned(points,matrix if move else np.eye(2))
    right,_ = aligned(other,np.eye(2) if move else matrix)
    xy,scale = physical
    weights = smooth(nodes,xy)
    d = left[:,None,:]-right[None,:,:]
    # Variance of the difference of the two Gaussian observation kernels.
    overlap = np.exp(-np.sum(d*d,axis=2)/(4.*1.15**2))
    pressure = (overlap[:,:,None]*d).mean(1)@jac*scale
    return weights@overlap.mean(1),weights@pressure


def residual(xy,field):
    """Remove translation and infinitesimal uniform scaling and rotation."""
    z = xy-xy.mean(0)
    turn = z[:,::-1]*[-1.,1.]
    f = field-field.mean(0)
    return f-(np.sum(z*f)*z+np.sum(turn*f)*turn)/np.sum(z*z)


def transport(g,force,drift):
    nodes = g.nodes.copy()
    xy = nodes[:,:2]
    blur = max(24.*v/k for v,k in zip(q.c.CFG["simplification_blurs"],q.sr.SIZES,strict=True))
    push = residual(xy,force)
    trial = residual(xy,blur*push/max(1.e-8,np.linalg.norm(push,axis=1).max())+drift)
    u,v = np.asarray(g.edges).T
    basis = xy[v]-xy[u]
    span = np.linalg.norm(basis,axis=1)
    gap = np.minimum(.24*span,np.maximum(0.,span-1.5))
    change = np.linalg.norm(trial[v]-trial[u],axis=1)
    # Limit distortion of each chord and cap the movement by the local radius.
    factor = min(1.,np.min(gap/np.maximum(change,1.e-12)),
                 np.min(nodes[:,2]/np.maximum(np.linalg.norm(trial,axis=1),1.e-12)))
    shift = factor*trial
    xy += shift
    edge = xy[v]-xy[u]
    # Rotate and scale each handle by the same similarity as its chord.
    real = np.sum(basis*edge,axis=1)/span**2
    imag = (basis[:,0]*edge[:,1]-basis[:,1]*edge[:,0])/span**2
    rot = g.handles[:,:,::-1]*[-1.,1.]
    handles = g.handles*real[:,None,None]+rot*imag[:,None,None]
    graph,scale,mass,rim = fit_network(a.Graph(nodes,g.edges,handles))
    return graph,dict(blur=blur,step=factor,shift=shift,factor=scale,
                      predicted_mass=mass,predicted_peripheral=rim)


def fields(log,pivot,signal,i):
    k = pivot[i]
    item = log.items[k]
    state = item["s"]
    nodes = state.graph.nodes
    def cloud(h,c):
        xy,scale = item["phases"][h]["physical"][a.CHANNELS[c]]
        return xy-np.asarray(PHASES[h]),scale
    drift = []
    for h in range(2):
        for c in (1,3,5):
            raw = cloud(h,c)[0]
            mini = cloud(h,c+1)[0]
            drift.append(smooth(nodes,mini)@mini-smooth(nodes,raw)@raw)
    drift = np.mean(drift,axis=0)
    contacts = []
    force = np.zeros_like(drift)
    for j in sorted(range(len(pivot)),key=lambda t:tuple(signal[t])):
        if j==i:
            continue
        rival = pivot[j]
        witness = winner(log.table.records,k,rival)
        score,c,h,b,move,idx = witness
        density,away = response(nodes,log.table.points[k,c,h],cloud(h,c),
                                log.table.points[rival,c,b],move,idx)
        contacts.append(dict(witness=witness,density=density,away=away))
        force += score**12*away
    return drift,contacts,force


def deform(log,pivot,signal,i,load):
    state = log.items[pivot[i]]["s"]
    drift,contacts,force = fields(log,pivot,signal,i)
    graph,proof = transport(state.graph,force,drift)
    return q.center(state.replace_graph(graph)),dict(action="contact motion",missing=0,
                 load=load,contacts=contacts,drift=drift,force=force,**proof)


def reallocate(log,pivot,panel,signal,loads):
    before = log.table.units,log.budget,len(log.table.records)
    def motion(i):
        return deform(log,pivot,signal,i,loads[i])
    edits = terminal(log,pivot,panel,signal,loads,motion=motion)
    assert before==(log.table.units,log.budget,len(log.table.records))
    return edits


def decide(book,groups,limit):
    # Keep E14 readings and both orders. E13a decides the actual submission.
    _,final = select(book,groups,limit)
    chosen = final["tested"][0]
    final.update(policy="contact motion",key=book.lower(chosen)[0])
    return chosen,final
