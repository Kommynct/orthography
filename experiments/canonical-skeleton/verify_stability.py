"""Rebuild development evidence from the sealed arrays. No image production or scoring."""
from itertools import combinations
import math
import resource
from time import perf_counter

import numpy as np
from scipy.ndimage import gaussian_filter
from scipy.spatial.distance import cdist

import adaptive_support as physical
from verify_terminal_reserve import walk
from verify_turn_pixels import inspect

SIZES = (14,18,24)
VIEWS = ("raw","minimized")


def agree(a,b):
    if isinstance(a,dict):
        assert a.keys()==b.keys()
        for k in a:
            agree(a[k],b[k])
    elif isinstance(a,(list,tuple)):
        assert len(a)==len(b)
        for x,y in zip(a,b,strict=True):
            agree(x,y)
    elif isinstance(a,(float,np.floating)):
        assert math.isfinite(a) and abs(a-b)<=1e-12
    else:
        assert a==b


def rebuild(item,images,first,phases,live):
    """Share path correspondence and the normalization primitive with the observer.
    Rebuild sites, the two distance directions, intensity and pruning independently.
    """
    local = item["local"]
    graph = item["export"]["state"]["graph"]
    assert graph==local["axis"]
    g = physical.a.Graph(np.array(graph["nodes"],float),tuple(map(tuple,graph["edges"])),
                         np.array(graph["handles"],float))
    source,error = physical.geometry(g)
    probes,signs = physical.targets(source,error)
    hubs = []
    degree = np.bincount(np.ravel(g.edges))
    for i,d in enumerate(degree):
        if d>=2:
            probes["node"+str(i)] = (g.nodes[i,:2],True)
        if d>=3:
            hubs.append(g.nodes[i,:2])
    for i,(center,_) in enumerate(local["cavities"]):
        probes["space"+str(i)] = (center,False)
    out = []
    for h in range(item["phases"]):
        ink = images["ink"][first+h]
        offset = np.asarray(phases[h])
        assert ink.shape==(112,112)
        for j,size in enumerate(SIZES):
            prior = local["optical"][3*h+j]
            assert (prior["phase"],prior["size"])==(h,size)
            raw,mini = images[f"masks_{size}"][first+h]
            visible = gaussian_filter(ink,112*.65/size)
            solid = np.argwhere(visible>.35)
            span = int(1+(solid.max(0)-solid.min(0)).max())
            assert prior.get("span",span)==span
            gray = physical.q.v.engine.center_shape(visible.astype(np.float32),64,48)
            frame = physical.a.vc.inverse_frame(ink,size)
            weights,slack = {},{}
            for stage,image in (("ink",ink),("filtered",visible),("normalized",gray)):
                yx = np.argwhere(np.ones(image.shape,bool))
                xy = frame(yx) if stage=="normalized" else (yx[:,::-1]+.5)*24/112
                for tag,(p,positive) in probes.items():
                    delta = xy-(p+offset)
                    selected = np.sqrt(np.sum(delta*delta,axis=-1))<=1
                    name = stage+"/"+tag
                    values = image[tuple(yx[selected].T)]
                    weights[name] = None
                    if values.size:
                        level = float(np.max(values))
                        weights[name] = level
                        slack[name] = (level-.35)*(1 if positive else -1)
            clouds,links = [],[]
            for index,mask in enumerate((raw,mini)):
                prefix = VIEWS[index]+"/"
                coords = frame(np.argwhere(mask))-offset
                clouds.append(coords)
                for tag,(p,positive) in probes.items():
                    closest = np.min(np.linalg.norm(coords-np.asarray(p),axis=-1))
                    slack[prefix+tag] = float((1-closest)*(1 if positive else -1))
                pixels = inspect(mask)["junctions"]
                actual = frame(pixels)-offset if pixels else []
                # The observer iterates a set. Compare unordered centers.
                agree(sorted(map(list,actual)),sorted(prior["junctions"][index]))
                if hubs and pixels:
                    dist = np.linalg.norm(np.array(hubs)[:,None]-actual,axis=-1)
                    slack[prefix+"site_to_pixel"] = 1.-float(max(map(min,dist)))
                    slack[prefix+"pixel_to_site"] = 1.-float(max(map(min,dist.T)))
                try:
                    skeleton = physical.skeleton(mask,frame,offset)
                except ValueError:
                    witness = dict(status="degenerate",linked=False)
                else:
                    witness = physical.relation(source,skeleton,signs)
                assert witness["linked"]==prior["linked"][index]
                links.append(dict(status=witness["status"],position=witness.get("position"),
                            paths=witness.get("path_map",[]),ends=witness.get("end_dots",[]),
                            depths=witness.get("depths",[])))
                for term in ("end_dots","depths"):
                    for n,x in enumerate(witness.get(term,[])):
                        slack[prefix+term+"/"+str(n)] = x
            distance = cdist(*clouds)
            lengths = walk(raw)
            magnification = 48./max(1.,span*size/112.)
            limit = 1.5*magnification
            room = (min(lengths)-limit)*24./(magnification*size) if lengths else None
            if room is not None:
                slack["pruning"] = room
            out.append(dict(phase=h,size=size,levels=weights,slack=slack,links=links,
                       fit=[distance.min(1).max(),distance.min(0).max()],
                       pruning=dict(span=span,size=size,lengths=lengths,limit=limit,room=room)))
    if live:
        agree(out,local["stability"])
    return out


