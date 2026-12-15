"""Larger matched optical workload. No glyph admission or constructor change."""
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
import phase_performance_sparse as s
import scalable_joint_search as scale

q=p.q
r=p.r

def timed(fn):
    start=perf_counter();value=fn()
    return value,perf_counter()-start

def main(out):
    out=Path(out);out.mkdir(parents=True,exist_ok=True)
    result={"status":"STRUCTURAL_PERFORMANCE_SPARSE_CONTROLS_ONLY",
        "source_commit":os.environ.get("GITHUB_SHA"),"alphabet_generated":False,
        "formal_synthesis_authorized":False,"protected_outcomes_read":False,
        "historical_seed_used":False,"reference_used_for_synthesis":False,
        "inventory_size":q.N,"workers":p.workers(),"full_transforms":len(p.a.old.FINE),
        "numpy_version":np.__version__,"shapely_version":S.__version__,
        "memory_limit_bytes":n.memory_limit(),"polls":24,"base_polls":20,"candidates":{}}
    def write():
        (out/"summary.json").write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")
    def stage(name,fn):
        try:result["candidates"][name]={"status":"parity_pass",**fn()}
        except Exception as exc:
            traceback.print_exc()
            result["candidates"][name]={"status":"failed","error":str(exc),"error_type":type(exc).__name__}
        write();print(name,result["candidates"][name]["status"],flush=True)
    tasks=[];attempts=[]
    for i,state in enumerate(q.joint_empty()):
        for j in range(result["polls"]):
            try:tasks.append((q.birth(state,226001+i*3001+j*151),i,j+1,"performance_birth"))
            except (ValueError,q.v.engine.InvalidGeometry,S.errors.GEOSException) as exc:
                attempts.append({"identity":i,"number":j+1,"error":str(exc)})
    with d.VisiblePool(fast_dp=True) as pool:
        old,t0=timed(lambda:pool.materialize(tasks))
    result["materialization_seconds"]=t0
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
    # Bit-exact descriptor control across all seven actual measurement channels.
    descriptors=[]
    for channel in p.a.CHANNELS:
        points=n.channel_points(base,r.PHASES,channel)
        ids=np.linspace(0,len(points)-1,min(16,len(points)),dtype=int)
        descriptors.extend(p.centered(points[i]) for i in ids)
    grid=tuple(p.a.old.FINE)
    original,seconds=timed(lambda:[p.descriptor(z,grid) for z in descriptors])
    def micro():
        actual,t=timed(lambda:[s.sparse_descriptor(z,grid) for z in descriptors])
        for (a,ai),(b,bi) in zip(original,actual,strict=True):
            if not np.array_equal(ai,bi) or not np.array_equal(a.view(np.uint32),b.view(np.uint32)):
                raise RuntimeError("descriptor bits changed")
        return {"descriptors":len(actual),"reference_seconds":seconds,
                "candidate_seconds":t,"speedup":seconds/t,"bit_exact":True}
    stage("sparse_descriptor",micro)
    del original
    # Preserve complete original reference tensors. Benchmark separate optical
    # candidates on the identical fixed workload, without generating more shapes.
    original,t1=timed(lambda:r.phase_tables(base))
    expanded_original,t2=timed(lambda:r.phase_tables(expanded))
    result["reference_optical_seconds"]=[t1,t2]
    write()
    budget=min(6144*n.MIB,n.memory_limit()*2//5)
    result["budget_bytes"]=budget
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
    stage("phase237_packed",lambda:optical(d.PackedChannels(budget=budget)))
    stage("sparse_full_cache",lambda:optical(s.SparseChannels(budget=budget)))
    stage("sparse_splat_tier",lambda:optical(s.SparseChannels(budget=budget,tier="splat")))
    stage("sparse_vertical_tier",lambda:optical(s.SparseChannels(budget=budget,tier="vertical")))
    del original,expanded_original
    # Keep all nine phases, compare complete group tensors and witnesses.
    groups=[]
    for j in range(4):
        trial=[block[j%len(block)] for block in base]
        probes=[{**z,"phases":r.phase_descriptions(z,r.AUDIT_PHASES)} for z in trial]
        groups.append(n.numeric_options(probes))
    def audit():
        serial,ts=timed(lambda:[r.phase_tables(group,r.AUDIT_PHASES) for group in groups])
        parallel,tp=timed(lambda:n.parallel_original_groups(groups,r.AUDIT_PHASES))
        reports=[p.compare_rows(x,y,g) for x,y,g in zip(serial,parallel,groups,strict=True)]
        return {"groups":len(groups),"phases":len(r.AUDIT_PHASES),"serial_seconds":ts,
                "parallel_seconds":tp,"speedup":ts/tp,"parity":reports}
    stage("parallel_original_nine_phase",audit)
    result["limits"]=[
        "Performance workload only; 20/24 polls are not a synthesis budget increase.",
        "No historical shape seed. Exact existing materializer used for the fixed workload.",
        "All transforms, independent phase combinations and score/witness rows retained.",
        "Sparse Gaussian omits only zero input lines, preserves axis order and float32 intermediate rounding.",
        "Each auxiliary tier stores exact original prefilter or vertical-filter bits; no approximate scoring.",
        "Same conservative 6GiB/40% cache quota, split equally between full and auxiliary tiers when used.",
        "Original uncached nine-phase scorer parallelized by complete group; no final audit relaxation.",
        "No adoption without measured parity and speed benefit; no automatic retry or new synthesis."]
    write()
    if any(z["status"]!="parity_pass" for z in result["candidates"].values()):
        raise RuntimeError("one or more independently archived candidates failed parity")

if __name__=="__main__":
    with scale.inventory_size(8):main(sys.argv[1])
