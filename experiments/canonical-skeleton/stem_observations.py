"""D12. Rule out affine copies by central symmetry and trace the extended path."""
from fractions import Fraction

import numpy as np

import branch_observations as branch
import counter_observations as counter
import feasibility_observations as base
from feasibility_observations import a, b, t
import fork_observations as fork
from response_audit import check


def symmetry(g):
    """Exactly certify or disprove central symmetry for four ordered spans."""
    x,y = g.nodes[:4,:2].T
    check(y[1]<y[0]==y[2]<y[3] and x[2]<min(x[1],x[3])<=max(x[1],x[3])<x[0],
          "ordered extrema")
    controls = [p for p,_ in a.curves(g)][:4]
    for p in controls:
        check(np.all(np.diff(p,axis=0)*(p[-1]-p[0])>=0),"monotone quadrant")
    # Uniqueness of each extremum forces opposite poles to share a midpoint.
    def total(u,v):
        return tuple(Fraction(r)+Fraction(s) for r,s in zip(u,v,strict=True))
    twice = total(g.nodes[0,:2],g.nodes[2,:2])
    if total(g.nodes[1,:2],g.nodes[3,:2])!=twice:
        return "asymmetric"
    for i in (0,1):
        check(all(total(u,v)==twice for u,v in zip(controls[i],controls[i+2],strict=True)),
              "symmetry unresolved")
    return "symmetric"


def facts(s,i):
    if i==1:
        return fork.facts(s,1)
    if i==2:
        return counter.facts(s,0)
    g = s.graph
    info = b.incidence(g)
    stem = len(g.edges)==5
    check(g.edges==((0,1),(1,2),(2,3),(3,0))+(((0,4),) if stem else ()) and
          info["cycles"]==info["components"]==1 and info["terminals"]==int(stem),"loop or stem")
    result = symmetry(g)
    if stem:
        check(not g.handles[4].any() and g.nodes[4,0]>g.nodes[0,0] and
              g.nodes[4,1]==g.nodes[0,1],"outward stem")
    return dict(key=[int(stem),1,result],incidence=info)


def observe(z,i):
    if i==1:
        return fork.observe(z,1)
    if i:
        return counter.observe(z,0 if i==2 else 3,opposite=(18.,12))
    g = z["s"].graph
    stem = len(g.edges)==5
    probes = {label:(xy,True) for label,xy in zip(("root","top","far","bottom"),
                                                   g.nodes[:4,:2],strict=True)}
    probes["middle"] = ((15.84375,12),stem)
    rows = counter.trace_probes(z,(int(stem),[g.nodes[0,:2]] if stem else []),probes)
    kept = np.empty((33,3,2),bool)
    for h,row in enumerate(rows):
        p,k = divmod(h,3)
        if stem:
            desc = z["phases"][p]
            frame = a.vc.inverse_frame(desc["ink"],row["size"])
            sites = g.nodes[[0],:2]+t.PHASES[p]
            poles = g.nodes[[2],:2]+t.PHASES[p]
            for mask,e in zip(desc["stages"][k],row["extraction"],strict=True):
                e["link"] = dict(linked=counter.linkage(mask,frame,sites,poles))
        kept[p,k] = branch.diagnose(row,(1,1))
    return rows,kept


def guards(group):
    return base.guards(group,describe_axis=facts,observe=observe,holes=(1,0,2,1))
