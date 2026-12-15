"""Matched full-grid performance controls, not a synthesis request."""
import json
import os
from pathlib import Path
import sys
from time import perf_counter

import numpy as np
import shapely as S

import phase_performance as p
import scalable_joint_search as scale
import whole_path_restoration as w

q=p.q
r=p.r
a=p.a

def timed(fn):
    start=perf_counter();value=fn()
    return value,perf_counter()-start

def compare(a,b):
    if isinstance(a,dict):
        if set(a)!=set(b):raise RuntimeError("affine report coverage")
        return max((compare(a[k],b[k]) for k in a),default=0.)
    if isinstance(a,(list,tuple)):
        if len(a)!=len(b):raise RuntimeError("affine report length")
        return max((compare(x,y) for x,y in zip(a,b)),default=0.)
    if isinstance(a,float):
        d=abs(a-b)
        if not np.isfinite(d) or d>1e-9:raise RuntimeError("affine numerical parity")
        return d
    if a!=b:raise RuntimeError("affine categorical parity")
    return 0.

def write(out,result):
    (out/"summary.json").write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")

def main(out):
    out=Path(out);out.mkdir(parents=True,exist_ok=True)
    result={"status":"STRUCTURAL_PERFORMANCE_CONTROLS_ONLY",
            "source_commit":os.environ.get("GITHUB_SHA"),
            "alphabet_generated":False,"formal_synthesis_authorized":False,
            "protected_outcomes_read":False,"historical_seed_used":False,
            "reference_used_for_synthesis":False,"inventory_size":q.N,
            "workers":p.workers(),"full_transforms":len(a.old.FINE),
            "numpy_version":np.__version__,"shapely_version":S.__version__,
            "blas_environment":{k:os.environ.get(k) for k in
                ("OPENBLAS_NUM_THREADS","OMP_NUM_THREADS","MKL_NUM_THREADS")}}
    start=perf_counter();proposals=[];base=[];extended=[];attempts=[]
    for i,state in enumerate(q.joint_empty()):
        block=[]
        for j in range(10):
            try:
                z=w.materialize(q.birth(state,226001+i*3001+j*151),i,j+1,"performance_birth")
                proposals.append(z)
                if "phases" in z:block.append((j,z))
            except (ValueError,q.v.engine.InvalidGeometry,S.errors.GEOSException) as exc:
                attempts.append({"identity":i,"number":j+1,"error":str(exc)})
        base.append([z for j,z in block if j<8]);extended.append([z for j,z in block])
    if not all(base) or sum(map(len,extended))<=sum(map(len,base)):
        raise RuntimeError("benchmark needs initial and additional measured geometry")
    result["materialization_seconds"]=perf_counter()-start
    result["base_options"]=[len(z) for z in base]
    result["extended_options"]=[len(z) for z in extended]
    result["attempts"]=attempts
    q.galleries(proposals,out,0)
    (out/"proposals.json").write_text(json.dumps([z["record"] for z in proposals],allow_nan=False)+"\n")
    write(out,result)
    print("materialization",result["materialization_seconds"],"seconds",flush=True)
    old1,t1=timed(lambda:r.phase_tables(base));print("baseline first",t1,"seconds",flush=True)
    old2,t2=timed(lambda:r.phase_tables(extended));print("baseline expanded",t2,"seconds",flush=True)
    with p.Measurements() as fast:
        new1,t3=timed(lambda:fast.measure(base));stats1=fast.stats.copy()
        print("optimized first",t3,"seconds",flush=True)
        new2,t4=timed(lambda:fast.measure(extended));stats2=fast.stats.copy()
        print("optimized expanded",t4,"seconds",flush=True)
    result["phase"]={"baseline_first_seconds":t1,"baseline_expanded_seconds":t2,
                     "optimized_first_seconds":t3,"optimized_expanded_seconds":t4,
                     "total_speedup":(t1+t2)/(t3+t4),"expanded_speedup":t2/t4,
                     "first_parity":p.compare_rows(old1,new1,base),
                     "expanded_parity":p.compare_rows(old2,new2,extended),
                     "first_stats":stats1,"expanded_stats":stats2,
                     "baseline_first_unique":old1[4],"baseline_expanded_unique":old2[4]}
    write(out,result)
    # Actual pair witnesses on the first measured option of each identity,
    # without any admission, selection, or archived shape initialization.
    ds=[z[0]["d"] for z in base]
    old,ta=timed(lambda:q.audit_affine(ds,{}));print("baseline affine",ta,"seconds",flush=True)
    with p.AffinePool() as pool:
        cache={}
        new,tb=timed(lambda:pool.audit(ds,cache));fresh=pool.last.copy()
        again,tc=timed(lambda:pool.audit(ds,cache));hit=pool.last.copy()
    result["affine"]={"baseline_seconds":ta,"optimized_seconds_including_startup":tb,
                      "cached_seconds":tc,"speedup":ta/tb,"pairs":old["tested"],
                      "parity_max_error":compare(old,new),"cache_parity_max_error":compare(new,again),
                      "fresh_stats":fresh,"cache_stats":hit}
    result["combined_measured_speedup"]=(t1+t2+ta)/(t3+t4+tb)
    result["limits"]=["Matched fresh local geometry; no structural admission or full construction run.",
        "Every original transform is rasterized. Only bit-identical raster rows share a descriptor and score.",
        "Only exactly equal centered float64 arrays and their previous directional scores are reused.",
        "Full tensor and threshold flags checked against original uncached scoring; changed tied witnesses checked independently.",
        "Original 72-sample bidirectional affine objective retained. All pair reports and geometric transport checked.",
        "Timing excludes setup, materialization, selection and independent per-shortlist verification; not an end-to-end speedup."]
    write(out,result)
    print("measured scoring/affine speedup",result["combined_measured_speedup"],flush=True)

if __name__=="__main__":
    with scale.inventory_size(8):main(sys.argv[1])
