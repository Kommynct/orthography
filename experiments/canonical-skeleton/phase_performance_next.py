"""Experimental performance controls. No change to the admitted scorer."""
from collections import Counter
from contextlib import contextmanager
from functools import lru_cache
from concurrent.futures import ProcessPoolExecutor,ThreadPoolExecutor
import math
import multiprocessing as mp
import os
from time import perf_counter

import numpy as np
from scipy.fft import dctn
import shapely as S

import phase_performance as p
import whole_path_restoration as w

q=p.q
r=p.r
a=p.a
v=p.v
m=w.m
MIB=1024**2
# Conservative allowance for float32 projected and original 1024-term dot
# products (including rounding of projected coefficients), not a similarity
# threshold. Bounds are only used to locate possible full-grid maxima.
GUARD=2.5e-4

def memory_limit():
    physical=os.sysconf("SC_PAGE_SIZE")*os.sysconf("SC_PHYS_PAGES")
    try:
        with open("/sys/fs/cgroup/memory.max") as f:value=f.read().strip()
        if value!="max":physical=min(physical,int(value))
    except (OSError,ValueError):pass
    return physical

def projection(z):
    # Orthogonal low-frequency projection of the actual normalized raster.
    # Explicitly measure omitted energy, not an assumed Gaussian bandlimit.
    x=np.asarray(z,dtype=np.float64).reshape(-1,32,32)
    d=dctn(x,axes=(-2,-1),norm="ortho")
    low=np.ascontiguousarray(d[:,:16,:16].reshape(len(x),-1),dtype=np.float32)
    tail=np.sqrt(np.sum(d[:,16:,:]**2,axis=(1,2))+
                 np.sum(d[:,:16,16:]**2,axis=(1,2)))
    norm=np.linalg.norm(x.reshape(len(x),-1),axis=1)
    if not np.isfinite(norm).all() or np.max(norm)>1.001:
        raise ValueError("projection requires finite normalized descriptors")
    return low,tail

def dense_maxima(ref,z):
    sim=ref@z.T
    win=sim.argmax(axis=1)
    return sim[np.arange(len(ref)),win],win

def bounded_maxima(ref,projected,z):
    low,tail=projected
    zl,zt=projection(z)
    coarse=(low@zl.T).astype(np.float64)
    radius=tail[:,None]*zt[None,:]+GUARD
    lower=np.max(coarse-radius,axis=1)
    rows,cols=np.nonzero(coarse+radius>=lower[:,None])
    total=len(ref)*len(z)
    stats={"possible_pairs":total,"candidate_pairs":len(rows),"screened_pairs":0,
           "dense_fallbacks":0,"threshold_fallbacks":0}
    # Avoid expensive gather/verification on difficult, broad candidate sets.
    if len(rows)>.025*total:
        stats["dense_fallbacks"]=1
        return (*dense_maxima(ref,z),stats)
    values=np.empty(len(rows),np.float32)
    for j in range(0,len(rows),2048):
        stop=min(j+2048,len(rows))
        values[j:stop]=np.einsum("ij,ij->i",ref[rows[j:stop]],z[cols[j:stop]])
    best=np.full(len(ref),-np.inf,np.float32)
    np.maximum.at(best,rows,values)
    win=np.full(len(ref),len(z),np.intp)
    ties=values==best[rows]
    np.minimum.at(win,rows[ties],cols[ties])
    if np.any(win==len(z)) or not np.isfinite(best).all():
        raise RuntimeError("incomplete bounded maximum")
    # Near a hard threshold use the original complete dense matrix, not a
    # projected decision or a differently accumulated candidate dot product.
    if np.any(abs(best.astype(float)-q.sr.LIMIT)<=2*GUARD):
        stats["dense_fallbacks"]=1
        stats["threshold_fallbacks"]=1
        return (*dense_maxima(ref,z),stats)
    stats["screened_pairs"]=total-len(rows)
    return best,win,stats

