"""Registered partial embedded-graph witness by coherent route selection.

Finite anchor projections and simple routes give a lower-bound witness, not a
continuous global optimum or a perceptual similarity score. No independent
part alignment. Endpoint consistency, injectivity, edge and interior-vertex
capacity enforce incidence. Search truncation is explicit.
"""
from dataclasses import dataclass
import math
import numpy as np
import shapely as S
from scipy.optimize import milp, Bounds, LinearConstraint, linear_sum_assignment
from scipy.sparse import coo_matrix
from route_accel import decide as bounded_frechet


@dataclass
class Graph:
    points: np.ndarray
    paths: list  # (anchor index, anchor index, oriented polyline)


def compress(points, edges):
    points=np.asarray(points,float);edges=np.asarray(edges,int).reshape(-1,2)
    adj=[[] for _ in points]
    for k,(i,j) in enumerate(edges):
        if i==j or np.linalg.norm(points[i]-points[j])==0:raise ValueError('zero edge')
        adj[i].append((j,k));adj[j].append((i,k))
    anchors={i for i,a in enumerate(adj) if len(a)!=2};used=set();paths=[]
    def walk(start,n,k):
        ids=[start,int(n)];used.add(k)
        while ids[-1] not in anchors and ids[-1]!=start:
            options=[(v,e) for v,e in adj[ids[-1]] if e not in used]
            if len(options)!=1:raise ValueError('chain incidence')
            v,e=options[0];ids.append(int(v));used.add(e)
        return ids
    for a in sorted(anchors):
        for b,k in adj[a]:
            if k not in used:paths.append(walk(a,b,k))
    for k,(a,b) in enumerate(edges):
        if k not in used:
            anchors.add(int(a));paths.append(walk(int(a),int(b),k))
    if len(used)!=len(edges):raise ValueError('unexplained edge')
    index={i:j for j,i in enumerate(sorted(anchors))}
    return Graph(points[sorted(anchors)],[(index[p[0]],index[p[-1]],points[p]) for p in paths])


def arc(p):return np.r_[0.,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))]


def interp(p,s,t):
    i=min(len(s)-2,max(0,int(np.searchsorted(s,t,side='right')-1)))
    return p[i]+(p[i+1]-p[i])*((t-s[i])/(s[i+1]-s[i]))


def subpath(p,s,a,b):
    inner=p[(s>a)&(s<b)];q=np.vstack((interp(p,s,a),inner,interp(p,s,b)));return q[np.r_[True,np.any(np.diff(q,axis=0)!=0,axis=1)]]


def project_split(g, anchors, eps):
    pts=list(g.points);paths=[]
    for u,v,p in g.paths:
        s=arc(p);delta=np.diff(p,axis=0);norm=(delta*delta).sum(1);cuts=[]
        for a in anchors:
            t=np.clip(((a-p[:-1])*delta).sum(1)/norm,0,1)
            q=p[:-1]+t[:,None]*delta;d=np.linalg.norm(q-a,axis=1);best=float(d.min())
            if best>eps:continue
            # All numerically tied nearest projections per path, not an exhaustive
            # set of continuous anchor positions. Distinct paths stay distinct.
            for k in np.flatnonzero(d<=best+1e-10):
                z=s[k]+t[k]*(s[k+1]-s[k])
                if 1e-10<z<s[-1]-1e-10:cuts.append(float(z))
        last=0.;node=u
        for z in sorted(cuts):
            if z-last<=1e-10:continue
            nxt=len(pts);pts.append(interp(p,s,z));paths.append((node,nxt,subpath(p,s,last,z)));last=z;node=nxt
        paths.append((node,v,subpath(p,s,last,s[-1])))
    return Graph(np.asarray(pts,float).reshape(-1,2),paths)


