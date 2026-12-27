"""D8. One rooted cycle and a projecting stem versus an unrooted cycle."""
import numpy as np

import branch_observations as branch
import feasibility_observations as base
import fork_observations as fork
from feasibility_observations import a, b, q, t
from response_audit import check


def facts(state,i):
    if i==1:
        return fork.facts(state,i)
    if i==3:
        return base.axis_facts(state,i)
    g = state.graph
    info = b.incidence(g)
    closed = i==0 and len(g.edges)==5
    expected = ((0,1),(0,2),(0,3)) + (((1,4),(4,2)) if closed else ())
    if i==2:
        expected = ((0,1),(1,2))
    check(g.edges==expected and info["components"]==1 and info["cycles"]==int(closed),
          "arc connectivity")
    for h,(p,_) in enumerate(a.curves(g)):
        if i==0 and h==2:
            check(not g.handles[h].any() and p[0,0]<p[3,0] and p[0,1]==p[3,1],"stem")
            continue
        diff = np.diff(p,axis=0)
        check(np.all((p[3]-p[0])*diff>=0) and (p[3]!=p[0]).all() and
              np.dot(diff[0],diff[-1])==0 and np.all(np.linalg.norm(diff,axis=1)>0),
              "nonlinear monotone quadrants")
    x,y = g.nodes[:,:2].T
    if i==0:
        check(x[1]==x[2]<x[0]<x[3] and y[1]<y[0]==y[3]<y[2],"half cycle")
        if closed:
            check(x[4]<x[1] and y[4]==y[0],"disjoint continuation")
    else:
        check(x[0]<x[1]<x[2] and y[0]==y[2]>y[1],"open arch")
    # No polynomial span with nonparallel end tangents lies on a line interval.
    # The other three-terminal program is entirely straight.
    return dict(key=[int(info["terminals"]),"curved"],incidence=info)


def rooted(mask,frame,site):
    sk = q.sr.sk
    chains,pts = sk._chains(mask)
    degree = {p:len(sk._neighbors(p,pts)) for p in pts}
    tips = [p for p,k in degree.items() if k==1]
    hubs = [p for p,k in degree.items() if k>=3]
    if len(chains)!=2 or len(hubs)!=1 or len(tips)!=1 or degree[hubs[0]]!=3 or 0 in degree.values():
        return False
    hub,tip = hubs[0],tips[0]
    links = {frozenset([c[0],c[-1]]) for c in chains}
    return bool(links=={frozenset([hub]),frozenset([hub,tip])} and
                np.linalg.norm(frame(hub)-site)<=1 and frame(tip)[0]>frame(hub)[0] and
                sk.topology(mask)==(1,1))


def observe(z,i):
    if i in (1,3):
        return fork.observe(z,i)
    g = z["s"].graph
    closed = i==0 and len(g.edges)==5
    if i==0:
        site = g.nodes[0,:2]
        expect = (1 if closed else 3,[site])
        probes = dict(hub=(site,True),stem=((15.75,12),True),
                      upper=((12.,9.75),True),lower=((12.,14.25),True),
                      closure=((6.5625,12),closed))
        if not closed:
            rays = g.nodes[1:,:2]-site
            rays /= np.linalg.norm(rays,axis=1)[:,None]
    else:
        expect = (2,[])
        apex = g.nodes[1,:2]
        probes = dict(apex=(apex,True))
    rows = b.trace(z,"topology",expect,phases=t.PHASES)
    check(len(rows)==99,"trace coverage")
    for row in rows:
        row["probes"] = {}
    for label,(xy,want) in probes.items():
        trace = b.trace(z,xy,expect,phases=t.PHASES)
        for row,other in zip(rows,trace,strict=True):
            row["probes"][label] = dict(point=xy,expected=want,values=other["values"])
    kept = np.empty((33,3,2),bool)
    for h,row in enumerate(rows):
        p,k = divmod(h,3)
        delta = t.PHASES[p]
        desc = z["phases"][p]
        frame = a.vc.inverse_frame(desc["ink"],row["size"])
        for mask,e in zip(desc["stages"][k],row["extraction"],strict=True):
            if i==2:
                e["depth"] = base.depth(mask,frame,apex+delta)
            elif closed:
                e["link"] = dict(linked=rooted(mask,frame,site+delta))
            else:
                e["link"] = t.c3.terminal_view(mask,frame,site+delta,rays)
        kept[p,k] = branch.diagnose(row,(1,int(closed)))
    return rows,kept


def guards(group):
    return base.guards(group,describe_axis=facts,observe=observe,
                       holes=(int(len(group[0]["s"].graph.edges)==5),0,0,1))
