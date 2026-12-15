"""Phase231: measured-conflict-directed whole coherent path transactions."""
from itertools import combinations, product

import numpy as np
from scipy.spatial import cKDTree

import whole_path_restoration as w

t=w.t
r=w.r
m=w.m
h=w.h
q=w.q
a=q.a
v=q.v
OPS=("witness_reroute","witness_terminal","witness_link","fresh_replacement")
# Replace redundant one-edge compaction and less specific polls rather than
# increasing the local option budget. Free operations remain available.
REPLACED=("compact_path","coherent_bend","regularized_link","split_deform")
GOALS=32
PAIR_POLLS=24
B=q.c.bezier(65)
T=np.linspace(0.,1.,65)
D=np.stack(((1-T)**2,2*T*(1-T),T*T),axis=1)

def active_views(group,rows,i):
    incident=[z for z in rows if i in z["pair"]]
    if not incident:raise ValueError("missing incident robust comparisons")
    worst=max(incident,key=lambda z:(z["similarity"],z["flags"]))
    pair=worst["pair"]
    chosen=[z for z in incident if z["pair"]==pair and z["similarity"]>q.sr.LIMIT]
    if not chosen:chosen=[worst]
    views=[]
    for z in chosen:
        target,source=z["target"],z["source"]
        tp,sp=z["target_phase"],z["source_phase"]
        ds=[g["d"] for g in group]
        ds[target]=group[target]["phases"][tp]
        ds[source]=group[source]["phases"][sp]
        M,offset=q.ic.skeleton_witness(ds,z)
        name=z["channel"]
        if i==target:
            points=ds[source]["physical"][name][0]@M.T+offset-np.asarray(r.PHASES[tp])
        else:
            points=(ds[target]["physical"][name][0]-offset)@np.linalg.inv(M).T-np.asarray(r.PHASES[sp])
        views.append(cKDTree(points))
    return views,{"pair":pair,"rows":[{k:z[k] for k in
        ("channel","similarity","flags","target_phase","source_phase","transform")} for z in chosen]}

def paths(g):
    """Exact edge incidence, maximal coherent paths, including cycles."""
    adj=[[] for _ in g.nodes];curves=list(a.curves(g));seen=set();out=[]
    for e,(i,j) in enumerate(g.edges):
        adj[i].append((e,j));adj[j].append((e,i))
    def trace(i,e,j):
        start=i;end=i;edges=[];points=[]
        while e not in seen:
            seen.add(e);edges.append(e)
            p,_=curves[e]
            if g.edges[e][0]!=i:p=p[::-1]
            points.extend((B@p)[0 if not points else 1:])
            end=j
            if len(adj[j])!=2:break
            i=j;e,j=next((k,x) for k,x in adj[i] if k!=e)
        return {"ends":(start,end),"edges":edges,"points":np.asarray(points)}
    for i,row in enumerate(adj):
        if len(row)!=2:
            for e,j in row:
                if e not in seen:out.append(trace(i,e,j))
    for e,(i,j) in enumerate(g.edges):
        if e not in seen:out.append(trace(i,e,j))
    if len(seen)!=len(g.edges):raise ValueError("path incidence incomplete")
    return out,np.asarray([len(row) for row in adj])

def arc_clearance(points,trees):
    ds=np.linalg.norm(np.diff(points,axis=0),axis=1)
    if ds.sum()<=1e-10:raise ValueError("degenerate witness path")
    mid=(points[:-1]+points[1:])*.5
    return np.array([float(np.average(tree.query(mid)[0],weights=ds)) for tree in trees])

def regular_curve(p):
    z=B@p;length=np.linalg.norm(np.diff(z,axis=0),axis=1).sum()
    tangent=D@(3*np.diff(p,axis=0))
    speed=np.linalg.norm(tangent,axis=1)
    units=tangent/np.maximum(speed[:,None],1e-9)
    angle=np.arccos(np.clip(np.sum(units[:-1]*units[1:],axis=1),-1,1))
    if length<1.5 or speed.min()/max(speed.mean(),1e-9)<.12 or angle.max()>.60:return None
    return z

