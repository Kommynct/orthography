"""Rebuild path eligibility, the limiting gain and actual stored cubic handles."""
from math import dist,fsum,hypot

import numpy as np

import autonomous_free_geometry as q
from verify_open_sweep import same


def paths(graph):
    adj = [[] for _ in graph["nodes"]]
    for i,j in graph["edges"]:
        adj[i].append(j)
        adj[j].append(i)
    for i,neighbors in enumerate(adj):
        if len(neighbors)==2:
            continue
        for j in neighbors:
            ids = [i,j]
            while len(adj[ids[-1]])==2:
                u, = set(adj[ids[-1]])-{ids[-2]}
                ids.append(u)
            if i<ids[-1] and len(ids)>2:
                yield tuple(ids)


def limits(x,blur):
    """Fit the control itself and intersect one-dimensional inequalities."""
    n = len(x)-1
    t = np.arange(n+1)/n
    w = 2.*t*(1.-t)
    rhs = x-((1.-t[:,None])**2*x[0]+t[:,None]**2*x[-1])
    control = np.linalg.lstsq(w[:,None],rhs,rcond=None)[0][0]
    mid = (x[0]+x[-1])/2.
    bounds = []
    for line,c,b in zip(x.T,control,mid,strict=True):
        span = line[-1]-line[0]
        if span==0.:
            bounds.append(0.)
            continue
        # Each normalized increment interpolates between 1 and the
        # contact proposal. Ensure at least 1/8 unit in that frame.
        bound = 1.
        for u in np.diff(line)*n/span:
            if u<.125:
                bound = min(bound,.875/(1.-u))
        if c!=b:
            bound = min(bound,max(0.,abs(span)/2.-blur)/abs(c-b))
        bounds.append(bound)
    return control-mid,np.asarray(bounds)


def derive(x,blur,row):
    offset,gain = limits(x,blur)
    same(row["offset"],offset)
    same(row["gain"],gain)
    n = len(x)-1
    points = []
    for i,p in enumerate(x):
        chord = (x[0]*(n-i)+x[-1]*i)/n
        points.append(p*gain+chord*(1.-gain))
    lengths = [dist(u,v) for u,v in zip(points,points[1:])]
    assert min(lengths)>0.
    def location(t):
        k = next(i for i in range(n) if fsum(lengths[:i+1])>=t)
        return points[k]+(points[k+1]-points[k])*(t-fsum(lengths[:k]))/lengths[k]
    z = np.vstack([x[0],*(location(fsum(lengths)*i/n) for i in range(1,n)),x[-1]])
    same(row["knots"],z)
    length = min(dist(u,v) for u,v in zip(z,z[1:]))
    same(row["shortest"],length)
    def reach(p):
        dx,dy = p[-1]-p[0]
        h = [(dx*v-dy*u)/hypot(dx,dy) for u,v in p-p[0]]
        return np.asarray([-min(h),max(h)])
    original,proposed = reach(x),reach(z)
    same(row["before"],original)
    same(row["after"],proposed)
    reason = ("shallow" if max(original)<=1. else "inside" if min(gain)>=1.-1.e-10
              else "depth" if any(old>1. and new<=1. for old,new in zip(original,proposed))
              else "length" if length<1.5 else "apply")
    assert row["reason"]==reason
    return z if reason=="apply" else None


def handles(z):
    d = np.diff(z,axis=0)
    velocity = d[:1].tolist()
    for left,right in zip(d,d[1:]):
        row = []
        for a,b in zip(left,right):
            if a*b<=0.:
                row.append(0.)
            else:
                size = min(1.45*min(abs(a),abs(b)),2./(1./abs(a)+1./abs(b)))
                row.append(size if a>0. else -size)
        velocity.append(row)
    velocity.append(d[-1])
    v = np.array(velocity)
    return np.stack([v[:-1]-d,d-v[1:]],axis=1)/3.


def verify(proof,after,blur):
    graph = proof["input"]
    nodes = np.array(graph["nodes"],float)
    links = graph["edges"]
    assert links==after["edges"]
    assert np.array_equal(nodes[:,2],np.array(after["nodes"])[:,2])
    target = np.asarray(graph["handles"],float).copy()
    edge = {tuple(sorted(pair)):k for k,pair in enumerate(links)}
    assert len(edge)==len(links)
    expected = set(paths(graph))
    changed = False
    for row in proof["paths"]:
        v = tuple(row["vertices"])
        assert v in expected
        expected.remove(v)
        z = derive(nodes[list(v),:2],blur,row)
        if z is None:
            continue
        changed = True
        nodes[list(v[1:-1]),:2] = z[1:-1]
        for i,j,h in zip(v[:-1],v[1:],handles(z),strict=True):
            k = edge[tuple(sorted((i,j)))]
            target[k] = h if links[k][0]==i else h[::-1]
            d = z[-1]-z[0]
            # Differences of the ordered controls have the chord's signs.
            u = nodes[j,:2]-nodes[i,:2]
            steps = np.array([u/3.+h[0],u/3.+h[1]-h[0],u/3.-h[1]])
            assert np.min(steps*d)>=-1.e-10
    assert not expected and proof["applied"] is changed
    if not changed:
        assert graph==after
        return
    same(target,after["handles"])
    # Use the actual pre-translation geometry to avoid quantization drift.
    raw = q.a.Graph(nodes,tuple(map(tuple,links)),target)
    region = q.joint_empty()[0].replace_graph(raw).region(q.v.FINE_TOL)
    offset = 12.-np.asarray(region.centroid.coords[0])
    same(nodes[:,:2]+offset,np.asarray(after["nodes"])[:,:2],1.e-7)
