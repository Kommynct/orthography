"""Downstream verification using pixel walks and edgewise cubic reconstruction."""
from itertools import combinations
import math

import numpy as np
from scipy.ndimage import gaussian_filter

from verify_open_sweep import same


def walk(mask):
    """Independent pixel graph. Follow every tip up to its first junction."""
    points = set(map(tuple,np.argwhere(mask).tolist()))
    adj = {p:set() for p in points}
    for y,x in points:
        for dy,dx in ((1,0),(0,1),(1,1),(-1,1)):
            p = y+dy,x+dx
            if p not in points:
                continue
            if dx*dy and ((y,p[1]) in points or (p[0],x) in points):
                continue
            adj[y,x].add(p)
            adj[p].add((y,x))
    lengths = []
    for tip,neighbors in adj.items():
        if len(neighbors)!=1:
            continue
        cur, = neighbors
        prev = tip
        steps = [math.dist(tip,cur)]
        while len(adj[cur])==2:
            nxt, = adj[cur]-{prev}
            steps.append(math.dist(cur,nxt))
            prev,cur = cur,nxt
        if len(adj[cur])>=3:
            lengths.append(math.fsum(steps))
    return sorted(lengths)


def partition(graph):
    nodes = np.asarray(graph["nodes"])
    adj = [[] for _ in nodes]
    lengths,mean = [],[]
    for k,(i,j) in enumerate(graph["edges"]):
        adj[i].append((k,j))
        adj[j].append((k,i))
        start,end = nodes[[i,j],:2]
        p,r = graph["handles"][k]
        t = np.arange(65)[:,None]/64.
        xy = start+t*(end-start)+3*t*(1.-t)*((1.-t)*p+t*r)
        d = np.hypot(*np.diff(xy,axis=0).T)
        lengths.append(math.fsum(d))
        mean.append(np.average((nodes[i,2]+np.diff(nodes[[i,j],2])[0]*(t[:-1,0]+1/128.)),weights=d))
    free,arms = set(),[]
    for start,neighbors in enumerate(adj):
        if len(neighbors)!=1 or neighbors[0][0] in free:
            continue
        steps = []
        at = start
        while True:
            k,other = next((k,v) for k,v in adj[at] if k not in free)
            steps.append(k)
            free.add(k)
            at = other
            if len(adj[at])!=2:
                break
        arms.append(math.fsum(lengths[k] for k in steps))
    s = math.fsum(arms)/math.fsum(lengths)
    return dict(free=sorted(free),arms=arms,share=s,mean=np.asarray(mean),lengths=np.asarray(lengths),
                mixed=0<len(free)<len(lengths))


def from_ink(raw,ink,phase,size):
    # Use the sealed 112 px raster. Never call the constructor's optical observer.
    assert ink.shape==(112,112) and raw.shape==(64,64)
    solid = gaussian_filter(ink,112.*.65/size)>.35
    rows,cols = np.nonzero(solid)
    span = int(1+max(rows.max()-rows.min(),cols.max()-cols.min()))
    native = max(1.,span*size/112.)
    limit = 72./native
    lengths = walk(raw)
    room = (min(lengths)*native/48.-1.5)*24./size if lengths else None
    return dict(phase=phase,size=size,span=span,lengths=lengths,room=room,limit=limit)


