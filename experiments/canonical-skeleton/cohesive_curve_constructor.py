"""Phase217: cohesive activation of continuous multilayer curved support.

Numerical support intervals come from jointly allocated continuous spline
fields, never from a motif catalog or a previous glyph. Every interval starts
inactive. One coupled integer solve allocates actual curved networks under
physical constraints, followed by exact nonlinear structural verification.
"""
from dataclasses import dataclass
from itertools import combinations
import json
import math
import os
from pathlib import Path
import sys

import numpy as np
from scipy.fft import dct
from scipy.optimize import milp, Bounds, LinearConstraint
from scipy.spatial import cKDTree
from skimage.measure import find_contours
import shapely as S

import implicit_curve_constructor as ic
import physical_support_constructor as physical
import joint_axis_restoration as a
import structural_restoration as sr
import constructive_information as c
import vector_topology_constructor as v
import affine_region_exchange as affine

N=a.N
D=ic.D
LAYERS=2
R=1.10
LIMITS=ic.LIMITS
CLEAR=physical.CLEAR
GRID=121

def empty():
    return np.zeros((N,LAYERS,D))

def potentials(b,state):
    if not np.array_equal(state,empty()):
        raise ValueError("jointly empty potential state required")
    xy=b.xy.reshape(-1,2)
    B=b.B.reshape(-1,D)
    w=np.exp(-np.sum((xy-12.)**2,axis=1)/50.)
    _,_,V=np.linalg.svd((w@B)[None,:],full_matrices=True)
    Z=V[1:].T
    _,s,U=np.linalg.svd(np.sqrt(w[:,None])*(B@Z),full_matrices=False)
    k=16
    if s[k-1]<=1e-10:raise ValueError("insufficient field rank")
    modes=Z@U[:k].T
    simplex=np.zeros((N,N-1))
    for j in range(N-1):
        z=math.sqrt((j+1)*(j+2))
        simplex[:j+1,j]=1/z;simplex[j+1,j]=-(j+1)/z
    mix=dct(np.eye(k),axis=0,norm="ortho")
    fields=[]
    for j in range(LAYERS):
        # Separate orthogonal mixed subspaces, no fixed axis/identity class.
        block=simplex@mix[1+j*6:N+j*6]@modes.T
        fields.append(np.stack([q/max(np.sqrt(w@((B@q)**2)/w.sum()),1e-9)
                                for q in block]))
    return np.stack(fields,axis=1),s[:k].tolist()

def clean(points):
    p=np.asarray(points,float)
    return p[np.r_[True,np.linalg.norm(np.diff(p,axis=0),axis=1)>1e-8]]

def arclength(p):
    return np.r_[0.,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))]

def at(p,s,t):
    return np.stack([np.interp(t,s,p[:,i]) for i in range(2)],axis=-1)

def intervals(p):
    # Cut long latent paths only to permit reversible support activation.
    # The cuts do not impose a glyph topology or a minimum cubic length.
    for q in ic.sections(clean(p)):
        s=arclength(q)
        if s[-1]<1e-7:continue
        ends=np.linspace(0,s[-1],max(1,math.ceil(s[-1]/8.5))+1)
        for lo,hi in zip(ends[:-1],ends[1:]):
            yield clean(np.vstack((at(q,s,lo),q[(s>lo)&(s<hi)],at(q,s,hi))))

@dataclass
class CurvePath:
    ends: tuple
    controls: tuple
    points: np.ndarray
    arc: np.ndarray
    kind: str

    @property
    def length(self):return float(self.arc[-1])

def path(ends,controls,kind):
    controls=tuple(np.asarray(q,float) for q in controls)
    p=clean(np.concatenate([c.bezier(65)@q for q in controls]))
    s=arclength(p)
    # Numerically uniform sampling of the true fitted curved path.
    t=np.linspace(0,s[-1],max(2,math.ceil(s[-1]/.15)+1))
    return CurvePath(ends,controls,at(p,s,t),t,kind)

