"""Phase233: measured two-stage joint constructive feedback.

A provisional combination is an unadmitted choice within the current round,
not a retained/rejected inventory or an external geometry seed.
"""
import numpy as np
from scipy.spatial import cKDTree

import portfolio_exchange as e
import conflict_path_restoration as x

w=x.w
t=x.t
r=x.r
q=x.q
a=q.a
v=q.v
RESERVED=("deform","coupled_deform","compact_raw")
OPS=("feedback_route","feedback_terminal","feedback_bend")
FOCUS=("balanced","count","phase")

def all_rival_views(group,rows,i):
    # Keep every violating channel of every incident pair. For a passing
    # pair retain its closest measured witness as a protection direction.
    chosen=[]
    for j in range(q.N):
        if j==i:continue
        pair=tuple(sorted((i,j)))
        incident=[z for z in rows if tuple(z["pair"])==pair]
        if not incident:raise ValueError("incomplete incident pair responses")
        bad=[z for z in incident if z["flags"]]
        chosen.extend(bad or [max(incident,key=lambda z:z["similarity"])])
    trees=[];guide=[]
    for z in chosen:
        target,source=z["target"],z["source"]
        tp,sp=z["target_phase"],z["source_phase"]
        ds=[g["d"] for g in group]
        ds[target]=group[target]["phases"][tp];ds[source]=group[source]["phases"][sp]
        M,offset=q.ic.skeleton_witness(ds,z)
        name=z["channel"]
        if i==target:
            points=ds[source]["physical"][name][0]@M.T+offset-np.asarray(r.PHASES[tp])
        else:
            points=(ds[target]["physical"][name][0]-offset)@np.linalg.inv(M).T-np.asarray(r.PHASES[sp])
        trees.append(cKDTree(points))
        guide.append({k:z[k] for k in ("pair","channel","similarity","flags",
                                       "target_phase","source_phase","transform")})
    return trees,guide

def self_views(option):
    out=[]
    for k,d in enumerate(option["phases"]):
        for name in q.VISIBLE:
            if not name.endswith("/minimized"):continue
            points=d["physical"][name][0]-np.asarray(r.PHASES[k])
            out.append((k,name,cKDTree(points)))
    if len(out)!=len(r.PHASES)*len(q.sr.SIZES):
        raise ValueError("missing physical self-persistence views")
    return out

def terminal_loss(option):
    s=option["s"]
    if not s.graph.edges:return None
    traces,degree=x.paths(s.graph)
    views=self_views(option)
    best=None
    for ti,trace in enumerate(traces):
        i,j=trace["ends"]
        if i==j:continue
        arc=x.arc_clearance(trace["points"],[tree for _,_,tree in views])
        for node in (i,j):
            if degree[node]!=1:continue
            point=s.graph.nodes[node,:2]
            distances=np.array([tree.query(point)[0] for _,_,tree in views])
            witness=int(distances.argmax())
            score=(float(distances[witness]),float(arc.max()),-ti,-node)
            if best is None or score>best[0]:
                best=(score,trace,node,ti,witness,distances,arc)
    if best is None:return None
    _,trace,node,ti,witness,distances,arc=best
    phase,channel,_=views[witness]
    return trace,node,traces,{"edges":trace["edges"],"terminal":node,
        "worst_terminal_distance":float(distances[witness]),
        "worst_arc_mean_distance":float(arc.max()),"phase":phase,"channel":channel,
        "terminal_distances":distances.tolist(),"arc_mean_distances":arc.tolist()}

def terminal_repair(option,k,trees):
    # Select the weakest actual terminal in the current provisional shape.
    # Make a meaningful geometry change: move the whole terminal path, not
    # add ink dots or redefine the observer's pruning rule.
    loss=terminal_loss(option)
    if loss is None:return None,{"reason":"no generating terminal"}
    trace,node,traces,diagnostic=loss
    s=option["s"];g=s.graph;i,j=trace["ends"]
    other=[z["points"] for z in traces if z is not trace]
    own=cKDTree(np.concatenate(other)) if other else None
    old=x.arc_clearance(trace["points"],trees)
    old_terminal=g.nodes[node,:2]
    best=None
    for gi in range(x.GOALS):
        goal=q.disk(q.poll(k+37*gi))
        start,end=g.nodes[[i,j],:2].copy()
        if node==i:start=goal
        else:end=goal
        if np.linalg.norm(end-start)<1.5:continue
        p=x.candidate(start,end,goal,k+31*gi,True)
        z=x.regular_curve(p)
        if z is None:continue
        gain=x.arc_clearance(z,trees)-old
        separation=float(own.query(goal)[0]) if own is not None else 0.
        path_separation=float(x.arc_clearance(z,[own])[0]) if own is not None else 0.
        # First support a distinguishable whole branch, then all actual
        # frozen rival directions. This is proposal-only ordering.
        score=(separation,*sorted(gain),path_separation,
               float(np.linalg.norm(goal-old_terminal)),-gi)
        if best is None or score>best[0]:
            best=(score,p,goal,gain,separation,path_separation)
    if best is None:return None,{"reason":"no regular terminal repair","loss":diagnostic}
    _,p,goal,gain,separation,path_separation=best
    z=x.replace_path(s,trace,p,node)
    return z,{"loss":diagnostic,"new_terminal":goal.tolist(),
              "own_terminal_separation":separation,"own_path_clearance":path_separation,
              "frozen_rival_clearance_gain":gain.tolist(),"explicit_sweep_replacement":True}

def edit(group,rows,i,k,op,step):
    trees,guide=all_rival_views(group,rows,i)
    option=group[i];s=option["s"];d=option["d"]
    if op=="feedback_route":z,detail=x.route(s,d,k,trees,False)
    elif op=="feedback_terminal":z,detail=terminal_repair(option,k,trees)
    elif op=="feedback_bend":z,detail=w.bend(s,k,trees,step)
    else:raise ValueError("unknown feedback operation")
    return z,{"incident_witnesses":guide,"proposal":detail}

def sources(options,nominal,robust,parent):
    selected,_=e.shortlist(options,nominal,robust,parent)
    if not selected:
        if parent is None:raise ValueError("no provisional birth choice")
        choice=(0,)*q.N
        rows=q.group_rows(nominal,choice);pr=q.group_rows(robust,choice)
        selected=[{"choice":choice,"focus":"incumbent",
                   "profile":w.profile(rows,pr,[z[0]["record"] for z in options])}]
    by={z["focus"]:z for z in selected}
    return [(op,by.get(focus,selected[0])) for op,focus in zip(OPS,FOCUS)]

def parity(initial_nominal,initial_tensor,initial_keys,nominal,tensor,keys):
    index={key:j for j,key in enumerate(keys)}
    if len(index)!=len(keys) or any(k not in index for k in initial_keys):
        raise ValueError("missing first-stage pair key")
    err=float(np.max(abs(initial_tensor-tensor[[index[k] for k in initial_keys]])))
    for key in initial_keys:
        old={z["channel"]:z["similarity"] for z in initial_nominal[key]}
        new={z["channel"]:z["similarity"] for z in nominal[key]}
        if old.keys()!=new.keys():raise ValueError("first-stage channel coverage changed")
        err=max(err,max((abs(old[k]-new[k]) for k in old),default=0.))
    if err>1e-6:raise ValueError("first-stage response parity")
    return err
