"""Exact affine orbits of finite rational embedded piecewise-linear skeletons.

This is a continuous segment-support certificate for the stated PL model,
not a certificate about the unknown continuous medial axis or visual identity.
No numerical near-match tolerance, fitting, angular grid or topology quota.
"""
from dataclasses import dataclass
from fractions import Fraction as F
from itertools import combinations, permutations
from math import gcd, lcm
from numbers import Integral

def rational(x):
    if isinstance(x, Integral):return F(int(x))
    if isinstance(x, F):return x
    raise TypeError("exact skeleton needs integer or rational coordinates")

def sub(a,b):
    return (a[0]-b[0],a[1]-b[1])

def add(a,b):
    return (a[0]+b[0],a[1]+b[1])

def det(a,b):
    return a[0]*b[1]-a[1]*b[0]

def turn(a,b,c):
    return det(sub(b,a),sub(c,a))

def inside_segment(p,a,b):
    return turn(a,b,p)==0 and all(min(x,y)<=z<=max(x,y) for z,x,y in zip(p,a,b))

@dataclass(frozen=True)
class Graph:
    points:tuple
    edges:tuple

def graph(points,edges):
    """Require a noded planar embedding. Reject rather than silently repair."""
    p=tuple(tuple(rational(x) for x in v) for v in points)
    if not p or any(len(v)!=2 for v in p) or len(set(p))!=len(p):
        raise ValueError("empty, duplicate or malformed vertices")
    e=tuple(sorted(tuple(sorted(map(int,z))) for z in edges))
    if len(set(e))!=len(e) or any(len(z)!=2 or not 0<=z[0]<z[1]<len(p) for z in e):
        raise ValueError("invalid segment incidence")
    coords=integers(p)
    for i,j in e:
        if any(k not in (i,j) and inside_segment(v,coords[i],coords[j]) for k,v in enumerate(coords)):
            raise ValueError("unnoded vertex or overlapping segment")
    for (i,j),(u,v) in combinations(e,2):
        if len({i,j,u,v})!=4:continue
        a,b,c,d=coords[i],coords[j],coords[u],coords[v]
        if turn(a,b,c)*turn(a,b,d)<0 and turn(c,d,a)*turn(c,d,b)<0:
            raise ValueError("unnoded crossing")
    return Graph(p,e)

def reduce(g):
    """Erase only exact straight-through degree-two subdivisions."""
    adj=[set() for _ in g.points]
    for i,j in g.edges:adj[i].add(j);adj[j].add(i)
    active=set(range(len(g.points)))
    pending=list(active)
    while pending:
        k=pending.pop()
        if k not in active or len(adj[k])!=2:continue
        i,j=sorted(adj[k])
        if not inside_segment(g.points[k],g.points[i],g.points[j]):continue
        adj[i].remove(k);adj[j].remove(k)
        adj[i].add(j);adj[j].add(i)
        active.remove(k);pending.extend((i,j))
    ids=sorted(active);lookup={i:k for k,i in enumerate(ids)}
    return Graph(tuple(g.points[i] for i in ids),
        tuple(sorted((lookup[i],lookup[j]) for i in ids for j in adj[i] if i<j)))

def integers(points):
    den=lcm(*(x.denominator for p in points for x in p))
    return tuple(tuple(int(x*den) for x in p) for p in points)

def hull(p):
    order=sorted(range(len(p)),key=lambda i:p[i])
    def half(ids):
        h=[]
        for i in ids:
            while len(h)>1 and turn(p[h[-2]],p[h[-1]],p[i])<=0:h.pop()
            h.append(i)
        return h
    if len(order)==1:return order
    return half(order)[:-1]+half(reversed(order))[:-1]

def signature(rank,den,nums,edges):
    if den<0:
        den=-den;nums=[(-x,-y) for x,y in nums]
    common=gcd(den,*(v for xy in nums for v in xy))
    den//=common;nums=[(x//common,y//common) for x,y in nums]
    order=sorted(range(len(nums)),key=nums.__getitem__)
    lookup={i:j for j,i in enumerate(order)}
    return (rank,den,tuple(nums[i] for i in order),
        tuple(sorted(tuple(sorted((lookup[i],lookup[j]))) for i,j in edges)))

@dataclass(frozen=True)
class Orbit:
    graph:Graph
    key:tuple
    frame:tuple
    frames_tested:int

def canonical(g):
    """Enumerate all maximal-area extreme triangles, not sampled transforms.

    Invertible affine maps preserve extreme vertices and scale all triangle
    areas by the same positive factor. Every ordered maximum frame therefore
    maps to an ordered maximum frame. Coordinates and incidence in the frame
    are complete invariants of the reduced embedded PL graph.
    """
    g=reduce(g);p=integers(g.points);h=hull(p)
    best=None;frame=None;count=0
    if len(h)==1:
        return Orbit(g,(0,1,((0,0),),()),(g.points[h[0]],),1)
    if len(h)==2:
        for i,j in (tuple(h),tuple(reversed(h))):
            d=sub(p[j],p[i]);k=0 if d[0] else 1
            key=signature(1,d[k],[(x[k]-p[i][k],0) for x in p],g.edges)
            count+=1
            if best is None or key<best:best,frame=key,(g.points[i],g.points[j])
    else:
        area=0;triangles=[]
        for ids in combinations(h,3):
            i,j,k=ids;z=abs(turn(p[i],p[j],p[k]))
            if z>area:area=z;triangles=[ids]
            elif z==area:triangles.append(ids)
        for tri in triangles:
            for i,j,k in permutations(tri):
                u,v=sub(p[j],p[i]),sub(p[k],p[i]);d=det(u,v)
                rel=[sub(x,p[i]) for x in p]
                key=signature(2,d,[(det(x,v),det(u,x)) for x in rel],g.edges)
                count+=1
                if best is None or key<best:best,frame=key,tuple(g.points[t] for t in (i,j,k))
    if best is None:raise RuntimeError("no exact frame")
    return Orbit(g,best,frame,count)