class CachedMeasurements(p.Measurements):
    """Exact centered keys, bounded immutable transform cache, full row coverage.

    Projected maxima are opt-in experimental only; original independent
    uncached shortlist and nine-phase verification must remain unchanged.
    """
    def __init__(self,threads=None,budget=None,projected=False,channels=None):
        super().__init__(threads)
        self.budget=min(4096*MIB,memory_limit()//4) if budget is None else budget
        if self.budget<0:raise ValueError("negative descriptor budget")
        self.per_channel=self.budget//(len(a.CHANNELS) if channels is None else channels)
        self.transformed={}
        self.projected=projected

    def scores(self,channel,points):
        if tuple(a.old.FINE)!=self.grid:raise ValueError("transform grid changed")
        start=perf_counter();unique=[];index={};lookup=[]
        for points_j in points:
            z=p.centered(points_j);key=z.tobytes()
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
        for i in new:refs[i]=p.descriptor(unique[i],(a.ID,))[0][0]
        old_set=set(old.tolist());all_ids=np.arange(n)
        sources=[j for j in range(n) if j not in old_set or len(new)]
        projected=projection(refs) if self.projected else None
        # Cache a deterministic prefix of the measured domain, preserving
        # early incumbent/retained options rather than FIFO-thrashing on the
        # expanded table. Count worst-case dense bytes, including indices.
        max_entry=len(self.grid)*(a.old.S*a.old.S*4+np.dtype(np.intp).itemsize)
        desired=set(keys[:self.per_channel//max_entry])
        next_cache={};hits=Counter();measure=Counter()
        for key in desired:
            for cache in self.transformed.values():
                if key in cache:
                    next_cache[key]=cache[key];break
        def make(j):
            began=perf_counter()
            key=keys[j]
            for cache in self.transformed.values():
                if key in cache:
                    return j,*cache[key],True,perf_counter()-began
            z,ix=p.descriptor(unique[j],self.grid)
            z.setflags(write=False);ix.setflags(write=False)
            return j,z,ix,False,perf_counter()-began
        products=rows_kept=0;descriptor_worker_seconds=score_seconds=0.
        for j,z,ix,hit,elapsed in p.bounded_map(self.pool,make,sources,max(1,2*self.threads)):
            descriptor_worker_seconds+=elapsed
            hits["cache_hits" if hit else "cache_misses"]+=1
            if keys[j] in desired:next_cache[keys[j]]=(z,ix)
            rows=new if j in old_set else all_ids
            ref=refs if j not in old_set else refs[rows]
            began=perf_counter()
            if projected is None:
                val,win=dense_maxima(ref,z)
            else:
                pr=projected if j not in old_set else (projected[0][rows],projected[1][rows])
                val,win,stats=bounded_maxima(ref,pr,z)
                measure.update(stats)
            score_seconds+=perf_counter()-began
            scores[rows,j]=val;winner[rows,j]=ix[win]
            rows_kept+=len(z);products+=len(rows)*len(z)
        # The cache for one channel is replaced atomically after all workers
        # have finished reading the old immutable cache. At most one extra
        # channel's quota is transiently live; shared objects are overcounted.
        self.transformed[channel]=next_cache
        cache_bytes=sum(z.nbytes+ix.nbytes for cache in self.transformed.values() for z,ix in cache.values())
        if cache_bytes>self.budget:raise RuntimeError("descriptor budget exceeded")
        self.previous[channel]={"index":index,"refs":refs,"scores":scores,"winner":winner}
        self.stats[channel]={"unique_centered":n,"reused_descriptions":len(old),
            "cached_directional_scores":len(old)**2,"fresh_directional_scores":n*n-len(old)**2,
            "full_transform_rows":len(sources)*len(self.grid),"scored_transform_rows":rows_kept,
            "dot_products":products,"uncached_dot_products":n*n*len(self.grid),
            "cache_hits":hits["cache_hits"],"cache_misses":hits["cache_misses"],
            "cache_bytes_conservative":cache_bytes,"cache_budget":self.budget,
            "projected":self.projected,**measure,"descriptor_worker_seconds":descriptor_worker_seconds,
            "score_seconds":score_seconds,"seconds":perf_counter()-start}
        return scores,winner,np.asarray(lookup),n

def vector_sweep(points,radii,tol=v.TOL):
    """Same subdivision, disk resolution, pair union/hull and final union."""
    p0,r0=np.asarray(points,float),np.asarray(radii,float)
    if p0.shape!=(4,2) or r0.shape!=(4,) or min(r0)<=0:
        raise ValueError("invalid sweep")
    pending=[(p0,r0)];ends=[];radii=[]
    resolution=max(4,math.ceil(math.pi/(4*math.acos(1-min(.99,tol/(2*max(r0)))))))
    while pending:
        a0,b0=pending.pop()
        line=np.asarray(v.c.line(a0[0],a0[-1]))
        lr=np.linspace(b0[0],b0[-1],4)
        error=float(np.max(np.linalg.norm(a0-line,axis=1)+abs(b0-lr)))
        if error>tol/2:
            l,h=v.x.split_cubic(a0,.5)
            u,z=v.x.split_cubic(b0,.5)
            pending.extend(((h,z),(l,u)))
            continue
        ends.extend((a0[0],a0[-1]));radii.extend((b0[0],b0[-1]))
    disks=S.buffer(S.points(np.asarray(ends)),np.asarray(radii),quad_segs=resolution)
    pieces=S.convex_hull(S.union_all(disks.reshape(-1,2),axis=1))
    return v.polygonal(S.union_all(pieces))

@contextmanager
def geometry_optimizations(vectorized=False):
    """Scoped exact memoization; original functions remain reference controls."""
    original_sweep=v.sweep;original_region=a.region;original_samples=m.actual_samples
    @lru_cache(maxsize=256)
    def sweep(pb,rb,tol):
        fn=vector_sweep if vectorized else original_sweep
        return fn(np.frombuffer(pb,np.float64).reshape(4,2),
                            np.frombuffer(rb,np.float64),tol)
    def sweep_call(points,radii,tol=v.TOL):
        points=np.asarray(points,float);radii=np.asarray(radii,float)
        if points.shape!=(4,2) or radii.shape!=(4,):
            return original_sweep(points,radii,tol)
        return sweep(points.tobytes(),radii.tobytes(),tol)
    @lru_cache(maxsize=96)
    def region(nb,edges,hb,tol,allow_disconnected):
        g=a.Graph(np.frombuffer(nb,np.float64).reshape(-1,3),edges,
                  np.frombuffer(hb,np.float64).reshape(-1,2,2))
        return original_region(g,tol,allow_disconnected=allow_disconnected)
    def region_call(g,tol=v.TOL,*,allow_disconnected=False):
        return region(np.asarray(g.nodes,float).tobytes(),g.edges,
                      np.asarray(g.handles,float).tobytes(),tol,allow_disconnected)
    @lru_cache(maxsize=48)
    def samples(ib,ishape,itype,size,mb,mshape,mtype):
        return original_samples(np.frombuffer(ib,np.dtype(itype)).reshape(ishape),size,
                                np.frombuffer(mb,np.dtype(mtype)).reshape(mshape))
    def samples_call(ink,size,mask):
        return samples(ink.tobytes(),ink.shape,ink.dtype.str,size,
                       mask.tobytes(),mask.shape,mask.dtype.str)
    v.sweep=sweep_call;a.region=region_call;m.actual_samples=samples_call
    try:yield
    finally:
        v.sweep=original_sweep;a.region=original_region;m.actual_samples=original_samples

def materialize_task(task):
    return w.materialize(*task)

def optimized_materialize(tasks,*,threads=0,vectorized=False):
    # Geometry remains in the same process. A translated precision-model
    # geometry cannot always be round-tripped via WKB + set_precision.
    # Scope the original-function replacement outside all thread lifetimes.
    with geometry_optimizations(vectorized):
        if not threads:
            return [materialize_task(task) for task in tasks]
        with ThreadPoolExecutor(max_workers=threads) as pool:
            return list(p.bounded_map(pool,materialize_task,tasks,2*threads))

@contextmanager
def profile_materialization(stats):
    # Inclusive timings (nested calls overlap), serial baseline only.
    targets=((v,"sweep"),(a,"region"),(v,"raster"),(a,"describe"),
             (q,"visible_description"),(q,"physical"),(m,"coherence"),
             (m,"actual_samples"),(w,"persistence"))
    originals=[]
    def instrument(fn,key):
        def call(*args,**kwargs):
            start=perf_counter()
            try:return fn(*args,**kwargs)
            finally:
                row=stats.setdefault(key,{"calls":0,"inclusive_seconds":0.})
                row["calls"]+=1;row["inclusive_seconds"]+=perf_counter()-start
        return call
    try:
        for module,name in targets:
            fn=getattr(module,name)
            originals.append((module,name,fn))
            setattr(module,name,instrument(fn,module.__name__+"."+name))
        yield
    finally:
        for module,name,fn in originals:setattr(module,name,fn)

def channel_points(options,phases,name):
    result=[]
    for block in options:
        for option in block:
            ds=option["phases"]
            if len(ds)!=len(phases):raise ValueError("incomplete phase description")
            for d in (ds[:1] if name=="axis" else ds):
                if name not in d["points"]:
                    if name=="axis":continue
                    raise ValueError("missing visible channel")
                result.append(d["points"][name])
    return result

_channel_scorer=None

def init_channel_worker(budget,channels,cache):
    global _channel_scorer
    _channel_scorer=(CachedMeasurements(threads=0,budget=budget,channels=channels)
                     if cache else p.Measurements(threads=0))

def score_channel(name,points):
    result=_channel_scorer.scores(name,points)
    return result,_channel_scorer.stats[name]

class ParallelChannelMeasurements:
    """Independent numeric-only channel workers with persistent exact caches."""
    def __init__(self,count=None,cache=False,budget=None):
        self.count=p.workers() if count is None else count
        self.count=max(1,min(self.count,len(a.CHANNELS)))
        self.cache=cache
        self.budget=min(4096*MIB,memory_limit()//4) if budget is None else budget
        self.pools=[]
        self.stats={}

    def __enter__(self):
        self.env={k:os.environ.get(k) for k in ("OPENBLAS_NUM_THREADS","OMP_NUM_THREADS","MKL_NUM_THREADS")}
        for k in self.env:os.environ[k]="1"
        try:
            self.assignment={name:i%self.count for i,name in enumerate(a.CHANNELS)}
            for i in range(self.count):
                channels=sum(j==i for j in self.assignment.values())
                budget=(self.budget//len(a.CHANNELS))*channels
                self.pools.append(ProcessPoolExecutor(max_workers=1,
                    mp_context=mp.get_context("spawn"),initializer=init_channel_worker,
                    initargs=(budget,channels,self.cache)))
            return self
        except BaseException:
            self.__exit__(None,None,None)
            raise

    def __exit__(self,*exc):
        try:
            for pool in self.pools:pool.shutdown(wait=True)
        finally:
            self.pools=[]
            for k,value in self.env.items():
                if value is None:os.environ.pop(k,None)
                else:os.environ[k]=value

    def measure(self,options,phases=r.PHASES):
        self.stats={}
        inputs={name:channel_points(options,phases,name) for name in a.CHANNELS}
        futures={name:self.pools[self.assignment[name]].submit(score_channel,name,points)
                 for name,points in inputs.items() if points}
        def score(name,points):
            if len(points)!=len(inputs[name]) or any(x is not y for x,y in zip(points,inputs[name])):
                raise RuntimeError("parallel channel input order changed")
            value,stats=futures.pop(name).result()
            self.stats[name]=stats
            return value
        result=r.phase_tables(options,phases,score_fn=score)
        if futures:raise RuntimeError("unconsumed parallel channel result")
        return result

def numeric_options(trial):
    return [[{"phases":[{"points":d["points"]} for d in option["phases"]]}]
            for option in trial]

def original_group_table(options,phases=r.PHASES):
    import scalable_joint_search as scale
    with scale.inventory_size(len(options)):
        return r.phase_tables(options,phases)

def parallel_original_groups(groups,phases=r.PHASES):
    """Independent, uncached full original scorer for complete groups."""
    env={k:os.environ.get(k) for k in ("OPENBLAS_NUM_THREADS","OMP_NUM_THREADS","MKL_NUM_THREADS")}
    for k in env:os.environ[k]="1"
    try:
        with ProcessPoolExecutor(max_workers=p.workers(),mp_context=mp.get_context("spawn")) as pool:
            return list(pool.map(original_group_table,groups,[phases]*len(groups),chunksize=1))
    finally:
        for k,value in env.items():
            if value is None:os.environ.pop(k,None)
            else:os.environ[k]=value

def compare_materialized(old,new):
    """Exact geometry/raster/point/flag parity; tight scalar parity."""
    if isinstance(old,np.ndarray):
        if not isinstance(new,np.ndarray) or old.dtype!=new.dtype or not np.array_equal(old,new):
            raise RuntimeError("materialization array changed")
        return 0.
    if isinstance(old,S.Geometry):
        if p.pack(old)!=p.pack(new):raise RuntimeError("materialization geometry or precision changed")
        return 0.
    if isinstance(old,dict):
        if old.keys()!=new.keys():raise RuntimeError("materialization fields changed")
        return max((compare_materialized(old[k],new[k]) for k in old if k!="s"),default=0.)
    if isinstance(old,(list,tuple)):
        if len(old)!=len(new):raise RuntimeError("materialization length changed")
        return max((compare_materialized(x,y) for x,y in zip(old,new)),default=0.)
    if isinstance(old,(float,np.floating)):
        delta=abs(old-new)
        if not np.isfinite(delta) or delta>1e-9:raise RuntimeError("materialization scalar changed")
        return float(delta)
    if old!=new:raise RuntimeError("materialization categorical value changed")
    return 0.
