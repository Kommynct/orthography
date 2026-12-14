"""Phase215: joint binary support allocation with physical ink/clearance guards.

The chart is a numerical discretization of possible paths, never a glyph bank.
All identity edge vectors begin zero; one coupled MILP activates them together.
Exact exported geometry, not the sampled union objective, decides progress.
"""
from itertools import combinations
import json
import math
import os
from pathlib import Path
import sys

import numpy as np
from scipy.optimize import milp, Bounds, LinearConstraint
from scipy.sparse import coo_matrix

import joint_axis_restoration as a
import structural_restoration as sr
import structural_support_constructor as support
import affine_region_exchange as affine

N=a.N
K=7
EDGES=np.array(list(combinations(range(K),2)))
E=len(EDGES)
R=1.1
CLEAR=2*R+.60
SIDE=12
PITCH=24/SIDE
MAX_WITNESS_SAMPLES=1600
LIMITS=support.LIMITS

def sites():
    # Deterministic free numerical chart, independent of any glyph geometry.
    i=np.arange(K,dtype=float)
    angle=i*math.pi*(3-math.sqrt(5))
    return 12+7.6*np.sqrt((i+.5)/K)[:,None]*np.stack((np.cos(angle),np.sin(angle)),axis=1)

def grid(n):
    z=(np.arange(n)+.5)*24/n
    x,y=np.meshgrid(z,z)
    return np.stack((x,y),axis=-1).reshape(-1,2)

def segment_dist(points,xy):
    u=xy[EDGES[:,0]]
    d=xy[EDGES[:,1]]-u
    q=np.asarray(points)[:,None,:]-u[None,:,:]
    t=np.clip(np.einsum("ped,ed->pe",q,d)/np.sum(d*d,axis=1),0,1)
    return np.linalg.norm(q-t[...,None]*d,axis=2)

def mask(points,xy,radius):
    return segment_dist(points,xy)<=radius

def render_bits(bits,coverage):
    return (coverage@np.asarray(bits,dtype=int))>0

class Model:
    def __init__(self):
        self.lo=[];self.hi=[];self.integer=[];self.ri=[];self.ci=[];self.data=[]
        self.rl=[];self.ru=[]
    def var(self,lo=0.,hi=1.,integer=False):
        i=len(self.lo)
        self.lo.append(lo);self.hi.append(hi);self.integer.append(int(integer))
        return i
    def row(self,terms,lo=-np.inf,hi=np.inf):
        k=len(self.rl)
        for j,v in terms:
            if j>=0 and v:
                self.ri.append(k);self.ci.append(j);self.data.append(float(v))
        self.rl.append(lo);self.ru.append(hi)
    def matrix(self):
        return coo_matrix((self.data,(self.ri,self.ci)),shape=(len(self.rl),len(self.lo))).tocsc()
    def union(self,x,cover):
        z=np.full(len(cover),-1,dtype=int)
        for i,edges in enumerate(cover):
            active=x[edges]
            if not len(active):continue
            if len(active)==1:
                z[i]=active[0];continue
            q=self.var();z[i]=q
            for e in active:self.row([(q,1),(e,-1)],lo=0.)
            self.row([(q,1)]+[(e,-1) for e in active],hi=0.)
        return z
    def difference(self,t,u,v,weight=1.):
        # Exact sampled union symmetric difference: overlap epigraph is
        # tight at a maximizer, with binary edge variables and forced ORs.
        terms=[(t,-1)]
        for x,y in zip(u,v):
            if x==y:continue
            if x>=0:terms.append((x,weight))
            if y>=0:terms.append((y,weight))
            if x>=0 and y>=0:
                z=self.var()
                self.row([(z,1),(x,-1),(y,-1)],lo=-1.)
                terms.append((z,-2*weight))
        self.row(terms,lo=0.)

