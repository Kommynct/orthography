"""Redistribute the turn of an existing path after the measured joint motion.

The control estimate uses only the existing knot polygon. No fitting of
images, extra score, independent birth or change to the observer.
"""
import numpy as np

from elastic_edit import a,atlas,q
from filled_area import reallocate as contact
from open_sweep import interpolate


def depth(x):
    d = x[-1]-x[0]
    h = (x-x[0])@np.array([-d[1],d[0]])/np.linalg.norm(d)
    return np.array([-h.min(),h.max()])


def distribute(x,blur):
    """Keep as much of each measured deviation as the two bounds permit."""
    n = len(x)-1
    t = np.linspace(0.,1.,n+1)
    span = x[-1]-x[0]
    line = x[0]+t[:,None]*span
    line[-1] = x[-1]
    residual = x-line
    w = 2.*t*(1.-t)
    offset = (w@residual)/(w@w)
    room = np.maximum(0.,np.abs(span)/2.-blur)
    adverse = np.maximum(0.,-(np.diff(residual,axis=0)*np.sign(span)).min(0))
    gain = np.ones(2)
    for budget,cost in ((room,abs(offset)),(.875*abs(span)/n,adverse)):
        gain = np.minimum(gain,np.divide(budget,cost,out=np.ones(2),where=cost>0.))
    gain[span==0.] = 0.
    bounded = line+residual*gain
    # Restore spacing before applying the original variable radii.
    length = np.r_[0.,np.cumsum(np.linalg.norm(np.diff(bounded,axis=0),axis=1))]
    stations = np.linspace(0.,length[-1],n+1)
    out = np.column_stack([np.interp(stations,length,z) for z in bounded.T])
    out[[0,-1]] = x[[0,-1]]
    old,new = depth(x),depth(out)
    shortest = np.linalg.norm(np.diff(out,axis=0),axis=1).min()
    if old.max()<=1.:
        reason = "shallow"
    elif np.all(gain>=1.-1.e-10):
        reason = "inside"
    elif np.any((old>1.) & (new<=1.)):
        reason = "depth"
    elif shortest<1.5:
        reason = "length"
    else:
        reason = "apply"
    return out,dict(offset=offset,gain=gain,before=old,after=new,shortest=shortest,
                    reason=reason,knots=out)


def project(state,blur):
    graph = state.graph
    nodes,handles = graph.nodes.copy(),graph.handles.copy()
    records = []
    for p in atlas(graph).paths:
        ids = list(p.vertices)
        if ids[0]==ids[-1] or len(ids)<3:
            continue
        knots,row = distribute(p.points,blur)
        records.append(dict(vertices=ids,**row))
        if row["reason"]!="apply":
            continue
        # Shared endpoints stay fixed. Handles follow each stored edge direction.
        segment = interpolate(knots,np.eye(2),nodes[ids,2])
        nodes[ids[1:-1],:2] = knots[1:-1]
        for e,forward,h in zip(p.edges,p.forward,segment.handles,strict=True):
            handles[e] = h if forward else h[::-1]
    used = any(r["reason"]=="apply" for r in records)
    out = state
    if used:
        out = q.center(state.replace_graph(a.Graph(nodes,graph.edges,handles)))
    return out,dict(input=graph.serial(),paths=records,applied=used)


def reallocate(log,pivot,panel,signal,loads):
    edits = contact(log,pivot,panel,signal,loads)
    result = []
    for state,edit in edits:
        if edit["action"]=="contact motion":
            state,proof = project(state,edit["blur"])
            edit = dict(edit,distribution=proof)
        result.append((state,edit))
    return result
