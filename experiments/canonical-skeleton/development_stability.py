"""Use the two paid positions to test a second change of the same magnitude.

This extrapolation ranks complete passes only. No part is an acceptance bound.
"""
from itertools import combinations

import numpy as np

from completion_order import purchase
from terminal_reserve import measure
from support_kernel import STAGES, q


def capture(row,phase,images,masks,frame,sites,span):
    """Signed distances to actual probe predicates, before reducing them to bits."""
    delta = row["offset"]
    size = row["size"]
    slack = {}
    levels = {}
    threshold = q.c.CFG["threshold"]
    for name,img in zip(STAGES[:3],images,strict=True):
        yx = np.indices(img.shape).reshape(2,-1).T
        xy = frame(yx) if name=="normalized" else (yx[:,::-1]+.5)*24/len(img)
        for label,r in row["probes"].items():
            distance = np.linalg.norm(xy-(np.asarray(r["point"])+delta),axis=1)
            inside = distance<=1.
            key = name+"/"+label
            if not inside.any():
                levels[key] = None
                continue
            high = float(img.ravel()[inside].max())
            levels[key] = high
            slack[key] = (high-threshold) if r["expected"] else (threshold-high)
    links = []
    clouds = []
    for name,mask,obs in zip(STAGES[-2:],masks,row["extraction"],strict=True):
        xy = frame(np.argwhere(mask))-delta
        clouds.append(xy)
        for label,r in row["probes"].items():
            dist = float(np.linalg.norm(xy-r["point"],axis=1).min())
            slack[name+"/"+label] = 1.-dist if r["expected"] else dist-1.
        centers = obs["junction_pixels"]
        if sites and centers:
            dist = np.linalg.norm(np.array(sites)[:,None,:]-np.array(centers)[None,:,:],axis=2)
            slack[name+"/site_to_pixel"] = 1.-float(dist.min(axis=1).max())
            slack[name+"/pixel_to_site"] = 1.-float(dist.min(axis=0).max())
        link = obs["link"]
        links.append(dict(status=link["status"],position=link.get("position"),
                          ends=link.get("end_dots",[]),depths=link.get("depths",[]),
                          paths=link.get("path_map",[])))
        for kind in ("depths","end_dots"):
            for i,value in enumerate(link.get(kind,[])):
                slack[f"{name}/{kind}/{i}"] = value
    raw,mini = clouds
    distance = np.linalg.norm(raw[:,None]-mini[None,:],axis=2)
    fit = [float(distance.min(axis=d).max()) for d in (1,0)]
    pruning = measure(masks[0],size,span)
    if pruning["room"] is not None:
        slack["pruning"] = pruning["room"]
    return dict(size=size,phase=phase,levels=levels,slack=slack,links=links,
                fit=fit,pruning=pruning)


def warnings(rows):
    """Each key is one predicate on the same program, stage, probe and size."""
    assert len(rows)==6
    alarms = []
    for a,b in zip(rows[:3],rows[3:],strict=True):
        assert (a["phase"],b["phase"])==(0,1) and a["size"]==b["size"]
        u,v = a["slack"],b["slack"]
        for key in sorted(u.keys()|v.keys()):
            if key not in u or key not in v or min(u[key],v[key])<=abs(u[key]-v[key]):
                alarms.append([a["size"],key])
    return alarms


def envelope(series):
    """Axis once, then each visible channel in 00, 01, 10, 11 order."""
    assert len(series)==25
    return max([float(series[0])]+[float(max(z)+(max(z)-min(z)))
                for z in np.asarray(series[1:]).reshape(6,4)])


def choose(book,final):
    # Preserve E13a order on exact ties and whenever no complete pass exists.
    ranked = []
    alerts = {}
    envelope_by_edge = {}
    for tags in final["tested"]:
        if any(book.lower(tags)[0][:4]):
            continue
        for k in tags:
            if k not in alerts:
                alerts[k] = warnings(book.log.local(k)["stability"])
        pairs = list(combinations(sorted(tags),2))
        for p in pairs:
            assert p in book.full
            if p not in envelope_by_edge:
                envelope_by_edge[p] = envelope(book.known[p])
        values = [envelope_by_edge[p] for p in pairs]
        key = [sum(bool(alerts[k]) for k in tags),sum(v>.74 for v in values),max(values)]
        ranked.append(dict(tags=tags,key=key))
    chosen = min(ranked,key=lambda r:r["key"])["tags"] if ranked else final["tested"][0]
    return chosen,ranked


def select(book,groups,limit):
    old,final = purchase(book,groups,limit)
    units = book.log.table.units
    chosen,ranked = choose(book,final)
    final.update(stability=dict(original=old,passes=ranked),key=book.lower(chosen)[0])
    assert units==book.log.table.units
    return chosen,final
