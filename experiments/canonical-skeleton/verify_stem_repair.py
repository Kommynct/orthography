"""D12. Independent declarations, incidence, edit invariants and complete tables."""
from pathlib import Path
import sys

import numpy as np

from feasibility_observations import a, b
from stem_observations import guards
import verify_counter_repair as cycles
import verify_fork_repair as audit


def view(g,i,row):
    if i in (1,3):
        if i==1:
            assert row["probes"]["hub"]["point"]==[12,12]
        return audit.view(g,i,row)
    if i==2:
        probes = dict(root=([10.5,12],True),far=([6,12],True),middle=([12,12],True),
                      opposite=([18,12],True))
        return cycles.check_view(row,[[10.5,12],[13.5,12]],probes,[1,2],0)
    n = g["axes"][0]["incidence"]["terminals"]
    probes = dict(root=([13.125,12],True),top=([9,8.625],True),far=([6,12],True),
                  bottom=([9.5625,15.375],True),middle=([15.84375,12],bool(n)))
    return cycles.check_view(row,[[13.125,12]] if n else [],probes,[1,1],n)


def inspect(g):
    n = g["axes"][0]["incidence"]["terminals"]
    assert n in (0,1)
    assert [z["key"] for z in g["axes"]]==[[n,1,"asymmetric"],[3,"1/3","1/3","1/3"],
                                         [0,2],[0,1,"symmetric"]]
    return audit.prior.inspect_guard(g,view_check=view,holes=(1,0,2,1))


def prescribed(group,h):
    stem,fan,bridge,ring = [z["s"].graph for z in group]
    for z,r in zip(group,(1.0625,1.09375,.9375,1.),strict=True):
        s = z["s"]
        assert s.precision==1e-9 and s.added.is_empty and s.cut.is_empty
        assert (s.graph.nodes[:,2]==r).all()
    assert fan.edges==((0,1),(0,2),(0,3)) and not fan.handles.any()
    assert np.array_equal(fan.nodes[:,:2],[[12,12],[18,12],[9,6.5625],[9,17.4375]])
    assert ring.edges==((0,1),(1,2),(2,3),(3,0))
    assert stem.edges==ring.edges+(((0,4),) if h else ()) and not stem.handles[4:].any()
    assert bridge.edges==ring.edges+((0,4),(4,5),(5,6),(6,7),(7,4)) and not bridge.handles[4].any()
    assert np.array_equal(stem.nodes[:,:2],[[13.125,12],[9,8.625],[6,12],[9.5625,15.375],
                                           [18.5625,12]][:4+h])
    assert np.array_equal(bridge.nodes[:,:2],[[10.5,12],[8.25,9],[6,12],[8.25,15],
                              [13.5,12],[15.75,8.8125],[18,12],[15.75,15.1875]])
    assert np.array_equal(ring.nodes[:,:2],[[16.5,12],[12,7.3125],[7.5,12],[12,16.6875]])
    for g,offset,x,y in ((stem,0,1.9375,1.875),(bridge,0,1.25,1.625),
                         (bridge,5,-1.25,1.75),(ring,0,2.5,2.5625)):
        dirs = [[0,-y],[-x,0],[0,y],[x,0]]
        for k,(p,_) in enumerate(list(a.curves(g))[offset:offset+4]):
            assert np.array_equal(p[1]-p[0],dirs[k]) and np.array_equal(p[3]-p[2],dirs[(k+1)%4])
    assert stem.nodes[[0,2],0].sum()!=stem.nodes[[1,3],0].sum()
    spans = [p for p,_ in a.curves(ring)]
    assert all((spans[k]+spans[k+2]==24).all() for k in (0,1))


def confirm(groups,checks):
    left,right = audit.untouched(groups)
    g,h = left["s"].graph,right["s"].graph
    assert np.array_equal(g.nodes,h.nodes[:4]) and np.array_equal(g.handles,h.handles[:4])
    assert g.edges==h.edges[:4]
    probes = [b.support(left,right,"topology",(1,1),(1,1)),
              b.support(left,right,(15.84375,12),False,True),b.support(left,right,"area",None,None)]
    confirmed = all(z["envelopes_agree"] and z["export_agrees"] and z["area_delta"]>0 for z in probes)
    confirmed &= checks[0]["regions"][0]!=checks[1]["regions"][0]
    missing = []
    for k,(x,y) in enumerate(zip(checks[0]["traces"][0],checks[1]["traces"][0],strict=True)):
        for m,(u,v) in enumerate(zip(x["extraction"],y["extraction"],strict=True)):
            if (u["loss"] or v["loss"] or v["terminal_pixels"]-u["terminal_pixels"]!=1 or
                u["junction_pixels"] or len(v["junction_pixels"])!=1):
                missing.append([k//3,k%3,m])
    return dict(physical=probes,missing=missing,confirmed=bool(confirmed and not missing))


if __name__=="__main__":
    if not __debug__ or len(sys.argv)!=3 or sys.argv[2] not in ("restart","verify"):
        raise ValueError("D12 verification mode")
    out = Path(sys.argv[1])
    if sys.argv[2]=="restart":
        audit.restart(out,program=prescribed,observe=guards,validate=inspect,edit_check=confirm)
    else:
        audit.verify(out,validate=inspect)
