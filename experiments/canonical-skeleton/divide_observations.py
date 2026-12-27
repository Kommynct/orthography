"""D13. Check a straight-sided cycle against a true oval and trace both cavities."""
import numpy as np

import branch_observations as branch
import counter_observations as counter
import feasibility_observations as base
from feasibility_observations import a, b, t
import fork_observations as fork
from response_audit import check


def facts(s,i):
    g = s.graph
    if i==1:
        return fork.facts(s,1)
    if i==2:
        return counter.facts(s,1)
    if i==3:
        info = counter.facts(s,3)
        for p,_ in a.curves(g):
            # A nonzero horizontal or vertical initial tangent and a diagonal chord
            # exclude a straight subarc of this polynomial.
            check(np.count_nonzero(p[1]-p[0])==1 and np.all(p[3]!=p[0]),"curved spans")
        info["key"].append("no line")
        return info
    if len(g.edges)==9:
        return counter.facts(s,0)
    check(g.edges==((0,1),(1,2),(3,4),(4,5),(0,3),(2,5)) and not g.handles[4:].any(),
          "two straight rails")
    x,y = g.nodes[:,:2].T
    check(x[1]<x[0]==x[2]<x[3]==x[5]<x[4] and
          y[0]==y[3]<y[1]==y[4]<y[2]==y[5],"separated caps")
    for p,_ in list(a.curves(g))[:4]:
        check(np.all(np.diff(p,axis=0)*(p[-1]-p[0])>=0),"monotone cap quadrant")
    info = b.incidence(g)
    check(info["components"]==info["cycles"]==1 and not info["terminals"],"one opening")
    return dict(key=[0,1,"line"],incidence=info)


def observe(z,i):
    if i==1:
        return fork.observe(z,1)
    if i:
        return counter.observe(z,1 if i==2 else 3)
    g = z["s"].graph
    split = len(g.edges)==9
    sites = g.nodes[[0,4],:2] if split else []
    poles = g.nodes[[2,6] if split else [1,4],:2]
    probes = dict(left=(poles[0],True),right=(poles[1],True),
                  center=((12,12),split),upper=((12,8.8125),not split),
                  lower=((12,15.1875),not split))
    rows = counter.trace_probes(z,(0,list(sites)),probes)
    kept = np.empty((33,3,2),bool)
    for h,row in enumerate(rows):
        p,k = divmod(h,3)
        if split:
            desc = z["phases"][p]
            frame = a.vc.inverse_frame(desc["ink"],row["size"])
            delta = t.PHASES[p]
            for mask,e in zip(desc["stages"][k],row["extraction"],strict=True):
                e["link"] = dict(linked=counter.linkage(mask,frame,sites+delta,poles+delta))
        kept[p,k] = branch.diagnose(row,(1,1+split))
    return rows,kept


def guards(group):
    n = 1+int(len(group[0]["s"].graph.edges)==9)
    return base.guards(group,describe_axis=facts,observe=observe,holes=(n,0,1,1))
