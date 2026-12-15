"""Phase229: constraint-family portfolio restoration and coherent free links.

All retained states are newly constructed, measured complete joint states.
No historic glyph seed, independent admission, weighted metric sum or quota.
"""
from itertools import combinations,product
import math

import numpy as np
from scipy.spatial import cKDTree

import phase_robust_geometry as r
import coherent_free_geometry as m
import affine_joint_selection as h

q=h.q
a=q.a
v=q.v
OPS=("connect_components","conflict_link","compact_path")
FOCI=("balanced","axis","legacy","phase")
ROUND_FOCUS=("axis","legacy","phase","balanced")
HARD=("physical","topology","phase","axis","legacy")
PREFER=("cohesion","coherence","center")
FAMILY=HARD+PREFER

def profile(rows,phase_rows,records):
    b=m.rank(rows,records)
    pr=r.phase_rank(phase_rows)
    t=[z["phase_topology"]["mismatches"] for z in records]
    # Legacy unavailable cannot silently improve its family.
    return {"physical":tuple(b[:2]),"topology":(max(t),sum(t)),
            "phase":(pr[0],pr[1]),"axis":(b[4],b[5],b[6]),
            "legacy":(b[4],b[7]),"cohesion":tuple(b[8:10]),
            "coherence":tuple(b[10:16]),"center":(b[16],),
            "nominal":tuple(b[2:4]),"phase_worst":pr[3],"phase_excess":pr[2]}

def zero(x):
    return all(z==0 for z in x)

def failures(p):
    return sum(not zero(p[k]) for k in HARD)

def protected(parent,child):
    if parent is None:return True
    return all(not zero(parent[k]) or zero(child[k]) for k in (*HARD,"nominal"))

def dominates(left,right):
    return all(tuple(left[k])<=tuple(right[k]) for k in FAMILY) and any(
        tuple(left[k])<tuple(right[k]) for k in FAMILY)

def order(p,focus,affine_residual=0.):
    # Feasible group first. Physical and phase topology retain precedence.
    # A failed family is a discrete feasibility fact, not a weighted sum of
    # dissimilar measurements. Family order deliberately varies by branch.
    orders={"balanced":("phase","axis","legacy"),
            "axis":("axis","legacy","phase"),
            "legacy":("legacy","axis","phase"),
            "phase":("phase","axis","legacy")}
    front=tuple(tuple(p[k]) for k in orders[focus])
    if focus=="balanced":front=(failures(p),*front)
    else:front=(*front,failures(p))
    return (failures(p)!=0,tuple(p["physical"]),tuple(p["topology"]),*front,
            tuple(p["nominal"]),*(tuple(p[k]) for k in PREFER),
            -affine_residual,p["phase_worst"],p["phase_excess"])

def shortlist(options,nominal,robust,parent):
    """Single exhaustive measured combination pass, one extreme per focus.

    No affine certification until each selected group receives fresh actual
    bidirectional continuous witnesses. Include four distinct choices.
    """
    best={focus:None for focus in FOCI}
    eligible=0;count=0
    # Keep four best per focus to avoid duplicate choices without rerunning.
    lists={focus:[] for focus in FOCI}
    for choice in product(*(range(len(z)) for z in options)):
        count+=1
        if parent is not None and not any(choice):continue
        rr=q.group_rows(nominal,choice);pp=q.group_rows(robust,choice)
        rec=[options[i][j]["record"] for i,j in enumerate(choice)]
        p=profile(rr,pp,rec)
        if not protected(parent,p):continue
        if parent is not None and dominates(parent,p):continue
        # Equality of hard families is allowed only if a preference or
        # actual robust margin changes; exact current state excluded.
        eligible+=1
        for focus in FOCI:
            k=order(p,focus)
            item=(k,choice,p)
            items=lists[focus]
            if len(items)<len(FOCI) or (k,choice)<(items[-1][0],items[-1][1]):
                items.append(item);items.sort(key=lambda z:(z[0],z[1]))
                del items[len(FOCI):]
    selected=[]
    for focus in FOCI:
        for _,choice,p in lists[focus]:
            if all(z["choice"]!=choice for z in selected):
                selected.append({"focus":focus,"choice":choice,"profile":p})
                break
    return selected,{"joint_combinations":count,"eligible_combinations":eligible}

