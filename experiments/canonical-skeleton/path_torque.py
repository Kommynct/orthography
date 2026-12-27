"""Rotate attached paths using their own component of the paid contact field."""
from math import atan2,cos,pi,sin

import numpy as np

from contact_motion import fields,reallocate as contact,residual
from elastic_edit import a,q
from filled_area import _apply
from terminal_reserve import split


def rays(g,root):
    out = {}
    for k,edge in enumerate(g.edges):
        if root in edge:
            i = 0 if edge[0]==root else 1
            neighbor = edge[1-i]
            chord = g.nodes[neighbor,:2]-g.nodes[root,:2]
            out[neighbor] = chord+3.*g.handles[k,i]
    return out


def sector(directions,tip,positive):
    """Available angle toward the nearest incident tangent in this direction."""
    if any(np.linalg.norm(v)<1.e-9 for v in directions.values()):
        return 0.
    u = directions[tip]
    limit = pi
    for k,v in directions.items():
        if k==tip:
            continue
        cross = u[0]*v[1]-v[0]*u[1]
        angle = atan2(cross,u@v)
        if abs(angle)<1.e-10:
            return 0.
        limit = min(limit,(angle if positive else -angle)%(2.*pi))
    return limit


def rotate(state,parent,force,blur):
    """Rigid rotation per terminal, followed by a single common translation."""
    g = state.graph
    assert g.edges==parent.edges
    xy = parent.nodes[:,:2]
    pressure = residual(xy,force)
    parts = split(g)[0]
    degree = np.bincount(np.ravel(g.edges))
    rows = []
    for root,tail,edges in parts:
        if degree[root]<3:
            continue
        ids = list(map(int,tail))
        arm = xy[ids]-xy[root]
        turn = arm[:,::-1]*[-1.,1.]
        drive = np.sum(turn*pressure[ids])/np.linalg.norm(arm,axis=1).sum()
        rows.append(dict(root=int(root),nodes=ids,edges=sorted(map(int,edges)),drive=drive))
    assert rows
    strength = max(abs(r["drive"]) for r in rows)
    nodes,handles = g.nodes.copy(),g.handles.copy()
    for row in rows:
        root,ids,edges = row["root"],row["nodes"],row["edges"]
        arm = g.nodes[ids,:2]-g.nodes[root,:2]
        reach = np.linalg.norm(arm,axis=1).max()
        radius = g.nodes[root,2]
        guard = 2.*atan2(radius+blur/2.,2.*radius+blur/2.)
        gap = sector(rays(g,root),ids[0],row["drive"]>0.)
        budget = min(2.*radius/reach,.4*max(0.,gap-guard))
        angle = budget*row["drive"]/max(strength,1.e-8)
        if abs(angle)<1.e-9:
            angle = 0.
        row.update(gap=gap,guard=guard,reach=reach,budget=budget,angle=angle)
        if angle:
            matrix = np.array([[cos(angle),sin(angle)],[-sin(angle),cos(angle)]])
            nodes[ids,:2] = nodes[root,:2]+arm@matrix
            handles[edges] = handles[edges]@matrix
    used = any(r["angle"]!=0. for r in rows)
    trial = state
    if used:
        trial = q.center(state.replace_graph(a.Graph(nodes,g.edges,handles)))
    return trial,dict(input=g.serial(),pressure=pressure,paths=rows,applied=used)


def reallocate(log,pivot,panel,signal,loads):
    before = log.budget,log.table.units,len(log.table.records)
    rows = contact(log,pivot,panel,signal,loads)
    direct = {12+i for i,e in enumerate(log.trace[2]["edits"]) if e["mode"]=="terminal expansion"}
    result = []
    for i,(state,edit) in enumerate(rows):
        mixed = edit["action"]=="terminal reserve"
        k = pivot[i]
        parent = log.items[k]["s"].graph
        degree = np.bincount(np.ravel(parent.edges))
        eligible = (edit.get("source",k)==k and not any(log.local(k)["score"])
                    and edit["action"] in ("terminal reserve","contact motion")
                    and np.any(degree==1) and np.any(degree>=3)
                    and state.added.is_empty and state.cut.is_empty)
        if eligible:
            if mixed:
                drift,contacts,force = fields(log,pivot,signal,i)
                edit = dict(edit,drift=drift,contacts=contacts,force=force)
            state,proof = rotate(state,parent,edit["force"],edit["blur"])
            edit = dict(edit,torque=proof)
        fit = (mixed and edit["source"] in direct) or edit.get("torque",{}).get("applied")
        result.append(_apply((state,edit)) if fit else (state,edit))
    assert before==(log.budget,log.table.units,len(log.table.records))
    return result
