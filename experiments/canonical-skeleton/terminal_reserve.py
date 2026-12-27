"""Exchange reach between attached ends and the paths that carry them."""
from math import fsum,hypot,tanh

import numpy as np

from elastic_edit import a,atlas,q
from open_sweep import redistribute


def split(g):
    degree = np.bincount(np.ravel(g.edges))
    arms = []
    free = np.zeros(len(g.edges),bool)
    for p in atlas(g).paths:
        ids = p.vertices
        if degree[ids[0]]==1:
            ids = ids[::-1]
        if degree[ids[-1]]==1:
            arms.append((ids[0],ids[1:],p.edges))
            free[p.edges] = True
    lengths = a.arc_data(g)[1].reshape(-1,64).sum(1)
    return arms,free,lengths,float(lengths[free].sum()/lengths.sum())


def measure(mask,size,span):
    """Length over the initial pruning threshold, in physical cell units."""
    cfg = q.c.CFG
    factor = (cfg["canonical_canvas"]-16)/max(1.,span*size/cfg["analysis_px"])
    limit = factor*cfg["skeleton_spur_tolerance_native_px"]
    chains,points = q.sr.sk._chains(mask)
    lengths = []
    for chain in chains:
        lo,hi = sorted(len(q.sr.sk._neighbors(chain[k],points)) for k in (0,-1))
        if lo==1 and hi>=3:
            lengths.append(fsum(hypot(i-u,j-v) for (i,j),(u,v) in zip(chain,chain[1:])))
    return dict(size=size,span=span,limit=limit,lengths=sorted(lengths),
                room=(min(lengths)-limit)*24./(factor*size) if lengths else None)


def resize(state,parts,views,local,drive):
    """Retain every attachment and scale each maximal path as a whole."""
    arms,free,lengths,_ = parts
    assert arms and not free.all()
    blur = max(24.*b/s for s,b in zip(q.sr.SIZES,q.c.CFG["simplification_blurs"],strict=True))
    room = min(v["room"] if len(v["lengths"])==len(arms) else -.5*blur for v in views)
    usable = room-.5*blur
    if usable<0:
        take = max(-1.25*blur,usable)
    elif drive<0:
        take = .5*blur*drive
    else:
        take = .5*usable*drive
    longest = max(lengths[edges].sum() for _,_,edges in arms)
    end_scale = max(1.5/lengths[free].min(),1.-take/longest)
    # Split spare room between radius and the supporting paths. Fall back
    # to the extra length alone on a graph without any cavities.
    gap = min((c for _,c in local["cavities"]),default=None)
    loss = any(any(label.startswith("space") for _,label in reasons)
               for _,_,reasons in local["losses"])
    need = 0. if gap is None else max(0.,1.+blur-gap)+.35*blur*loss
    g = state.graph
    nodes = g.nodes.copy()
    radius = float(min(nodes[:,2]))
    trim = min(.30*need,max(0.,radius-.90))
    nodes[:,2] -= trim
    released = (1.-end_scale)*lengths[free].sum()
    grow = max(0.,released)/lengths[~free].sum()
    if gap is not None:
        grow += (need-trim+.25*blur*max(0.,drive))/(gap+radius)
    # Sweep area is linear in each path scale. Keep the remaining budget
    # for the core after paying for the ends. Guards still decide on export.
    w = a.arc_data(g)[1].reshape(-1,64)
    t = (np.arange(64)+.5)/64.
    r = nodes[np.asarray(g.edges),2]
    mass = 2.*np.sum(w*(r[:,:1]*(1.-t)+r[:,1:]*t),axis=1)
    budget = (72.-end_scale*mass[free].sum())/mass[~free].sum()
    core_scale = max(1.,min(1.22,1.+grow,budget))
    xy = g.nodes[:,:2]
    center = xy.mean(axis=0)
    nodes[:,:2] = center+core_scale*(xy-center)
    for root,ids,_ in arms:
        nodes[list(ids),:2] = nodes[root,:2]+end_scale*(xy[list(ids)]-xy[root])
    factors = np.where(free,end_scale,core_scale)
    graph = a.Graph(nodes,g.edges,g.handles*factors[:,None,None])
    return q.center(state.replace_graph(graph)),dict(blur=blur,room=room,take=take,gap=gap,
        space_loss=loss,trim=trim,released=released,free=np.flatnonzero(free),
        scales=[end_scale,core_scale],predicted_mass=mass@factors)


def reallocate(log,pivot,panel,signal,loads,*,motion=None):
    """All four proposals depend only on the already recorded observations."""
    atlas_by_tag = [split(item["s"].graph) for item in log.items]
    weights = np.zeros((4,4))
    for (i,j),row in zip(q.PAIRS,panel,strict=True):
        weights[i,j] = weights[j,i] = fsum(float(x)**12 for x in row)
    rivals = [atlas_by_tag[k][-1] for k in pivot]
    result = []
    for i,k in enumerate(pivot):
        candidates = [t for t in range(i,len(atlas_by_tag),4)
                      if atlas_by_tag[t][0] and not atlas_by_tag[t][1].all()]
        if not candidates:
            if motion is not None and not any(log.local(k)["score"]):
                result.append(motion(i))
                continue
            result.append(redistribute(log.items[k]["s"],signal[i],loads[i],
                                       len(log.local(k)["missing"])))
            continue
        def key(t):
            return -len(log.items[t]["phases"]),sum(log.local(t)["score"]),t
        tag = min(candidates,key=key)
        item,local = log.items[tag],log.local(tag)
        views = []
        for z in local["optical"]:
            h,s = z["phase"],z["size"]
            raw = item["phases"][h]["stages"][q.sr.SIZES.index(s)][0]
            views.append(dict(phase=h,**measure(raw,s,z["span"])))
        parts = atlas_by_tag[tag]
        share = parts[-1]
        weight = fsum(weights[i])
        drive = tanh(3.*fsum(w*(u-share) for w,u in zip(weights[i],rivals))/weight) if weight else 0.
        state,proof = resize(item["s"],parts,views,local,drive)
        result.append((state,dict(action="terminal reserve",load=loads[i],source=tag,
                         missing=len(local["missing"]),views=views,share=share,drive=drive,
                         weights=weights[i],rivals=rivals,**proof)))
    return result
