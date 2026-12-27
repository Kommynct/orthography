"""Independent checks of repeated conflicts and the new terminal attachments."""
from itertools import combinations,product
from math import dist,fsum,tanh

import numpy as np

from verify_contact_motion import check_fit
from verify_open_sweep import same


def eligibility(signal,local,peaks):
    order = sorted(range(4),key=lambda k:tuple(signal[k]))
    pairs = []
    for x,y in combinations(range(4),2):
        data = []
        for wave in (4,8):
            i,j = sorted((wave+order[x],wave+order[y]))
            if local[i][0] and local[j][0] and (i,j) in peaks:
                data.append(peaks[i,j])
        if len(data)==2 and min(data)>.74:
            pairs.append([x,y]+data)
    best = None
    for bits in product((0,1),repeat=len(pairs)):
        group = [p for p,b in zip(pairs,bits,strict=True) if b]
        used = {k for p in group for k in p[:2]}
        if len(used)==2*len(group):
            rank = (-len(group),-fsum(min(p[2:]) for p in group),group)
            if best is None or rank<best:
                best = rank
    moves = {}
    for x,y,*_ in best[-1]:
        if local[8+order[x]][1]<local[8+order[y]][1]:
            x,y = y,x
        moves[order[x]] = y
    return moves,dict(chosen=best[-1],candidates=pairs)


def check(before,after,proof,amount):
    from verify_collective_transaction import graph_counts
    tips,hubs,cycles = graph_counts(before)
    assert graph_counts(after)==(tips+1,hubs+1,cycles)
    assert proof["action"]=="terminal expansion"
    nodes = before["nodes"]
    n = len(nodes)
    neighbors = [[] for _ in nodes]
    for i,j in before["edges"]:
        neighbors[i].append(j)
        neighbors[j].append(i)
    options = proof["options"]
    assert [r["tip"] for r in options]==[k for k,b in enumerate(neighbors) if len(b)==1]
    blur = .65*24./14.
    same(proof["blur"],blur,1.e-12)
    for r in options:
        i,j = r["tip"],r["parent"]
        assert neighbors[i]==[j]
        x,y,w = nodes[i]
        origin = complex(x,y)
        direction = origin-complex(*nodes[j][:2])
        direction /= abs(direction)
        gap = float("inf")
        for h,sign in enumerate((-1,1)):
            lateral = max(sign*((complex(u,v)-origin)/direction).imag for u,v,_ in nodes)
            skew = tanh(lateral/(blur+w)-2.+sign*(2.*amount-1.))
            run = blur+(1.75+.46*skew)*w
            rise = 2.*blur+(2.42-.35*skew)*w
            target = direction*complex(run,sign*rise)
            same(r["offsets"][h],[target.real,target.imag],1.e-12)
            same(r["ends"][h],max(.875,w*(.965-.025*skew)),1.e-12)
            for f in (.5,1.):
                t = origin+target*f
                gap = min(gap,min(dist((t.real,t.imag),(a,b))-radius
                                  for k,(a,b,radius) in enumerate(nodes) if k!=i))
        same(r["room"],gap,1.e-12)
    use = min(options,key=lambda r:(-round(r["room"],9),r["tip"]))
    i = use["tip"]
    assert i==proof["site"] and len(after["nodes"])==n+2
    assert [list(e) for e in after["edges"]]==[list(e) for e in before["edges"]]+[[i,n],[i,n+1]]
    y = np.asarray(after["nodes"])
    x = np.asarray(nodes)
    factor = proof["factor"]
    same(y[:n,:2]-y[i,:2],factor*(x[:,:2]-x[i,:2]))
    same(y[n:,:2]-y[i,:2],factor*np.asarray(use["offsets"]))
    same(y[:,2],np.r_[x[:,2],use["ends"]],1.e-12)
    same(after["handles"][:-2],factor*np.asarray(before["handles"]))
    same(after["handles"][-2:],np.zeros((2,2,2)))
    check_fit(after,proof)


def verify(journal,signal,known,scores,edits):
    items = journal["items"]
    peaks = {p:float(max(scores.edge(*p,False))) for p in known}
    local = {}
    for k in range(4,12):
        v = items[k]["local"]
        clear = not (v["bad"] or v["unresolved"] or any(h==0 for h,*_ in v["missing"]))
        local[k] = clear,v["margins"][0]
    moves,allocation = eligibility(signal,local,peaks)
    for i,r in enumerate(edits):
        assert r["allocation"]==allocation and r["opponent"]==moves.get(i)
        if i in moves:
            assert r["mode"]=="terminal expansion"
            graph = items[12+i]["local"]["axis"]
            if "area_fit" in r:
                graph = r["area_fit"]["before"]
            check(items[8+i]["local"]["axis"],graph,r["change"],r["amount"])
        else:
            assert r["mode"]=="relaxed arc"
    return moves