@dataclass
class Chart:
    nodes: np.ndarray
    paths: tuple

def components(n,paths):
    adj=[set() for _ in range(n)]
    for p in paths:
        i,j=p.ends
        adj[i].add(j);adj[j].add(i)
    unseen=set(range(n));out=[]
    while unseen:
        q={min(unseen)};todo=list(q)
        for i in todo:
            for j in sorted(adj[i]-q):
                q.add(j);todo.append(j)
        unseen-=q;out.append(sorted(q))
    return out

def chart(b,fields,n=GRID):
    z=np.linspace(0.,24.,n);xx,yy=np.meshgrid(z,z)
    xy=np.stack((xx,yy),axis=-1)
    B=b.design(xy)
    lines=[]
    for q in fields:
        for ch in find_contours(B@q,0.):
            p=ch[:,::-1]*24/(n-1)
            # Envelope only bounds latent support; mass and actual ink
            # concentration are independent constructive constraints below.
            gate=7.0-np.linalg.norm((p-12.)/[1.,1.02],axis=1)
            for part in ic.clip_chain(p,gate):
                part=clean(part)
                if len(part)>1 and arclength(part)[-1]>1e-5:
                    lines.append(S.LineString(part))
    nodes=[];lookup={};paths=[]
    def node(p):
        key=tuple(np.round(p,8))
        if key not in lookup:
            lookup[key]=len(nodes);nodes.append(np.asarray(p,float))
        return lookup[key]
    # Actual intersections of independently continuous contours provide
    # stable junction candidates. No predetermined sites or straight edges.
    if lines:
        for line in S.get_parts(S.union_all(lines)):
            if line.geom_type!="LineString":raise ValueError("unexpected noded geometry")
            for q in intervals(np.asarray(line.coords)):
                if len(q)<2:continue
                i,j=node(q[0]),node(q[-1])
                if i==j:continue
                controls=[p for _,p in v.curves.fit_arc(q,ic.FIT)]
                paths.append(path((i,j),controls,"implicit"))
    # Reversible, optional curved connections across remaining components,
    # derived from their actual endpoints and tangent directions.
    xy=np.asarray(nodes,float).reshape(-1,2)
    groups=components(len(nodes),paths)
    def tangent(i):
        p=next(q for q in paths if i in q.ends)
        z=p.points if p.ends[0]==i else p.points[::-1]
        t=z[min(4,len(z)-1)]-z[0]
        return t/max(np.linalg.norm(t),1e-9)
    for g,h in combinations(groups,2):
        d=np.linalg.norm(xy[g,None,:]-xy[None,h,:],axis=2)
        u,w=np.unravel_index(d.argmin(),d.shape)
        i,j=g[u],h[w]
        L=float(d[u,w])
        if not .7<=L<=5.5:continue
        p,q=xy[i],xy[j];e=(q-p)/L
        t0=e-.55*tangent(i);t1=e+.55*tangent(j)
        t0/=np.linalg.norm(t0);t1/=np.linalg.norm(t1)
        bez=np.stack((p,p+t0*L/3,q-t1*L/3,q))
        paths.append(path((i,j),[bez],"gap_connection"))
    return Chart(xy,tuple(paths))

def cover(ch,points,r):
    return np.column_stack([cKDTree(q.points).query(points)[0]<=r
                            for q in ch.paths]) if ch.paths else np.zeros((len(points),0),bool)

def witness_conflicts(ch,e):
    p=ch.paths[e];out=[]
    for t in (.25,.50,.75):
        s=t*p.length;z=at(p.points,p.arc,s)
        bad=[]
        for j,q in enumerate(ch.paths):
            valid=np.ones(len(q.points),bool)
            if j==e:
                along=abs(q.arc-s)
                if q.ends[0]==q.ends[1]:along=np.minimum(along,q.length-along)
                valid=along>=CLEAR*1.5
            else:
                for k,u in enumerate(p.ends):
                    for l,w in enumerate(q.ends):
                        if u==w:
                            d1=s if k==0 else p.length-s
                            d2=q.arc if l==0 else q.length-q.arc
                            valid&=d1+d2>=CLEAR*1.5
            if valid.any() and np.any(np.linalg.norm(q.points[valid]-z,axis=1)<CLEAR):
                bad.append(j)
        out.append(bad)
    return out

