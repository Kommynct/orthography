"""Independent leaf walks, tangential projections and cubic endpoint checks."""
from cmath import exp,phase
from math import atan,fsum,pi

import numpy as np

from autonomous_free_geometry import joint_empty,serial
from verify_open_sweep import same


def points(values):
    z = np.asarray(values)
    return z[...,0]+1j*z[...,1]


def leaves(graph):
    adj = [[] for _ in graph["nodes"]]
    for k,(u,v) in enumerate(graph["edges"]):
        adj[u].append((v,k))
        adj[v].append((u,k))
    paths = {}
    for tip,neighbors in enumerate(adj):
        if len(neighbors)!=1:
            continue
        tail = [tip]
        edges = []
        previous = None
        while True:
            at = tail[-1]
            other,k = next((j,k) for j,k in adj[at] if j!=previous)
            edges.append(k)
            if len(adj[other])!=2:
                if len(adj[other])>=3:
                    paths[tip] = (other,tail[::-1],sorted(edges))
                break
            tail.append(other)
            previous = at
    return paths


def opening(graph,root,next_node,sign):
    x = points(graph["nodes"])
    arguments = {}
    for k,endpoints in enumerate(graph["edges"]):
        if root not in endpoints:
            continue
        u,v = endpoints
        a,b = points(graph["handles"][k])
        # Cubic control beside the junction, relative to that junction.
        other,w = (v,a) if root==u else (u,b)
        tangent = (x[other]-x[root])/3.+w
        if 3.*abs(tangent)<1.e-9:
            return 0.
        arguments[other] = phase(tangent)
    center = arguments.pop(next_node)
    arcs = [(sign*(a-center))%(2.*pi) for a in arguments.values()]
    if min(min(arcs),2.*pi-max(arcs))<1.e-10:
        return 0.
    return min(pi,*arcs)


def check(parent,after,edit):
    proof = edit["torque"]
    g = proof["input"]
    assert parent["edges"]==g["edges"]==after["edges"]
    assert [p[2] for p in g["nodes"]]==[p[2] for p in after["nodes"]]
    z = points(parent["nodes"])
    values = points(edit["force"])
    basis = np.column_stack([np.ones(len(z)),z-z.mean()])
    rem = values-basis@np.linalg.lstsq(basis,values,rcond=None)[0]
    same(proof["pressure"],np.column_stack([rem.real,rem.imag]),1.e-12)
    forces = points(proof["pressure"])
    paths = leaves(g)
    assert paths
    drive = {}
    for tip,(root,tail,_) in paths.items():
        offsets = z[tail]-z[root]
        numer = fsum((f*d.conjugate()).imag for f,d in zip(forces[tail],offsets,strict=True))
        drive[tip] = numer/fsum(map(abs,offsets))
    rows = proof["paths"]
    assert len(rows)==len(paths) and {r["nodes"][-1] for r in rows}==set(paths)
    scale = max(1.e-8,*(abs(r["drive"]) for r in rows))
    x = points(g["nodes"])
    out,h = x.copy(),points(g["handles"])
    used = False
    blur = .65*24./14.
    same(edit["blur"],blur,1.e-12)
    for r in rows:
        tip = r["nodes"][-1]
        root,tail,edges = paths[tip]
        assert (r["root"],r["nodes"],r["edges"])==(root,tail,edges)
        same(drive[tip],r["drive"],1.e-12)
        reach = max(abs(x[i]-x[root]) for i in tail)
        radius = g["nodes"][root][2]
        guard = 2.*atan((2.*radius+blur)/(4.*radius+blur))
        gap = opening(g,root,tail[0],1 if r["drive"]>0. else -1)
        limit = max(0.,min((gap-guard)*2./5.,2.*radius/reach))
        angle = r["drive"]/scale*limit
        if abs(angle)<1.e-9:
            angle = 0.
        same([r["reach"],r["guard"],r["gap"],r["budget"],r["angle"]],
             [reach,guard,gap,limit,angle])
        assert bool(r["angle"])==bool(angle)
        used |= bool(angle)
        factor = exp(1j*r["angle"])
        out[tail] = x[root]+(x[tail]-x[root])*factor
        h[edges] *= factor
    assert proof["applied"] is used
    if not used:
        assert g==after
    # Full vector verification also checks the absolute centroid on every fit.
    same(np.abs(h-points(after["handles"])),np.zeros(h.shape))
    offset = points(after["nodes"])-out
    same(abs(offset-offset[0]),np.zeros(len(out)))


def verify(journal,trace):
    event = journal["events"][-1]
    empty = serial(joint_empty()[0])
    changed = []
    for i,edit in enumerate(event["edits"]):
        k = event["start"][i]
        parent = journal["items"][k]
        local = parent["local"]
        layers = parent["export"]["state"]
        direct = edit.get("source",k)==k
        eligible = (direct and not any(local["score"]) and bool(leaves(local["axis"]))
                    and edit["action"] in {"contact motion","terminal reserve"}
                    and all(layers[name]==empty[name] for name in ("added","cut")))
        assert ("torque" in edit)==eligible
        if eligible:
            target = journal["items"][16+i]["local"]["axis"]
            if "area_fit" in edit:
                target = edit["area_fit"]["before"]
            check(local["axis"],target,edit)
            if edit["torque"]["applied"]:
                changed.append(16+i)
    assert trace["torque"]["tags"]==changed
