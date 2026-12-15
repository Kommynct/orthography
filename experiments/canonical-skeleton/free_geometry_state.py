"""Free geometry primitives. Geometry access is separate from admission.

A state can be empty, disconnected, multiply enclosed, or independently
filled/cut. No physical or perceptual guard is waived by being representable.
"""
from dataclasses import dataclass, field

import numpy as np
import shapely as S
from shapely.geometry import Polygon

import joint_axis_restoration as a
import vector_topology_constructor as v

def empty_graph():
    return a.Graph(np.empty((0,3)),(),np.empty((0,2,2)))

@dataclass(frozen=True)
class State:
    graph: a.Graph = field(default_factory=empty_graph)
    added: object = field(default_factory=Polygon)
    cut: object = field(default_factory=Polygon)
    precision: float = 0.

    def __post_init__(self):
        if not np.isfinite(self.precision) or self.precision<0:
            raise ValueError("invalid overlay precision")

    def _snap(self,g):
        return S.set_precision(g,self.precision) if self.precision else g

    def _union(self,a,b):
        return S.union(self._snap(a),self._snap(b),grid_size=self.precision) if self.precision else a.union(b)

    def _difference(self,a,b):
        return S.difference(self._snap(a),self._snap(b),grid_size=self.precision) if self.precision else a.difference(b)

    def region(self,tol=v.TOL):
        base=a.region(self.graph,tol,allow_disconnected=True) if self.graph.edges else Polygon()
        return v.polygonal(self._difference(self._union(base,self.added),self.cut))

    def insert(self,controls,radii,ends=(None,None)):
        # Both ends may be new, one may be attached, or both attached.
        p=np.asarray(controls,float);r=np.asarray(radii,float)
        if p.shape!=(4,2) or r.shape!=(2,) or not np.isfinite(p).all() or not np.isfinite(r).all() or np.any(r<=0):
            raise ValueError("invalid free cubic")
        nodes=self.graph.nodes.copy();ij=[]
        for k,j in enumerate(ends):
            z=p[3*k]
            if j is None:
                j=len(nodes);nodes=np.vstack((nodes,[*z,r[k]]))
            elif not 0<=j<len(nodes) or not np.allclose(nodes[j],[*z,r[k]],rtol=0,atol=1e-8):
                raise ValueError("attachment must match position and radius")
            ij.append(int(j))
        if ij[0]==ij[1]:
            raise ValueError("split closed cubic into separate edges")
        if np.linalg.norm(np.diff(p,axis=0),axis=1).sum()<=1e-10:
            raise ValueError("zero-length cubic")
        g=a.Graph(nodes,self.graph.edges+(tuple(ij),),
                  np.concatenate((self.graph.handles,a.as_handle(p)[None])))
        return State(g,self.added,self.cut,self.precision),tuple(ij)

    def split(self,edge,t):
        if not 0.<t<1. or not 0<=edge<len(self.graph.edges):
            raise ValueError("invalid subdivision")
        g=self.graph;i,j=g.edges[edge]
        p,r=list(a.curves(g))[edge]
        left,right=a.x.split_cubic(p,t)
        lr,rr=a.x.split_cubic(r,t)
        k=len(g.nodes)
        nodes=np.vstack((g.nodes,[*left[-1],lr[-1]]))
        edges=list(g.edges);edges[edge]=(i,k);edges.append((k,j))
        handles=g.handles.copy();handles[edge]=a.as_handle(left)
        handles=np.concatenate((handles,a.as_handle(right)[None]))
        return State(a.Graph(nodes,tuple(edges),handles),self.added,self.cut,self.precision),k

    def delete(self,edges):
        dead=set(edges)
        if not dead<=set(range(len(self.graph.edges))):
            raise ValueError("invalid edge deletion")
        keep=[k for k in range(len(self.graph.edges)) if k not in dead]
        g=self.graph
        if not keep:return State(empty_graph(),self.added,self.cut,self.precision)
        used=sorted({i for k in keep for i in g.edges[k]})
        lookup={i:j for j,i in enumerate(used)}
        h=a.Graph(g.nodes[used].copy(),tuple(tuple(lookup[i] for i in g.edges[k]) for k in keep),
                  g.handles[keep].copy())
        return State(h,self.added,self.cut,self.precision)

    def surgery(self,add=None,cut=None):
        # Algebraically equivalent to (old region union add) minus cut,
        # while retaining independent generating axes and edit regions.
        add=Polygon() if add is None else add
        cut=Polygon() if cut is None else cut
        if not add.is_valid or not cut.is_valid:
            raise ValueError("invalid signed patch")
        plus=v.polygonal(self._difference(self._union(self.added,add),cut))
        minus=v.polygonal(self._union(self._difference(self.cut,add),cut))
        return State(self.graph,plus,minus,self.precision)

    def replace_graph(self,g):
        # Free positions, endpoints, radii and handles; validated on export.
        return State(g,self.added,self.cut,self.precision)