def geometry(m,x,ch):
    K=len(ch.nodes);E=len(ch.paths)
    incident=[np.array([j for j,p in enumerate(ch.paths) if i in p.ends],int)
              for i in range(K)]
    used=[];roots=[];source=[]
    for es in incident:
        y=m.var();used.append(y)
        for e in x[es]:m.row([(y,1),(e,-1)],lo=0.)
        m.row([(y,1)]+[(e,-1) for e in x[es]],hi=0.)
        root=m.var(integer=True);roots.append(root)
        m.row([(root,1),(y,-1)],hi=0.)
        f=m.var(hi=K);source.append(f)
        m.row([(f,1),(root,-K)],hi=0.)
    m.row([(q,1) for q in roots],lo=1.,hi=1.)
    balance=[[(source[i],1),(used[i],-1)] for i in range(K)]
    for e,p in zip(x,ch.paths):
        i,j=p.ends
        for u,v0 in ((i,j),(j,i)):
            f=m.var(hi=K)
            m.row([(f,1),(e,-K)],hi=0.)
            balance[u].append((f,-1));balance[v0].append((f,1))
    for q in balance:m.row(q,lo=0.,hi=0.)
    lengths=np.array([p.length for p in ch.paths])
    m.row(list(zip(x,lengths)),lo=8.,hi=34.)
    span=[]
    for i,p in enumerate(ch.paths):
        if np.ptp(p.points,axis=0).max()>=7.1:span.append(x[i])
        for j in range(i):
            q=ch.paths[j]
            if np.ptp(np.vstack((p.points,q.points)),axis=0).max()>=7.1:
                u=m.var();span.append(u)
                m.row([(u,1),(x[i],-1)],hi=0.)
                m.row([(u,1),(x[j],-1)],hi=0.)
    m.row([(q,1) for q in span],lo=1.)
    arc_center=[];arc_peripheral=[]
    for e,p in enumerate(ch.paths):
        mid=(p.points[:-1]+p.points[1:])/2
        w=np.diff(p.arc)
        r=sr.radial_coordinates(mid,a.ADV)
        arc_center.append(np.average(r,axis=0,weights=w))
        arc_peripheral.append(np.average(np.maximum(np.linalg.norm(r,axis=1)-.55,0.)**2,weights=w))
        if p.length<1.5:
            # Not a tiny terminal. Numerical pieces can remain in longer
            # physical chains, with true branch length verified on export.
            for u in p.ends:
                m.row([(x[j],1) for j in incident[u] if j!=e]+[(x[e],-1)],lo=0.)
        exposure=[]
        for bad in witness_conflicts(ch,e):
            if e in bad:continue
            z=m.var();exposure.append(z)
            m.row([(z,1),(x[e],-1)],hi=0.)
            for j in bad:m.row([(z,1),(x[j],1)],hi=1.)
        m.row([(z,1) for z in exposure]+[(x[e],-1)],lo=0.)
    m.row(list(zip(x,lengths*(np.asarray(arc_peripheral)-LIMITS["generated_peripheral"][0]))),hi=0.)
    for k in range(2):
        for sign in (-1.,1.):
            m.row(list(zip(x,lengths*(sign*np.asarray(arc_center)[:,k]-math.sqrt(.06)))),hi=0.)
    pts=physical.grid(24)
    ink=m.union(x,cover(ch,pts,R))
    radial=sr.radial_coordinates(pts,a.ADV)
    cost=np.maximum(np.linalg.norm(radial,axis=1)-.55,0.)**2
    m.row([(q,1) for q in ink],lo=12.,hi=75.)
    m.row(list(zip(ink,cost-LIMITS["peripheral"])),hi=0.)
    m.row([(q,1) for q in ink]+list(zip(x,-.70*2*R*lengths)),lo=0.)
    for k in range(2):
        for sign in (-1.,1.):
            m.row(list(zip(ink,sign*radial[:,k]-math.sqrt(.06))),hi=0.)
    return lengths

