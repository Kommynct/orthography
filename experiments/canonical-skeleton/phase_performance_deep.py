"""Phase236: exact packed descriptors and parallel exported-ink extraction."""
from contextlib import contextmanager
from concurrent.futures import ProcessPoolExecutor
from collections import Counter
import copy
import multiprocessing as mp
import os
from time import perf_counter

import numpy as np
from scipy import ndimage as ndi
import shapely as S

import phase_performance as p
import phase_performance_next as n
import whole_path_restoration as w

q=p.q
r=p.r
a=p.a
v=p.v

def pack_descriptor(z,ix):
    """Store every nonzero IEEE float32 bit pattern, including signed zero."""
    bits=np.ascontiguousarray(z).view(np.uint32).reshape(-1)
    keep=bits!=0
    mask=np.packbits(keep)
    values=bits[keep]
    if mask.nbytes+values.nbytes>=z.nbytes:
        return (None,z,ix,z.shape)
    return (mask,values,ix,z.shape)

def unpack_descriptor(item):
    mask,values,ix,shape=item
    if mask is None:return values,ix
    size=int(np.prod(shape))
    keep=np.unpackbits(mask,count=size).astype(bool)
    bits=np.zeros(size,np.uint32)
    bits[keep]=values
    return bits.view(np.float32).reshape(shape),ix

def descriptor_bytes(item):
    mask,values,ix,_=item
    return (0 if mask is None else mask.nbytes)+values.nbytes+ix.nbytes

class PackedMeasurements(n.CachedMeasurements):
    """Same exact full-grid dot products; compress only stored descriptors."""
    def begin_channel(self,channel):
        pass

    def generate_descriptor(self,channel,key,points):
        return (*p.descriptor(points,self.grid),None)

    def preserve_auxiliary(self,channel,key,aux):
        pass

    def end_channel(self,channel,had_sources):
        return {}

    def scores(self,channel,points):
        if tuple(a.old.FINE)!=self.grid:raise ValueError("transform grid changed")
        start=perf_counter();unique=[];index={};lookup=[]
        for points_j in points:
            z=p.centered(points_j);key=z.tobytes()
            if key not in index:
                index[key]=len(unique);unique.append(z)
            lookup.append(index[key])
        count=len(unique);prior=self.previous.get(channel);keys=list(index)
        old=np.array([i for i,k in enumerate(keys) if prior is not None and k in prior["index"]],np.intp)
        new=np.array([i for i,k in enumerate(keys) if prior is None or k not in prior["index"]],np.intp)
        old_ids=np.array([prior["index"][keys[i]] for i in old],np.intp)
        refs=np.empty((count,a.old.S*a.old.S),np.float32)
        scores=np.empty((count,count),np.float32);winner=np.empty((count,count),np.int32)
        if len(old):
            refs[old]=prior["refs"][old_ids]
            scores[np.ix_(old,old)]=prior["scores"][np.ix_(old_ids,old_ids)]
            winner[np.ix_(old,old)]=prior["winner"][np.ix_(old_ids,old_ids)]
        for i in new:refs[i]=p.descriptor(unique[i],(a.ID,))[0][0]
        old_set=set(old.tolist());all_ids=np.arange(count)
        sources=[j for j in range(count) if j not in old_set or len(new)]
        self.begin_channel(channel)
        previous_bytes=sum(descriptor_bytes(item) for cache in self.transformed.values() for item in cache.values())
        next_cache={};next_bytes=0;full=False;hits=Counter()
        products=rows_kept=0
        descriptor_seconds=score_seconds=pack_seconds=0.

        def find(key):
            for cache in self.transformed.values():
                if key in cache:return cache[key]
            return None
        def remember(key,item):
            nonlocal next_bytes,full
            if full:return
            size=descriptor_bytes(item)
            if next_bytes+size>self.per_channel:
                full=True;return
            next_cache[key]=item;next_bytes+=size
        if not sources:
            for key in keys:
                item=find(key)
                if item is not None:remember(key,item)
        for j in sources:
            began=perf_counter();key=keys[j]
            item=find(key);aux=None
            if item is None:
                z,ix,aux=self.generate_descriptor(channel,key,unique[j]);hits["cache_misses"]+=1
            else:
                z,ix=unpack_descriptor(item);hits["cache_hits"]+=1
            descriptor_seconds+=perf_counter()-began
            if not full:
                began=perf_counter()
                remember(key,pack_descriptor(z,ix) if item is None else item)
                pack_seconds+=perf_counter()-began
            if aux is not None and key not in next_cache:
                self.preserve_auxiliary(channel,key,aux)
            rows=new if j in old_set else all_ids
            ref=refs if j not in old_set else refs[rows]
            began=perf_counter();val,win=n.dense_maxima(ref,z)
            score_seconds+=perf_counter()-began
            scores[rows,j]=val;winner[rows,j]=ix[win]
            rows_kept+=len(z);products+=len(rows)*len(z)
        self.transformed[channel]=next_cache
        cache_bytes=sum(descriptor_bytes(item) for cache in self.transformed.values() for item in cache.values())
        if cache_bytes>self.budget:raise RuntimeError("packed cache budget exceeded")
        self.previous[channel]={"index":index,"refs":refs,"scores":scores,"winner":winner}
        self.stats[channel]={"unique_centered":count,"reused_descriptions":len(old),
            "cached_directional_scores":len(old)**2,"fresh_directional_scores":count*count-len(old)**2,
            "full_transform_rows":len(sources)*len(self.grid),"scored_transform_rows":rows_kept,
            "dot_products":products,"uncached_dot_products":count*count*len(self.grid),
            "cache_hits":hits["cache_hits"],"cache_misses":hits["cache_misses"],
            "cache_entries":len(next_cache),"cache_bytes_conservative":cache_bytes,
            "peak_cache_bytes_conservative":previous_bytes+next_bytes,
            "cache_budget":self.budget,"descriptor_worker_seconds":descriptor_seconds,
            "pack_seconds":pack_seconds,"score_seconds":score_seconds}
        self.stats[channel].update(self.end_channel(channel,bool(sources)))
        self.stats[channel]["seconds"]=perf_counter()-start
        return scores,winner,np.asarray(lookup),count

