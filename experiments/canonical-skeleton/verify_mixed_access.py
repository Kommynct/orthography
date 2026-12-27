"""Read signed regions and reconstruct each intervention from the saved controls."""
from functools import partial
from pathlib import Path
import sys

import numpy as np
from shapely.geometry import box

from feasibility_observations import a, b, d, j, q, t
import opportunity_observations as obs
from opportunity_program import specification
from response_audit import read
import verify_opportunity as v

NAMES = ["base","minus","plus","split","wide","boundary","graph","joint"]


def prescribed(plan,group,h):
    name = NAMES[h]
    row = plan["slots"][0]
    cmd, = row["before"]
    (x,y),(z,k) = np.asarray(cmd["ends"])+12.
    r,s = cmd["radii"]
    w = (s+r)/2
    assert y==k and r>s and x<z
    for i,(item,slot) in enumerate(zip(group,plan["slots"],strict=True)):
        state = item["s"]
        assert state.precision==1e-9
        if i or name in ("boundary","joint"):
            v.prescribed(state,slot["after" if i or name=="joint" else "before"],True)
            continue
        assert state.added.equals(box(x,y-w,z,y+w))
        assert state.cut.equals(box(0,0,x-w,24))
        graph = state.graph
        if name=="graph":
            v.prescribed(q.f.State(graph,precision=state.precision),row["after"],True)
            continue
        assert not graph.handles.any()
        shift = {"minus":-1,"plus":1}.get(name,0)*plan["spec"]["radius_step"]
        if name=="wide":
            shift = (r-s)/2
        expected = [[x,y,r+shift],[z,y,s+shift]]
        if name=="split":
            expected.append([(x+z)/2,y,w])
            assert graph.edges==((0,2),(2,1))
        else:
            assert graph.edges==((0,1),)
        assert np.array_equal(graph.nodes,expected)


def observe(plan,group):
    n = group[0]["record"]["operation"]
    switched = n in ("graph","joint")
    values = [[[(12.+np.array(p)).tolist(),bool(flag==switched)] for p,flag in slot["switches"]]
              for slot in plan["slots"]]
    return obs.guards(group,values)


def shapes(z):
    return [*d.envelope(z["s"]),z["s"].region(.0025),z["d"]["region"]]


def check_edits(groups,checks):
    base = groups[0][0]
    images = j.raster_arrays(groups[0])
    def fixed(g):
        return v.prior.saved([z["record"] for z in g[1:]])
    results = {}
    src = shapes(base)
    for name,group,guard in zip(NAMES[1:],groups[1:],checks[1:],strict=True):
        assert fixed(group)==fixed(groups[0])
        rasters = j.raster_arrays(group)
        different = {}
        for key,old in images.items():
            new = rasters[key]
            assert old[1:].tobytes()==new[1:].tobytes()
            delta = (old[0]!=new[0]).reshape(33,-1)
            different[key] = np.flatnonzero(delta.any(1)).tolist()
        obj = group[0]
        regions = shapes(obj)
        area = [x.symmetric_difference(y).area for x,y in zip(src,regions,strict=True)]
        m = dict(different=different,all_masks_unchanged=not any(changed for key,changed in
                 different.items() if key!="ink"),area_delta=area)
        if name=="split":
            parent = q.serial(base["s"])
            candidate = q.serial(obj["s"])
            resolved,record = t.f.resolve(parent,dict(parent=t.f.digest(parent),steps=[[0,.5]],
                                                     presented=candidate))
            assert record["unchanged"] and t.f.wire(resolved)==t.f.wire(parent)
            m.update(confirmed=False,routing=record)
        elif name in ("graph","joint"):
            physical = v.confirm(0,base,obj,checks[0],guard)
            changed = len(different["ink"])==33 and all(different.values())
            m.update(confirmed=bool(changed and physical["direction_confirmed"]),opening=physical)
        else:
            assert np.array_equal(a.axis_points(obj["s"].graph),a.axis_points(base["s"].graph))
            m["confirmed"] = min(area)>0
        results[name] = m
    # Paired shapes differ only by their signed layer. Both signs must have
    # actual effects. Keep the topology of the signed overlay as an observation.
    signed = {}
    for lhs,rhs in (("base","boundary"),("graph","joint")):
        i,k = NAMES.index(lhs),NAMES.index(rhs)
        signed[NAMES[i]] = [dict(added=x.difference(y).area,cut=y.difference(x).area,
                                  topology=q.v.curves.topology(x),bare=q.v.curves.topology(y))
                             for x,y in zip(shapes(groups[i][0]),shapes(groups[k][0]),strict=True)]
    effective = all(min(r["added"],r["cut"])>0 for seq in signed.values() for r in seq)
    barrier = all(tuple(r["topology"])==(1,2) and tuple(r["bare"])==(1,1) for r in signed["graph"])
    results["joint"].update(signed=signed,signed_effect=bool(effective and barrier))
    results["joint"]["confirmed"] &= effective
    return results


def conclude(out,answers,proof,control,x,y):
    flat = True
    with np.load(out/"full.npz",allow_pickle=False) as f,np.load(out/"verified.npz",allow_pickle=False) as r:
        n = len(NAMES)
        for h,name in enumerate(NAMES[1:],1):
            m = control["moves"][name]
            same = all((z[h::n]==z[::n]).all() for z in
                       (f["directed"],f["choices"],f["tie_counts"],r["maxima"]))
            assert m["identical"]==same and m["maximum_change"]==abs(x[h]-x[0]).max()
            assert m["changed_rows"]==int((x[h]!=x[0]).sum())
            if h in (1,2):
                obs = proof["edit"][name]
                assert obs["confirmed"]==(min(obs["area_delta"])>0)
                arm = control["arms"][name]
                flat &= (same and obs["confirmed"] and obs["all_masks_unchanged"] and
                         arm["valid"] and arm["retained"])
    repairs = [name for name,answer in answers.items() if answer["replace"]]
    assert not answers["split"]["progress"]
    signs = proof["edit"]["joint"]
    effect = all(row["added"]>0 and row["cut"]>0 for group in signs["signed"].values() for row in group)
    effect &= all(row["topology"]==[1,2] and row["bare"]==[1,1] for row in signs["signed"]["graph"])
    assert effect==signs["signed_effect"]
    valid,retained = v.inspect(read(out/"boundary-guards.json"))
    mixed = (repairs==["joint"] and effect and not v.inspect(read(out/"graph-guards.json"))[0] and
             valid and retained and np.any(y[NAMES.index("boundary"),::6535]>.74))
    expected = dict(repairs=repairs,mixed=bool(mixed),flat_opportunity=bool(flat and "joint" in repairs))
    assert control["decision"]==expected
    return expected


if __name__=="__main__":
    if not __debug__ or len(sys.argv)!=3 or sys.argv[2] not in ("restart","verify"):
        raise ValueError("mixed mode")
    out = Path(sys.argv[1])
    plan = read(out/"draw.json")
    assert plan==specification() and plan["spec"]["arms"]==NAMES and plan["spec"]["radius_step"]==2.**-28
    if sys.argv[2]=="restart":
        v.audit.restart(out,program=partial(prescribed,plan),observe=partial(observe,plan),
                        validate=v.inspect,edit_check=check_edits,names=NAMES)
    else:
        v.directional(out,True,variants=NAMES)
        v.audit.verify(out,validate=v.inspect,names=NAMES,conclude=conclude,reuse=7*3*28)