class Normalized(physical.Model):
    # Exact linearization of t*(u+v), where occupied samples are forced
    # binary by the active support OR. No reward for additional ink alone.
    def __init__(self):
        super().__init__();self.products={};self.overlaps={}
    def product(self,t,x):
        key=t,x
        if key not in self.products:
            z=self.var();self.products[key]=z
            self.row([(z,1),(t,-1)],hi=0.)
            self.row([(z,1),(x,-1)],hi=0.)
            self.row([(z,1),(t,-1),(x,-1)],lo=-1.)
        return self.products[key]
    def overlap(self,x,y):
        key=tuple(sorted((x,y)))
        if key not in self.overlaps:
            z=self.var();self.overlaps[key]=z
            self.row([(z,1),(x,-1)],hi=0.)
            self.row([(z,1),(y,-1)],hi=0.)
            self.row([(z,1),(x,-1),(y,-1)],lo=-1.)
        return self.overlaps[key]
    def mismatch(self,t,u,v):
        terms=[]
        for x,y in zip(u,v):
            if x>=0:terms.extend(((x,1),(self.product(t,x),-1)))
            if y>=0:terms.extend(((y,1),(self.product(t,y),-1)))
            if x>=0 and y>=0:terms.append((self.overlap(x,y),-2))
        self.row(terms,lo=0.)

def solve(charts,blank,witnesses=(),seconds=120):
    if len(blank)!=N or any(len(q)!=len(ch.paths) or np.any(q) for q,ch in zip(blank,charts)):
        raise ValueError("all latent supports must start inactive")
    if any(not len(ch.paths) for ch in charts):
        return None,{"reason":"empty latent chart"}
    m=Normalized()
    x=[np.array([m.var(integer=True) for _ in ch.paths]) for ch in charts]
    for q,ch in zip(x,charts):geometry(m,q,ch)
    t=m.var()
    for r in (.95,1.65):
        z=[m.union(q,cover(ch,physical.grid(physical.SIDE),r)) for q,ch in zip(x,charts)]
        for i,j in combinations(range(N),2):
            for perm in physical.dihedral():m.mismatch(t,z[i],z[j][perm])
    used=[]
    for w in witnesses:
        i,j=w["target"],w["source"]
        M=np.asarray(w["matrix"]);offset=np.asarray(w["offset"])
        try:
            P,Q=physical.witness_grid(np.concatenate([p.points for k in (i,j) for p in charts[k].paths]),M,offset)
        except ValueError as exc:
            used.append({**w,"unavailable":str(exc)});continue
        r=1.65 if w["kind"]=="full_region" else .95
        u=m.union(x[i],cover(charts[i],P,r));v0=m.union(x[j],cover(charts[j],Q,r))
        m.mismatch(t,u,v0);used.append({**w,"samples":len(P)})
    A=m.matrix();objective=np.zeros(len(m.lo));objective[t]=-1.
    res=milp(objective,integrality=np.asarray(m.integer),bounds=Bounds(m.lo,m.hi),
             constraints=LinearConstraint(A,m.rl,m.ru),
             options={"time_limit":float(seconds),"mip_rel_gap":.10})
    info={"status":int(res.status),"message":str(res.message),"variables":len(m.lo),
          "integer_variables":int(sum(m.integer)),"constraints":len(m.rl),"witnesses":used}
    for key in ("mip_node_count","mip_dual_bound","mip_gap","fun"):
        value=getattr(res,key,None)
        info[key]=float(value) if value is not None and np.isfinite(value) else None
    if res.x is None:return None,info
    y=np.asarray(res.x);z=A@y;integer=np.asarray(m.integer,bool)
    err=max(float(np.max(np.asarray(m.lo)-y)),float(np.max(y-np.asarray(m.hi))),
            float(np.max(np.asarray(m.rl)-z)),float(np.max(z-np.asarray(m.ru))),
            float(np.max(abs(y[integer]-np.rint(y[integer])))))
    info["incumbent_max_violation"]=err
    if not np.isfinite(y).all() or err>1e-5:return None,{**info,"reason":"invalid_incumbent"}
    bits=[np.rint(y[q]).astype(int) for q in x]
    info.update(normalized_minimum_mismatch=float(y[t]),bits=[q.tolist() for q in bits])
    return bits,info

