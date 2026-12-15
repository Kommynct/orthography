"""Phase234: finite-domain joint feasibility and bounded restoration.

All factors reduce actual measured local geometry and pair responses.
No synthetic similarity, independent admission or fixed shape family.
"""
from contextlib import contextmanager
from itertools import combinations
import math

import numpy as np

import feedback_restoration as f
import portfolio_exchange as e
import whole_path_restoration as w
import conflict_path_restoration as x

q=w.q
t=w.t
r=w.r
m=w.m
BEAM=512
LEAVES=32
NODE_CAP=200000
SOLUTION_CAP=32
D=25
SUM=(1,3,5,6,8,9,11,13)
HARD={"physical":(0,1),"topology":(2,3),"phase":(4,5),
      "axis":(6,7,8),"legacy":(6,9),"nominal":(10,11)}

@contextmanager
def inventory_size(n):
    if n<2:raise ValueError("inventory needs at least two identities")
    a=q.a
    old=q.N,q.PAIRS,q.LABELS,a.N,a.LABELS
    q.N=n;q.PAIRS=tuple(combinations(range(n),2));q.LABELS=tuple(map(str,range(n)))
    a.N=n;a.LABELS=q.LABELS
    try:yield
    finally:q.N,q.PAIRS,q.LABELS,a.N,a.LABELS=old

def combine(a,b):
    z=np.maximum(a,b)
    z[...,SUM]=a[...,SUM]+b[...,SUM]
    return z

def unary(record):
    b=m.rank([], [record])
    top=record["phase_topology"]["mismatches"]
    persistence=record["phase_persistence"].values()
    z=np.zeros(D)
    z[:4]=b[0],b[1],top,top
    z[6]=b[4];z[9]=b[7]
    z[14:16]=max(x["worst_rms"] for x in persistence),max(x["worst_distance"] for x in persistence)
    z[16:25]=b[8:17]
    return z

def pair(nominal,robust):
    visible=q.visible_rank(nominal)
    axis=q.rank_values([z["similarity"] for z in nominal if z["channel"]=="axis"])
    phase=r.phase_rank(robust)
    z=np.zeros(D)
    z[4:6]=phase[:2];z[7:9]=axis[:2];z[10:12]=visible[:2]
    z[12:14]=phase[3],phase[2]
    return z

def profile(z):
    return {"physical":(int(z[0]),int(z[1])),"topology":(int(z[2]),int(z[3])),
            "phase":(float(z[4]),int(z[5])),
            "axis":(int(z[6]),float(z[7]),int(z[8])),
            "legacy":(int(z[6]),int(z[9])),
            "nominal":(float(z[10]),int(z[11])),
            "phase_worst":float(z[12]),"phase_excess":float(z[13]),
            "persistence":tuple(z[14:16]),"cohesion":(int(z[16]),float(z[17])),
            "coherence":tuple(z[18:24]),"center":(float(z[24]),)}

def indices(mask):
    while mask:
        bit=mask&-mask
        yield bit.bit_length()-1
        mask^=bit

def bits(values):
    return sum(1<<int(j) for j in np.flatnonzero(values))

