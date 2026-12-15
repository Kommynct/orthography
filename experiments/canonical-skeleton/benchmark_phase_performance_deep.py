"""Frozen exact-cache and exported-ink optimization controls, no synthesis."""
import json
import os
from pathlib import Path
import sys
from time import perf_counter
import traceback

import numpy as np
import shapely as S
import phase_performance as p
import phase_performance_next as n
import phase_performance_deep as d
import scalable_joint_search as scale
import whole_path_restoration as w

q=p.q
r=p.r

def timed(fn):
    start=perf_counter();value=fn()
    return value,perf_counter()-start

def main(out):
    out=Path(out);out.mkdir(parents=True,exist_ok=True)
    result={"status":"STRUCTURAL_PERFORMANCE_DEEP_CONTROLS_ONLY",
        "source_commit":os.environ.get("GITHUB_SHA"),"alphabet_generated":False,
        "formal_synthesis_authorized":False,"protected_outcomes_read":False,
        "historical_seed_used":False,"reference_used_for_synthesis":False,
        "inventory_size":q.N,"workers":p.workers(),"full_transforms":len(p.a.old.FINE),
        "numpy_version":np.__version__,"shapely_version":S.__version__,
        "memory_limit_bytes":n.memory_limit(),"polls":15,"base_polls":12,"candidates":{}}
    def write():
        (out/"summary.json").write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")
    def stage(name,fn):
        try:result["candidates"][name]={"status":"parity_pass",**fn()}
        except Exception as exc:
            traceback.print_exc()
            result["candidates"][name]={"status":"failed","error":str(exc),"error_type":type(exc).__name__}
        write();print(name,result["candidates"][name],flush=True)
    tasks=[];attempts=[]
    for i,s in enumerate(q.joint_empty()):
        for j in range(result["polls"]):
            try:tasks.append((q.birth(s,226001+i*3001+j*151),i,j+1,"performance_birth"))
            except (ValueError,q.v.engine.InvalidGeometry,S.errors.GEOSException) as exc:
                attempts.append({"identity":i,"number":j+1,"error":str(exc)})
    old,t0=timed(lambda:[w.materialize(*task) for task in tasks])
    result["reference_materialization_seconds"]=t0
    result["attempts"]=attempts
    q.galleries(old,out,0)
    (out/"proposals.json").write_text(json.dumps([z["record"] for z in old],allow_nan=False)+"\n")
    base=[[] for _ in range(q.N)];expanded=[[] for _ in range(q.N)]
    for z in old:
        if "phases" not in z:continue
        i=z["record"]["identity"];expanded[i].append(z)
        if z["record"]["number"]<=result["base_polls"]:base[i].append(z)
    if not all(base) or sum(map(len,expanded))<=sum(map(len,base)):
        raise RuntimeError("incomplete matched control")
    result["base_options"]=[len(z) for z in base]
    result["expanded_options"]=[len(z) for z in expanded]
    write()
    original,t1=timed(lambda:r.phase_tables(base))
    expanded_original,t2=timed(lambda:r.phase_tables(expanded))
    result["reference_optical_seconds"]=[t1,t2]
    def optical(backend):
        start=perf_counter()
        with backend as scorer:
            first,t1=timed(lambda:scorer.measure(base));s1=scorer.stats.copy()
            second,t2=timed(lambda:scorer.measure(expanded));s2=scorer.stats.copy()
        elapsed=perf_counter()-start
        return {"first_seconds":t1,"expanded_seconds":t2,"seconds_including_context":elapsed,
            "first_parity":p.compare_rows(original,first,base),
            "expanded_parity":p.compare_rows(expanded_original,second,expanded),
            "first_stats":s1,"expanded_stats":s2}
    stage("validated_parallel_cache",lambda:optical(n.ParallelChannelMeasurements(cache=True)))
    stage("packed_equal_budget",lambda:optical(d.PackedChannels()))
    budget=min(6144*n.MIB,n.memory_limit()*2//5)
    result["larger_packed_budget_bytes"]=budget
    stage("packed_larger_budget",lambda:optical(d.PackedChannels(budget=budget)))
    del original,expanded_original
    def local(fn):
        candidate,elapsed=timed(fn)
        maximum=max(n.compare_materialized(x,y) for x,y in zip(old,candidate,strict=True))
        if any(z["s"] is not task[0] for z,task in zip(candidate,tasks,strict=True)):
            raise RuntimeError("state identity changed")
        return {"seconds":elapsed,"speedup_vs_original":t0/elapsed,"compared":len(old),
            "scalar_max_error":maximum,"geometry_raster_points_and_flags_identical":True}
    stage("validated_vectorized",lambda:local(lambda:n.optimized_materialize(tasks,vectorized=True)))
    def parallel(fast_dp):
        def measure():
            with d.VisiblePool(fast_dp=fast_dp) as pool:
                return pool.materialize(tasks)
        return local(measure)
    stage("parallel_exported_ink",lambda:parallel(False))
    stage("parallel_exported_ink_pruned_dp",lambda:parallel(True))
    result["limits"]=[
        "Fresh matched performance workload only; no admission or historic shape seed.",
        "Every full transform and phase measured; packed cache restores float32 bits exactly.",
        "Original uncached full scorer and original materializer used as references.",
        "Exported path, bounds and topology only passed to visible workers; parent GEOS state never serialized.",
        "DP lower-bound pruning preserves original primitive equations, order and tie rule.",
        "All candidates separately recorded; no automatic retry or synthesis."]
    write()
    if any(z["status"]!="parity_pass" for z in result["candidates"].values()):
        raise RuntimeError("one or more performance candidates failed parity")

if __name__=="__main__":
    with scale.inventory_size(8):main(sys.argv[1])