def graph(ch,bits):
    nodes=[];edges=[];handles=[];lookup={}
    def node(p):
        key=tuple(np.round(p,8))
        if key not in lookup:
            lookup[key]=len(nodes);nodes.append([*p,R])
        return lookup[key]
    for path0,bit in zip(ch.paths,bits):
        if not bit:continue
        for p in path0.controls:
            i,j=node(p[0]),node(p[-1])
            if i==j:raise ValueError("degenerate cubic")
            edges.append((i,j));handles.append(a.as_handle(p))
    return a.Graph(np.asarray(nodes,float).reshape(-1,3),tuple(edges),
                   np.asarray(handles,float).reshape(-1,2,2))

def structural_paths(g):
    # Exact graph incidence, ordered cubic paths, and coherent physical
    # length. Degree-two numerical knots do not create new terminals.
    adj=[[] for _ in g.nodes]
    curves=list(a.curves(g))
    for e,(i,j) in enumerate(g.edges):
        adj[i].append((e,j));adj[j].append((e,i))
    seen=set();out=[]
    def visit(i,e,j):
        start=i;pieces=[]
        while e not in seen:
            seen.add(e)
            p=curves[e][0]
            if g.edges[e][0]!=i:p=p[::-1]
            pieces.append(p)
            if len(adj[j])!=2:break
            i=j
            e,j=next((k,w) for k,w in adj[i] if k!=e)
        # For a closed cycle, traversal stops at its first already used edge.
        last=pieces[-1][-1]
        end=int(np.argmin(np.linalg.norm(g.nodes[:,:2]-last,axis=1)))
        return path((start,end),pieces,"coherent")
    for i,row in enumerate(adj):
        if len(row)!=2:
            for e,j in row:
                if e not in seen:out.append(visit(i,e,j))
    for e,(i,j) in enumerate(g.edges):
        if e not in seen:out.append(visit(i,e,j))
    return tuple(out)

def branch_lengths(g):
    return [p.length for p in structural_paths(g)]

def exposure_rows(g):
    ch=Chart(g.nodes[:,:2],structural_paths(g))
    out=[]
    for e,p in enumerate(ch.paths):
        conflicts=witness_conflicts(ch,e)
        out.append({"length":p.length,"exposed_samples":sum(not q for q in conflicts),
                    "sample_count":len(conflicts)})
    return out

