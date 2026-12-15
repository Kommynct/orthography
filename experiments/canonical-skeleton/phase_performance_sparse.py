"""Exact sparse filtering and bounded two-tier descriptor cache controls.

The original scorer and admitted Phase237 backend remain independent.
"""
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
import multiprocessing as mp
import os
from time import perf_counter

import numpy as np
from scipy import ndimage as ndi

import phase_performance as p
import phase_performance_next as n
import phase_performance_deep as d

a=p.a
r=p.r
v=p.v

def splat(points,grid):
    # Identical transform, radius, rounding and ordered accumulation.
    xy=np.einsum("tij,nj->tni",p.matrices(grid),points)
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
    return p.compact(base,grid)

def active_filter(z,axis):
    # Gaussian is separable and independent along each line. Omit only
    # identically zero input lines; those produce identically zero output.
    # All splat and filtered values are nonnegative finite float32.
    view=np.moveaxis(z,axis,-1)
    lines=np.ascontiguousarray(view).reshape(-1,view.shape[-1])
    active=np.any(lines,axis=1)
    result=np.zeros_like(lines)
    result[active]=ndi.gaussian_filter1d(lines[active],1.15,axis=-1,
                                        mode="reflect",truncate=4.0)
    return np.ascontiguousarray(np.moveaxis(result.reshape(view.shape),-1,axis))

def normalized(z):
    z=z.reshape(len(z),-1)
    z/=np.maximum(np.linalg.norm(z,axis=1,keepdims=True),1e-9)
    return z

def sparse_descriptor(points,grid):
    base,ix=splat(points,grid)
    return normalized(active_filter(active_filter(base,1),2)),ix

class SparseMeasurements(d.PackedMeasurements):
    """Full float32 scores; optional exact intermediate cache for overflow."""

    def __init__(self,*,budget,channels,tier=None):
        if tier not in (None,"splat","vertical"):raise ValueError("unknown auxiliary tier")
        self.tier=tier
        self.total_budget=budget
        self.aux_budget=budget//2 if tier else 0
        self.aux_per_channel=self.aux_budget//channels
        super().__init__(threads=0,budget=budget-self.aux_budget,channels=channels)
        self.auxiliary={}
        self._next={}
        self._next_bytes=0
        self._full=False
        self._metrics=Counter()

    def begin_channel(self,channel):
        self._next={}
        self._next_bytes=0
        self._full=False
        self._metrics=Counter()

    def generate_descriptor(self,channel,key,points):
        start=perf_counter()
        item=None
        if self.tier:
            for cache in self.auxiliary.values():
                if key in cache:item=cache[key];break
        if item is None:
            base,ix=splat(points,self.grid)
            self._metrics["splat_misses"]+=1
            self._metrics["splat_seconds"]+=perf_counter()-start
            start=perf_counter()
            vertical=active_filter(base,1)
            self._metrics["vertical_seconds"]+=perf_counter()-start
            aux=(base,ix) if self.tier=="splat" else (vertical,ix) if self.tier=="vertical" else None
        else:
            base,ix=d.unpack_descriptor(item)
            self._metrics["aux_hits"]+=1
            self._metrics["aux_unpack_seconds"]+=perf_counter()-start
            if self.tier=="splat":
                start=perf_counter()
                vertical=active_filter(base,1)
                self._metrics["vertical_seconds"]+=perf_counter()-start
            else:vertical=base
            aux=item
        start=perf_counter()
        z=normalized(active_filter(vertical,2))
        self._metrics["horizontal_normalize_seconds"]+=perf_counter()-start
        return z,ix,aux

    def preserve_auxiliary(self,channel,key,aux):
        if self._full:return
        start=perf_counter()
        item=d.pack_descriptor(*aux) if len(aux)==2 else aux
        size=d.descriptor_bytes(item)
        if self._next_bytes+size>self.aux_per_channel:
            self._full=True
        else:
            self._next[key]=item
            self._next_bytes+=size
        self._metrics["aux_pack_seconds"]+=perf_counter()-start

    def end_channel(self,channel,had_sources):
        previous=sum(d.descriptor_bytes(item) for cache in self.auxiliary.values() for item in cache.values())
        peak=previous+self._next_bytes
        if had_sources:self.auxiliary[channel]=self._next
        used=sum(d.descriptor_bytes(item) for cache in self.auxiliary.values() for item in cache.values())
        if used>self.aux_budget:raise RuntimeError("auxiliary cache budget exceeded")
        return {"auxiliary_tier":self.tier,"auxiliary_bytes":used,
                "auxiliary_peak_bytes_conservative":peak,"auxiliary_budget":self.aux_budget,
                "total_cache_budget":self.total_budget,
                "auxiliary_entries":len(self.auxiliary.get(channel,{})),
                **self._metrics}

def init_worker(budget,channels,tier):
    n._channel_scorer=SparseMeasurements(budget=budget,channels=channels,tier=tier)

class SparseChannels(d.PackedChannels):
    def __init__(self,*,budget,tier=None,count=None):
        super().__init__(count=count,budget=budget)
        self.tier=tier

    def __enter__(self):
        self.env={k:os.environ.get(k) for k in ("OPENBLAS_NUM_THREADS","OMP_NUM_THREADS","MKL_NUM_THREADS")}
        for k in self.env:os.environ[k]="1"
        try:
            self.assignment={name:i%self.count for i,name in enumerate(a.CHANNELS)}
            for i in range(self.count):
                channels=sum(j==i for j in self.assignment.values())
                budget=(self.budget//len(a.CHANNELS))*channels
                self.pools.append(ProcessPoolExecutor(max_workers=1,
                    mp_context=mp.get_context("spawn"),initializer=init_worker,
                    initargs=(budget,channels,self.tier)))
            return self
        except BaseException:
            self.__exit__(None,None,None);raise
