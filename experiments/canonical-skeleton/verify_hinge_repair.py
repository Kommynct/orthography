"""Independent D10 geometry declarations, support and edge audit."""
from pathlib import Path
import sys

import numpy as np

from feasibility_observations import a, b
from hinge_observations import guards
import verify_counter_repair as cycles
import verify_fork_repair as audit


def view(g,i,row):
    if i==3:
        return audit.view(g,3,row)
    if i==0:
        opened = g["axes"][0]["incidence"]["terminals"]==3
        y = 13.5 if opened else 12.
        probes = dict(center=([12,12],True),left=([9.375,y],True),right=([14.625,y],True),
                      third=([12,8.25],opened))
        return cycles.check_view(row,[[12,12]] if opened else [],probes,[1,0],2+opened)
    if i==1:
        probes = dict(root=([12.5625,12],True),far=([5.8125,12],True),
                      middle=([15.28125,12],True))
        return cycles.check_view(row,[[12.5625,12]],probes,[1,1],1)
    probes = dict(root=([10.5,12],True),far=([5.625,12],True),middle=([12,12],True),
                  opposite=([18.375,12],True))
    return cycles.check_view(row,[[10.5,12],[13.5,12]],probes,[1,2],0)


def inspect(g):
    n = g["axes"][0]["incidence"]["terminals"]
    assert n in (2,3)
    assert [z["key"] for z in g["axes"]]==[[n,0],[1,1,"29/36"],[0,2],[0,1]]
    return audit.prior.inspect_guard(g,view_check=view,holes=(0,1,2,1))


def prescribed(group,h):
    fan,stem,bridge,ring = [z["s"].graph for z in group]
    for z,r in zip(group,(1.0625,1.03125,.9375,1.125),strict=True):
        s = z["s"]
        assert s.precision==1e-9 and s.added.is_empty and s.cut.is_empty
        assert (s.graph.nodes[:,2]==r).all()
    assert fan.edges==((0,1),(0,2),(0,3))[:2+h] and not fan.handles.any()
    assert np.array_equal(fan.nodes[:,:2],[[12,12],[6.75,12+3*h],[17.25,12+3*h],[12,6]][:3+h])
    assert ring.edges==((0,1),(1,2),(2,3),(3,0))
    assert stem.edges==ring.edges+((0,4),) and not stem.handles[4].any()
    assert bridge.edges==stem.edges+((4,5),(5,6),(6,7),(7,4)) and not bridge.handles[4].any()
    assert np.array_equal(stem.nodes[:,:2],[[12.5625,12],[9.1875,9],[5.8125,12],
                                            [9.1875,15],[18,12]])
    assert np.array_equal(bridge.nodes[:,:2],[[10.5,12],[8.0625,9.1875],[5.625,12],
         [8.0625,14.8125],[13.5,12],[15.9375,9.1875],[18.375,12],[15.9375,14.8125]])
    assert np.array_equal(ring.nodes[:,:2],[[16.125,12],[12,7.6875],[7.875,12],[12,16.3125]])
    for g,offset,x,y in ((stem,0,1.875,1.625),(bridge,0,1.3125,1.5625),
                         (bridge,5,-1.3125,1.5625),(ring,0,2.25,2.375)):
        dirs = [[0,-y],[-x,0],[0,y],[x,0]]
        for k,(p,_) in enumerate(list(a.curves(g))[offset:offset+4]):
            assert np.array_equal(p[1]-p[0],dirs[k]) and np.array_equal(p[3]-p[2],dirs[(k+1)%4])


def confirm(groups,checks):
    left,right = audit.untouched(groups)
    g,h = left["s"].graph,right["s"].graph
    assert g.edges==h.edges[:2] and np.array_equal(g.nodes[0],h.nodes[0])
    assert np.array_equal(h.nodes[1:3]-g.nodes[1:3],[[0,3,0],[0,3,0]])
    probes = [b.support(left,right,"topology",(1,0),(1,0)),
              b.support(left,right,(12,8.25),False,True),b.support(left,right,"area",None,None)]
    for x in (7.625,16.375):
        probes += [b.support(left,right,(x,12),True,False),
                   b.support(left,right,(x,14.5),False,True)]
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
        raise ValueError("D10 verification mode")
    out = Path(sys.argv[1])
    if sys.argv[2]=="restart":
        audit.restart(out,program=prescribed,observe=guards,validate=inspect,edit_check=confirm)
    else:
        audit.verify(out,validate=inspect)
