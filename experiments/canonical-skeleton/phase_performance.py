"""Measured structural performance: exact reuse and parallel CPU work.

Original full-grid scorer remains the independent verification backend.
No geometry, transform-grid, phase, or acceptance criterion is removed.
"""
from collections import deque
from concurrent.futures import ThreadPoolExecutor,ProcessPoolExecutor
from functools import lru_cache
from fractions import Fraction
import multiprocessing as mp
import os
from time import perf_counter

import numpy as np
from scipy import ndimage as ndi
import shapely as S

import phase_robust_geometry as r

q=r.q
a=q.a
v=q.v
TOL=1e-6

def workers():
    n=len(os.sched_getaffinity(0)) if hasattr(os,"sched_getaffinity") else (os.cpu_count() or 1)
    try:
        with open("/sys/fs/cgroup/cpu.max") as f:quota,period=f.read().split()
        if quota!="max":n=min(n,max(1,int(quota)//int(period)))
    except (OSError,ValueError):pass
    return max(1,min(n,4))

@lru_cache(maxsize=4)
def matrices(grid):
    z=a.old.transform_matrices(grid)
    z.setflags(write=False)
    return z

@lru_cache(maxsize=4)
def possible_duplicates(grid):
    seen={};repeat=[];first=[]
    for i,(x,y,flip,angle) in enumerate(grid):
        key=Fraction(str(x))/Fraction(str(y)),flip,angle
        if key in seen:
            repeat.append(i);first.append(seen[key])
        else:seen[key]=i
    return np.asarray(repeat,np.intp),np.asarray(first,np.intp)

def compact(base,grid):
    # Uniform scale may cancel mathematically. Only remove rows whose
    # actual float32 pre-filter raster is bit-identical to an earlier row.
    repeat,first=possible_duplicates(grid)
    keep=np.ones(len(grid),bool)
    if len(repeat):
        bits=base.reshape(len(grid),-1).view(np.uint32)
        keep[repeat[np.all(bits[repeat]==bits[first],axis=1)]]=False
    ids=np.flatnonzero(keep)
    return base[ids],ids

def centered(points):
    points=np.asarray(points,dtype=float)
    if len(points)<2:raise v.engine.InvalidGeometry("degenerate visible skeleton")
    return np.ascontiguousarray(points-points.mean(0))

def descriptor(points,grid):
    # Same operations and float32 accumulation order as point_vectors.
    xy=np.einsum("tij,nj->tni",matrices(grid),points)
    radius=np.linalg.norm(xy,axis=2).max(1)
    if (radius<=1e-8).any():raise v.engine.InvalidGeometry("zero visible radius")
    xy=xy/radius[:,None,None]*11.75+15.75
    floor=np.floor(xy).astype(np.intp);f=xy-floor
    base=np.zeros((len(grid),a.old.S,a.old.S),np.float32)
    ids=np.arange(len(grid))[:,None]
    for dx in (0,1):
        for dy in (0,1):
            weight=(f[:,:,0] if dx else 1-f[:,:,0])*(f[:,:,1] if dy else 1-f[:,:,1])
            np.add.at(base,(ids,floor[:,:,1]+dy,floor[:,:,0]+dx),weight)
    base,keep=compact(base,grid)
    z=ndi.gaussian_filter(base,(0,1.15,1.15)).reshape(len(keep),-1)
    z/=np.maximum(np.linalg.norm(z,axis=1,keepdims=True),1e-9)
    return z,keep

def bounded_map(pool,fn,items,prefetch):
    if pool is None:
        for item in items:yield fn(item)
        return
    it=iter(items);pending=deque()
    for item in it:
        pending.append(pool.submit(fn,item))
        if len(pending)==prefetch:break
    while pending:
        result=pending.popleft().result()
        try:pending.append(pool.submit(fn,next(it)))
        except StopIteration:pass
        yield result

class Measurements:
    """Bounded last-table cache per channel; no persistent or historic data."""
    def __init__(self,threads=None):
        self.threads=max(0,workers()-2) if threads is None else threads
        self.grid=tuple(a.old.FINE)
        self.previous={};self.stats={};self.pool=None

    def __enter__(self):
        if self.threads:self.pool=ThreadPoolExecutor(max_workers=self.threads)
        return self

    def __exit__(self,*exc):
        if self.pool is not None:self.pool.shutdown(wait=True)

    def scores(self,channel,points):
        if tuple(a.old.FINE)!=self.grid:raise ValueError("transform grid changed")
        start=perf_counter();unique=[];index={};lookup=[]
        for p in points:
            z=centered(p);key=z.tobytes()
            if key not in index:
                index[key]=len(unique);unique.append(z)
            lookup.append(index[key])
        n=len(unique);prior=self.previous.get(channel);keys=list(index)
        old=np.array([i for i,k in enumerate(keys) if prior is not None and k in prior["index"]],np.intp)
        new=np.array([i for i,k in enumerate(keys) if prior is None or k not in prior["index"]],np.intp)
        old_ids=np.array([prior["index"][keys[i]] for i in old],np.intp)
        refs=np.empty((n,a.old.S*a.old.S),np.float32)
        scores=np.empty((n,n),np.float32);winner=np.empty((n,n),np.int32)
        if len(old):
            refs[old]=prior["refs"][old_ids]
            scores[np.ix_(old,old)]=prior["scores"][np.ix_(old_ids,old_ids)]
            winner[np.ix_(old,old)]=prior["winner"][np.ix_(old_ids,old_ids)]
        for i in new:refs[i]=descriptor(unique[i],(a.ID,))[0][0]
        old_set=set(old.tolist());all_ids=np.arange(n)
        sources=[j for j in range(n) if j not in old_set or len(new)]
        def make(j):
            z,ix=descriptor(unique[j],self.grid)
            return j,z,ix
        products=rows_kept=0
        for j,z,ix in bounded_map(self.pool,make,sources,max(1,2*self.threads)):
            rows=new if j in old_set else all_ids
            ref=refs if j not in old_set else refs[rows]
            sim=ref@z.T
            win=sim.argmax(axis=1)
            scores[rows,j]=sim[np.arange(len(rows)),win]
            winner[rows,j]=ix[win]
            rows_kept+=len(z);products+=len(rows)*len(z)
        self.previous[channel]={"index":index,"refs":refs,"scores":scores,"winner":winner}
        self.stats[channel]={"unique_centered":n,"reused_descriptions":len(old),
            "cached_directional_scores":len(old)**2,"fresh_directional_scores":n*n-len(old)**2,
            "full_transform_rows":len(sources)*len(self.grid),"scored_transform_rows":rows_kept,
            "dot_products":products,"uncached_dot_products":n*n*len(self.grid),
            "seconds":perf_counter()-start}
        return scores,winner,np.asarray(lookup),n

    def measure(self,options,phases=r.PHASES):
        self.stats={}
        return r.phase_tables(options,phases,score_fn=self.scores)

def pack(g):
    return S.to_wkb(g),float(S.get_precision(g))

def unpack(data):
    blob,precision=data
    z=S.from_wkb(blob)
    if precision:z=S.set_precision(z,precision,mode="pointwise")
    if S.to_wkb(z)!=blob or float(S.get_precision(z))!=precision:
        raise RuntimeError("geometry transport changed coordinates or precision")
    return z

def _affine(task):
    one,two=map(unpack,task)
    w=q.sr.affine.bidirectional(one,two,72)
    residual=min(z["residual"] for z in w.values())
    return {"residual":residual,"exact_control_tolerance_flag":residual<=q.sr.EXACT_CONTROL_TOL,
            "witnesses":w}

class AffinePool:
    def __init__(self,count=None):
        self.count=workers() if count is None else count
        self.pool=None

    def __enter__(self):
        self.env={k:os.environ.get(k) for k in ("OPENBLAS_NUM_THREADS","OMP_NUM_THREADS","MKL_NUM_THREADS")}
        for k in self.env:os.environ[k]="1"
        try:self.pool=ProcessPoolExecutor(max_workers=self.count,mp_context=mp.get_context("spawn"))
        except BaseException:
            self.restore_env()
            raise
        return self

    def restore_env(self):
        for k,value in self.env.items():
            if value is None:os.environ.pop(k,None)
            else:os.environ[k]=value

    def __exit__(self,*exc):
        try:
            if self.pool is not None:self.pool.shutdown(wait=True)
        finally:self.restore_env()

    def audit(self,ds,cache):
        regions=[d["region"] for d in ds]
        paths=[v.path(g) for g in regions]
        payload=[pack(g) for g in regions]
        todo={}
        for i,j in q.PAIRS:
            key=paths[i],paths[j]
            if key not in cache and key not in todo:todo[key]=(payload[i],payload[j])
        start=perf_counter()
        for key,result in zip(todo,self.pool.map(_affine,todo.values(),chunksize=1)):
            cache[key]=result
        rows=[{"pair":[i,j],**cache[paths[i],paths[j]]} for i,j in q.PAIRS]
        self.last={"new_pairs":len(todo),"cached_pairs":len(rows)-len(todo),
                   "workers":self.count,"seconds":perf_counter()-start}
        return {"pairs":rows,"tested":len(rows),"expected":len(q.PAIRS),
                "exact_flags":sum(z["exact_control_tolerance_flag"] for z in rows)}

def compare_rows(old,new,options):
    n1,b1,t1,k1,_=old;n2,b2,t2,k2,_=new
    if k1!=k2 or t1.shape!=t2.shape:raise RuntimeError("phase table coverage")
    diff=float(np.max(abs(t1-t2)))
    if diff>TOL or not np.array_equal(t1.astype(float)>q.sr.LIMIT,t2.astype(float)>q.sr.LIMIT):
        raise RuntimeError("phase tensor or flags changed")
    changed=0;error=0.;row_error=0.;cache={}
    for one,two in ((n1,n2),(b1,b2)):
        for key in k1:
            i,j,u,v=key;opts={i:options[i][u],j:options[j][v]}
            if len(one[key])!=len(two[key]):raise RuntimeError("channel coverage")
            for x,y in zip(one[key],two[key]):
                if x["channel"]!=y["channel"] or x["pair"]!=y["pair"]:raise RuntimeError("row identity")
                de=abs(x["similarity"]-y["similarity"]);row_error=max(row_error,de)
                if de>TOL or (x["similarity"]>q.sr.LIMIT)!=(y["similarity"]>q.sr.LIMIT):
                    raise RuntimeError("row score or flag changed")
                for field in ("flags","same_phase_flags","comparisons"):
                    if x.get(field)!=y.get(field):raise RuntimeError("row count changed")
                if abs(x.get("excess_sum",0.)-y.get("excess_sum",0.))>25*TOL:
                    raise RuntimeError("row excess changed")
                fields=("target","source","target_phase","source_phase","transform")
                if any(x[k]!=y[k] for k in fields):
                    changed+=1;name=y["channel"]
                    target=opts[y["target"]]["phases"][y["target_phase"]]["points"][name]
                    source=opts[y["source"]]["phases"][y["source_phase"]]["points"][name]
                    k=(target.tobytes(),source.tobytes(),y["transform"])
                    if k not in cache:
                        ref=a.old.point_vectors(target,[a.ID])[0]
                        z=a.old.point_vectors(source,[a.old.FINE[y["transform"]]])[0]
                        cache[k]=float(ref@z)
                    d=abs(cache[k]-x["similarity"]);error=max(error,d)
                    if d>TOL:raise RuntimeError("changed witness is not an equivalent maximum")
    return {"tensor_max_error":diff,"row_max_error":row_error,"flags_identical":True,
            "changed_witness_rows":changed,"changed_witness_max_error":error}

def verify_trial(trial,choice,nominal,robust,tensor,keys,*,original=None):
    options=[[z] for z in trial]
    if original is None:original=r.phase_tables(options)
    lookup={key:j for j,key in enumerate(keys)}
    selected_keys=[(i,j,0,0) for i,j in q.PAIRS]
    source=[(i,j,choice[i],choice[j]) for i,j in q.PAIRS]
    fast=({k:nominal[s] for k,s in zip(selected_keys,source)},
          {k:robust[s] for k,s in zip(selected_keys,source)},
          tensor[[lookup[s] for s in source]],selected_keys,{})
    report=compare_rows(original,fast,options)
    n,b,t,k,_=original
    zero=(0,)*q.N
    return q.group_rows(n,zero),q.group_rows(b,zero),r.group_scores(t,k,zero),report