def candidate(start,end,goal,k,terminal=False):
    p=np.asarray(q.c.line(start,end),float)
    u=q.poll(k)
    if terminal:
        p[1:3]+=(2*u[2:6].reshape(2,2)-1)*min(3.,np.linalg.norm(end-start)*.45)
    else:
        p[1:3]+=(goal-(start+end)*.5)*4/3
        p[1:3]+=(2*u[2:6].reshape(2,2)-1)*.7
    return p

def replace_path(s,trace,p,moved=None):
    """Replace one actual path, preserving all unrelated cubic controls."""
    g=s.graph;nodes=g.nodes.copy();i,j=trace["ends"]
    if moved is not None:nodes[moved,:2]=p[0 if moved==i else -1]
    if i==j or not np.allclose(nodes[[i,j],:2],p[[0,-1]],rtol=0,atol=1e-8):
        raise ValueError("path rewrite endpoint mismatch")
    keep=[e for e in range(len(g.edges)) if e not in trace["edges"]]
    edges=tuple(g.edges[e] for e in keep)+((i,j),)
    used=sorted({k for edge in edges for k in edge})
    idx={k:l for l,k in enumerate(used)}
    handles=np.concatenate((g.handles[keep],a.as_handle(p)[None]),axis=0)
    graph=a.Graph(nodes[used],tuple((idx[x],idx[y]) for x,y in edges),handles)
    # Explicit changed sweep alternative. No old signed patch compensates
    # for rewritten structure; signed edits remain separate active options.
    return q.center(q.f.State(graph=graph,precision=s.precision))

def base_state(s,d):
    if s.graph.edges:return s,"current_graph"
    z,_=m.reconcile(s,d,"minimized")
    z,_=w.regularize(z,True)
    if z is None:raise ValueError("no own-axis refit")
    return z,"own_minimized_refit"

def route(s,d,k,trees,terminal):
    s,source=base_state(s,d)
    g=s.graph;traces,degree=paths(g)
    goals=[q.disk(q.poll(k+37*l)) for l in range(GOALS)]
    best=None
    for ti,trace in enumerate(traces):
        i,j=trace["ends"]
        if i==j:continue
        ends=[x for x in (i,j) if degree[x]==1] if terminal else [None]
        old=arc_clearance(trace["points"],trees)
        other=[z["points"] for z in traces if z is not trace]
        own=[cKDTree(np.concatenate(other))] if other else []
        for moved in ends:
            for gi,goal in enumerate(goals):
                start,end=g.nodes[[i,j],:2].copy()
                if moved==i:start=goal
                if moved==j:end=goal
                if np.linalg.norm(end-start)<1.5:continue
                p=candidate(start,end,goal,k+101*ti+31*gi,terminal)
                z=regular_curve(p)
                if z is None:continue
                gain=arc_clearance(z,trees)-old
                clearance=arc_clearance(z,own)[0] if own else 0.
                score=(*sorted(gain),float(clearance),-ti,-gi)
                if best is None or score>best[0]:
                    best=(score,trace,p,moved,gain,goal)
    if best is None:return None,{"reason":"no regular path rewrite"}
    _,trace,p,moved,gain,goal=best
    z=replace_path(s,trace,p,moved)
    return z,{"source":source,"rewritten_edges":trace["edges"],"endpoints":trace["ends"],
              "moved_terminal":moved,"goal":goal.tolist(),"frozen_clearance_gain":gain.tolist(),
              "explicit_sweep_replacement":True}

