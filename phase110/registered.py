"""Exact fixed-registration embedded graph overlap, a small-case oracle.

Graph vertices are topological identities, not coordinate keys. All input
coordinates must be finite decimal/rational values in a common frame.
Subdivide each original edge at vertex positions from either graph without
merging coincident vertices or edges. Maximize common edge length under a
single injective vertex correspondence. Not an optical/perceptual score.
"""
from collections import defaultdict
from fractions import Fraction
from itertools import permutations, product
from math import dist, fsum, perm


def point(p):
    if len(p) != 2:
        raise ValueError('expected planar point')
    return tuple(Fraction(str(x)) for x in p)


def parameter(a, b, p):
    x, y = (b[k]-a[k] for k in range(2))
    u, v = (p[k]-a[k] for k in range(2))
    if x*v != y*u:
        return None
    return u/x if x else v/y


def refine(graph, sites):
    p = list(map(point, graph['points']))
    edges = set()
    original = set()
    for i, j in graph['edges']:
        if not 0 <= i < len(graph['points']) or not 0 <= j < len(graph['points']) or p[i] == p[j]:
            raise ValueError('invalid edge')
        a, b = p[i], p[j]
        if (min(i,j),max(i,j)) in original:
            raise ValueError('duplicate edge')
        original.add((min(i,j),max(i,j)))
        cuts = []
        for q in sites:
            t = parameter(a,b,q)
            if t is not None and 0 < t < 1:
                cuts.append((t,q))
        chain = [i]
        for _, q in sorted(cuts):
            chain.append(len(p))
            p.append(q)
        chain.append(j)
        edges.update(tuple(sorted(e)) for e in zip(chain,chain[1:]))
    return p, sorted(edges)


def topology(p, edges):
    adj = [set() for _ in p]
    for i,j in edges:
        adj[i].add(j)
        adj[j].add(i)
    unused = set(range(len(p)))
    components = 0
    while unused:
        todo = [unused.pop()]
        components += 1
        while todo:
            q = adj[todo.pop()] & unused
            unused -= q
            todo.extend(q)
    return {'components':components,'cycle_rank':len(edges)-len(p)+components,
            'degrees':[len(x) for x in adj]}


def compare(a, b, max_maps=100000):
    sites = set(map(point,a['points'])) | set(map(point,b['points']))
    p,e = refine(a,sites)
    q,f = refine(b,sites)
    if not e or not f:
        return {'status':'unavailable','reason':'absent graph edges'}
    ga,gb = defaultdict(list),defaultdict(list)
    for i,x in enumerate(p): ga[x].append(i)
    for j,x in enumerate(q): gb[x].append(j)
    groups = [(ga[x],gb[x]) for x in sorted(ga.keys() & gb.keys())]
    count = 1
    for u,v in groups:
        count *= perm(max(len(u),len(v)),min(len(u),len(v)))
        if count > max_maps:
            return {'status':'unavailable','reason':'ambiguous correspondence exceeds bound'}
    def choices(u,v):
        if len(u)<=len(v):
            return [tuple(zip(u,w)) for w in permutations(v,len(u))]
        return [tuple(zip(w,v)) for w in permutations(u,len(v))]
    lengths = [dist(p[i],p[j]) for i,j in e]
    other = [dist(q[i],q[j]) for i,j in f]
    lookup = {edge:k for k,edge in enumerate(f)}
    best = None
    for option in product(*(choices(u,v) for u,v in groups)):
        m = dict(pair for group in option for pair in group)
        pairs = [(k,lookup[tuple(sorted((m[i],m[j])))]) for k,(i,j) in enumerate(e)
                 if i in m and j in m and tuple(sorted((m[i],m[j]))) in lookup]
        score = (fsum(lengths[k] for k,_ in pairs),len(pairs))
        if best is None or score > best[0]:
            best = score,m,pairs
    _,m,pairs = best
    ia,ib = map(set,zip(*pairs)) if pairs else (set(),set())
    ta,tb = topology(p,e),topology(q,f)
    missing_a = [k for k in range(len(e)) if k not in ia]
    missing_b = [k for k in range(len(f)) if k not in ib]
    def residual(points, edges, length, missing):
        return {'length':fsum(length[k] for k in missing),
                'fraction':fsum(length[k] for k in missing)/fsum(length),
                'edges':[[list(map(float,points[i])),list(map(float,points[j]))]
                         for k in missing for i,j in [edges[k]]]}
    return {'status':'exact','maps_examined':count,'shared_length':best[0][0],
            'a':residual(p,e,lengths,missing_a),'b':residual(q,f,other,missing_b),
            'topology_a':ta,'topology_b':tb,'unmatched_vertices_a':sorted(set(range(len(p)))-set(m)),'unmatched_vertices_b':sorted(set(range(len(q)))-set(m.values())),'degree_changes':[
                [i,j,ta['degrees'][i],tb['degrees'][j]] for i,j in sorted(m.items())
                if ta['degrees'][i]!=tb['degrees'][j]],'matched_edges':pairs}


def full(result):
    return (result['status']=='exact' and not result['a']['edges'] and not result['b']['edges']
            and not result['unmatched_vertices_a'] and not result['unmatched_vertices_b']
            and not result['degree_changes'] and result['topology_a']['components']==result['topology_b']['components']
            and result['topology_a']['cycle_rank']==result['topology_b']['cycle_rank'])