def physical_constraints(m,x,xy):
    u,z=xy[EDGES[:,0]],xy[EDGES[:,1]]
    lengths=np.linalg.norm(z-u,axis=1)
    # No hidden continuous fractional edges: every path either exists or not.
    # Require broad visible extent without prescribing any shape family.
    used=[]
    roots=[]
    source=[]
    for i in range(K):
        e=x[np.any(EDGES==i,axis=1)]
        y=m.var();used.append(y)
        for q in e:m.row([(y,1),(q,-1)],lo=0.)
        m.row([(y,1)]+[(q,-1) for q in e],hi=0.)
        root=m.var(integer=True);roots.append(root)
        m.row([(root,1),(y,-1)],hi=0.)
        f=m.var(hi=K);source.append(f)
        m.row([(f,1),(root,-K)],hi=0.)
    m.row([(q,1) for q in roots],lo=1.,hi=1.)
    flows={}
    for k,(i,j) in enumerate(EDGES):
        for u0,v0 in ((i,j),(j,i)):
            f=m.var(hi=K);flows[u0,v0]=f
            m.row([(f,1),(x[k],-K)],hi=0.)
    for i in range(K):
        terms=[(source[i],1),(used[i],-1)]
        for j in range(K):
            if i!=j:terms.extend(((flows[j,i],1),(flows[i,j],-1)))
        m.row(terms,lo=0.,hi=0.)
    span=[]
    for i,j in EDGES:
        if np.max(abs(xy[i]-xy[j]))>=7.1:
            q=m.var();span.append(q)
            m.row([(q,1),(used[i],-1)],hi=0.)
            m.row([(q,1),(used[j],-1)],hi=0.)
    m.row([(q,1) for q in span],lo=1.)
    m.row(list(zip(x,lengths)),lo=8.,hi=34.)
    # Arc-weighted physical radial concentration on actual active paths.
    tt=(np.arange(17)+.5)/17
    pos=(u[:,None,:]*(1-tt[None,:,None])+z[:,None,:]*tt[None,:,None])
    radial=np.linalg.norm(sr.radial_coordinates(pos,a.ADV),axis=2)
    cost=np.maximum(radial-.55,0.)**2
    m.row(list(zip(x,lengths*(cost.mean(1)-LIMITS["generated_peripheral"][0]))),hi=0.)
    # Each active path needs at least one exposed interior witness separated
    # from other selected axes. Crossings and junctions remain possible.
    tt=np.array([.25,.5,.75])
    points=u[:,None,:]*(1-tt[None,:,None])+z[:,None,:]*tt[None,:,None]
    distances=segment_dist(points.reshape(-1,2),xy).reshape(E,len(tt),E)
    for e in range(E):
        if lengths[e]<1.5:
            m.row([(x[e],1)],hi=0.);continue
        exposed=[]
        for d in distances[e]:
            q=m.var();exposed.append(q)
            m.row([(q,1),(x[e],-1)],hi=0.)
            for j in np.flatnonzero(d<CLEAR):
                if j!=e:m.row([(q,1),(x[j],1)],hi=1.)
        m.row([(q,1) for q in exposed]+[(x[e],-1)],lo=0.)
    # Actual finite-radius sampled ink union, not sum of ideal stroke areas.
    points=grid(24)
    ink=m.union(x,mask(points,xy,R))
    radial=np.linalg.norm(sr.radial_coordinates(points,a.ADV),axis=1)
    cost=np.maximum(radial-.55,0.)**2
    m.row([(q,1) for q in ink],lo=12.,hi=75.)
    m.row([(q,z) for q,z in zip(ink,cost-LIMITS["peripheral"])],hi=0.)
    m.row([(q,1) for q in ink]+list(zip(x,-.70*2*R*lengths)),lo=0.)
    # Conservative sampled centroid box; exact recentered geometry checked later.
    center=sr.radial_coordinates(points,a.ADV)
    for k in range(2):
        for sign in (-1.,1.):
            m.row([(q,z) for q,z in zip(ink,sign*center[:,k]-math.sqrt(.06))],hi=0.)
    return lengths

def dihedral():
    z=np.arange(SIDE*SIDE).reshape(SIDE,SIDE)
    return [np.rot90(z[:,::-1] if flip else z,k).ravel()
            for flip in (False,True) for k in range(4)]

def graph(xy,bits):
    edges=EDGES[np.asarray(bits,dtype=bool)]
    if not len(edges):
        raise ValueError("empty support incumbent")
    used=np.unique(edges)
    lookup={int(j):i for i,j in enumerate(used)}
    g=a.Graph(np.column_stack((xy[used],np.full(len(used),R))),
              tuple((lookup[int(i)],lookup[int(j)]) for i,j in edges),
              np.zeros((len(edges),2,2)))
    q=a.recenter(g)
    return q,q.nodes[0,:2]-g.nodes[0,:2]

def witness_grid(xy,M,t):
    # Sample the entire union support bounding box; no cropped-source loophole.
    radius=R+.55
    corners=np.array([[x,y] for x in (xy[:,0].min()-radius,xy[:,0].max()+radius)
                       for y in (xy[:,1].min()-radius,xy[:,1].max()+radius)])
    z=np.concatenate((corners,corners@M.T+t))
    lo=np.floor(z.min(0)/PITCH)*PITCH
    hi=np.ceil(z.max(0)/PITCH)*PITCH
    shape=np.maximum(1,np.rint((hi-lo)/PITCH).astype(int))
    if np.prod(shape)>MAX_WITNESS_SAMPLES:
        raise ValueError("witness grid exceeds frozen budget")
    xx,yy=np.meshgrid(lo[0]+(np.arange(shape[0])+.5)*PITCH,
                      lo[1]+(np.arange(shape[1])+.5)*PITCH)
    points=np.stack((xx,yy),axis=-1).reshape(-1,2)
    return points,(points-t)@np.linalg.inv(M).T