def mv(M,p):
    return tuple(sum(x*y for x,y in zip(row,p)) for row in M)

def mm(A,B):
    return tuple(tuple(sum(A[i][k]*B[k][j] for k in range(2)) for j in range(2)) for i in range(2))

def inverse(M):
    (a,b),(c,d)=M
    delta=a*d-b*c
    if not delta:raise ValueError("singular map")
    return ((d/delta,-b/delta),(-c/delta,a/delta))

def extend(frame):
    p=frame[0]
    if len(frame)==1:return p,add(p,(F(1),F(0))),add(p,(F(0),F(1)))
    if len(frame)==2:
        q=frame[1];x,y=sub(q,p)
        return p,q,add(p,(-y,x))
    return frame

def frame_map(source,target):
    a,b,c=extend(source);d,e,f=extend(target)
    def columns(u,v):return ((u[0],v[0]),(u[1],v[1]))
    M=mm(columns(sub(e,d),sub(f,d)),inverse(columns(sub(b,a),sub(c,a))))
    return M,sub(d,mv(M,a))

def transformed(g,M,t):
    M=tuple(tuple(rational(x) for x in row) for row in M)
    t=tuple(rational(x) for x in t);inverse(M)
    return graph([add(mv(M,p),t) for p in g.points],g.edges)

def verify(source,target,M,t):
    lookup={p:i for i,p in enumerate(target.points)}
    points=[add(mv(M,p),t) for p in source.points]
    if len(points)!=len(lookup) or set(points)!=set(lookup):return False
    edges={tuple(sorted((lookup[points[i]],lookup[points[j]]))) for i,j in source.edges}
    return edges==set(target.edges)

def witness(source,target):
    """Exact positive witnesses in both directions, including incidence."""
    if source.key!=target.key:return {"equivalent":False,"rank":[source.key[0],target.key[0]]}
    M,t=frame_map(source.frame,target.frame)
    N,u=frame_map(target.frame,source.frame)
    I=((F(1),F(0)),(F(0),F(1)))
    if not (verify(source.graph,target.graph,M,t) and verify(target.graph,source.graph,N,u)
        and mm(N,M)==I and mm(M,N)==I and add(mv(N,t),u)==(0,0) and add(mv(M,u),t)==(0,0)):
        raise RuntimeError("exact bidirectional frame witness failed")
    def serial(A,b):return {"matrix":[[str(x) for x in row] for row in A],"offset":[str(x) for x in b]}
    return {"equivalent":True,"rank":[source.key[0],target.key[0]],
            "source_to_target":serial(M,t),"target_to_source":serial(N,u)}

def maximum_clique(adj,eligible=None,node_cap=2000000):
    """Exact finite graph capacity when exhaustive, with explicit bound otherwise."""
    n=len(adj);full=(1<<n)-1
    if any(x<0 or x&~full or x&(1<<i) for i,x in enumerate(adj)):
        raise ValueError("invalid adjacency")
    if any(bool(adj[i]&(1<<j))!=bool(adj[j]&(1<<i)) for i,j in combinations(range(n),2)):
        raise ValueError("asymmetric adjacency")
    root=full if eligible is None else eligible
    if root<0 or root&~full or node_cap<1:raise ValueError("invalid domain or cap")
    best=();nodes=0;stopped=False
    def color(P):
        order=[];bounds=[];c=0
        while P:
            c+=1;available=P
            while available:
                bit=available&-available;i=bit.bit_length()-1
                order.append(i);bounds.append(c)
                P^=bit;available&=~(bit|adj[i])
        return order,bounds
    _,root_bounds=color(root)
    def search(P,current):
        nonlocal best,nodes,stopped
        if stopped:return
        if nodes>=node_cap:stopped=True;return
        nodes+=1
        if len(current)>len(best):best=current
        order,bounds=color(P)
        for i,bound in zip(reversed(order),reversed(bounds)):
            if stopped or len(current)+bound<=len(best):return
            search(P&adj[i],current+(i,))
            P&=~(1<<i)
    search(root,())
    best=tuple(sorted(best))
    if any(not adj[i]&(1<<j) for i,j in combinations(best,2)):
        raise RuntimeError("invalid clique witness")
    return {"size":len(best),"indices":list(best),"exhaustive":not stopped,
            "upper_bound":len(best) if not stopped else max(root_bounds,default=0),
            "nodes":nodes,"eligible":root.bit_count(),"node_cap":node_cap}