class Factors:
    def __init__(self,local,edges):
        self.local=local;self.edges=edges;self.n=len(local)
        self.pairs=tuple(combinations(range(self.n),2))
        self.sizes=[len(z) for z in local]
        if not all(self.sizes) or set(edges)!=set(self.pairs):raise ValueError("incomplete factors")
        self.support={}
        for (i,j),v in edges.items():
            if v.shape!=(self.sizes[i],self.sizes[j],D):raise ValueError("pair factor shape")
            ok=np.all(v[...,:12]==0,axis=-1)
            self.support[i,j]=[bits(row) for row in ok]
            self.support[j,i]=[bits(row) for row in ok.T]
        self.domains=[bits(np.all(v[:,:12]==0,axis=-1)) for v in local]
        self.minimum={k:z.min(axis=(0,1)) for k,z in edges.items()}
        self.conditioned={}
        for (i,j),z in edges.items():
            self.conditioned[i,j]=z.min(axis=1)
            self.conditioned[j,i]=z.min(axis=0)
        self.local_min=[z.min(axis=0) for z in local]

    @classmethod
    def measured(cls,options,nominal,robust):
        local=[np.stack([unary(z["record"]) for z in block]) for block in options]
        edges={}
        for i,j in combinations(range(len(options)),2):
            values=np.empty((len(options[i]),len(options[j]),D))
            for u in range(len(options[i])):
                for v in range(len(options[j])):
                    key=i,j,u,v
                    if len(robust[key])!=len(q.VISIBLE) or len(nominal[key])<len(q.VISIBLE):
                        raise ValueError("incomplete measured responses")
                    values[u,v]=pair(nominal[key],robust[key])
            edges[i,j]=values
        return cls(local,edges)

    def value(self,choice):
        z=np.zeros(D)
        for i,u in enumerate(choice):z=combine(z,self.local[i][u])
        for i,j in self.pairs:z=combine(z,self.edges[i,j][choice[i],choice[j]])
        return z

    def feasible(self,node_cap=NODE_CAP,solution_cap=SOLUTION_CAP):
        # Exact over finite measured domains unless a declared cap stops it.
        solutions=[];nodes=0;reason=None
        chosen=[-1]*self.n
        def visit(domains,remaining):
            nonlocal nodes,reason
            if nodes>=node_cap:reason="node_cap";return
            nodes+=1
            if not remaining:
                solutions.append(tuple(chosen))
                if len(solutions)>=solution_cap:reason="solution_cap"
                return
            if any(not domains[j] for j in remaining):return
            i=min(remaining,key=lambda j:(domains[j].bit_count(),j))
            tail=tuple(j for j in remaining if j!=i)
            values=[]
            for u in indices(domains[i]):
                narrowed=[domains[j]&self.support[i,j][u] for j in tail]
                if all(narrowed):
                    values.append((-sum(z.bit_count() for z in narrowed),u,narrowed))
            for _,u,narrowed in sorted(values):
                chosen[i]=u;next_domains=domains.copy()
                for j,mask in zip(tail,narrowed):next_domains[j]=mask
                visit(next_domains,tail)
                chosen[i]=-1
                if reason is not None:return
        visit(self.domains.copy(),tuple(range(self.n)))
        return solutions,{"nodes":nodes,"solutions_found":len(solutions),
                          "exhaustive":reason is None,"stop":reason,
                          "unary_domains":[z.bit_count() for z in self.domains],
                          "node_cap":node_cap,"solution_cap":solution_cap}

    def lower(self,values,choices,assigned,future):
        # Independent componentwise minima are optimistic bounds, not
        # predictions that all independently minimized factors are attainable.
        z=values.copy()
        for j in future:z=combine(z,self.local_min[j])
        for i,j in combinations(future,2):
            z=combine(z,self.minimum[min(i,j),max(i,j)])
        for i in assigned:
            for j in future:z=combine(z,self.conditioned[i,j][choices[:,i]])
        return z

    def beam(self,focus,parent,width=BEAM,leaves=LEAVES):
        order=sorted(range(self.n),key=lambda j:(self.domains[j].bit_count(),self.sizes[j],j))
        choices=np.full((1,self.n),-1,dtype=int)
        values=np.zeros((1,D));expanded_count=0;kept=[]
        protected=sorted({i for name,columns in HARD.items()
                          if parent is not None and t.zero(parent[name]) for i in columns})
        for stage,j in enumerate(order):
            prior=order[:stage];assigned=order[:stage+1];future=order[stage+1:]
            n=self.sizes[j]
            candidates=np.repeat(choices,n,axis=0)
            u=np.tile(np.arange(n),len(choices));candidates[:,j]=u
            z=combine(np.repeat(values,n,axis=0),self.local[j][u])
            for i in prior:
                edge=self.edges[min(i,j),max(i,j)]
                factor=edge[candidates[:,i],u] if i<j else edge[u,candidates[:,i]]
                z=combine(z,factor)
            expanded_count+=len(z)
            lower=self.lower(z,candidates,assigned,future)
            if protected:
                valid=np.all(lower[:,protected]==0,axis=1)
                z=z[valid];lower=lower[valid];candidates=candidates[valid]
            if not len(z):
                return [],{"focus":focus,"expanded":expanded_count,"kept":kept+[0],"leaves":0}
            ix=ranking(lower,focus)[:width]
            choices=candidates[ix];values=z[ix];kept.append(len(ix))
        out=[tuple(map(int,x)) for x in choices[:leaves]]
        return out,{"focus":focus,"expanded":expanded_count,"kept":kept,"leaves":len(out)}

