"""Phase230: whole coherent path repair and measured optical self-persistence."""
from itertools import combinations,product
import math

import numpy as np
from scipy.spatial import cKDTree
from shapely import affinity
import shapely as S

import constraint_portfolio as t

r=t.r
m=t.m
h=t.h
q=t.q
a=q.a
v=q.v
OPS=("regularize_all","regularize_sweep","compact_raw","compact_minimized",
     "coherent_bend","regularized_link")
FOCI=t.FOCI
ROUND_FOCUS=t.ROUND_FOCUS
FAMILY=t.FAMILY+("persistence",)
STEP=.25
FIT_TOL=m.FIT_TOL

def paths(g):
    adj=[[] for _ in g.nodes];curves=list(a.curves(g));seen=set()
    for e,(i,j) in enumerate(g.edges):
        adj[i].append((e,j));adj[j].append((e,i))
    # Explicit traversal tracks last edge endpoint even for cycles.
    def trace(i,e,j):
        start=i;points=[];radii=[];end=i
        while e not in seen:
            seen.add(e);p,rr=curves[e]
            if g.edges[e][0]!=i:p,rr=p[::-1],rr[::-1]
            B=q.c.bezier(65);k=0 if not points else 1
            points.extend((B@p)[k:]);radii.extend((B@rr)[k:])
            end=j
            if len(adj[j])!=2:break
            i=j;e,j=next((k,w) for k,w in adj[i] if k!=e)
        return start,end,np.asarray(points),np.asarray(radii)
    out=[]
    for i,row in enumerate(adj):
        if len(row)!=2:
            for e,j in row:
                if e not in seen:out.append(trace(i,e,j))
    for e,(i,j) in enumerate(g.edges):
        if e not in seen:out.append(trace(i,e,j))
    if len(seen)!=len(g.edges):raise ValueError("incomplete coherent incidence")
    return out

def samples(points,radii):
    ds=np.linalg.norm(np.diff(points,axis=0),axis=1)
    keep=np.r_[True,ds>1e-10]
    points=points[keep];radii=radii[keep]
    arc=np.r_[0.,np.cumsum(np.linalg.norm(np.diff(points,axis=0),axis=1))]
    if arc[-1]<=1e-8:raise ValueError("zero coherent path")
    z=np.linspace(0,arc[-1],max(2,math.ceil(arc[-1]/STEP)+1))
    p=np.stack([np.interp(z,arc,points[:,i]) for i in range(2)],axis=1)
    return z,p,np.interp(z,arc,radii)

def cubic_fit(points,radii,arc):
    if np.linalg.norm(points[-1]-points[0])<=1e-8:return None
    tt=(arc-arc[0])/(arc[-1]-arc[0]);u=1-tt
    B=np.stack((u**3,3*u*u*tt,3*u*tt*tt,tt**3),axis=1)
    p=np.empty((4,2));p[0],p[-1]=points[0],points[-1]
    p[1:3]=np.linalg.lstsq(B[:,1:3],points-B[:,0,None]*p[0]-B[:,3,None]*p[-1],rcond=None)[0]
    err=float(np.max(np.linalg.norm(B@p-points,axis=1)))
    rerr=float(np.max(np.abs(radii-(radii[0]+tt*(radii[-1]-radii[0])))))
    T=np.linspace(0,1,65);U=1-T
    z=q.c.bezier(65)@p
    length=float(np.linalg.norm(np.diff(z,axis=0),axis=1).sum())
    tangent=np.stack((U*U,2*U*T,T*T),axis=1)@(3*np.diff(p,axis=0))
    speed=np.linalg.norm(tangent,axis=1)
    units=tangent/np.maximum(speed[:,None],1e-9)
    turn=float(np.max(np.arccos(np.clip(np.sum(units[:-1]*units[1:],axis=1),-1,1))))
    # Same legacy local cubic conditions, not an altered formal threshold.
    if length<1.5 or speed.min()/max(speed.mean(),1e-9)<.12 or turn>.60:return None
    return p,np.array([radii[0],radii[-1]]),max(err,rerr),err,rerr

