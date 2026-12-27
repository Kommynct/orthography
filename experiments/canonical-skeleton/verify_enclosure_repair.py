"""Independent D8 program and outcome checks. No endpoint constructor imported."""
from pathlib import Path
import sys

import numpy as np

import verify_fork_repair as audit
from enclosure_observations import guards
from feasibility_observations import a, b, j


def view(g,i,row):
    if i in (1,3):
        return audit.view(g,i,row)
    closed = i==0 and g["axes"][0]["incidence"]["cycles"]==1
    probes = (dict(hub=([12.9375,12],True),stem=([15.75,12],True),upper=([12,9.75],True),
                   lower=([12,14.25],True),closure=([6.5625,12],closed)) if i==0
              else dict(apex=([12,9.75],True)))
    assert set(row["probes"])==set(probes) and len(row["values"])==6
    top = [1,int(closed)]
    errors,ok = [],[]
    for h,name in enumerate(("ink","filtered","normalized","threshold","raw","minimized")):
        if row["values"][h]!=top:
            errors.append([name,"topology"])
        for key,(site,want) in probes.items():
            test = row["probes"][key]
            assert test["point"]==site and test["expected"]==want and len(test["values"])==6
            if test["values"][h]!=want:
                errors.append([name,key])
        if h<4:
            continue
        obs = row["extraction"][h-4]
        hubs = obs["junction_pixels"]
        located = (bool(hubs) and all(np.linalg.norm(np.asarray(v)-[12.9375,12])<=1.
                   for v in hubs)) if i==0 else not hubs
        count = (1 if closed else 3) if i==0 else 2
        assert obs["incidence"]==(located and obs["terminal_pixels"]==count and not obs["isolated"])
        if not obs["incidence"] or obs["topology"]!=top:
            errors.append([name,"incidence"])
        if i==0:
            if not obs["link"]["linked"]:
                errors.append([name,"link"])
            else:
                assert len(hubs)==1
                if not closed:
                    assert sorted(obs["link"]["assignment"])==[0,1,2]
        elif obs["depth"] is None or obs["depth"]<=0:
            errors.append([name,"depth"])
        active = [z for z in errors if z[0] not in ("raw","minimized") or z[0]==name]
        assert obs["loss"]==(active[0] if active else None)
        ok.append(not active)
    assert row["losses"]==errors and row["first_loss"]==(errors[0] if errors else None)
    return tuple(ok)


def inspect(g):
    n = g["axes"][0]["incidence"]["cycles"]
    assert n in (0,1) and [z["key"][0] for z in g["axes"]]==[3-2*n,3,2,0]
    return audit.prior.inspect_guard(g,view_check=view,holes=(n,0,0,1))


def prescribed(group,h):
    stem,hub,arc,ring = [z["s"].graph for z in group]
    for z,r in zip(group,(1.,1.125,1.,1.09375),strict=True):
        s = z["s"]
        assert s.precision==1e-9 and s.added.is_empty and s.cut.is_empty
        assert (s.graph.nodes[:,2]==r).all()
    assert np.array_equal(stem.nodes[:,:2],[[12.9375,12],[9.75,8.8125],[9.75,15.1875],
                                          [18.5625,12],[6.5625,12]][:4+h])
    assert stem.edges==((0,1),(0,2),(0,3),(1,4),(4,2))[:3+2*h] and not stem.handles[2].any()
    directions = [((0,-1),(-1,0)),((0,1),(-1,0)),None,((-1,0),(0,1)),((0,1),(1,0))]
    for k,(p,_) in enumerate(a.curves(stem)):
        if k!=2:
            assert np.array_equal(np.array([p[1]-p[0],p[3]-p[2]]),1.75*np.array(directions[k]))
    assert not hub.handles.any() and hub.edges==((0,1),(0,2),(0,3))
    assert np.array_equal(hub.nodes[:,:2],[[12,12],[12,18],[6.9375,9],[17.0625,9]])
    assert arc.edges==((0,1),(1,2))
    assert np.array_equal([p for p,r in a.curves(arc)],
        [[[7.3125,14.8125],[7.3125,12],[9.375,9.75],[12,9.75]],
         [[12,9.75],[14.625,9.75],[16.6875,12],[16.6875,14.8125]]])
    assert ring.edges==((0,1),(1,2),(2,3),(3,0))
    assert np.array_equal(ring.nodes[:,:2],[[12,7.5],[16.3125,12],[12,16.5],[7.6875,12]])
    dirs = [[2.375,0],[0,2.5],[-2.375,0],[0,-2.5]]
    for i,(p,_) in enumerate(a.curves(ring)):
        assert np.array_equal(p[1]-p[0],dirs[i]) and np.array_equal(p[3]-p[2],dirs[(i+1)%4])


def confirm(groups,checks):
    left,right = [group[0] for group in groups]
    old,new = [j.raster_arrays(group) for group in groups]
    for key in old:
        assert old[key][1:].tobytes()==new[key][1:].tobytes()
        assert old[key][0].tobytes()!=new[key][0].tobytes()
    assert all(not np.array_equal(x,y) for x,y in zip(old["ink"][0],new["ink"][0],strict=True))
    assert audit.prior.saved([z["record"] for z in groups[0][1:]])==audit.prior.saved(
           [z["record"] for z in groups[1][1:]])
    g,h = left["s"].graph,right["s"].graph
    assert np.array_equal(g.nodes,h.nodes[:4]) and np.array_equal(g.handles,h.handles[:3])
    probes = [b.support(left,right,"topology",(1,0),(1,1)),
              b.support(left,right,(6.5625,12),False,True),b.support(left,right,"area",None,None)]
    confirmed = all(z["envelopes_agree"] and z["export_agrees"] and z["area_delta"]>0 for z in probes)
    confirmed &= checks[0]["regions"][0]!=checks[1]["regions"][0]
    missing = []
    for k,(x,y) in enumerate(zip(checks[0]["traces"][0],checks[1]["traces"][0],strict=True)):
        for m,(u,v) in enumerate(zip(x["extraction"],y["extraction"],strict=True)):
            if (u["loss"] or v["loss"] or u["terminal_pixels"]-v["terminal_pixels"]!=2 or
                u["topology"]!=[1,0] or v["topology"]!=[1,1]):
                missing.append([k//3,k%3,m])
    return dict(physical=probes,missing=missing,confirmed=bool(confirmed and not missing))


if __name__=="__main__":
    if not __debug__ or len(sys.argv)!=3 or sys.argv[2] not in ("restart","verify"):
        raise ValueError("D8 verification mode")
    out = Path(sys.argv[1])
    if sys.argv[2]=="restart":
        audit.restart(out,program=prescribed,observe=guards,validate=inspect,edit_check=confirm)
    else:
        audit.verify(out,validate=inspect)
