"""D5. Separate optical losses, raw support and minimized support at each location."""
import numpy as np

import feasibility_observations as obs
from feasibility_observations import STAGES, a, b, q, t
from response_audit import check

ARM_SITE = (12.,8.)


def facts(state,i):
    g = state.graph
    if i in (1,3):
        return obs.axis_facts(state,i)
    info = b.incidence(g)
    check(not g.handles.any() and info["components"]==1 and not info["cycles"],"linear tree")
    if i==2:
        check(g.edges==((0,1),) and g.nodes[0,0]<g.nodes[1,0] and
              g.nodes[0,1]==g.nodes[1,1],"straight span")
        kind = "segment"
    else:
        n = len(g.edges)
        check(n in (2,3) and g.edges==tuple((0,j+1) for j in range(n)),"hub order")
        rays = g.nodes[1:,:2]-g.nodes[0,:2]
        check(rays[0,0]<0<rays[1,0] and rays[0,1]==rays[1,1]>0,"genuine bend")
        if n==3:
            check(rays[2,0]==0 and rays[2,1]<0,"distinct third ray")
        kind = "junction" if n==3 else "corner"
    return dict(key=[int(info["terminals"]),kind],incidence=info)


def diagnose(row,target):
    losses = []
    for h,stage in enumerate(STAGES):
        if row["values"][h]!=target:
            losses.append([stage,"topology"])
        for label,probe in row["probes"].items():
            if probe["values"][h]!=probe["expected"]:
                losses.append([stage,label])
        if h<4:
            continue
        e = row["extraction"][h-4]
        for key,ok in (("incidence",e["incidence"] and tuple(e["topology"])==target),
                       ("link","link" not in e or e["link"]["linked"]),
                       ("depth","depth" not in e or e["depth"] is not None and e["depth"]>0),
                       ("straddle",e.get("straddle",True))):
            if not ok:
                losses.append([stage,key])
        # An error on the other skeleton is still binding on the group.
        e["loss"] = next((item for item in losses if item[0] in (*STAGES[:4],stage)),None)
    row["losses"] = losses
    row["first_loss"] = losses[0] if losses else None
    return [e["loss"] is None for e in row["extraction"]]


def observe(z,i):
    g = z["s"].graph
    hub = i==0 and len(g.edges)==3
    site = g.nodes[0,:2]
    probes = {}
    if i==0:
        probes.update(vertex=(site,True),arm=(ARM_SITE,hub))
        if hub:
            rays = g.nodes[1:,:2]-site
            rays /= np.linalg.norm(rays,axis=1)[:,None]
    elif i==1:
        p = next(a.curves(g))[0]
        probes["apex"] = (np.array([1.,3.,3.,1.])@p/8,True)
    elif i==2:
        probes["center"] = (g.nodes[:,:2].mean(0),True)
    expect = (3 if hub else 0 if i==3 else 2,[site] if hub else [])
    rows = b.trace(z,"topology",expect,phases=t.PHASES)
    for row in rows:
        row["probes"] = {}
    for name,(point,expected) in probes.items():
        trace = b.trace(z,point,expect,phases=t.PHASES)
        for row,seen in zip(rows,trace,strict=True):
            row["probes"][name] = dict(point=point,expected=expected,values=seen["values"])
    check(len(rows)==99,"support coverage")
    kept = np.empty((33,3,2),bool)
    for h,row in enumerate(rows):
        p,k = divmod(h,3)
        offset = t.PHASES[p]
        desc = z["phases"][p]
        check(row["offset"]==offset and row["size"]==q.sr.SIZES[k],"view order")
        frame = a.vc.inverse_frame(desc["ink"],row["size"])
        for mask,e in zip(desc["stages"][k],row["extraction"],strict=True):
            if hub:
                e["link"] = t.c3.terminal_view(mask,frame,site+offset,rays)
            elif i<2:
                apex = site if i==0 else probes["apex"][0]
                e["depth"] = obs.depth(mask,frame,apex+offset)
            elif i==2:
                pixels = set(map(tuple,np.argwhere(mask)))
                ends = sorted(frame(px)[0] for px in pixels if len(q.sr.sk._neighbors(px,pixels))==1)
                mid = probes["center"][0][0]+offset[0]
                e["straddle"] = bool(len(ends)==2 and ends[0]<mid<ends[1])
        kept[p,k] = diagnose(row,(1,int(i==3)))
    return rows,kept


def guards(group):
    return obs.guards(group,describe_axis=facts,observe=observe)