def nondominated(states):
    # Equal family profiles retain the stronger actual affine residual,
    # then deterministic archive ID. Affine is separate, not a hard
    # monotonic veto. Only exact-gate-passing states enter this function.
    unique={}
    for z in states:
        key=tuple(tuple(z["profile"][k]) for k in FAMILY)
        incumbent=unique.get(key)
        if incumbent is None or (-z["residual"],z["id"])<(-incumbent["residual"],incumbent["id"]):
            unique[key]=z
    candidates=list(unique.values())
    return [z for z in candidates if not any(
        x is not z and dominates(x["profile"],z["profile"]) for x in candidates)]

def representatives(states):
    front=nondominated(states)
    keep=[]
    for focus in FOCI:
        if not front:break
        z=min(front,key=lambda x:(order(x["profile"],focus,x["residual"]),x["id"]))
        if all(z["id"]!=x["id"] for x in keep):keep.append(z)
    return keep,front

def pick_state(states,focus):
    return min(states,key=lambda x:(order(x["profile"],focus,x["residual"]),x["id"]))

def components(g):
    unseen=set(range(len(g.nodes)));out=[]
    while unseen:
        group={min(unseen)}
        while True:
            nxt=group|{y for x,y in g.edges if x in group}|{x for x,y in g.edges if y in group}
            if nxt==group:break
            group=nxt
        unseen-=group;out.append(sorted(group))
    return out

def connect_components(s,d,k):
    # Work on current freshly generated axes, or explicit refit of the
    # current actual body if signed edits disagree with the graph.
    source="current_graph"
    if not s.graph.edges or not s.added.is_empty or not s.cut.is_empty:
        s,_=m.reconcile(s,d,"raw");source="own_raw_refit"
    groups=components(s.graph)
    if len(groups)<2:return None,None
    nodes=s.graph.nodes
    pairs=[(i,j) for one,two in combinations(groups,2) for i in one for j in two]
    i,j=min(pairs,key=lambda z:(np.linalg.norm(nodes[z[0],:2]-nodes[z[1],:2]),z))
    p=np.asarray(q.c.line(nodes[i,:2],nodes[j,:2]),float)
    # A small continuous curved alternative; endpoints and radii exact.
    delta=p[-1]-p[0];length=float(np.linalg.norm(delta))
    if length<=1e-8:return None,None
    normal=np.array([-delta[1],delta[0]])/length
    u=q.poll(k)
    p[1:3]+=normal[None,:]*(2*u[6:8,None]-1)*min(1.5,.25*length)
    h,_=s.insert(p,nodes[[i,j],2],(i,j))
    return q.center(h),{"source":source,"connected_nodes":[i,j],"distance":length}

