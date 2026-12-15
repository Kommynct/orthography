"""Matched optimization controls only, no candidate admission or synthesis."""
import json
import os
from pathlib import Path
import sys
from time import perf_counter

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
    with backend as scorer:
        first,t1=timed(lambda:scorer.measure(base));s1=scorer.stats.copy()
        print("first",type(scorer).__name__,t1,flush=True)
        second,t2=timed(lambda:scorer.measure(expanded));s2=scorer.stats.copy()
        print("expanded",type(scorer).__name__,t2,flush=True)
    return (first,second),{"first_seconds":t1,"expanded_seconds":t2,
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
            "memory_limit_bytes":n.memory_limit(),"polls":15,"base_polls":12}
    tasks=[];attempts=[];start=perf_counter()
    for i,state in enumerate(q.joint_empty()):
        for j in range(result["polls"]):
            try:tasks.append((q.birth(state,226001+i*3001+j*151),i,j+1,"performance_birth"))
            except (ValueError,q.v.engine.InvalidGeometry,S.errors.GEOSException) as exc:
                attempts.append({"identity":i,"number":j+1,"error":str(exc)})
    result["birth_seconds"]=perf_counter()-start
    result["attempts"]=attempts
    old,t1=timed(lambda:[w.materialize(*task) for task in tasks])
    print("serial materialization",t1,flush=True)
    new,t2=timed(lambda:n.parallel_materialize(tasks))
    print("parallel cached/vectorized materialization",t2,flush=True)
    maximum=max(n.compare_materialized(x,y) for x,y in zip(old,new,strict=True))
    result["materialization"]={"serial_seconds":t1,"parallel_seconds":t2,
        "speedup":t1/t2,"compared":len(old),"scalar_max_error":maximum,
        "geometry_raster_points_and_flags_identical":True}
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
    for name,projected in (("cache_only",False),("cache_and_bounded_maxima",True)):
        candidate,stats=tables(n.CachedMeasurements(projected=projected),base,expanded)
        stats["parity_original"]=parity(original,candidate,base,expanded)
        stats["parity_current"]=parity(reference,candidate,base,expanded)
        stats["speedup_vs_current"]=(result["current_optimized"]["first_seconds"]+
            result["current_optimized"]["expanded_seconds"])/(stats["first_seconds"]+stats["expanded_seconds"])
        stats["expanded_speedup_vs_current"]=result["current_optimized"]["expanded_seconds"]/stats["expanded_seconds"]
        result[name]=stats
        write(out,result)
        del candidate
    result["limits"]=[
        "Performance controls only. No geometry initialization for a later synthesis run.",
        "All full grid transforms and independent phases are measured; projected bounds never supply admitted scores.",
        "Every bounded candidate dot product uses the actual full descriptor; dense fallback near hard threshold and on broad candidate sets.",
        "No adoption before matched full-table parity and measured speed benefit; original uncached shortlist and final audit remain mandatory.",
        "Local timing includes process startup and geometry serialization, excludes initial birth operation generation.",
        "No claim of end-to-end speedup until a matched complete workflow.",
        "No new dependencies or coverage changes."]
    write(out,result)

if __name__=="__main__":
    with scale.inventory_size(8):main(sys.argv[1])