def actual_witnesses(desc,rows,w,shifts):
    out=[]
    def add(i,j,M,t,kind):
        t=np.asarray(t)+M@shifts[j]-shifts[i]
        out.append({"target":i,"source":j,"matrix":M.tolist(),"offset":t.tolist(),"kind":kind})
    for row in w["pairs"]:
        i,j=map(int,row["pair"])
        for target,source,key in ((j,i,"a_to_b"),(i,j,"b_to_a")):
            z=row["witnesses"][key]
            add(target,source,np.asarray(z["matrix"]),np.asarray(z["offset"]),"full_region")
    # Worst actual skeleton witness per pair guides construction. All 42
    # exact rows remain mandatory in evaluation.
    for i,j in combinations(range(N),2):
        q=max((q for q in rows if q["pair"]==[i,j]),key=lambda q:q["similarity"])
        target,source=q["target"],q["source"]
        name=q["channel"]
        M=a.MATRICES[q["transform"]]
        P=desc[target]["points"][name];Q=desc[source]["points"][name]
        pp,sp=desc[target]["physical"][name];qq,sq=desc[source]["physical"][name]
        rp=np.linalg.norm(P-P.mean(0),axis=1).max()
        rq=np.linalg.norm((Q-Q.mean(0))@M.T,axis=1).max()
        M=np.diag(1/sp)@M@np.diag(sq)*(rp/rq)
        t=pp.mean(0)-M@qq.mean(0)
        add(target,source,M,t,name)
    return out

def solve(xy,witnesses=(),seconds=100,empty=None):
    if empty is not None and (empty.shape!=(N,E) or np.any(empty)):
        raise ValueError("collective birth requires exact empty geometry")
    m=Model()
    x=np.array([[m.var(integer=True) for _ in range(E)] for _ in range(N)])
    lengths=None
    for q in x:lengths=physical_constraints(m,q,xy)
    # Anonymous label symmetry only: any group can be relabeled in this order.
    for i in range(N-1):
        m.row(list(zip(x[i],lengths))+list(zip(x[i+1],-lengths)),hi=0.)
    t=m.var(hi=SIDE*SIDE*2)
    cover=mask(grid(SIDE),xy,R+.55)
    broad=[m.union(q,cover) for q in x]
    for i,j in combinations(range(N),2):
        for perm in dihedral():
            m.difference(t,broad[i],broad[j][perm])
    used=[]
    for q in witnesses:
        M=np.asarray(q["matrix"]);offset=np.asarray(q["offset"])
        try:P,Q=witness_grid(xy,M,offset)
        except ValueError as exc:
            used.append({**q,"unavailable":str(exc)});continue
        u=m.union(x[q["target"]],mask(P,xy,R+.55))
        v=m.union(x[q["source"]],mask(Q,xy,R+.55))
        # Same physical sample pitch and objective units for every witness.
        m.difference(t,u,v)
        used.append({**q,"samples":len(P)})
    A=m.matrix()
    objective=np.zeros(len(m.lo));objective[t]=-1.
    res=milp(objective,integrality=np.asarray(m.integer),
             bounds=Bounds(m.lo,m.hi),
             constraints=LinearConstraint(A,m.rl,m.ru),
             options={"time_limit":float(seconds),"mip_rel_gap":.10})
    info={"status":int(res.status),"message":str(res.message),"variables":len(m.lo),
          "integer_variables":int(sum(m.integer)),"constraints":len(m.rl),
          "exchange_witnesses":used}
    for key in ("mip_node_count","mip_dual_bound","mip_gap","fun"):
        value=getattr(res,key,None)
        info[key]=float(value) if value is not None and np.isfinite(value) else None
    if res.x is None:return None,info
    y=np.asarray(res.x)
    if not np.isfinite(y).all():raise ValueError("nonfinite MILP incumbent")
    integer=np.asarray(m.integer,dtype=bool)
    z=A@y
    error=max(float(np.max(np.asarray(m.lo)-y)),float(np.max(y-np.asarray(m.hi))),
              float(np.max(np.asarray(m.rl)-z)),float(np.max(z-np.asarray(m.ru))),
              float(np.max(abs(y[integer]-np.rint(y[integer])))))
    info["incumbent_max_violation"]=error
    if error>1e-5:
        info["reason"]="invalid_incumbent";return None,info
    bits=np.rint(y[x]).astype(int)
    info["sampled_minimum_mismatch"]=float(y[t])
    info["bits"]=bits.tolist()
    info["physical_lengths"]=(bits@lengths).tolist()
    return bits,info