def init_packed_worker(budget,channels):
    n._channel_scorer=PackedMeasurements(threads=0,budget=budget,channels=channels)

class PackedChannels(n.ParallelChannelMeasurements):
    def __init__(self,count=None,budget=None):
        super().__init__(count=count,cache=True,budget=budget)
        if self.budget<0:raise ValueError("negative packed cache budget")
    def __enter__(self):
        self.env={k:os.environ.get(k) for k in ("OPENBLAS_NUM_THREADS","OMP_NUM_THREADS","MKL_NUM_THREADS")}
        for k in self.env:os.environ[k]="1"
        try:
            self.assignment={name:i%self.count for i,name in enumerate(a.CHANNELS)}
            for i in range(self.count):
                channels=sum(j==i for j in self.assignment.values())
                budget=(self.budget//len(a.CHANNELS))*channels
                self.pools.append(ProcessPoolExecutor(max_workers=1,
                    mp_context=mp.get_context("spawn"),initializer=init_packed_worker,
                    initargs=(budget,channels)))
            return self
        except BaseException:
            self.__exit__(None,None,None);raise

@contextmanager
def ink_filters(ink):
    """Reuse identical Gaussian filtering of this exact immutable ink array."""
    original=ndi.gaussian_filter;cache={}
    def gaussian(z,sigma,*args,**kwargs):
        if z is not ink or args or kwargs or not np.isscalar(sigma):
            return original(z,sigma,*args,**kwargs)
        key=float(sigma)
        if key not in cache:cache[key]=original(z,sigma)
        return cache[key]
    ndi.gaussian_filter=gaussian
    try:yield
    finally:ndi.gaussian_filter=original

def describe_export(path,bounds,topology):
    """Original visible-description arithmetic, using actual exported SVG.

    Only the immutable path and measured metadata cross the worker boundary.
    The parent retains the original GEOS object and precision model.
    """
    ink=v.raster(path,q.c.CFG["analysis_px"])
    with ink_filters(ink):
        quality=q.sr.body_rows(ink,a.ADV)
        quality.update(generated_axis=None,vector_topology=list(topology),
                       bounds=list(bounds),axes={})
        stages=v.engine.observer_skeleton_stages(ink,q.c.CFG)
        pts={};maps={}
        for size,(raw,mini) in zip(q.sr.SIZES,stages):
            physical=a.vc.inverse_frame(ink,size)
            scale=1./(physical([1.,1.])-physical([0.,0.]))
            for kind,mask in (("raw",raw),("minimized",mini)):
                name=f"{size}/{kind}"
                points=np.argwhere(mask)[:,::-1].astype(float)
                if len(points)<2:raise ValueError("degenerate "+name)
                pts[name]=points;maps[name]=(physical(points[:,::-1]),scale)
                quality["axes"][name]=q.sr.axis_rows(ink,mask,size,a.ADV)
    return {"ink":ink,"quality":quality,"points":pts,"physical":maps,"stages":stages}

def init_visible_worker(fast_dp):
    if fast_dp:
        import description_models
        import fast_description_models
        description_models.describe_chain=fast_description_models.describe_chain

def describe_task(key):
    try:return {"description":describe_export(*key)}
    except (ValueError,v.engine.InvalidGeometry,S.errors.GEOSException) as exc:
        return {"error":str(exc)}

def region_key(z):
    return v.path(z),tuple(z.bounds),tuple(v.curves.topology(z))

class VisiblePool:
    """Persistent exported-ink workers; parent owns every geometry operation."""
    def __init__(self,count=None,fast_dp=False):
        self.count=p.workers() if count is None else count
        self.fast_dp=fast_dp
        self.pool=None
    def __enter__(self):
        self.env={k:os.environ.get(k) for k in ("OPENBLAS_NUM_THREADS","OMP_NUM_THREADS","MKL_NUM_THREADS")}
        for k in self.env:os.environ[k]="1"
        try:
            self.pool=ProcessPoolExecutor(max_workers=self.count,mp_context=mp.get_context("spawn"),
                initializer=init_visible_worker,initargs=(self.fast_dp,))
            return self
        except BaseException:
            self.__exit__(None,None,None);raise
    def __exit__(self,*exc):
        try:
            if self.pool is not None:self.pool.shutdown(wait=True)
        finally:
            self.pool=None
            for k,value in self.env.items():
                if value is None:os.environ.pop(k,None)
                else:os.environ[k]=value

    def original_groups(self,trials,phases=r.PHASES):
        # Original uncached scorer, numeric-only transport, all requested phases.
        return list(self.pool.map(n.original_group_table,
                                  map(n.numeric_options,trials),[phases]*len(trials),chunksize=1))

    def materialize(self,tasks,*,capture_errors=False):
        original_visible=q.visible_description;original_axis=a.describe
        out=[];pending={}
        submitted=reused=0
        def submit(z):
            nonlocal submitted,reused
            key=region_key(z)
            if key not in pending:
                pending[key]=self.pool.submit(describe_task,key);submitted+=1
            else:reused+=1
            return pending[key]
        def visible(z):
            # Use copies of numeric results for independent proposal records.
            result=submit(z).result()
            if "error" in result:raise ValueError(result["error"])
            d=copy.deepcopy(result["description"]);d["region"]=z
            return d
        def axis(g,*,allow_disconnected=False,region_override=None):
            if region_override is None:
                return original_axis(g,allow_disconnected=allow_disconnected)
            z=region_override
            if z.is_empty or not z.is_valid:raise ValueError("invalid vector sweep")
            d=visible(z);aq=a.axis_quality(g)
            aq["coverage"]=float(z.area/max(aq["ideal_area"],1e-9))
            d["quality"]["generated_axis"]=aq
            points=a.axis_points(g)
            d["points"]={"axis":points,**d["points"]}
            d["physical"]={"axis":(points,np.ones(2)),**d["physical"]}
            return d
        # Limit in-flight numeric descriptions and memoized geometry by batch.
        # Speculatively prepare every phase; a failed preparation is handled
        # by the unchanged original materializer, not silently removed.
        with n.geometry_optimizations(vectorized=True):
            q.visible_description=visible;a.describe=axis
            try:
                for begin in range(0,len(tasks),max(4,2*self.count)):
                    batch=tasks[begin:begin+max(4,2*self.count)]
                    pending={}
                    for s,_,_,_ in batch:
                        for phase in r.PHASES:
                            try:
                                state=s if phase==(0.,0.) else q.translated(s,np.asarray(phase))
                                z=state.region(v.FINE_TOL)
                                if not z.is_empty and z.is_valid:submit(z)
                            except (ValueError,v.engine.InvalidGeometry,S.errors.GEOSException):
                                continue
                    for task in batch:
                        try:out.append(w.materialize(*task))
                        except (ValueError,v.engine.InvalidGeometry,S.errors.GEOSException) as exc:
                            if not capture_errors:raise
                            out.append({"materialization_error":str(exc)})
                    # Consume speculative work even when nominal rejection
                    # makes its descriptions unnecessary to the result.
                    for future in pending.values():future.result()
            finally:
                q.visible_description=original_visible;a.describe=original_axis
        self.last={"submitted_descriptions":submitted,"exact_path_reuses":reused}
        return out
