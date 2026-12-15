"""Whole-path homeomorphism diagnostic for embedded PL metric graphs.

No topology pruning or new skeleton extraction. Match contracted incidence
exactly; within a matched path use proportional arc length, including a fixed
finite set of shifts for free cycles. No geodesic score is used to choose maps.
"""
from dataclasses import dataclass, replace
from collections import defaultdict
import math

import numpy as np
from scipy.optimize import linear_sum_assignment

import structural_metric_graph as metric

NODE_CAP=8192
CYCLE_SHIFTS=32
TOL=1e-8
FIELDS=("continuous_position_max","geodesic_max","geodesic_arc_mean",
        "path_length_max","geodesic_upper_bound")
STATUSES=("matched","topology_mismatch","search_capped")

@dataclass(frozen=True)
class Path:
    vertices:tuple
    edges:np.ndarray
    forward:np.ndarray
    knots:np.ndarray
    points:np.ndarray
    length:float
    free:bool

@dataclass(frozen=True)
class Structure:
    graph:metric.Graph
    nodes:tuple
    kinds:tuple
    incidence:tuple
    paths:tuple
    by_endpoints:dict
    sample_path:np.ndarray
    sample_u:np.ndarray
    isolated_nodes:dict

def decompose(g):
    adj=[[] for _ in g.points]
    isolate={}
    for k,(u,v) in enumerate(g.edges):
        u,v=int(u),int(v)
        if u==v:
            if u in isolate or g.lengths[k]!=0.:raise ValueError("invalid isolate")
            isolate[u]=k;continue
        adj[u].append((v,k));adj[v].append((u,k))
    nodes={i for i,rows in enumerate(adj) if len(rows)!=2}
    kinds={i:0 for i in nodes};visited=set();paths=[]
    edge_path=np.full(len(g.edges),-1,int)
    edge_begin=np.zeros(len(g.edges));edge_end=np.zeros(len(g.edges))
    def trace(start,neighbor,first,free):
        vertices=[start,neighbor];edges=[first];visited.add(first)
        current=neighbor
        while current!=start and current not in nodes:
            choices=[(v,k) for v,k in adj[current] if k not in visited]
            if len(choices)!=1:raise ValueError("incomplete path decomposition")
            v,k=choices[0];vertices.append(v);edges.append(k);visited.add(k);current=v
        length=float(g.lengths[edges].sum())
        if length<=0:raise ValueError("empty path")
        knots=np.r_[0.,np.cumsum(g.lengths[edges])/length];knots[-1]=1.
        forward=np.asarray([int(g.edges[k,0])==u for k,u in zip(edges,vertices[:-1],strict=True)])
        for i,k in enumerate(edges):
            edge_path[k]=len(paths)
            edge_begin[k],edge_end[k]=(knots[i],knots[i+1]) if forward[i] else (knots[i+1],knots[i])
        paths.append(Path(tuple(vertices),np.asarray(edges,int),forward,knots,g.points[vertices],length,free))
    for u in sorted(nodes):
        for v,k in adj[u]:
            if k not in visited:trace(u,v,k,False)
    for u,rows in enumerate(adj):
        for v,k in rows:
            if k in visited:continue
            if len(rows)!=2:raise ValueError("missed real path")
            nodes.add(u);kinds[u]=1;trace(u,v,k,True)
            if paths[-1].vertices[-1]!=u:raise ValueError("open free cycle")
    if len(visited)!=len(g.edges)-len(isolate):raise ValueError("edge coverage")
    nodes=tuple(sorted(nodes));node_ids={u:i for i,u in enumerate(nodes)}
    incidence=np.zeros((len(nodes),len(nodes)),int);by=defaultdict(list)
    for i,path in enumerate(paths):
        u,v=node_ids[path.vertices[0]],node_ids[path.vertices[-1]]
        key=tuple(sorted((u,v)));by[key].append(i)
        incidence[u,v]+=1
        if u!=v:incidence[v,u]+=1
    sample_path=edge_path[g.sample_edges]
    sample_u=edge_begin[g.sample_edges]+g.sample_fractions*(edge_end[g.sample_edges]-edge_begin[g.sample_edges])
    return Structure(g,nodes,tuple(kinds[i] for i in nodes),
        tuple(tuple(map(int,row)) for row in incidence),tuple(paths),dict(by),
        sample_path,sample_u,{node_ids[u]:k for u,k in isolate.items()})

def rotate(s,M):
    g=metric.rotate(s.graph,M)
    return replace(s,graph=g,paths=tuple(replace(p,points=p.points@M.T) for p in s.paths))

def points_at(path,u):
    u=np.asarray(u,float)
    return np.stack([np.interp(u,path.knots,path.points[:,i]) for i in range(2)],axis=-1)

