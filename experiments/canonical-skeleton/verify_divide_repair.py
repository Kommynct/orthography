"""D13. Declare the poles and tangents separately and verify the physical split."""
from pathlib import Path
import sys

import numpy as np

from divide_observations import guards
from feasibility_observations import a, b
import verify_counter_repair as cycles
import verify_fork_repair as audit


def view(g,i,row):
    if i in (1,3):
        return audit.view(g,i,row)
    if i==2:
        probes = dict(root=([12.1875,12],True),far=([5.8125,12],True),middle=([15.28125,12],True))
        return cycles.check_view(row,[[12.1875,12]],probes,[1,1],1)
    n = g["axes"][0]["incidence"]["cycles"]
    sites = [[10.5,12],[13.5,12]] if n==2 else []
    probes = dict(left=([5.8125,12],True),right=([18.1875,12],True),center=([12,12],n==2),
                  upper=([12,8.8125],n==1),lower=([12,15.1875],n==1))
    return cycles.check_view(row,sites,probes,[1,n],0)


def inspect(g):
    n = g["axes"][0]["incidence"]["cycles"]
    assert n in (1,2)
    key = [0,1,"line"] if n==1 else [0,2]
    assert [z["key"] for z in g["axes"]]==[key,[3,"1/3","1/3","1/3"],[1,1,"33/34"],[0,1,"no line"]]
    return audit.prior.inspect_guard(g,view_check=view,holes=(n,0,1,1))


def tangents(g,offset,x,y,indices=range(4)):
    dirs = [[0,-y],[-x,0],[0,y],[x,0]]
    curves = list(a.curves(g))
    for j,k in enumerate(indices):
        p = curves[offset+j][0]
        assert np.array_equal(p[1]-p[0],dirs[k]) and np.array_equal(p[3]-p[2],dirs[(k+1)%4])


def prescribed(group,h):
    body,fan,stem,ring = [z["s"].graph for z in group]
    for z,r in zip(group,(.90625,1.03125,1.0625,1.0625),strict=True):
        s = z["s"]
        assert s.precision==1e-9 and s.added.is_empty and s.cut.is_empty
        assert (s.graph.nodes[:,2]==r).all()
    assert fan.edges==((0,1),(0,2),(0,3)) and not fan.handles.any()
    assert np.array_equal(fan.nodes[:,:2],[[12,12],[18.375,12],[8.8125,6.5625],[8.8125,17.4375]])
    assert ring.edges==((0,1),(1,2),(2,3),(3,0))
    assert stem.edges==ring.edges+((0,4),) and not stem.handles[4].any()
    assert np.array_equal(stem.nodes[:,:2],[[12.1875,12],[9,8.625],[5.8125,12],[9,15.375],[18.375,12]])
    assert np.array_equal(ring.nodes[:,:2],[[16.3125,12],[12,7.5],[7.6875,12],[12,16.5]])
    tangents(stem,0,1.75,1.875)
    tangents(ring,0,2.375,2.5)
    caps = [[8.15625,8.8125],[5.8125,12],[8.15625,15.1875],
            [15.84375,8.8125],[18.1875,12],[15.84375,15.1875]]
    if h:
        assert body.edges==stem.edges+((4,5),(5,6),(6,7),(7,4)) and not body.handles[4].any()
        assert np.array_equal(body.nodes[:,:2],[[10.5,12]]+caps[:3]+[[13.5,12]]+caps[3:])
        tangents(body,0,1.3125,1.75)
        tangents(body,5,-1.3125,1.75)
    else:
        assert body.edges==((0,1),(1,2),(3,4),(4,5),(0,3),(2,5)) and not body.handles[4:].any()
        assert np.array_equal(body.nodes[:,:2],caps)
        tangents(body,0,1.3125,1.75,(1,2))
        tangents(body,2,-1.3125,1.75,(1,2))


def confirm(groups,checks):
    left,right = audit.untouched(groups)
    g,h = left["s"].graph,right["s"].graph
    assert np.array_equal(g.nodes,h.nodes[[1,2,3,5,6,7]])
    assert np.array_equal(g.handles[:4],h.handles[[1,2,6,7]])
    probes = [b.support(left,right,"topology",(1,1),(1,2)),
              b.support(left,right,(12,12),False,True),b.support(left,right,"area",None,None)]
    for y in (8.8125,15.1875):
        probes.append(b.support(left,right,(12,y),True,False))
    confirmed = all(z["envelopes_agree"] and z["export_agrees"] and z["area_delta"]>0 for z in probes)
    confirmed &= checks[0]["regions"][0]!=checks[1]["regions"][0]
    missing = []
    for k,(x,y) in enumerate(zip(checks[0]["traces"][0],checks[1]["traces"][0],strict=True)):
        for m,(u,v) in enumerate(zip(x["extraction"],y["extraction"],strict=True)):
            if (u["loss"] or v["loss"] or u["terminal_pixels"] or v["terminal_pixels"] or
                u["junction_pixels"] or len(v["junction_pixels"])!=2 or
                u["topology"]!=[1,1] or v["topology"]!=[1,2]):
                missing.append([k//3,k%3,m])
    return dict(physical=probes,missing=missing,confirmed=bool(confirmed and not missing))


if __name__=="__main__":
    if not __debug__ or len(sys.argv)!=3 or sys.argv[2] not in ("restart","verify"):
        raise ValueError("D13 verification mode")
    out = Path(sys.argv[1])
    if sys.argv[2]=="restart":
        audit.restart(out,program=prescribed,observe=guards,validate=inspect,edit_check=confirm)
    else:
        audit.verify(out,validate=inspect)