def verify_change(src,dst,record,parts,views,shares,weights):
    r = record
    assert r["action"]=="terminal reserve" and parts["mixed"]
    assert r["missing"]==len(src["missing"])
    assert len(views)==len(r["views"])==len(src["optical"])
    for row,test in zip(views,r["views"],strict=True):
        for k in ("phase","size","span"):
            assert row[k]==test[k]
        same(row["limit"],test["limit"],1.e-12)
        if row["lengths"]:
            same(row["lengths"],test["lengths"],1.e-12)
            same(row["room"],test["room"],1.e-12)
        else:
            assert test["lengths"]==[] and test["room"] is None
    same(w:=np.asarray(weights),r["weights"],1.e-12)
    same(shares,r["rivals"],1.e-12)
    share = parts["share"]
    drive = math.tanh(3.*(np.average(shares,weights=w)-share)) if w.sum() else 0.
    same([share,drive],[r["share"],r["drive"]],1.e-12)
    blur = .65*24./14.
    room = min(v["room"] if len(parts["arms"])==len(v["lengths"]) else -blur/2 for v in views)
    if room<blur/2:
        delta = max(-1.25*blur,room-blur/2)
    else:
        delta = (blur if drive<0 else room-blur/2)*drive/2.
    same([blur,room,delta],[r["blur"],r["room"],r["take"]])
    assert r["free"]==parts["free"]
    old,new = src["axis"],dst["axis"]
    assert old["edges"]==new["edges"]
    x,y = (np.asarray(z["nodes"]) for z in (old,new))
    free = np.isin(np.arange(len(old["edges"])),parts["free"])
    length = parts["lengths"]
    end = max(1.-delta/max(parts["arms"]),1.5/min(length[free]))
    gain = math.fsum(length[free])*(1.-end)
    assert r["space_loss"]==any(name.startswith("space") for _,_,loss in src["losses"] for _,name in loss)
    gap = min((v for _,v in src["cavities"]),default=None)
    assert r["gap"]==gap
    radius = min(x[:,2])
    cut = 0.
    expansion = max(gain,0.)/math.fsum(length[~free])
    if gap is not None:
        deficit = max(0.,1.+blur-gap)+(.35*blur if r["space_loss"] else 0.)
        cut = min(max(0.,radius-.90),.3*deficit)
        expansion += (deficit-cut+.25*blur*max(0.,drive))/(gap+radius)
    costs = 2.*length*(parts["mean"]-cut)
    cap = (72.-end*math.fsum(costs[free]))/math.fsum(costs[~free])
    core = max(1.,min(cap,1.22,1.+expansion))
    same([gain,cut],[r["released"],r["trim"]])
    same([end,core],r["scales"])
    same(x[:,2]-cut,y[:,2])
    # Differences remove the single common translation. Check every attachment,
    # internal node, handle and share of the final mass independently.
    for k,(i,j) in enumerate(old["edges"]):
        factor = end if free[k] else core
        same((x[i,:2]-x[j,:2])*factor,y[i,:2]-y[j,:2])
        same(np.asarray(old["handles"][k])*factor,new["handles"][k])
    fresh = partition(new)
    same(2.*math.fsum(fresh["mean"]*fresh["lengths"]),r["predicted_mass"])


def verify(folder,items,pivot,edits,loads):
    info = [partition(item["local"]["axis"]) for item in items]
    keys = [(tag,h) for tag,z in enumerate(items) for h in range(z["phases"])]
    assert len(keys)==35
    readings = {}
    with np.load(folder/"search"/"pixels.npz",allow_pickle=False) as data:
        ink = data["ink"]
        masks = {size:data[f"masks_{size}"] for size in (14,18,24)}
    for tag,shape in enumerate(info):
        if not shape["mixed"]:
            continue
        rows = []
        for obs in items[tag]["local"]["optical"]:
            h,s = obs["phase"],obs["size"]
            k = keys.index((tag,h))
            row = from_ink(masks[s][k,0],ink[k],h,s)
            assert row["span"]==obs["span"]
            rows.append(row)
        readings[str(tag)] = rows
    shares = [info[tag]["share"] for tag in pivot]
    pairs = list(combinations(range(4),2))
    tags = set()
    for i,r in enumerate(edits):
        options = [k for k in range(i,16,4) if info[k]["mixed"]]
        if not options:
            assert r["action"]!="terminal reserve"
            continue
        tag = min(options,key=lambda k:(-items[k]["phases"],sum(items[k]["local"]["score"]),k))
        assert r["source"]==tag
        weights = [0. if i==j else loads[pairs.index(tuple(sorted((i,j))))] for j in range(4)]
        target = items[16+i]["local"]
        if "area_fit" in r:
            target = dict(target,axis=r["area_fit"]["before"])
        if "torque" in r:
            target = dict(target,axis=r["torque"]["input"])
        verify_change(items[tag]["local"],target,r,info[tag],
                      readings[str(tag)],shares,weights)
        assert info[16+i]["mixed"]
        tags.add(16+i)
    return tags,readings
