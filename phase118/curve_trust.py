"""Shared-knot free-curve adapter for Phase117 constrained minimax steps.

The primary and guard functions here are supervised area recovery diagnostics,
not a perceptual observer or a glyph generator. No target geometry reaches the
optimizer. Fine polygonal coverage approximates continuous cubic coverage.
"""
from pathlib import Path
import sys
import json
import hashlib
import numpy as np
import shapely as S
ROOT=Path(__file__).resolve().parents[1]
for directory in ('phase112','phase114','phase117'):
    sys.path.insert(0,str(ROOT/directory))
from signed_region import Native
from subpixel_topology import MultiNative,HOLD
import curve_regions as C
from trust_region import Snapshot,Linearization,step


class Parameterization:
    def __init__(self,curves):
        self.layout=[];values=[]
        for part in curves:
            rings=[]
            for ring in part:
                segments=[]
                for cubic,c in ring:
                    c=np.asarray(c,dtype=float)
                    if c.shape!=(4,2) or not np.isfinite(c).all():raise ValueError('invalid curve')
                    segments.append((bool(cubic),len(values)))
                    values.extend(c[:3] if cubic else c[:1])
                for (_,c),(_,d) in zip(ring,ring[1:]+ring[:1]):
                    if not np.array_equal(c[3],d[0]):raise ValueError('disconnected knots')
                rings.append(tuple(segments))
            self.layout.append(tuple(rings))
        self.layout=tuple(self.layout);self.x=np.asarray(values,dtype=float).ravel()

    def curves(self,x):
        p=np.asarray(x,dtype=float).reshape(-1,2)
        if p.size!=self.x.size or not np.isfinite(p).all():raise ValueError('parameter vector')
        out=[]
        for part in self.layout:
            rings=[]
            for ring in part:
                segments=[]
                for i,(cubic,k) in enumerate(ring):
                    b=p[ring[(i+1)%len(ring)][1]]
                    c=np.vstack((p[k:k+3],b)) if cubic else C.line_controls(p[k],b)
                    segments.append((cubic,c))
                rings.append(segments)
            out.append(rings)
        return out

    def gradient(self,rows):
        v=np.zeros_like(self.x).reshape(-1,2)
        for part,dp in zip(self.layout,rows):
            for ring,dr in zip(part,dp):
                for (cubic,k),d in zip(ring,dr):
                    v[k:k+(3 if cubic else 1)]=d[:3] if cubic else d[:1]
        return v.ravel()


class Problem:
    def __init__(self,curves,train_targets,hold_targets,w=14,h=22,tol=.00125):
        self.native=Native(w,h);self.hold=MultiNative(w,h,HOLD);self.tol=tol
        self.params=tuple(Parameterization(c) for c in curves)
        self.cuts=np.r_[0,np.cumsum([p.x.size for p in self.params])]
        self.x=np.concatenate([p.x for p in self.params])
        self.train=tuple(np.asarray(y,dtype=float) for y in train_targets)
        self.held=tuple(np.asarray(y,dtype=float) for y in hold_targets)
        self.topologies=tuple(C.topology(C.region(c,tol)) for c in curves)
        self.keys=tuple(f'recovery/{i}' for i in range(len(curves)))
        self.guards=tuple(f'shifted-recovery/{i}' for i in range(len(curves)))
        self.domain=S.box(0,0,w,h)
        self.numerical_bound=4*max(w,h)
        self.ceiling=self.evaluate(self.x).guards.copy()
        self.signature=hashlib.sha256(b''.join(np.ascontiguousarray(x).tobytes() for x in [self.x,*self.train,*self.held])).hexdigest()

    def decode(self,x):
        x=np.asarray(x,dtype=float)
        if x.shape!=self.x.shape or not np.isfinite(x).all():raise ValueError('invalid joint parameter vector')
        return [p.curves(x[a:b]) for p,a,b in zip(self.params,self.cuts[:-1],self.cuts[1:])]

    def render(self,x):
        curves=self.decode(x);out=[]
        for i,c in enumerate(curves):
            ts=C.tessellate(c,self.tol);g=C.region(c,ts=ts);fine=C.region(c,self.tol/4)
            # Check actual sampled geometry, not control-point hull. No arbitrary
            # coordinate clipping or deletion of regions. Fine topology is a
            # convergence screen, not a proof about continuous self-intersection.
            if any(not v.is_valid or v.is_empty or C.topology(v)!=self.topologies[i] or not self.domain.covers(v) for v in (g,fine)):
                raise ValueError(f'invalid geometry or extent/{i}')
            out.append((c,ts,g,fine))
        return out

    def evaluate(self,x):
        rows=self.render(x);p={};g={}
        for i,(_,_,q,_) in enumerate(rows):
            p[self.keys[i]]=self.native.loss(q,self.train[i])
            g[self.guards[i]]=self.hold.loss(q,self.held[i])
        return Snapshot(p,g)

    def linearize(self,x):
        rows=self.render(x);p={};g={};J={};K={}
        for i,(c,ts,q,_) in enumerate(rows):
            a=self.native.render(q)-self.train[i];b=self.hold.render(q)-self.held[i]
            p[self.keys[i]]=float(np.square(a).sum())
            g[self.guards[i]]=float(np.square(b).sum()/len(self.hold.shifts))
            a0,b0=self.cuts[i:i+2]
            j=np.zeros_like(self.x);k=np.zeros_like(self.x)
            j[a0:b0]=self.params[i].gradient(C.gradient(self.native,c,ts,2*a))
            k[a0:b0]=self.params[i].gradient(C.gradient(self.hold,c,ts,2*b))
            J[self.keys[i]]=j;K[self.guards[i]]=k
        return Linearization(Snapshot(p,g),J,K)

    def frozen_value(self,x,reference):
        p={};g={}
        for i,(c,(_,ts,_,_)) in enumerate(zip(self.decode(x),reference)):
            q=C.region(c,ts=ts)
            p[self.keys[i]]=self.native.loss(q,self.train[i]);g[self.guards[i]]=self.hold.loss(q,self.held[i])
        return Snapshot(p,g)

    def advance(self,x,radius,full=False):
        n=len(x);b=np.full(n,self.numerical_bound)
        return step(x,radius,-b,b,np.ones(n),self.linearize,self.evaluate,self.ceiling,full=full)

    def checkpoint(self,x,radius,trace):
        return {'schema':1,'fixture_signature':self.signature,'x':x.tolist(),'radius':radius,'iteration':len(trace),'trace':trace}

    def resume(self,state):
        if state['schema']!=1 or state['fixture_signature']!=self.signature or state['iteration']!=len(state['trace']):raise ValueError('incompatible checkpoint')
        x=np.asarray(state['x']);r=float(state['radius']);trace=list(state['trace'])
        if not np.isfinite(r) or r<=0:raise ValueError('invalid radius')
        z=self.evaluate(x)
        if trace and (trace[-1]['after']['primary']!=z.primary or trace[-1]['after']['guards']!=z.guards):raise ValueError('checkpoint score mismatch')
        if any(v>self.ceiling[k] for k,v in z.guards.items()):raise ValueError('infeasible checkpoint')
        return x,r,trace

    def run(self,count,state=None):
        x,r,trace=(self.x.copy(),.25,[]) if state is None else self.resume(state)
        for _ in range(count):
            q=self.advance(x,r);x,r=q.x,q.radius;z=self.evaluate(x)
            trace.append({'accepted':q.accepted,'reason':q.reason,'radius':r,'after':{'primary':z.primary,'guards':z.guards},'trace':q.trace})
        return self.checkpoint(x,r,trace)
