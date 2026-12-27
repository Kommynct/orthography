"""Use repeated measured conflicts to open space at an existing free terminal."""
from itertools import combinations
from math import fsum,tanh

import numpy as np

from elastic_edit import q,unit
from shared_wall import fit_network
from shoulder_relaxation import plan as default_plan


def match(signal,local,peaks):
    """Maximum disjoint set of repeated vetoes. All keys in coefficient order."""
    order = sorted(range(len(signal)),key=lambda k:tuple(signal[k]))
    n = len(order)
    candidates = []
    for a,b in combinations(range(n),2):
        rows = [tuple(sorted((order[a]+h*n,order[b]+h*n))) for h in (1,2)]
        if all(p in peaks and peaks[p]>.74 and all(local[k][0] for k in p) for p in rows):
            candidates.append((a,b,*(peaks[p] for p in rows)))
    # Exact small control. Nonconflicting moves can be made simultaneously.
    def groups(left):
        if not left:
            yield ()
            return
        a,*tail = left
        yield from groups(tail)
        for edge in candidates:
            if edge[0]==a and edge[1] in tail:
                for rest in groups([i for i in tail if i!=edge[1]]):
                    yield (edge,)+rest
    def key(group):
        return -len(group),-fsum(min(p,q) for _,_,p,q in group),group
    chosen = min(groups(list(range(n))),key=key)
    moves = {}
    for a,b,_,_ in chosen:
        source = max((a,b),key=lambda t:(local[2*n+order[t]][1],-t))
        moves[order[source]] = order[b if source==a else a]
    return moves,dict(candidates=candidates,chosen=chosen)


def sites(g,amount,blur):
    """Evaluate outward room in the local frame. All existing knots participate."""
    adjacent = [[] for _ in g.nodes]
    for i,j in g.edges:
        adjacent[i].append(j)
        adjacent[j].append(i)
    xy = g.nodes[:,:2]
    for tip,neighbors in enumerate(adjacent):
        if len(neighbors)!=1:
            continue
        parent, = neighbors
        direction = unit(xy[tip]-xy[parent])
        normal = np.array([-direction[1],direction[0]])
        xy0 = xy-xy[tip]
        width = g.nodes[tip,2]
        tube = width+blur
        offsets,ends = [],[]
        for side in (-1,1):
            # Crowding on one side carries its extension farther outward.
            occupied = float(max(xy0@(side*normal)))
            tilt = tanh((occupied-2.*tube)/tube+side*(2.*amount-1.))
            forward = tube+width*(.75+.46*tilt)
            reach = 2.*tube+width*(.42-.35*tilt)
            step = direction*forward+side*normal*reach
            offsets.append(step)
            ends.append(max(.875,width*(.965-.025*tilt)))
        # Compare clearance from the *other* old knots at half and full reach.
        d = np.asarray(offsets)
        samples = np.vstack((.5*d,d))
        keep = np.arange(len(xy))!=tip
        gaps = np.linalg.norm(samples[:,None]-xy0[None,keep],axis=2)-g.nodes[keep,2]
        yield dict(tip=tip,parent=parent,offsets=d,ends=ends,room=float(gaps.min()))


def extend(state,amount):
    blur = max(24.*b/s for s,b in zip(q.sr.SIZES,q.c.CFG["simplification_blurs"],strict=True))
    options = list(sites(state.graph,amount,blur))
    # Resolve insignificant numerical differences before breaking an intrinsic knot tie.
    use = max(options,key=lambda r:(round(r["room"],9),-r["tip"]))
    node = use["tip"]
    x = state.graph.nodes[node]
    for step,radius in zip(use["offsets"],use["ends"],strict=True):
        state,(start,end) = state.insert(q.c.line(x[:2],x[:2]+step),
                                          [x[2],radius],(node,None))
        assert start==node and end==len(state.graph.nodes)-1
    graph,factor,mass,rim = fit_network(state.graph)
    return q.center(state.replace_graph(graph)),dict(action="terminal expansion",options=options,
                    site=node,blur=blur,factor=factor,predicted_mass=mass,predicted_peripheral=rim)


def plan(signal,start,current,log):
    before = log.budget,log.table.units
    assert len(start)==4 and len(log.items)==12
    known = {tuple(sorted((u[0],v[0]))) for u,v in log.table.forward}
    peaks = {p:float(max(log.table.rows(*p))) for p in known}
    local = {}
    for k in range(4,12):
        v = log.local(k)
        local[k] = not any(v["score"]),v["margins"][0]
    moves,proof = match(signal,local,peaks)
    rows = default_plan(signal,start,current,log,alternatives={
        i:(log.items[8+i]["s"],extend) for i in moves})
    info = sorted(range(4),key=lambda k:tuple(signal[k]))
    for i,(_,edit) in enumerate(rows):
        edit.update(allocation=proof,opponent=info.index(moves[i]) if i in moves else None)
    assert before==(log.budget,log.table.units)
    return rows