def survival(gs,desc):
    # Quantify actual generated-to-visible path loss independently of scores.
    result=[]
    from scipy.spatial import cKDTree
    for g,d in zip(gs,desc):
        if not d.get("stages"):
            result.append(None);continue
        points,weights=a.arc_data(g)
        channels={}
        for k,(p,scale) in d["physical"].items():
            if k=="axis":continue
            dist=cKDTree(p).query(points)[0]
            channels[k]={"mean_distance":float(np.average(dist,weights=weights)),
                         "uncovered_arc_fraction":float(np.average(dist>1.5,weights=weights))}
        result.append(channels)
    return result

def export(bits,xy,out,label):
    gs,shift=zip(*(graph(xy,q) for q in bits))
    data,desc,rows,w=support.export(gs,out,label)
    data["axis_survival"]=survival(gs,desc)
    return data,desc,rows,w,gs,np.asarray(shift)

def main(out):
    out=Path(out);out.mkdir(parents=True,exist_ok=True)
    xy=sites()
    blank=np.zeros((N,E),dtype=int)
    result={"status":"PHYSICAL_SUPPORT_CONTROLS_ONLY","source_commit":os.environ.get("GITHUB_SHA"),
            "alphabet_generated":False,"formal_synthesis_authorized":False,"protected_outcomes_read":False,
            "historical_seed_used":False,"birth":{"empty_identities":N,"joint_birth_transactions":1,
            "chart":xy.tolist(),"potential_edges":E},"limits":LIMITS,"trace":[],"accepted_transactions":0}
    bits,info=solve(xy,seconds=100,empty=blank)
    result["birth"]["solver"]=info
    print("birth",info["status"],info.get("sampled_minimum_mismatch"),flush=True)
    if bits is None:
        result["final"]=None
        result["limitation"]="No feasible joint incumbent; no generated geometry."
        (out/"summary.json").write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")
        return
    data,desc,rows,w,gs,shift=export(bits,xy,out,"Physical joint birth")
    states=[("Physical joint birth",gs,desc)]
    result["initial"]=data
    a.charts(states,out)
    (out/"partial.json").write_text(json.dumps(result,allow_nan=False)+"\n")
    if rows is not None:
        ww=actual_witnesses(desc,rows,w,shift)
        trial,proposal=solve(xy,ww,seconds=140)
        rec={"kind":"joint_witness_exchange","proposal":proposal}
        print("exchange",proposal["status"],proposal.get("sampled_minimum_mismatch"),flush=True)
        if trial is not None and not np.array_equal(bits,trial):
            dd,ds,nr,nw,gg,ns=export(trial,xy,out,"Witness exchange")
            states.append(("Witness exchange",gg,ds))
            rec["result"]=dd
            ok,reason=support.eligible(data,dd,rows,nr,w,nw) if nr is not None else (False,"missing_extraction")
            rec["decision"]=reason
            if ok:
                data,desc,rows,w,gs=dd,ds,nr,nw,gg
                result["accepted_transactions"]+=1
        else:rec["decision"]="no_distinct_feasible_incumbent"
        result["trace"].append(rec)
        # A separate continuous trial makes the support coordinates genuinely
        # free after binary birth; exact physical and structural guards decide.
        if not data["geometry_failures"]:
            try:
                trial,proposal=a.smooth_proposal(gs,desc,rows,LIMITS,.20)
            except (ValueError,RuntimeError) as exc:
                trial=None;proposal={"reason":"solver_error","detail":str(exc)}
            rec={"kind":"continuous_refinement","proposal":proposal}
            if trial is not None:
                dd,ds,nr,nw=support.export(trial,out,"Continuous trial")
                dd["axis_survival"]=survival(trial,ds)
                states.append(("Continuous trial",trial,ds))
                ok,reason=support.eligible(data,dd,rows,nr,w,nw) if nr is not None else (False,"missing_extraction")
                rec.update(result=dd,decision=reason)
                if ok:
                    data=dd;result["accepted_transactions"]+=1
            else:rec["decision"]="unavailable"
            result["trace"].append(rec)
    result["final"]=data
    result["limitations"]=[
        "Seven-site fixed birth chart is a bounded numerical resolution, not a complete free-topology solver.",
        "Sampled finite-radius union and exposed-path conditions are constructive approximations, not human recognition.",
        "Only D4 plus one exchange of exact full-region and worst actual skeleton witnesses; full exact all-pair audit independent.",
        "MILP time/gap bounds do not prove global optimum or absence of transform conflicts.",
        "Connected-body probe; free signed boundaries, adaptive vertex creation/merger, radius derivative and richer relational evidence remain open.",
        "No formal qualification, recognition, mapping or width optimization."
    ]
    a.charts(states,out)
    (out/"summary.json").write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")
    (out/"partial.json").unlink()

if __name__=="__main__":
    main(sys.argv[1])
