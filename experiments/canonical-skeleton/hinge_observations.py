"""D10. Retain both moving arms and check the new ray, fixed bridges and cavities."""
import numpy as np

import branch_observations as branch
import counter_observations as counter
import feasibility_observations as base
from feasibility_observations import a, b, q, t
from response_audit import check


def facts(s,i):
    if i:
        return counter.facts(s,0 if i==2 else i)
    g = s.graph
    info = b.incidence(g)
    count = len(g.edges)
    check(count in (2,3) and not g.handles.any() and g.edges==tuple((0,k+1) for k in range(count)),
          "hinge incidence")
    rays = g.nodes[1:,:2]-g.nodes[0,:2]
    check(rays[0,0]<0<rays[1,0] and (rays.sum(0)==0).all(),"balanced tips")
    if count==3:
        check(rays[0,1]==rays[1,1]>0 and rays[2,0]==0 and rays[2,1]<0,"distinct rays")
    else:
        check((rays[:,1]==0).all(),"straight through center")
    return dict(key=[count,0],incidence=info)


def observe(z,i):
    if i:
        return counter.observe(z,0 if i==2 else i,opposite=(18.375,12))
    g = z["s"].graph
    hub = g.nodes[0,:2]
    opened = len(g.edges)==3
    expect = (3,[hub]) if opened else (2,[])
    probes = dict(center=(hub,True),left=((hub+g.nodes[1,:2])/2,True),
                  right=((hub+g.nodes[2,:2])/2,True),third=((12,8.25),opened))
    rows = counter.trace_probes(z,expect,probes)
    unit = g.nodes[1:,:2]-hub
    unit /= np.linalg.norm(unit,axis=1)[:,None]
    kept = np.empty((33,3,2),bool)
    for h,row in enumerate(rows):
        p,k = divmod(h,3)
        site = hub+t.PHASES[p]
        desc = z["phases"][p]
        frame = a.vc.inverse_frame(desc["ink"],row["size"])
        for mask,e in zip(desc["stages"][k],row["extraction"],strict=True):
            if opened:
                e["link"] = t.c3.terminal_view(mask,frame,site,unit)
            else:
                pts = set(map(tuple,np.argwhere(mask)))
                ends = sorted(frame(px)[0] for px in pts if len(q.sr.sk._neighbors(px,pts))==1)
                e["straddle"] = bool(len(ends)==2 and ends[0]<site[0]<ends[1])
        kept[p,k] = branch.diagnose(row,(1,0))
    return rows,kept


def guards(group):
    return base.guards(group,describe_axis=facts,observe=observe,holes=(0,1,2,1))
