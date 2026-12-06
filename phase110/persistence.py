"""Bounded leaf reduction. Removed vertices stay within a graph-distance bound.

This derived support view retains every connected component and every cycle;
raw paths, removed length and native ink remain separate evidence.
"""
import heapq
import numpy as np


def prune(g,tolerance):
    if g['status']!='ok':return g
    if tolerance<0:raise ValueError('negative tolerance')
    x,e=g['points'],g['edges'];length=np.linalg.norm(x[e[:,0]]-x[e[:,1]],axis=1)
    adj=[set() for _ in x]
    for k,(i,j) in enumerate(e):adj[i].add(k);adj[j].add(k)
    roots=set(g['roots']);height=np.zeros(len(x));keep=np.ones(len(e),bool);vertices=np.ones(len(x),bool);heap=[]
    def enqueue(i):
        if i not in roots and len(adj[i])==1:
            k=next(iter(adj[i]));heapq.heappush(heap,(float(height[i]+length[k]),i,k))
    for i in range(len(x)):enqueue(i)
    while heap:
        d,i,k=heapq.heappop(heap)
        if d>tolerance:break
        if not vertices[i] or len(adj[i])!=1 or k not in adj[i] or i in roots:continue
        a,b=e[k];j=int(b if a==i else a)
        keep[k]=False;vertices[i]=False;adj[i].remove(k);adj[j].remove(k);height[j]=max(height[j],d)
        enqueue(j)
    remap=np.cumsum(vertices)-1
    return {'status':'ok','points':x[vertices],'edges':remap[e[keep]],'roots':remap[g['roots']].tolist(),
            'retained_vertices':vertices,'retained_edges':keep,'removed_length':float(length[~keep].sum()),
            'retained_length':float(length[keep].sum()),'max_removed_distance':float(height[vertices].max()) if vertices.any() else 0.}