def export(b,gs,edits,label):
    ds=[];errors=[];paths=[]
    for i,(g,q) in enumerate(zip(gs,edits)):
        state=ic.empty()[0].copy();state[2*D:3*D]=q
        region,record=ic.make_region(b,state,g)
        paths.append(v.path(region))
        try:d=a.describe(g,allow_disconnected=True,region_override=region)
        except (ValueError,v.engine.InvalidGeometry,S.errors.GEOSException) as exc:
            d={"ink":v.raster(paths[-1],112) if paths[-1] else np.zeros((112,112)),"stages":[]}
            errors.append([i,str(exc)])
        ds.append(d)
    data={"label":label,"graphs":[g.serial() for g in gs],"paths":paths,"errors":errors,
          "structurally_feasible":False}
    if errors:return data,ds,None,None
    rows=a.compare(ds);w=sr.affine_audit([d["region"] for d in ds],a.LABELS)
    data.update(a.summary(ds,rows,w))
    bad=a.geometry_failures(ds,LIMITS)
    data["legacy_geometry_failures"]=bad
    data["structural_branch_lengths"]=[branch_lengths(g) for g in gs]
    corrected=[]
    for i,k in bad:
        q=ds[i]["quality"]["generated_axis"]
        if k=="curve_regularity_or_overlap" and q["shortest_edge"]<1.5 and min(data["structural_branch_lengths"][i])>=1.5 and q["minimum_relative_speed"]>=.12 and q["max_sample_turn"]<=.60 and q["coverage"]>=.70:
            continue
        corrected.append([i,k])
    data["coherent_path_exposure"]=[exposure_rows(g) for g in gs]
    for i,records in enumerate(data["coherent_path_exposure"]):
        if any(not r["exposed_samples"] for r in records):corrected.append([i,"coherent_path_exposure"])
    data["geometry_failures"]=corrected
    data["structurally_feasible"]=bool(data["structurally_feasible"] and not bad and not corrected)
    data["curvature"]=[ic.curvature(g) for g in gs]
    data["axis_survival"]=physical.survival(gs,ds)
    return data,ds,rows,w

def witnesses(ds,rows,w):
    out=[]
    for row in w["pairs"]:
        i,j=map(int,row["pair"])
        for target,source,key in ((j,i,"a_to_b"),(i,j,"b_to_a")):
            z=row["witnesses"][key]
            out.append({"target":target,"source":source,"matrix":z["matrix"],
                        "offset":z["offset"],"kind":"full_region"})
    for q in rows:
        M,t=ic.skeleton_witness(ds,q)
        out.append({"target":q["target"],"source":q["source"],"matrix":M.tolist(),
                    "offset":t.tolist(),"kind":q["channel"]})
    return out

def decision(old,new,rows,nr,w,nw):
    if nr is None:return False,"missing_extraction"
    if any(q["similarity"]<=sr.LIMIT<z["similarity"] for q,z in zip(rows,nr)):
        return False,"new_skeleton_violation"
    if any(not q["exact_control_tolerance_flag"] and z["exact_control_tolerance_flag"]
           for q,z in zip(w["pairs"],nw["pairs"])):
        return False,"new_exact_affine_duplicate"
    if min(q["residual"] for q in nw["pairs"])<min(q["residual"] for q in w["pairs"])-1e-8:
        return False,"worst_affine_regression"
    # Keep all historical geometry failures independently visible. Only
    # the separate coherent-path restoration diagnostic is subdivision invariant.
    before={tuple(q) for q in old["geometry_failures"]}
    after={tuple(q) for q in new["geometry_failures"]}
    if after-before:return False,"new_physical_failure"
    if after<before and a.rank(nr)[0]<=a.rank(rows)[0]+1e-8:
        return True,"geometry_restoration_progress"
    if not after and a.rank(nr)<a.rank(rows):return True,"structural_progress"
    return False,"no_exact_progress"

