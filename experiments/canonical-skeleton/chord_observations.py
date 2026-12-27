"""D14. Distinguish an actual central vacancy from preserved incidence."""
import numpy as np

import branch_observations as branch
import counter_observations as counter
import feasibility_observations as base
from feasibility_observations import a, b, q, t
from response_audit import check
import stem_observations as stem


def facts(s,i):
    g = s.graph
    if i or len(g.edges)==5:
        return stem.facts(s,i)
    inc = b.incidence(g)
    check(g.edges==((0,1),(0,2)) and not g.handles.any() and
          g.nodes[1,0]<g.nodes[0,0]<g.nodes[2,0] and
          np.all(g.nodes[:,1]==g.nodes[0,1]) and inc["terminals"]==2,"through interval")
    return dict(key=[2,0],incidence=inc)


def observe(z,i):
    if i==2:
        return counter.observe(z,0,opposite=(18.28125,12))
    if i:
        return stem.observe(z,i)
    g = z["s"].graph
    expanded = len(g.edges)==5
    root,far,tip = g.nodes[[0,2,4] if expanded else [0,1,2],:2]
    probes = dict(root=(root,True),extension=((root+tip)/2,True),center=((root+far)/2,not expanded),
                  upper=((9.1875,8.625),expanded),lower=((9.5625,15.375),expanded))
    expect = (1,[root]) if expanded else (2,[])
    rows = counter.trace_probes(z,expect,probes)
    kept = np.empty((33,3,2),bool)
    for h,row in enumerate(rows):
        p,k = divmod(h,3)
        delta = t.PHASES[p]
        desc = z["phases"][p]
        frame = a.vc.inverse_frame(desc["ink"],row["size"])
        for mask,e in zip(desc["stages"][k],row["extraction"],strict=True):
            if expanded:
                e["link"] = dict(linked=counter.linkage(mask,frame,np.array([root+delta]),
                                                         np.array([far+delta])))
            else:
                pts = set(map(tuple,np.argwhere(mask)))
                tips = sorted(frame(v)[0] for v in pts if len(q.sr.sk._neighbors(v,pts))==1)
                e["straddle"] = bool(len(tips)==2 and tips[0]<(far[0]+root[0])/2+delta[0]
                                      and tips[1]>root[0]+delta[0])
        kept[p,k] = branch.diagnose(row,(1,int(expanded)))
    return rows,kept


def guards(group):
    n = int(len(group[0]["s"].graph.edges)==5)
    return base.guards(group,describe_axis=facts,observe=observe,holes=(n,0,2,1))