def segment_graph(g):
    seg=np.concatenate([np.stack((p[:-1],p[1:]),axis=1) for _,_,p in g.paths],axis=0)
    return {'points':seg.reshape(-1,2),'edges':np.arange(seg.size//2).reshape(-1,2)}


def support_split(g,other,eps):
    """Propose partial path boundaries from inner geometric support intervals.

    Finite samples propose cuts only. A selected route still must satisfy full
    continuous Frechet and incidence constraints at the original epsilon.
    """
    seg=segment_graph(other);tree=S.STRtree(S.linestrings(seg['points'][seg['edges']]))
    pts=list(g.points);paths=[]
    for u,v,p in g.paths:
        s=arc(p);n=min(4096,max(1,int(np.ceil(s[-1]/(eps/4)))))
        t=np.unique(np.r_[s,np.linspace(0,s[-1],n+1)])
        x=np.array([interp(p,s,z) for z in t]);pairs,d=tree.query_nearest(S.points(x),return_distance=True,all_matches=False)
        distance=np.empty(len(t));distance[pairs[0]]=d;near=distance<=eps*.5
        cuts=[]
        for k in range(1,len(t)):
            if near[k] and not near[k-1] and 1e-10<t[k]<s[-1]-1e-10:cuts.append(float(t[k]))
            if near[k-1] and not near[k] and 1e-10<t[k-1]<s[-1]-1e-10:cuts.append(float(t[k-1]))
        last=0.;node=u
        for z in sorted(cuts):
            if z-last<=1e-10:continue
            nxt=len(pts);pts.append(interp(p,s,z));paths.append((node,nxt,subpath(p,s,last,z)));last=z;node=nxt
        paths.append((node,v,subpath(p,s,last,s[-1])))
    return Graph(np.asarray(pts,float).reshape(-1,2),paths)


def intervals(p,q,eps):
    """Free-space intervals on segments of p against fixed vertices of q."""
    d=np.diff(p,axis=0);l=(d*d).sum(1)
    if np.any(l<=0):raise ValueError('degenerate polyline')
    z=q[None,:,:]-p[:-1,None,:];t=(z*d[:,None,:]).sum(2)/l[:,None]
    off=z-t[:,:,None]*d[:,None,:];r=eps*eps-(off*off).sum(2)
    width=np.sqrt(np.maximum(0,r)/l[:,None]);lo=np.maximum(0,t-width);hi=np.minimum(1,t+width)
    bad=(r<0)|(lo>hi);lo[bad]=np.inf;hi[bad]=-np.inf
    return lo,hi


def frechet(p,q,eps):
    """Continuous monotone polyline free-space reachability (floating point)."""
    if eps<0 or np.linalg.norm(p[0]-q[0])>eps or np.linalg.norm(p[-1]-q[-1])>eps:return False
    bl,bh=intervals(p,q,eps);ll,lh=intervals(q,p,eps);m,n=len(p)-1,len(q)-1
    prev=np.full(n,np.inf)
    for i in range(m):
        right=np.full(n,np.inf);bottom=np.inf
        for j in range(n):
            left=prev[j]
            if i==j==0:left=bottom=0.
            if not (np.isfinite(left) or np.isfinite(bottom)):bottom=np.inf;continue
            # Convex cell: entry from bottom allows every free right coordinate;
            # entry from left allows only right coordinates at least entry t.
            r=max(ll[j,i+1],0. if np.isfinite(bottom) else left)
            if r<=lh[j,i+1]:right[j]=r
            t=max(bl[i,j+1],0. if np.isfinite(left) else bottom)
            bottom=t if t<=bh[i,j+1] else np.inf
        prev=right
    # The final corner is free (checked above). A reachable final boundary can
    # reach its upper endpoint 1 along that same convex free interval.
    return bool((np.isfinite(prev[-1]) and lh[-1,-1]>=1) or (np.isfinite(bottom) and bh[-1,-1]>=1))


@dataclass
class Route:
    source: int
    mapping: tuple
    target_edges: tuple
    interior: tuple
    a_length: float
    b_length: float


def propose(a,b,eps,max_states,max_routes,mode='all',max_cells=None):
    if mode=='unmatched':
        x,y=a.points,b.points
        if len(x) and len(y):
            d=np.linalg.norm(x[:,None,:]-y[None,:,:],axis=2)
            a=project_split(a,y[d.min(0)>eps],eps);b=project_split(b,x[d.min(1)>eps],eps)
    elif mode in ('all','support'):
        if mode=='support':a,b=support_split(a,b,eps),support_split(b,a,eps)
        a=project_split(a,b.points,eps);b=project_split(b,a.points,eps)
    elif mode!='none':raise ValueError('unknown projection mode')
    al=np.array([arc(p)[-1] for _,_,p in a.paths]);bl=np.array([arc(p)[-1] for _,_,p in b.paths]);adj=[[] for _ in b.points]
    for k,(u,v,p) in enumerate(b.paths):adj[u].append((v,k,p));adj[v].append((u,k,p[::-1]))
    candidates=[np.flatnonzero(np.linalg.norm(b.points-p,axis=1)<=eps).tolist() for p in a.points];routes=[];states=0;truncated=False;seen=set();cells=0;ambiguous=0
    for i in np.argsort(-al,kind="stable"):
        u,v,p=a.paths[i];i=int(i)
        low,high=p.min(0)-eps,p.max(0)+eps
        eligible={k for k,(_,_,q) in enumerate(b.paths) if np.all(q.min(0)>=low) and np.all(q.max(0)<=high)}
        ends=set(candidates[v]);closed=u==v
        for start in candidates[u]:
            # Stack stores visited topology, not merged coordinate keys.
            stack=[(start,(start,),(),())]
            while stack:
                node,vertices,edges,curves=stack.pop();states+=1
                if states>max_states or len(routes)>=max_routes:truncated=True;break
                if edges and node in ends and ((closed and node==start) or (not closed and node!=start)):
                    q=np.concatenate([curves[0],*[c[1:] for c in curves[1:]]])
                    if max_cells is None:
                        match=frechet(p,q,eps)
                    else:
                        match,used,_=bounded_frechet(p,q,eps,frechet,max(0,max_cells-cells));cells+=used
                        if match is None:ambiguous+=1
                    if match:
                        mapping=tuple(sorted(set(((u,start),(v,node)))))
                        key=(i,mapping,tuple(sorted(edges)),tuple(sorted(vertices[1:-1])))
                        if key not in seen:
                            seen.add(key);routes.append(Route(i,mapping,tuple(edges),tuple(vertices[1:-1]),float(al[i]),float(bl[list(edges)].sum())))
                    if closed:continue
                for nxt,k,q in adj[node]:
                    if k not in eligible or k in edges:continue
                    if nxt in vertices and not(closed and nxt==start):continue
                    if closed and node==start and edges:continue
                    stack.append((nxt,vertices+(nxt,),edges+(k,),curves+(q,)))
            if truncated:break
        if truncated:break
    return a,b,al,bl,routes,states,truncated or ambiguous>0


def certify(routes,selected):
    used_source=set();used_edge=set();used_inside=set();mp={};rev={}
    for i in selected:
        r=routes[i]
        if r.source in used_source or used_edge.intersection(r.target_edges) or used_inside.intersection(r.interior):raise ValueError('route capacity')
        used_source.add(r.source);used_edge.update(r.target_edges);used_inside.update(r.interior)
        for u,v in r.mapping:
            if u in mp and mp[u]!=v or v in rev and rev[v]!=u:raise ValueError('incoherent anchor map')
            mp[u]=v;rev[v]=u
    if set(rev)&used_inside:raise ValueError('interior vertex reuse')


def greedy(a,b,al,bl,routes):
    total_a,total_b=al.sum(),bl.sum()
    weight=np.array([r.a_length/total_a+r.b_length/total_b for r in routes])
    distortion=np.array([sum(np.linalg.norm(a.points[u]-b.points[v]) for u,v in r.mapping) for r in routes])
    mismatch=np.array([abs(r.a_length-r.b_length) for r in routes])
    source=np.array([r.a_length for r in routes])
    orders=[np.lexsort((distortion,mismatch,-weight)),np.lexsort((-weight,mismatch,distortion,-source)),np.lexsort((distortion,-weight,-source))]
    best=[]
    for order in orders:
        selected=[];used_source=set();used_edge=set();used_inside=set();mp={};rev={}
        for i in order:
            r=routes[i]
            if r.source in used_source or used_edge.intersection(r.target_edges) or used_inside.intersection(r.interior) or set(rev).intersection(r.interior):continue
            if any(v in used_inside or u in mp and mp[u]!=v or v in rev and rev[v]!=u for u,v in r.mapping):continue
            selected.append(int(i));used_source.add(r.source);used_edge.update(r.target_edges);used_inside.update(r.interior)
            for u,v in r.mapping:mp[u]=v;rev[v]=u
        if weight[selected].sum()>weight[best].sum():best=selected
    certify(routes,best)
    return best,float(weight[best].sum())


def select(a,b,al,bl,routes,time_limit):
    if not routes:return [],'empty',None
    fallback,lower=greedy(a,b,al,bl,routes)
    if lower>=2-1e-12:return fallback,'capacity_bound',0.
    if time_limit<=0:return fallback,'deterministic_greedy',None
    maps=sorted({pair for r in routes for pair in r.mapping});mi={pair:len(routes)+k for k,pair in enumerate(maps)}
    cols=[];rows=[];data=[];upper=[]
    def constraint(indices,values=None,cap=1.):
        n=len(upper);cols.extend(indices);rows.extend([n]*len(indices));data.extend(values if values is not None else [1.]*len(indices));upper.append(cap)
    # Source path capacity; target arc capacity; target interior vertex capacity
    # combined with mapped anchors; consistent injective anchor correspondence.
    src=[[] for _ in a.paths];edge=[[] for _ in b.paths];inside=[[] for _ in b.points];source_map=[[] for _ in a.points];target_map=[[] for _ in b.points]
    for k,r in enumerate(routes):
        src[r.source].append(k)
        for e in r.target_edges:edge[e].append(k)
        for v in r.interior:inside[v].append(k)
        for pair in r.mapping:constraint([k,mi[pair]],[1.,-1.],0.)
    for (u,v),k in mi.items():source_map[u].append(k);target_map[v].append(k)
    for group in src+edge+source_map+[i+m for i,m in zip(inside,target_map)]:
        if group:constraint(group)
    n=len(routes)+len(maps);cost=np.zeros(n);cost[:len(routes)]=[-(r.a_length/al.sum()+r.b_length/bl.sum()) for r in routes]
    mat=coo_matrix((data,(rows,cols)),shape=(len(upper),n)).tocsc()
    z=milp(cost,integrality=np.ones(n),bounds=Bounds(0,1),constraints=LinearConstraint(mat,-np.inf,upper),options={'time_limit':time_limit,'mip_rel_gap':0.})
    if z.x is None:return fallback,'greedy_only',None
    raw_gap=getattr(z,'mip_gap',None);gap=float(raw_gap) if raw_gap is not None and math.isfinite(raw_gap) else None
    selected=[i for i,x in enumerate(z.x[:len(routes)]) if x>.5]
    certify(routes,selected)
    if -cost[selected].sum()+1e-12<lower:return fallback,'greedy_better',gap
    return selected,'optimal' if z.status==0 else 'limited',gap


def isolates(g):return sorted(set(range(len(g.points)))-{i for u,v,_ in g.paths for i in (u,v)})


def point_matches(a,b,eps):
    ia,ib=isolates(a),isolates(b);matches=[]
    if ia and ib:
        d=np.linalg.norm(a.points[ia,None,:]-b.points[None,ib,:],axis=2)
        i,j=linear_sum_assignment(d<=eps,maximize=True)
        matches=[(ia[u],ib[v]) for u,v in zip(i,j) if d[u,v]<=eps]
    return matches,sorted(set(ia)-{u for u,v in matches}),sorted(set(ib)-{v for u,v in matches})


def attempt(a,b,eps,max_states,max_routes,time_limit,mode,max_cells=None):
    if eps<=0:raise ValueError('use registered oracle for exact zero tolerance')
    if not a.paths or not b.paths:return {'status':'unavailable','reason':'absent path'}
    a,b,al,bl,routes,states,truncated=propose(a,b,eps,max_states,max_routes,mode,max_cells)
    selected,solver,gap=select(a,b,al,bl,routes,time_limit)
    chosen=[routes[i] for i in selected];used_a={r.source for r in chosen};used_b={k for r in chosen for k in r.target_edges}
    ma=[k for k in range(len(al)) if k not in used_a];mb=[k for k in range(len(bl)) if k not in used_b]
    # Isolated anchors have no path-length mass and cannot disappear into a
    # perfect score; raw topology and region evidence must still be checked.
    pm,ua,ub=point_matches(a,b,eps)
    return {'point_matches':pm,'status':'witness','mode':mode,'search_truncated':truncated,'solver':solver,'solver_gap':gap,'states':states,'proposals':len(routes),
            'a':{'total_length':float(al.sum()),'unmatched_length':float(al[ma].sum()),'unmatched_fraction':float(al[ma].sum()/al.sum()),'unmatched_paths':ma,'isolated':isolates(a),'unmatched_isolated':ua},
            'b':{'total_length':float(bl.sum()),'unmatched_length':float(bl[mb].sum()),'unmatched_fraction':float(bl[mb].sum()/bl.sum()),'unmatched_paths':mb,'isolated':isolates(b),'unmatched_isolated':ub},
            'routes':[{'source':r.source,'mapping':r.mapping,'target_edges':r.target_edges,'interior':r.interior,'a_length':r.a_length,'b_length':r.b_length} for r in chosen]}


def compare(a,b,eps,max_states=20000,max_routes=3000,time_limit=3.):
    if eps<=0:raise ValueError('use registered oracle for exact zero tolerance')
    if not a.paths or not b.paths:return {'status':'unavailable','reason':'absent path'}
    attempts=[];best=None;loss=float('inf')
    for mode in ('none','unmatched','all','support'):
        z=attempt(a,b,eps,max_states,max_routes,time_limit,mode)
        score=z['a']['unmatched_fraction']+z['b']['unmatched_fraction']
        attempts.append({'mode':mode,'residual_sum':score,'solver':z['solver'],'truncated':z['search_truncated'],'states':z['states'],'proposals':z['proposals']})
        if score<loss:best=z;loss=score
        # Complete edge coverage reaches the absolute capacity bound, regardless
        # of projection enumeration; no arbitrary near-perfect acceptance stop.
        if not z['a']['unmatched_paths'] and not z['b']['unmatched_paths']:break
    best['attempts']=attempts
    return best
