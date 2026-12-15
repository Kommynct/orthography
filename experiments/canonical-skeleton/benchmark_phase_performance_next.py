"""Independent matched controls; archive each result before another candidate."""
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
import scalable_joint_search as scale
import whole_path_restoration as w

q=p.q
r=p.r

def timed(fn):
    start=perf_counter()
    value=fn()
    return value,perf_counter()-start

def write(out,result):
    (out/"summary.json").write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")

def tables(backend,base,expanded):
    start=perf_counter()
    with backend as scorer:
        first,t1=timed(lambda:scorer.measure(base));s1=scorer.stats.copy()
        print("first",type(scorer).__name__,t1,flush=True)
        second,t2=timed(lambda:scorer.measure(expanded));s2=scorer.stats.copy()
        print("expanded",type(scorer).__name__,t2,flush=True)
    return (first,second),{"first_seconds":t1,"expanded_seconds":t2,
                          "total_seconds_including_context":perf_counter()-start,
                          "first_stats":s1,"expanded_stats":s2}

def parity(reference,other,base,expanded):
    return {"first":p.compare_rows(reference[0],other[0],base),
            "expanded":p.compare_rows(reference[1],other[1],expanded)}

def main(out):
    out=Path(out);out.mkdir(parents=True,exist_ok=True)
    result={"status":"STRUCTURAL_PERFORMANCE_NEXT_CONTROLS_ONLY",
            "source_commit":os.environ.get("GITHUB_SHA"),
            "alphabet_generated":False,"formal_synthesis_authorized":False,
            "protected_outcomes_read":False,"historical_seed_used":False,
            "reference_used_for_synthesis":False,"inventory_size":q.N,
            "workers":p.workers(),"full_transforms":len(p.a.old.FINE),
            "numpy_version":np.__version__,"shapely_version":S.__version__,
            "memory_limit_bytes":n.memory_limit(),"polls":15,"base_polls":12,
            "candidates":{}}
    def stage(name,fn):
        try:
            result["candidates"][name]={"status":"parity_pass",**fn()}
        except Exception as exc:
            traceback.print_exc()
            result["candidates"][name]={"status":"failed","error_type":type(exc).__name__,"error":str(exc)}
        write(out,result)
        print(name,result["candidates"][name]["status"],flush=True)

    tasks=[];attempts=[];start=perf_counter()
    for i,state in enumerate(q.joint_empty()):
        for j in range(result["polls"]):
            try:tasks.append((q.birth(state,226001+i*3001+j*151),i,j+1,"performance_birth"))
            except (ValueError,q.v.engine.InvalidGeometry,S.errors.GEOSException) as exc:
                attempts.append({"identity":i,"number":j+1,"error":str(exc)})
    result["birth_seconds"]=perf_counter()-start
    result["attempts"]=attempts
    profile={}
    with n.profile_materialization(profile):
        old,t1=timed(lambda:[w.materialize(*task) for task in tasks])
    print("serial materialization",t1,flush=True)
    result["materialization_reference"]={"seconds":t1,"proposals":len(old),"inclusive_profile":profile}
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
    write(out,result)

    # Optical controls do not depend on any experimental geometry backend.
    original_first,ta=timed(lambda:r.phase_tables(base))
    print("original first",ta,flush=True)
    original_expanded,tb=timed(lambda:r.phase_tables(expanded))
    print("original expanded",tb,flush=True)
    original=(original_first,original_expanded)
    result["original"]={"first_seconds":ta,"expanded_seconds":tb}
    reference,stats=tables(p.Measurements(),base,expanded)
    stats["parity"]=parity(original,reference,base,expanded)
    result["current_optimized"]=stats
    write(out,result)

    def optical(backend):
        candidate,stats=tables(backend,base,expanded)
        stats["parity_original"]=parity(original,candidate,base,expanded)
        stats["parity_current"]=parity(reference,candidate,base,expanded)
        stats["speedup_vs_current"]=result["current_optimized"]["total_seconds_including_context"]/stats["total_seconds_including_context"]
        stats["expanded_speedup_vs_current"]=result["current_optimized"]["expanded_seconds"]/stats["expanded_seconds"]
        return stats
    stage("cache_only",lambda:optical(n.CachedMeasurements()))
    stage("parallel_channel_exact",lambda:optical(n.ParallelChannelMeasurements()))
    stage("parallel_channel_cache",lambda:optical(n.ParallelChannelMeasurements(cache=True)))
    stage("cache_and_bounded_maxima",lambda:optical(n.CachedMeasurements(projected=True)))
    del reference,original,original_first,original_expanded

    # Four independent complete groups of fresh controls. Pass only numeric
    # skeleton arrays to workers; the original full scorer is unmodified.
    groups=[n.numeric_options([block[j%len(block)] for block in base]) for j in range(4)]
    def shortlist():
        serial,ts=timed(lambda:[r.phase_tables(group) for group in groups])
        parallel,tp=timed(lambda:n.parallel_original_groups(groups))
        reports=[p.compare_rows(x,y,group) for x,y,group in zip(serial,parallel,groups,strict=True)]
        return {"groups":len(groups),"serial_seconds":ts,"parallel_seconds_including_startup":tp,
                "speedup":ts/tp,"parity":reports}
    stage("independent_shortlist_parallel",shortlist)

    def local(threads,vectorized):
        new,t2=timed(lambda:n.optimized_materialize(tasks,threads=threads,vectorized=vectorized))
        maximum=max(n.compare_materialized(x,y) for x,y in zip(old,new,strict=True))
        if any(z["s"] is not task[0] for z,task in zip(new,tasks,strict=True)):
            raise RuntimeError("state identity changed")
        return {"seconds":t2,"speedup_vs_serial":t1/t2,"compared":len(old),
                "scalar_max_error":maximum,"geometry_raster_points_and_flags_identical":True}
    stage("materialization_memoized",lambda:local(0,False))
    stage("materialization_vectorized",lambda:local(0,True))
    stage("materialization_threaded",lambda:local(p.workers(),False))

    result["limits"]=[
        "Performance controls only; no geometry initialization for later synthesis.",
        "Every full-grid transform and construction phase remains in the measured response.",
        "Optional projected bounds never supply an admitted score; full dot products and dense near-threshold fallback remain mandatory.",
        "Original uncached complete group scorer retained in independent shortlist control.",
        "Numeric-only workers use pinned single-thread BLAS; no geometry crosses a process boundary.",
        "Threaded geometry preserves state and precision; strict WKB, raster, point and flag parity required.",
        "Stage timings include worker startup/shutdown; serial profiling times are inclusive and not additive.",
        "Each candidate independently archived, including failure. No production adoption or automatic retry.",
        "No new dependencies, coverage changes or end-to-end speed claim."]
    write(out,result)
    if any(x["status"]!="parity_pass" for x in result["candidates"].values()):
        raise RuntimeError("one or more independently archived performance candidates failed parity")

if __name__=="__main__":
    with scale.inventory_size(8):main(sys.argv[1])
