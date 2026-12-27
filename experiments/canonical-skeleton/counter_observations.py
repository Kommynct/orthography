"""Incidence, order and affine invariants for the opposed counter experiment."""
from fractions import Fraction

import numpy as np

import branch_observations as branch
import feasibility_observations as base
from feasibility_observations import a, b, q, t
from response_audit import check


def facts(state,i):
    if i==2:
        return branch.facts(state,i)
    g = state.graph
    info = b.incidence(g)
    double = i==0 and len(g.edges)==9
    expected = ((0,1),(1,2),(2,3),(3,0))
    if i!=3:
        expected += ((0,4),)
    if double:
        expected += ((4,5),(5,6),(6,7),(7,4))
    check(g.edges==expected and info["components"]==1 and info["cycles"]==1+double,
          "connected cycles")
    for k,(p,_) in enumerate(a.curves(g)):
        if k==4:
            check(not g.handles[k].any() and p[0,0]<p[-1,0] and p[0,1]==p[-1,1],"axial stem")
            continue
        lo,hi = np.minimum(p[0],p[3]),np.maximum(p[0],p[3])
        check(np.all(hi>lo) and np.all((p[-1]-p[0])*np.diff(p,axis=0)>=0),
              "disjoint monotone quadrants")
    for h in range(1+double):
        x,y = g.nodes[4*h:4*h+4,:2].T
        check(y[1]<y[0]==y[2]<y[3] and x[1]==x[3] and
              (x[0]<x[1]<x[2] if h else x[2]<x[1]<x[0]),"cycle orientation")
    # The stem line has exactly two intersections with the closed curve.
    # Distances along that line acquire the same factor under any affine map.
    key = [int(info["terminals"]),int(info["cycles"])]
    if key[0]==1:
        root,far,tip = map(Fraction,g.nodes[[0,2,4],0])
        key.append(str((tip-root)/(root-far)))
    return dict(key=key,incidence=info)


def linkage(mask,frame,sites,poles):
    """One closed chain per root and a unique bridge or outward stem."""
    sk = q.sr.sk
    chains,pts = sk._chains(mask)
    degree = {p:len(sk._neighbors(p,pts)) for p in pts}
    if not set(degree.values())<={1,2,3} or len(chains)!=len(sites)+1:
        return False
    hubs = sorted((p for p,k in degree.items() if k==3),key=lambda p:frame(p)[0])
    tips = [p for p,k in degree.items() if k==1]
    if len(hubs)!=len(sites) or len(hubs)+len(tips)!=2 or len(poles)!=len(hubs):
        return False
    if tips and frame(tips[0])[0]<=frame(hubs[0])[0]:
        return False
    for hub,xy,pole in zip(hubs,sites,poles,strict=True):
        rings = [c for c in chains if c[0]==hub==c[-1]]
        if len(rings)!=1 or np.linalg.norm(frame(hub)-xy)>1.:
            return False
        if min(np.linalg.norm(frame(p)-pole) for p in rings[0])>1.:
            return False
    return any({c[0],c[-1]}==set(hubs+tips) for c in chains)


def trace_probes(z,expect,probes):
    rows = b.trace(z,"topology",expect,phases=t.PHASES)
    check(len(rows)==99,"trace coverage")
    for row in rows:
        row["probes"] = {}
    for label,(xy,want) in probes.items():
        trace = b.trace(z,xy,expect,phases=t.PHASES)
        for row,other in zip(rows,trace,strict=True):
            row["probes"][label] = dict(point=xy,expected=want,values=other["values"])
    return rows


def observe(z,i,*,opposite=(18.5625,12)):
    if i>=2:
        return branch.observe(z,i)
    g = z["s"].graph
    double = len(g.edges)==9
    sites = g.nodes[[0,4] if double else [0],:2]
    poles = g.nodes[[2,6] if double else [2],:2]
    expect = (int(not double),list(sites))
    probes = dict(root=(sites[0],True),far=(poles[0],True),
                  middle=(g.nodes[[0,4],:2].mean(0),True))
    if i==0:
        probes["opposite"] = (opposite,double)
    rows = trace_probes(z,expect,probes)
    kept = np.empty((33,3,2),bool)
    for h,row in enumerate(rows):
        p,k = divmod(h,3)
        delta = t.PHASES[p]
        desc = z["phases"][p]
        frame = a.vc.inverse_frame(desc["ink"],row["size"])
        for mask,e in zip(desc["stages"][k],row["extraction"],strict=True):
            e["link"] = dict(linked=linkage(mask,frame,sites+delta,poles+delta))
        kept[p,k] = branch.diagnose(row,(1,1+double))
    return rows,kept


def guards(group):
    n = 1+int(len(group[0]["s"].graph.edges)==9)
    return base.guards(group,describe_axis=facts,observe=observe,holes=(n,1,0,1))