def conflict_link(s,d,k,trees):
    # Jointly guided free curved link. Can branch, bridge, create a loop
    # or change crossings; no assigned final topology. Sample actual
    # current axes for incidence, not a persistent fixed site graph.
    source="current_graph"
    if not s.graph.edges:
        s,_=m.reconcile(s,d,"minimized");source="own_minimized_refit"
    g=s.graph
    if not g.edges:return None,None
    own=cKDTree(a.axis_points(g))
    candidates=np.stack([q.disk(q.poll(k+37*j)) for j in range(48)])
    # Actual aligned rival clearance and own support clearance are distinct
    # proposal criteria. No proposal score is accepted as structural proof.
    clearance=own.query(candidates)[0]
    if trees:
        rival=np.min(np.stack([t.query(candidates)[0] for t in trees]),axis=0)
    else:rival=clearance
    target=candidates[max(range(len(candidates)),key=lambda i:(min(clearance[i],rival[i]),rival[i],clearance[i],-i))]
    nodes=g.nodes
    u=q.poll(k)
    if u[0]<.5 or len(nodes)<2:
        # Attachment may be at a node or on the interior of any cubic.
        starts=[(float(np.linalg.norm(row[:2]-target)),i,None,None) for i,row in enumerate(nodes)]
        for e,(controls,_) in enumerate(a.curves(g)):
            for t in (.25,.5,.75):
                b=(1-t)**3*controls[0]+3*t*(1-t)**2*controls[1]+3*t*t*(1-t)*controls[2]+t**3*controls[3]
                starts.append((float(np.linalg.norm(b-target)),None,e,t))
        _,i,e,t=min(starts,key=lambda x:x[0])
        if i is None:s,i=s.split(e,t)
        g=s.graph;start=g.nodes[i,:2];end=target;ends=(i,None)
        radii=[g.nodes[i,2],.85+.65*u[1]]
        p=np.asarray(q.c.line(start,end),float)
        p[1:3]+=(2*u[2:6].reshape(2,2)-1)*min(2.5,np.linalg.norm(end-start)*.4)
    else:
        # Connect two freely selected existing incidences through a new
        # high-clearance midpoint; permits a new enclosed region.
        pairs=list(combinations(range(len(nodes)),2))
        def priority(ij):
            x,y=nodes[list(ij),:2]
            return (min(np.linalg.norm(target-x),np.linalg.norm(target-y)),
                    np.linalg.norm(x-y),-ij[0],-ij[1])
        i,j=max(pairs,key=priority)
        start,end=nodes[[i,j],:2];ends=(i,j);radii=nodes[[i,j],2]
        p=np.asarray(q.c.line(start,end),float)
        # At t=.5, moving both handles by 4/3 of midpoint offset
        # places the curve at the chosen free point.
        p[1:3]+=(target-(start+end)*.5)*4/3
        p[1:3]+=(2*u[2:6].reshape(2,2)-1)*.6
    h,_=s.insert(p,radii,ends)
    return q.center(h),{"source":source,"target":target.tolist(),
                        "attached":list(ends),"rival_clearance":float(rival.max())}

def compact_path(s):
    # Refit adjacent degree-two cubics as one physical curve. This is
    # an explicit geometry-changing local option, not a legacy waiver.
    g=s.graph;curves=list(a.curves(g));adj=[[] for _ in g.nodes]
    for e,(i,j) in enumerate(g.edges):
        adj[i].append((e,j));adj[j].append((e,i))
    trials=[]
    for k,links in enumerate(adj):
        if len(links)!=2:continue
        (e,i),(f,j)=links
        if i==j or e==f:continue
        x=curves[e][0] if g.edges[e]==(i,k) else curves[e][0][::-1]
        y=curves[f][0] if g.edges[f]==(k,j) else curves[f][0][::-1]
        xx=q.c.bezier(65)@x;yy=q.c.bezier(65)@y
        samples=np.concatenate((xx,yy[1:]))
        fitted=v.curves.fit_arc(samples,m.FIT_TOL)
        if len(fitted)!=1:continue
        length=min(np.linalg.norm(np.diff(xx,axis=0),axis=1).sum(),
                   np.linalg.norm(np.diff(yy,axis=0),axis=1).sum())
        trials.append((float(length),k,e,f,i,j,np.asarray(fitted[0][1],float)))
    if not trials:return None,None
    length,k,e,f,i,j,p=min(trials,key=lambda z:z[:6])
    keep=[z for z in range(len(g.edges)) if z not in (e,f)]
    used=[z for z in range(len(g.nodes)) if z!=k];idx={z:t for t,z in enumerate(used)}
    edges=tuple((idx[g.edges[z][0]],idx[g.edges[z][1]]) for z in keep)+((idx[i],idx[j]),)
    handles=np.concatenate((g.handles[keep],a.as_handle(p)[None]))
    h=s.replace_graph(a.Graph(g.nodes[used].copy(),edges,handles))
    return q.center(h),{"merged_edges":[e,f],"shorter_old_cubic_length":length,
                        "fit_tolerance":m.FIT_TOL}

def edit(group,i,k,op,trees):
    s=group[i]["s"];d=group[i]["d"]
    if op=="connect_components":return connect_components(s,d,k)
    if op=="conflict_link":return conflict_link(s,d,k,trees)
    if op=="compact_path":return compact_path(s)
    raise ValueError("unknown restoration operation")
