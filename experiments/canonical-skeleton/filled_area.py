"""Vector proposal information only. The exported observer still decides."""
import numpy as np
from shapely import affinity

from elastic_edit import q
from accessible_branches import plan as allocate
from contact_motion import reallocate as redistribute


_X,_W = np.polynomial.legendre.leggauss(12)
_X = .5*(_X+1.)
_W = .5*_W


def _flux(a,d):
    """Integral along each directed segment of the radial flux coefficient.

    The divergence of x H(r) is (r-b)_+ squared when
    H(r) = integral from 0 to r of t (t-b)_+ squared dt / r squared.
    Split at the circle and bound each quadrature interval's length.
    """
    b = .55
    square = np.sum(d*d,axis=1)
    mid = -np.sum(a*d,axis=1)/square
    near = a+mid[:,None]*d
    half = np.sqrt(np.maximum(0.,b*b-np.sum(near*near,axis=1))/square)
    cuts = np.clip(np.stack([mid-half,mid+half],axis=1),0.,1.)
    cross = a[:,0]*d[:,1]-a[:,1]*d[:,0]
    total = 0.
    for left,right in ((np.zeros(len(a)),cuts[:,0]),(cuts[:,1],np.ones(len(a)))):
        pieces = np.ceil((right-left)*np.sqrt(square)*4.).astype(int)
        index = np.repeat(np.arange(len(a)),pieces)
        if not len(index):
            continue
        k = np.arange(len(index))-(np.cumsum(pieces)-pieces)[index]
        step = (right[index]-left[index])/pieces[index]
        t = left[index,None]+step[:,None]*(k[:,None]+_X)
        x,y = a[index].T
        u,v = d[index].T
        r = np.hypot(x[:,None]+u[:,None]*t,y[:,None]+v[:,None]*t)
        f = np.maximum(0.,r-b)**3*(3.*r+b)/(12.*np.maximum(r,b)**2)
        total += np.sum(cross[index]*step*(f@_W))
    return total


def excess(region):
    """Compute the centered area average over all components minus holes."""
    if region.is_empty or not region.is_valid or region.area<=0.:
        raise ValueError("invalid filled area")
    center = np.asarray(region.centroid.coords[0])
    span = np.array([q.a.ADV/2.-2.,9.2])
    parts = region.geoms if region.geom_type=="MultiPolygon" else [region]
    value = 0.
    for body in parts:
        for i,ring in enumerate([body.exterior,*body.interiors]):
            z = (np.asarray(ring.coords)-center)/span
            d = np.diff(z,axis=0)
            keep = np.any(d!=0.,axis=1)
            sign = 1. if ring.is_ccw==(i==0) else -1.
            value += sign*_flux(z[:-1][keep],d[keep])
    return float(value*np.prod(span)/region.area)


def _trial(state,tick):
    g = state.graph
    s = tick/256.
    nodes = g.nodes.copy()
    nodes[:,:2] = 12.+s*(nodes[:,:2]-12.)
    def layer(z):
        return affinity.scale(z,s,s,origin=(12.,12.))
    trial = q.f.State(q.a.Graph(nodes,g.edges,s*g.handles),
                      layer(state.added),layer(state.cut),state.precision)
    z = trial.region(q.v.FINE_TOL)
    delta = 12.-np.array(z.centroid.coords[0])
    p,w = q.a.arc_data(trial.graph)
    axis = q.sr.center_rows(p+delta,w,q.a.ADV)["peripheral_excess"]
    ink = excess(z)
    fits = (ink<=.94*q.LIMITS["peripheral"] and
            axis<=.94*q.LIMITS["generated_peripheral"][0])
    return q.translated(trial,delta),dict(tick=tick,area=z.area,ink=ink,axis=axis,fits=bool(fits))


def fit(state):
    """Contract path coordinates with fixed radii. Never infer acceptance."""
    rows = []
    def read(tick):
        candidate,row = _trial(state,tick)
        rows.append(row)
        return candidate if row["fits"] else None
    lo,hi = 192,256
    out = read(hi)
    if out is not None:
        chosen = hi
    else:
        out = read(lo)
        if out is None:
            chosen,out = hi,state
        else:
            while hi-lo>1:
                mid = (hi+lo)//2
                choice = read(mid)
                if choice is None:
                    hi = mid
                else:
                    out,lo = choice,mid
            chosen = lo
    if chosen==256:
        # Preserve the original centered bytes when no contraction was made.
        out = state
    return out,dict(before=state.graph.serial(),chosen=chosen,trials=rows)


def _apply(row):
    state,record = row
    # These two operations start on graph-only donors. The integral and
    # coordinate operation also support signed regions for future callers.
    assert state.graph.edges and state.added.is_empty and state.cut.is_empty
    adjusted,proof = fit(state)
    return adjusted,dict(record,area_fit=proof)


def plan(signal,start,current,log):
    rows = allocate(signal,start,current,log)
    return [_apply(row) if row[1]["mode"]=="terminal expansion" else row for row in rows]


def reallocate(log,pivot,panel,signal,loads):
    rows = redistribute(log,pivot,panel,signal,loads)
    direct = {12+i for i,e in enumerate(log.trace[2]["edits"]) if e["mode"]=="terminal expansion"}
    return [_apply(row) if row[1]["action"]=="terminal reserve" and row[1]["source"] in direct
            else row for row in rows]