def fit_path(points,radii):
    arc,p,rr=samples(points,radii)
    # The knot list is local to this actual path and only a numerical
    # approximation budget. No persistent geometric sites or topology chart.
    knots=sorted(set(range(0,len(p),2))|{len(p)-1})
    n=len(knots);edges={}
    for u,i in enumerate(knots[:-1]):
        for w in range(u+1,n):
            j=knots[w]
            if arc[j]-arc[i]<1.5-1e-9:continue
            z=cubic_fit(p[i:j+1],rr[i:j+1],arc[i:j+1])
            if z is not None:edges[u,w]=z
    def solve(strict):
        best={n-1:((0,0.,0.) if strict else (0.,0,0.),[])}
        for i in range(n-2,-1,-1):
            candidates=[]
            for j in range(i+1,n):
                z=edges.get((i,j))
                if z is None or j not in best or (strict and z[2]>FIT_TOL):continue
                old,tail=best[j]
                score=(old[0]+1,max(old[1],z[2]),old[2]+z[2]) if strict else (
                    max(old[0],z[2]),old[1]+1,old[2]+z[2])
                candidates.append((score,j,[z,*tail]))
            if candidates:
                rank,_,tail=min(candidates,key=lambda z:(z[0],z[1]))
                best[i]=(rank,tail)
        return best.get(0)
    strict=solve(True)
    fit=strict if strict is not None else solve(False)
    if fit is None:raise ValueError("no regular cubic partition for current coherent path")
    return fit[1],strict is not None

def regularize(s,clear_signed=False):
    g=s.graph
    if not g.edges:return None,None
    blank=q.f.State(precision=s.precision);lookup={};details=[]
    for start,end,points,radii in paths(g):
        pieces,strict=fit_path(points,radii)
        current=lookup.get(start)
        for j,(p,rr,error,xyerr,rerr) in enumerate(pieces):
            p=p.copy();rr=rr.copy()
            tail=lookup.get(end) if j==len(pieces)-1 else None
            if current is not None:p[0]=blank.graph.nodes[current,:2];rr[0]=blank.graph.nodes[current,2]
            if tail is not None:p[-1]=blank.graph.nodes[tail,:2];rr[-1]=blank.graph.nodes[tail,2]
            blank,(i,k)=blank.insert(p,rr,(current,tail))
            if j==0:lookup[start]=i
            current=k
            if j==len(pieces)-1:lookup[end]=k
            # A closed cycle's last endpoint may have been allocated on
            # the first segment. Always close on that exact incidence.
        details.append({"ends":[start,end],"cubics":len(pieces),"within_existing_fit_tolerance":strict,
                        "max_sample_position_error":max(z[3] for z in pieces),
                        "max_sample_radius_error":max(z[4] for z in pieces)})
    if not clear_signed:
        blank=q.f.State(blank.graph,s.added,s.cut,s.precision)
    return q.center(blank),{"old_cubics":len(g.edges),"new_cubics":len(blank.graph.edges),
                           "fit_tolerance":FIT_TOL,"paths":details,"cleared_signed":clear_signed}

def bend(s,k,trees,step):
    if not s.graph.edges:return None,None
    g=s.graph;own=a.dense(g)
    if trees:
        clearance=np.min(np.stack([tree.query(own)[0] for tree in trees]),axis=0)
        origin=own[int(clearance.argmin())]
        goals=np.stack([q.disk(q.poll(k+37*j)) for j in range(48)])
        d=goals-origin;length=np.linalg.norm(d,axis=1)
        viable=length>.1
        if not viable.any():return None,None
        goals=goals[viable];d=d[viable];length=length[viable]
        displacement=d/length[:,None]*np.minimum(length,step)[:,None]
        trials=origin+displacement
        values=np.min(np.stack([tree.query(trials)[0] for tree in trees]),axis=0)
        delta=displacement[int(values.argmax())]
    else:
        origin=own[q.pick(q.poll(k)[0],len(own))]
        delta=(2*q.poll(k)[1:3]-1)*step
    # Coherent spatial deformation of nodes and handles; shared junctions
    # receive the same motion. This changes the actual path, not pixel dust.
    spread=max(2.,np.linalg.norm(np.ptp(own,axis=0))*.32)
    def warp(points):
        points=np.asarray(points)
        weight=np.exp(-np.sum((points-origin)**2,axis=1)/(2*spread*spread))
        return points+weight[:,None]*delta
    nodes=g.nodes.copy();nodes[:,:2]=warp(nodes[:,:2])
    handles=np.stack([a.as_handle(warp(p)) for p,rr in a.curves(g)])
    changed=a.Graph(nodes,g.edges,handles)
    before=a.dense(g);after=a.dense(changed);tree=cKDTree(before)
    h=q.f.State(changed,m.transport(s.added,tree,after-before),
                m.transport(s.cut,tree,after-before),s.precision)
    return q.center(h),{"origin":origin.tolist(),"displacement":delta.tolist(),"spread":float(spread)}