def parameter(sign,shift,free,u):
    v=sign*np.asarray(u)+shift
    return np.mod(v,1.) if free else np.clip(v,0.,1.)

def path_cost(p,q,sign,shifts):
    """Exact continuous max along each specified proportional-arc map.

    Both PL curves are affine in the common parameter between merged knots.
    Norm of their difference is convex there; endpoints attain the maximum.
    """
    shifts=np.asarray(shifts,float).reshape(-1,1)
    pulled=sign*(q.knots[None,:]-shifts)
    pulled=np.mod(pulled,1.) if p.free else np.clip(pulled,0.,1.)
    knots=np.concatenate((np.broadcast_to(p.knots,(len(shifts),len(p.knots))),pulled),axis=1)
    a=points_at(p,knots)
    b=points_at(q,parameter(sign,shifts,p.free,knots))
    return np.linalg.norm(a-b,axis=2).max(axis=1)

def path_match(p,q,signs):
    if p.free!=q.free:raise ValueError("free-cycle mismatch")
    rows=[]
    for sign in signs:
        if p.free:
            shifts=np.unique(np.mod(np.r_[np.arange(CYCLE_SHIFTS)/CYCLE_SHIFTS,
                                          q.knots,-sign*p.knots],1.))
        else:shifts=np.array([0. if sign==1 else 1.])
        costs=path_cost(p,q,sign,shifts)
        k=int(np.argmin(costs))
        rows.append((float(costs[k]),sign,float(shifts[k])))
    return min(rows)

def signature(s):
    degree=[sum(row)+row[i] for i,row in enumerate(s.incidence)]
    return [(s.kinds[i],degree[i],row[i],tuple(sorted((s.kinds[j],degree[j],m)
             for j,m in enumerate(row) if i!=j and m))) for i,row in enumerate(s.incidence)]

def bottleneck(cost):
    """Minimum bottleneck one-to-one assignment; sum breaks feasible ties."""
    cost=np.asarray(cost,float)
    if cost.ndim!=2 or cost.shape[0]!=cost.shape[1] or not np.isfinite(cost).all():
        raise ValueError("invalid path assignment")
    levels=np.unique(cost);lo=0;hi=len(levels)-1
    while lo<hi:
        k=(lo+hi)//2
        a,b=linear_sum_assignment(cost>levels[k])
        if np.any(cost[a,b]>levels[k]):lo=k+1
        else:hi=k
    allowed=np.where(cost<=levels[lo],cost,np.inf)
    a,b=linear_sum_assignment(allowed)
    if len(a)!=len(cost) or not np.isfinite(allowed[a,b]).all():raise RuntimeError("incomplete path assignment")
    return list(zip(a.tolist(),b.tolist()))

def match(a,b,node_cap=NODE_CAP):
    if node_cap<1:raise ValueError("invalid search cap")
    if len(a.nodes)!=len(b.nodes) or len(a.paths)!=len(b.paths):
        return {"status":"topology_mismatch","visited":0}
    A=signature(a);B=signature(b)
    if sorted(A)!=sorted(B):return {"status":"topology_mismatch","visited":0}
    domains=[[j for j,t in enumerate(B) if t==s] for s in A]
    aid={v:i for i,v in enumerate(a.nodes)};bid={v:i for i,v in enumerate(b.nodes)}
    cache={};best=None;visited=0;exhausted=True
    mapping={};used=set()
    def complete():
        nonlocal best
        cost=0.;pairs={}
        for i,j in mapping.items():
            if a.kinds[i]==0:
                cost=max(cost,float(np.linalg.norm(a.graph.points[a.nodes[i]]-b.graph.points[b.nodes[j]])))
        for key,aa in a.by_endpoints.items():
            bb=b.by_endpoints[tuple(sorted(mapping[i] for i in key))]
            if len(aa)!=len(bb):raise RuntimeError("path multiplicity mismatch")
            scores=np.empty((len(aa),len(bb)))
            fits={}
            for ii,i in enumerate(aa):
                p=a.paths[i]
                for jj,j in enumerate(bb):
                    q=b.paths[j]
                    signs=(1,-1) if key[0]==key[1] else (
                        1 if mapping[aid[p.vertices[0]]]==bid[q.vertices[0]] else -1,)
                    ck=(i,j,signs)
                    if ck not in cache:cache[ck]=path_match(p,q,signs)
                    fits[ii,jj]=cache[ck];scores[ii,jj]=cache[ck][0]
            for ii,jj in bottleneck(scores):
                value,sign,shift=fits[ii,jj]
                pairs[aa[ii]]=(bb[jj],sign,shift)
                cost=max(cost,value)
        if len(pairs)!=len(a.paths):raise RuntimeError("incomplete path witness")
        nodes=tuple(mapping[i] for i in range(len(a.nodes)))
        paths=tuple(pairs[i] for i in range(len(a.paths)))
        candidate=(cost,nodes,paths)
        if best is None or candidate<best:best=candidate
    def search():
        nonlocal visited,exhausted
        if visited>=node_cap:
            exhausted=False;return
        visited+=1
        if len(mapping)==len(A):complete();return
        options=[]
        for i in range(len(A)):
            if i in mapping:continue
            q=[j for j in domains[i] if j not in used and
                all(a.incidence[i][k]==b.incidence[j][v] for k,v in mapping.items())]
            if not q:return
            options.append((len(q),i,q))
        _,i,choices=min(options,key=lambda x:(x[0],x[1]))
        for j in choices:
            mapping[i]=j;used.add(j);search();used.remove(j);del mapping[i]
            if not exhausted:return
    search()
    if best is None:return {"status":"topology_mismatch" if exhausted else "search_capped","visited":visited}
    cost,nodes,paths=best
    return {"status":"matched" if exhausted else "search_capped","visited":visited,
        "position":cost,"node_map":nodes,"path_map":paths}

