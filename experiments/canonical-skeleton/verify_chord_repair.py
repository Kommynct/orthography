"""D14. Independent declarations, support and checkpoint reconstruction."""
from pathlib import Path
import sys

import numpy as np

from chord_observations import guards
from feasibility_observations import b
import verify_counter_repair as cycles
from verify_divide_repair import tangents
import verify_fork_repair as audit


def view(g,i,row):
    if i in (1,3):
        return audit.view(g,i,row)
    if i==2:
        probes = dict(root=([10.59375,12],True),far=([5.71875,12],True),
                      middle=([12,12],True),opposite=([18.28125,12],True))
        return cycles.check_view(row,[[10.59375,12],[13.40625,12]],probes,[1,2],0)
    n = g["axes"][0]["incidence"]["cycles"]
    probes = dict(root=([12.9375,12],True),extension=([15.5625,12],True),
                  center=([9.46875,12],n==0),upper=([9.1875,8.625],n==1),
                  lower=([9.5625,15.375],n==1))
    return cycles.check_view(row,[[12.9375,12]] if n else [],probes,[1,n],2-n)


def inspect(g):
    n = g["axes"][0]["incidence"]["cycles"]
    assert n in (0,1)
    key = [1,1,"asymmetric"] if n else [2,0]
    assert [z["key"] for z in g["axes"]]==[key,[3,"1/3","1/3","1/3"],[0,2],[0,1,"symmetric"]]
    return audit.prior.inspect_guard(g,view_check=view,holes=(n,0,2,1))


def prescribed(group,h):
    stem,fan,linked,ring = [z["s"].graph for z in group]
    for z in group:
        s = z["s"]
        assert s.precision==1e-9 and s.added.is_empty and s.cut.is_empty
    for g,r in ((fan,1.125),(linked,.90625),(ring,1.03125)):
        assert np.all(g.nodes[:,2]==r)
    assert fan.edges==((0,1),(0,2),(0,3)) and not fan.handles.any()
    assert np.array_equal(fan.nodes[:,:2],[[12,12],[12,5.625],[6.5625,15.1875],[17.4375,15.1875]])
    assert ring.edges==((0,1),(1,2),(2,3),(3,0))
    assert linked.edges==ring.edges+((0,4),(4,5),(5,6),(6,7),(7,4)) and not linked.handles[4].any()
    assert np.array_equal(linked.nodes[:,:2],[[10.59375,12],[8.15625,9.09375],[5.71875,12],
        [8.15625,14.90625],[13.40625,12],[15.84375,9.09375],[18.28125,12],[15.84375,14.90625]])
    assert np.array_equal(ring.nodes[:,:2],[[16.125,12],[12,7.3125],[7.875,12],[12,16.6875]])
    tangents(linked,0,1.34375,1.625)
    tangents(linked,5,-1.34375,1.625)
    tangents(ring,0,2.3125,2.5625)
    poles = np.array([[12.9375,12,1.0625],[9.1875,8.625,1.125],[6,12,1.1875],
                      [9.5625,15.375,1.125],[18.1875,12,.96875]])
    if h:
        assert stem.edges==ring.edges+((0,4),) and not stem.handles[4].any()
        assert np.array_equal(stem.nodes,poles)
        tangents(stem,0,1.9375,1.875)
    else:
        assert stem.edges==((0,1),(0,2)) and not stem.handles.any()
        assert np.array_equal(stem.nodes,poles[[0,2,4]])


def confirm(groups,checks):
    left,right = audit.untouched(groups)
    g,h = left["s"].graph,right["s"].graph
    assert np.array_equal(g.nodes,h.nodes[[0,2,4]]) and np.array_equal(g.handles[1],h.handles[4])
    probes = [b.support(left,right,"topology",(1,0),(1,1)),
              b.support(left,right,(9.46875,12),True,False),b.support(left,right,"area",None,None),
              b.support(left,right,(9.1875,8.625),False,True),
              b.support(left,right,(9.5625,15.375),False,True),
              b.support(left,right,(15.5625,12),True,True)]
    confirmed = all(z["envelopes_agree"] and z["export_agrees"] and z["area_delta"]>0 for z in probes)
    confirmed &= checks[0]["regions"][0]!=checks[1]["regions"][0]
    missing = []
    for k,(x,y) in enumerate(zip(checks[0]["traces"][0],checks[1]["traces"][0],strict=True)):
        for m,(u,v) in enumerate(zip(x["extraction"],y["extraction"],strict=True)):
            if (u["loss"] or v["loss"] or u["terminal_pixels"]!=2 or v["terminal_pixels"]!=1 or
                u["junction_pixels"] or len(v["junction_pixels"])!=1 or
                u["topology"]!=[1,0] or v["topology"]!=[1,1]):
                missing.append([k//3,k%3,m])
    return dict(physical=probes,missing=missing,confirmed=bool(confirmed and not missing))


if __name__=="__main__":
    if not __debug__ or len(sys.argv)!=3 or sys.argv[2] not in ("restart","verify"):
        raise ValueError("D14 verification mode")
    out = Path(sys.argv[1])
    if sys.argv[2]=="restart":
        audit.restart(out,program=prescribed,observe=guards,validate=inspect,edit_check=confirm)
    else:
        audit.verify(out,validate=inspect)