def ranking(z,focus):
    failed=sum(np.any(z[:,cols]>0,axis=1).astype(int) for name,cols in HARD.items() if name!="nominal")
    phase=[z[:,4],z[:,5]];count=phase[::-1];axis=[z[:,6],z[:,7],z[:,8]]
    legacy=[z[:,6],z[:,9]]
    if focus=="balanced":front=[failed,*phase,*axis,*legacy]
    elif focus=="count":front=[failed,*count,*axis,*legacy]
    elif focus=="phase":front=[*phase,*count,*axis,*legacy,failed]
    elif focus=="repair":front=[z[:,6],*legacy,*axis,*phase,failed]
    else:raise ValueError("unknown restoration focus")
    keys=[failed!=0,*[z[:,i] for i in range(4)],*front,z[:,10],z[:,11],
          z[:,12],z[:,13],*[z[:,i] for i in range(14,D)]]
    return np.lexsort(tuple(reversed(keys)))

def shortlist(options,nominal,robust,parent):
    table=Factors.measured(options,nominal,robust)
    solutions,exact=table.feasible()
    candidates=set(solutions)
    beam=[]
    for focus in e.FOCI:
        choices,stats=table.beam(focus,parent)
        candidates.update(choices);beam.append(stats)
    if parent is not None:candidates.add((0,)*q.N)
    evaluated=len(candidates)
    pool=[];eligible_exchange=0;feasible_count=0
    for choice in sorted(candidates):
        if parent is not None and not any(choice):continue
        rr=q.group_rows(nominal,choice);pr=q.group_rows(robust,choice)
        records=[options[i][j]["record"] for i,j in enumerate(choice)]
        p=w.profile(rr,pr,records);reduced=profile(table.value(choice))
        if not np.allclose(e.coordinates(p),e.coordinates(reduced),atol=1e-9,rtol=0):
            raise ValueError("complete measured factor parity")
        if not t.protected(parent,p) or (parent is not None and e.dominates(parent,p)):continue
        eligible_exchange+=parent is not None and any(
            j!=0 and z["operation"]=="portfolio_exchange" for j,z in zip(choice,records))
        feasible_count+=t.failures(p)==0
        pool.append({"choice":choice,"profile":p,"conflict_support":x.support_signature(rr,pr,p)})
    selected=[];used=set();supports=set()
    for focus in e.FOCI:
        ranked=sorted(pool,key=lambda z:(e.order(z["profile"],focus),z["choice"]))
        if not ranked:continue
        priority=[ranked[0]]+[z for z in ranked if z["conflict_support"] not in supports]+ranked
        for z in priority:
            if z["choice"] in used:continue
            selected.append({**z,"focus":focus});used.add(z["choice"]);supports.add(z["conflict_support"])
            break
    return selected,{"joint_combinations":math.prod(table.sizes),
                     "cartesian_enumerated":False,"complete_candidates_measured":evaluated,
                     "exact_feasibility":exact,"beam":beam,
                     "eligible_combinations":len(pool),"eligible_exchange_combinations":eligible_exchange,
                     "simultaneously_feasible_before_affine":feasible_count,
                     "distinct_hard_profiles":len({w.signature(z["profile"]) for z in pool}),
                     "distinct_conflict_supports":len({z["conflict_support"] for z in pool})}

def sources(options,nominal,robust,parent):
    selected,stats=shortlist(options,nominal,robust,parent)
    if not selected:
        choice=(0,)*q.N
        rows=q.group_rows(nominal,choice);pr=q.group_rows(robust,choice)
        selected=[{"choice":choice,"focus":"incumbent",
                   "profile":w.profile(rows,pr,[z[0]["record"] for z in options])}]
    by={z["focus"]:z for z in selected}
    return [(op,by.get(focus,selected[0])) for op,focus in zip(f.OPS,f.FOCUS)],stats