def main(out):
    out=Path(out);out.mkdir(parents=True,exist_ok=True)
    b=ic.Basis();fields,s=potentials(b,empty())
    charts=[chart(b,q) for q in fields]
    blank=[np.zeros(len(q.paths),int) for q in charts]
    result={"status":"COHESIVE_CURVE_CONTROLS_ONLY","source_commit":os.environ.get("GITHUB_SHA"),
            "alphabet_generated":False,"formal_synthesis_authorized":False,"historical_seed_used":False,
            "protected_outcomes_read":False,"birth":{"empty_identities":N,"layers":LAYERS,
            "joint_birth_transactions":1,"potentials":fields.tolist(),"singular_values":s,
            "latent_paths":[len(q.paths) for q in charts],
            "latent_components":[len(components(len(q.nodes),q.paths)) for q in charts],
            "support_kinds":[[p.kind for p in q.paths] for q in charts]},
            "limits":LIMITS,"trace":[],"accepted_transactions":0}
    bits,info=solve(charts,blank,seconds=120)
    result["birth"]["solver"]=info
    print("birth",info.get("status"),info.get("normalized_minimum_mismatch"),flush=True)
    if bits is None:
        result["final"]=None
        (out/"summary.json").write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")
        return
    gs=tuple(graph(ch,q) for ch,q in zip(charts,bits))
    edits=np.zeros((N,D))
    data,ds,rows,w=export(b,gs,edits,"Cohesive curve birth")
    states=[("Cohesive curve birth",gs,ds)]
    result["initial"]=data
    a.charts(states,out)
    (out/"partial.json").write_text(json.dumps(result,allow_nan=False)+"\n")
    if rows is not None:
        ww=witnesses(ds,rows,w)
        bb,info=solve(charts,blank,ww,seconds=160)
        rec={"kind":"joint_support_exchange","proposal":info}
        if bb is not None and any(not np.array_equal(x,y) for x,y in zip(bits,bb)):
            gg=tuple(graph(ch,q) for ch,q in zip(charts,bb))
            dd,ss,nr,nw=export(b,gg,edits,"Witness exchange")
            states.append(("Witness exchange",gg,ss))
            ok,why=decision(data,dd,rows,nr,w,nw)
            rec.update(result=dd,decision=why)
            if ok:gs,data,ds,rows,w=gg,dd,ss,nr,nw;result["accepted_transactions"]+=1
        else:rec["decision"]="no_distinct_feasible_incumbent"
        result["trace"].append(rec)
        print(rec["kind"],rec["decision"],flush=True)
        a.charts(states,out)
        (out/"partial.json").write_text(json.dumps(result,allow_nan=False)+"\n")
        try:
            bounded=tuple(a.fit_parameter_chart(g) for g in gs)
            if any(q.serial()!=z.serial() for q,z in zip(gs,bounded)):
                dd,ss,nr,nw=export(b,bounded,edits,"Exact subdivision")
                states.append(("Exact subdivision",bounded,ss))
                result["subdivision_audit"]=dd
                if nr is None:raise ValueError("bounded chart extraction")
            else:ss,nr=ds,rows
            trial,proposal=a.smooth_proposal(bounded,ss,nr,LIMITS,.25)
        except (ValueError,RuntimeError) as exc:
            trial=None;proposal={"reason":"solver_error","detail":str(exc)}
        rec={"kind":"free_cubic_refinement","proposal":proposal}
        if trial is not None:
            dd,ss,nr,nw=export(b,trial,edits,"Free cubic trial")
            states.append(("Free cubic trial",trial,ss))
            ok,why=decision(data,dd,rows,nr,w,nw)
            rec.update(result=dd,decision=why)
            if ok:data=dd;result["accepted_transactions"]+=1
        else:rec["decision"]="unavailable"
        result["trace"].append(rec)
        print(rec["kind"],rec["decision"],flush=True)
    result["final"]=data
    result["limitations"]=[
        "Finite latent support discretization of two continuous fields per identity; not unrestricted adaptive field refinement.",
        "Joint gate exchange changes topology; actual cubic controls can move freely after birth.",
        "Connected-body constraint is a small control, not a universal topology quota.",
        "Sampled ink/axis masks and normalized mismatch are constructive surrogates; exact legacy skeleton and full-region witnesses decide progress.",
        "Coherent-path length diagnostic retains original raw subdivision-dependent flags; no modification of formal thresholds.",
        "Independent signed-region field retained; no signed region optimization in this bounded run.",
        "No recognition, width, mapping, formal qualification or human-performance claim."
    ]
    a.charts(states,out)
    (out/"summary.json").write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")
    (out/"partial.json").unlink()

if __name__=="__main__":
    main(sys.argv[1])