def read_views(folder,journal,live=True):
    with np.load(folder/"search"/"pixels.npz",allow_pickle=False) as z:
        images = {k:z[k] for k in z.files}
    assert all(len(v)==35 for v in images.values())
    views = {}
    first = 0
    for tag,item in enumerate(journal["items"]):
        views[tag] = rebuild(item,images,first,journal["phases"],live)
        first += item["phases"]
    assert first==35 and len(views)==20
    return views


def changes(rows):
    if len(rows)==3:
        return None
    assert len(rows)==6
    alerts,lower,loss = [],[],[]
    for k,size in enumerate(SIZES):
        a,b = rows[k],rows[k+3]
        assert (a["phase"],b["phase"])==(0,1) and a["size"]==b["size"]==size
        for name in sorted(set(a["slack"]).union(b["slack"])):
            x,y = a["slack"].get(name),b["slack"].get(name)
            if x is None or y is None:
                alerts.append([size,name])
                continue
            small,large = sorted([x,y])
            room = small-(large-small)
            if room<=0:
                alerts.append([size,name])
            if y<x:
                lower.append([size,name])
        for j,stage in enumerate(VIEWS):
            p,r = a["links"][j],b["links"][j]
            if p["position"] is not None and r["position"] is not None:
                loss.append([size,stage,r["position"]-p["position"]])
    return dict(alerts=alerts,deteriorated=lower,position_change=loss,
                fit_change=(np.array([r["fit"] for r in rows[3:]])-
                            np.array([r["fit"] for r in rows[:3]])).tolist())


def edge_history(records,live):
    """Each record has two directions. Canonicalize tags before comparing corners."""
    by_pair = {}
    for index,r in enumerate(records):
        i,c,h = r["left"]
        j,d,k = r["right"]
        assert c==d and i%4!=j%4 and 0<=c<7
        order = [0,1] if i<j else [1,0]
        p = (min(i,j),max(i,j))
        key = (c,h,k) if i<j else (c,k,h)
        rows = by_pair.setdefault(p,{})
        assert key not in rows
        def both(name):
            return [r[name][m] for m in order]
        rows[key] = dict(index=index,value=max(r["maxima"]),directed=both("maxima"),
                         transforms=both("transforms"),at=both("at_nominal") if live else None)
    info = {}
    for edge,rows in sorted(by_pair.items()):
        assert len(rows) in (7,25)
        cross = len(rows)==25
        axis = rows[0,0,0]
        channels = []
        for c in range(1,7):
            group = [rows[c,u,v] for u,v in ([(0,0),(0,1),(1,0),(1,1)] if cross else [(0,0)])]
            nominal = group[0]
            changed,needs = [],[]
            for z in group:
                changed.append([x!=y for x,y in zip(z["transforms"],nominal["transforms"])])
                if live:
                    for m in range(2):
                        assert 0<=z["at"][m]<=z["directed"][m]
                        if not changed[-1][m]:
                            assert z["at"][m]==z["directed"][m]
                    needs.append(z["value"]>.74 and max(z["at"])<=.74)
            values = [z["value"] for z in group]
            high,low = max(values),min(values)
            channels.append(dict(size=SIZES[(c-1)//2],kind=VIEWS[(c-1)%2],
                         records=[z["index"] for z in group],scores=values,changed=changed,
                         needs_change=needs if live else None,spread=high-low if cross else None,
                         stress=high+(high-low) if cross else None))
        if live:
            assert axis["at"]==axis["directed"]
        info[edge] = dict(tags=edge,axis=axis["value"],axis_record=axis["index"],
                    channels=channels,peak=max(z["value"] for z in rows.values()),
                    nominal=max(z["value"] for (_,u,v),z in rows.items() if u==v==0),
                    stress=max([axis["value"]]+[x["stress"] for x in channels]) if cross else None)
    return info


def rank_passes(ordered,features,pairs):
    ranked = []
    for group in ordered:
        bad = [i for i in group if features[i]["alerts"]]
        witnesses = [pairs[p]["stress"] for p in combinations(sorted(group),2)]
        key = [len(bad),len([s for s in witnesses if s>.74]),max(witnesses)]
        ranked.append(dict(tags=list(group),key=key))
    return ranked


def decision(folder,journal,finalists):
    start = perf_counter()
    event = journal["events"][-1]
    views = read_views(folder,journal)
    features = {k:changes(r) for k,r in views.items()}
    pairs = edge_history(journal["table"]["records"],True)
    eligible = [v for v in finalists if not any(v["local"]) and v["peak"]<=.74]
    ordered = rank_passes([v["tags"] for v in eligible],features,pairs)
    assert event["stability"]==dict(original=list(finalists[0]["tags"]),passes=ordered)
    assert sorted(e for e,r in pairs.items() if r["stress"] is not None)==list(map(tuple,event["known"]))
    choice = min(range(len(ordered)),key=lambda i:ordered[i]["key"]) if ordered else 0
    winning = eligible[choice] if ordered else finalists[0]
    if "policy" in event:
        assert event["policy"]=="contact motion"
        winning = finalists[0]
    assert list(winning["tags"])==event["selected"]
    return winning,dict(original=finalists[0]["tags"],passes=ordered,position=choice,
                        submitted=winning["tags"],warning_choice=ordered[choice]["tags"] if ordered else None,
                        seconds=perf_counter()-start,peak_KiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
                        members=[features[k] for k in range(len(features))],pairs=list(pairs.values()))