def edit(group,i,k,op,trees,step):
    s=group[i]["s"];d=group[i]["d"]
    if op=="regularize_all":return regularize(s)
    if op=="regularize_sweep":return regularize(s,True)
    if op in ("compact_raw","compact_minimized"):
        z,source=m.reconcile(s,d,op.split("_",1)[1]);out,guide=regularize(z,True)
        return out,{"reconciliation":source,"regularization":guide}
    if op=="coherent_bend":return bend(s,k,trees,step)
    if op=="regularized_link":
        z,source=t.conflict_link(s,d,k,trees)
        if z is None:return None,None
        out,guide=regularize(z)
        return out,{"link":source,"regularization":guide}
    raise ValueError("unknown whole path operation")

def persistence(desc,phases):
    result={}
    for k,size in enumerate(q.sr.SIZES):
        for j,kind in enumerate(("raw","minimized")):
            rows=[]
            for phase,d in zip(phases,desc):
                (p,w,g),_=m.actual_samples(d["ink"],size,d["stages"][k][j])
                delta=np.asarray(phase)
                rows.append((p-delta,w,affinity.translate(g,xoff=-delta[0],yoff=-delta[1])))
            best_rms=0.;best_max=0.;witness=None
            for i,jj in combinations(range(len(rows)),2):
                z=m.bilateral(rows[i],rows[jj])
                rms=max(x["rms"] for x in z.values())
                dist=max(x["max"] for x in z.values())
                if rms>best_rms:best_rms=rms;witness=[i,jj]
                best_max=max(best_max,dist)
            result[f"{size}/{kind}"]={"worst_rms":best_rms,"worst_distance":best_max,
                                       "worst_rms_phases":witness,
                                       "phase_pairs":math.comb(len(rows),2)}
    return result

def materialize(s,i,j,op):
    z=r.materialize(s,i,j,op)
    if "phases" in z:
        try:
            z["record"]["phase_persistence"]=persistence(z["phases"],r.PHASES)
        except (ValueError,S.errors.GEOSException) as exc:
            z["record"].update(decision="persistence_measurement_reject",error=str(exc))
            del z["phases"]
    return z

def profile(rows,phase_rows,records):
    p=t.profile(rows,phase_rows,records)
    z=[x for record in records for x in record["phase_persistence"].values()]
    p["persistence"]=(max(x["worst_rms"] for x in z),max(x["worst_distance"] for x in z))
    return p

def dominates(left,right):
    return all(tuple(left[k])<=tuple(right[k]) for k in FAMILY) and any(
        tuple(left[k])<tuple(right[k]) for k in FAMILY)

def order(p,focus,residual=0.):
    # Insert measured self-persistence before remaining physical
    # preferences, never substitute it for robust inter-identity gates.
    old=t.order(p,focus,residual)
    return (*old[:-6],tuple(p["persistence"]),*old[-6:])

def signature(p):
    # Distinct hard response profiles, not merely different option IDs.
    # Keep the strongest representative for each complete measured tuple.
    return tuple(tuple(p[k]) for k in (*t.HARD,"nominal"))

def shortlist(options,nominal,robust,parent):
    lists={focus:{} for focus in FOCI};count=eligible=0
    for choice in product(*(range(len(z)) for z in options)):
        count+=1
        if parent is not None and not any(choice):continue
        rr=q.group_rows(nominal,choice);pp=q.group_rows(robust,choice)
        records=[options[i][j]["record"] for i,j in enumerate(choice)]
        p=profile(rr,pp,records)
        if not t.protected(parent,p) or (parent is not None and dominates(parent,p)):continue
        eligible+=1;sig=signature(p)
        for focus in FOCI:
            item=(order(p,focus),choice,p)
            old=lists[focus].get(sig)
            if old is None or item[:2]<old[:2]:lists[focus][sig]=item
    selected=[];used=set()
    for focus in FOCI:
        for _,choice,p in sorted(lists[focus].values(),key=lambda z:z[:2]):
            sig=signature(p)
            if sig not in used:
                selected.append({"focus":focus,"choice":choice,"profile":p})
                used.add(sig);break
    return selected,{"joint_combinations":count,"eligible_combinations":eligible,
                     "distinct_hard_profiles":len(lists["balanced"])}

def representatives(states):
    unique={}
    for z in states:
        key=tuple(tuple(z["profile"][k]) for k in FAMILY)
        prior=unique.get(key)
        if prior is None or (-z["residual"],z["id"])<(-prior["residual"],prior["id"]):unique[key]=z
    candidates=list(unique.values())
    front=[z for z in candidates if not any(x is not z and dominates(x["profile"],z["profile"]) for x in candidates)]
    keep=[]
    for focus in FOCI:
        if front:
            z=pick_state(front,focus)
            if all(z["id"]!=x["id"] for x in keep):keep.append(z)
    return keep,front

def pick_state(states,focus):
    return min(states,key=lambda x:(order(x["profile"],focus,x["residual"]),x["id"]))