def inverse_map(a,b,witness):
    nodes=[None]*len(b.nodes);paths=[None]*len(b.paths)
    for i,j in enumerate(witness["node_map"]):nodes[j]=i
    for i,(j,sign,shift) in enumerate(witness["path_map"]):
        inverse=-sign*shift
        if b.paths[j].free:inverse%=1.
        paths[j]=(i,sign,inverse)
    return {"node_map":nodes,"path_map":paths}

def mapped_samples(a,b,witness):
    ids=np.full(len(a.graph.samples),-1,int);t=np.zeros(len(ids))
    for i,(j,sign,shift) in enumerate(witness["path_map"]):
        selected=np.flatnonzero(a.sample_path==i)
        if not len(selected):continue
        q=b.paths[j];u=parameter(sign,shift,q.free,a.sample_u[selected])
        k=np.clip(np.searchsorted(q.knots,u,side="right")-1,0,len(q.edges)-1)
        frac=np.clip((u-q.knots[k])/(q.knots[k+1]-q.knots[k]),0.,1.)
        ids[selected]=q.edges[k];t[selected]=np.where(q.forward[k],frac,1.-frac)
    for i,k in a.isolated_nodes.items():
        selected=a.graph.sample_edges==k
        ids[selected]=b.isolated_nodes[witness["node_map"][i]]
    if np.any(ids<0):raise RuntimeError("incomplete arc correspondence")
    return ids,t

def relation(a,b,witness):
    g,h=a.graph,b.graph
    k,t=mapped_samples(a,b,witness)
    positions=h.starts[k]+t[:,None]*h.vectors[k]
    positional=np.linalg.norm(g.samples-positions,axis=1)
    i,j=g.pairs
    mapped=metric.pair_distances(h.vertex_geodesics,h.edges,h.lengths,k,t,i,j)
    connected=np.isfinite(g.geodesics)
    if not np.array_equal(connected,np.isfinite(mapped)):raise RuntimeError("homeomorphism changed connectivity")
    errors=abs(g.geodesics[connected]-mapped[connected])
    weights=g.pair_mass[connected];mass=weights.sum()
    return (float(errors.max()) if len(errors) else np.nan,
            float(np.dot(errors,weights)/mass) if mass>0 else np.nan,
            {"projection_edges":k.tolist(),"projection_fractions":t.tolist(),
             "projection_distances":positional.tolist(),"ambiguous_indices":[]})

def compare(a,b,*,details=False,node_cap=NODE_CAP):
    w=match(a,b,node_cap);result={"status":w["status"],"visited":w["visited"]}
    if "path_map" not in w:return result
    forward=relation(a,b,w);reverse=relation(b,a,inverse_map(a,b,w))
    lengths=[abs(a.paths[i].length-b.paths[j].length) for i,(j,_,_) in enumerate(w["path_map"])]
    bound=sum(lengths)
    # A shortest simple route uses at most the full length of each
    # contracted path, even when its endpoints lie within that path.
    if any(np.isfinite(x[0]) and x[0]>bound+TOL for x in (forward,reverse)):
        raise RuntimeError("path-length distortion bound violated")
    if any(max(x[2]["projection_distances"],default=0.)>w["position"]+TOL for x in (forward,reverse)):
        raise RuntimeError("continuous positional bound violated")
    result["metrics"]=np.asarray([[w["position"],forward[0],forward[1],max(lengths,default=0.),bound],
                                  [w["position"],reverse[0],reverse[1],max(lengths,default=0.),bound]])
    if details:result.update(witness=w,projections=[forward[2],reverse[2]])
    return result
