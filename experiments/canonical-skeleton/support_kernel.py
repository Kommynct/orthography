"""Construction-safe projection of the pinned physical predicates.

These functions must remain source-identical to their laboratory versions.
The isolated process cannot import the experiments or their fixtures.
"""
from fractions import Fraction as F
from itertools import combinations

import numpy as np
from scipy.ndimage import gaussian_filter

import autonomous_free_geometry as q

a,v = q.a,q.v
STAGES = ("ink","filtered","normalized","threshold","raw","minimized")


def check(value, label):
    if not value:
        raise ValueError(label)


def diff(u,v):
    return (u[0]-v[0],u[1]-v[1])


def dot(u,v):
    return u[0]*v[0]+u[1]*v[1]


def separate(p,q):
    """Prove disjoint interiors, including endpoints against the other interior.

    A nonconstant projection of a Bezier curve lies strictly between the
    extreme projected controls at every interior parameter. In the flat
    case each contact endpoint of the other curve must itself be shared.
    """
    shared = {p[0],p[-1]} & {q[0],q[-1]}
    normals = [(1,0),(0,1)]
    for curve in (p,q):
        for x,y in combinations(curve,2):
            u,v = diff(x,y)
            normals.extend([(u,v),(-v,u)])
    for n in normals:
        if n==(0,0):
            continue
        l,r = ([dot(x,n) for x in w] for w in (p,q))
        if max(l)<min(r) or max(r)<min(l):
            return True
        for x,y,u,v in ((l,r,p,q),(r,l,q,p)):
            if max(x)!=min(y):
                continue
            if min(x)<max(x) and min(y)<max(y):
                return True
            if min(x)==max(x) and min(y)<max(y):
                if all(v[i] in shared or y[i]>min(y) for i in (0,-1)):
                    return True
            if min(y)==max(y) and min(x)<max(x):
                if all(u[i] in shared or x[i]<max(x) for i in (0,-1)):
                    return True
    return False


def embedding(graph):
    pts = [tuple(map(F,p)) for p in graph.nodes[:,:2]]
    curves = [tuple(tuple(map(F,z)) for z in p) for p,_ in a.curves(graph)]
    failures = []
    if len(set(pts))!=len(pts):
        failures.append(["coincident nodes"])
    for i,p in enumerate(curves):
        axis = diff(p[3],p[0])
        if axis==(0,0) or any(dot(diff(p[h+1],p[h]),axis)<0 for h in range(3)):
            failures.append(["injectivity",i])
    for i,h in combinations(range(len(curves)),2):
        if not separate(curves[i],curves[h]):
            failures.append(["contact",i,h])
    return curves,failures


def incidence(graph):
    degree = np.bincount(np.ravel(graph.edges),minlength=len(graph.nodes))
    sets = [{i} for i in range(len(degree))]
    for i,k in graph.edges:
        both = sets[i] | sets[k]
        for u in both:
            sets[u] = both
    components = len({min(s) for s in sets})
    return dict(degrees=degree,components=components,cycles=len(graph.edges)-len(degree)+components,
                junctions=(degree >= 3).sum(),terminals=(degree == 1).sum())


def feature_mode(feature):
    if isinstance(feature,str):
        check(feature in ("area","topology"),"unknown feature")
        return feature
    return "point"


def observe(image, frame, feature):
    mode = feature_mode(feature)
    if mode == "topology":
        return q.sr.sk.topology(image > q.c.CFG["threshold"])
    if mode == "area":
        if frame is None:
            pixel = (24/len(image))**2
        else:
            pixel = np.prod(frame([1,1])-frame([0,0]))
        return float(image.sum(dtype=float)*pixel)
    yx = np.argwhere(image > q.c.CFG["threshold"])
    xy = (yx[:,::-1]+.5)*24/len(image) if frame is None else frame(yx)
    return bool(len(xy) and np.linalg.norm(xy-feature,axis=1).min() <= 1.)


# Junction locations are assertions about visible centerlines, including signed ink.
def extracted(mask,frame,offset,expect):
    terminals,sites = expect
    pixels = set(map(tuple,np.argwhere(mask)))
    degrees = {p:len(q.sr.sk._neighbors(p,pixels)) for p in pixels}
    ends = sum(k == 1 for k in degrees.values())
    isolated = sum(k == 0 for k in degrees.values())
    centers = [frame(p)-offset for p,k in degrees.items() if k >= 3]
    ok = not centers and not sites
    if centers and sites:
        dist = np.linalg.norm(np.asarray(centers)[:,None,:]-np.asarray(sites)[None,:,:],axis=-1)
        ok = max(dist.min(0).max(),dist.min(1).max()) <= 1.
    return dict(terminal_pixels=ends,isolated=isolated,junction_pixels=centers,
                topology=q.sr.sk.topology(mask),incidence=bool(ok and ends == terminals and not isolated))


def optical(d):
    cfg = q.c.CFG
    n = cfg["canonical_canvas"]
    rows = []
    for size,blur,(raw,mini) in zip(q.sr.SIZES,cfg["simplification_blurs"],d["stages"],strict=True):
        visible = gaussian_filter(d["ink"],cfg["analysis_px"]*blur/size)
        center = v.engine.center_shape(visible.astype(np.float32),n,n-16)
        rows.append((visible,center,center>cfg["threshold"],raw,mini))
    return rows


def diagnose(row,target):
    losses = []
    for h,stage in enumerate(STAGES):
        if row["values"][h]!=target:
            losses.append([stage,"topology"])
        for label,probe in row["probes"].items():
            if probe["values"][h]!=probe["expected"]:
                losses.append([stage,label])
        if h<4:
            continue
        e = row["extraction"][h-4]
        for key,ok in (("incidence",e["incidence"] and tuple(e["topology"])==target),
                       ("link","link" not in e or e["link"]["linked"]),
                       ("depth","depth" not in e or e["depth"] is not None and e["depth"]>0),
                       ("straddle",e.get("straddle",True))):
            if not ok:
                losses.append([stage,key])
        # An error on the other skeleton is still binding on the group.
        e["loss"] = next((item for item in losses if item[0] in (*STAGES[:4],stage)),None)
    row["losses"] = losses
    row["first_loss"] = losses[0] if losses else None
    return [e["loss"] is None for e in row["extraction"]]