def link(s,d,k,trees):
    s,source=base_state(s,d);g=s.graph
    own=cKDTree(a.axis_points(g))
    pairs=list(combinations(range(len(g.nodes)),2))
    if not pairs:return None,None
    if len(pairs)>PAIR_POLLS:
        ids=sorted({q.pick(q.poll(k+19*j)[0],len(pairs)) for j in range(PAIR_POLLS)})
        pairs=[pairs[j] for j in ids]
    goals=[q.disk(q.poll(k+37*j)) for j in range(GOALS)]
    best=None
    for i,j in pairs:
        start,end=g.nodes[[i,j],:2]
        if np.linalg.norm(end-start)<1.5:continue
        for gi,goal in enumerate(goals):
            p=candidate(start,end,goal,k+101*i+19*j+31*gi)
            z=regular_curve(p)
            if z is None:continue
            rival=arc_clearance(z,trees);support=arc_clearance(z,[own])[0]
            score=(*sorted(rival),float(support),-i,-j,-gi)
            if best is None or score>best[0]:best=(score,i,j,p,goal,rival,support)
    if best is None:return None,{"reason":"no regular curved link"}
    _,i,j,p,goal,rr,ss=best
    z,_=s.insert(p,g.nodes[[i,j],2],(i,j))
    return q.center(z),{"source":source,"attached":[i,j],"goal":goal.tolist(),
                         "frozen_rival_clearance":rr.tolist(),"own_path_clearance":float(ss)}

def edit(group,rows,i,k,op):
    s=group[i]["s"];d=group[i]["d"]
    trees,guide=active_views(group,rows,i)
    if op=="witness_reroute":z,detail=route(s,d,k,trees,False)
    elif op=="witness_terminal":z,detail=route(s,d,k,trees,True)
    elif op=="witness_link":z,detail=link(s,d,k,trees)
    elif op=="fresh_replacement":
        z=q.birth(q.f.State(precision=s.precision),k)
        detail={"fresh_empty_birth":True}
    else:raise ValueError("unknown conflict transaction")
    return z,{"active_witness":guide,"proposal":detail}

def support_signature(rows,phase_rows,p):
    # Distinct measured violation support, not differences caused solely
    # by an unrelated shape's centroid or tiny changes in excess count.
    visible=tuple((tuple(z["pair"]),z["channel"]) for z in phase_rows if z["flags"])
    axis=tuple(tuple(z["pair"]) for z in rows if z["channel"]=="axis" and z["similarity"]>q.sr.LIMIT)
    complete=tuple(not t.zero(p[k]) for k in t.HARD)
    return complete,visible,axis,p["axis"][0]

def shortlist(options,nominal,robust,parent):
    # The same number of group trials as Phase230. First distinguish actual
    # conflict sets; fall back to distinct numerical hard profiles.
    support={focus:{} for focus in w.FOCI};numeric={focus:{} for focus in w.FOCI}
    count=eligible=0
    for choice in product(*(range(len(z)) for z in options)):
        count+=1
        if parent is not None and not any(choice):continue
        rr=q.group_rows(nominal,choice);pp=q.group_rows(robust,choice)
        records=[options[i][j]["record"] for i,j in enumerate(choice)]
        p=w.profile(rr,pp,records)
        if not t.protected(parent,p) or (parent is not None and w.dominates(parent,p)):continue
        eligible+=1;sig=support_signature(rr,pp,p);num=w.signature(p)
        for focus in w.FOCI:
            item=(w.order(p,focus),choice,p,sig,num)
            for bank,key in ((support,sig),(numeric,num)):
                old=bank[focus].get(key)
                if old is None or item[:2]<old[:2]:bank[focus][key]=item
    selected=[];used_support=set();used_numeric=set()
    for focus in w.FOCI:
        primary=sorted(support[focus].values(),key=lambda z:z[:2])
        secondary=sorted(numeric[focus].values(),key=lambda z:z[:2])
        for _,choice,p,sig,num in primary+secondary:
            if num in used_numeric:continue
            if sig in used_support and any(z[3] not in used_support and z[4] not in used_numeric for z in primary):continue
            selected.append({"focus":focus,"choice":choice,"profile":p,"conflict_support":sig})
            used_support.add(sig);used_numeric.add(num);break
    return selected,{"joint_combinations":count,"eligible_combinations":eligible,
                     "distinct_hard_profiles":len(numeric["balanced"]),
                     "distinct_conflict_supports":len(support["balanced"])}
