"""Matched performance-only replay comparison, after fresh geometry execution.

The old archive is never read by the constructor and supplies no seeds.
"""
import gzip
import json
from pathlib import Path
import sys

import numpy as np

ROOT=Path(__file__).parent/"results/eight-identity-scaling/eight-identity-scaling-20261215-02"

def compare(old,new,where="",tolerance=1e-9):
    if isinstance(old,dict):
        if old.keys()!=new.keys():raise RuntimeError("field coverage "+where)
        return max((compare(old[k],new[k],where+"/"+k,tolerance) for k in old),default=0.)
    if isinstance(old,list):
        if len(old)!=len(new):raise RuntimeError("length "+where)
        return max((compare(x,y,where+"/"+str(i),tolerance)
                    for i,(x,y) in enumerate(zip(old,new))),default=0.)
    if isinstance(old,float):
        error=abs(old-new)
        if not np.isfinite(error) or error>tolerance:
            raise RuntimeError(f"numeric mismatch {where}: {old} vs {new}")
        return error
    if old!=new:raise RuntimeError(f"value mismatch {where}: {str(old)[:160]} vs {str(new)[:160]}")
    return 0.

def load(path):
    return json.loads(path.read_text())

def stage_totals(summary):
    totals={}
    for row in summary["trace"]:
        for stage,seconds in row["stage_seconds"].items():
            key=("optical_tables" if stage in ("first_measurement","expanded_measurement")
                 else "proposal_feedback" if stage in ("proposals","feedback_proposals")
                 else "independent_shortlist" if stage=="parallel_original_shortlist" or stage.endswith("_optical")
                 else "affine" if stage.endswith("_affine")
                 else "joint_search" if stage in ("joint_search","feedback_source_search")
                 else "other")
            totals[key]=totals.get(key,0.)+seconds
    return totals

def main(out):
    out=Path(out)
    old=load(ROOT/"summary.json");new=load(out/"summary.json")
    report={"status":"MATCHED_PERFORMANCE_REPLAY","baseline_directory":str(ROOT.name),
        "source_commit":new["source_commit"],"baseline_source_commit":old["source_commit"],
        "historical_geometry_used_for_generation":False,
        "baseline_stage_seconds":stage_totals(old),"optimized_stage_seconds":stage_totals(new),
        "optimized_end_to_end_seconds":new["end_to_end_seconds"],
        "optimized_final_audit_seconds":new["final_audit_seconds"],
        "rounds":[]}
    try:
        for key in ("inventory_size","pair_count","birth_polls","poll_offset","rounds","operations",
                    "construction_phases","audit_phases","selected_state_id","accepted_transactions"):
            compare(old[key],new[key],key)
        if len(old["trace"])!=len(new["trace"]):raise RuntimeError("round count")
        for i,(a,b) in enumerate(zip(old["trace"],new["trace"])):
            row={"round":i}
            for key in ("round","focus","parent","option_counts","exchange_slots","exact_feasibility",
                        "affine_trials","retained","frontier"):
                row[key+"_max_error"]=compare(a[key],b[key],f"trace/{i}/{key}",1e-6)
            # Complete archived measured tensors, not just selected groups.
            with np.load(ROOT/f"phase-pairs-{i}.npz",allow_pickle=False) as x,np.load(out/f"phase-pairs-{i}.npz",allow_pickle=False) as y:
                for key in ("keys","phases","channels"):
                    if not np.array_equal(x[key],y[key]):raise RuntimeError("tensor axis "+key)
                u,z=x["scores"],y["scores"]
                if u.shape!=z.shape:raise RuntimeError("tensor shape")
                error=float(np.max(abs(u-z)))
                if error>1e-6 or not np.array_equal(u.astype(float)>.74,z.astype(float)>.74):
                    raise RuntimeError("full tensor or threshold mismatch")
                row["tensor_max_error"]=error;row["tensor_entries"]=int(u.size)
            with gzip.open(ROOT/a["pair_table_file"],"rt") as f,gzip.open(out/b["pair_table_file"],"rt") as g:
                row["pair_table_max_error"]=compare(json.load(f),json.load(g),f"round/{i}/pair_tables",1e-6)
            # Actual proposal states/paths, local extraction and flags.
            x=load(ROOT/f"round-{i}.json");y=load(out/f"round-{i}.json")
            row["proposal_count"]=len(x["proposals"])
            row["proposal_max_error"]=compare(x["proposals"],y["proposals"],f"round/{i}/proposals",1e-9)
            row["attempt_max_error"]=compare(x["attempts"],y["attempts"],f"round/{i}/attempts",1e-9)
            report["rounds"].append(row)
        for key in ("initial","final","final_portfolio","portfolio_audits","phase_audit",
                    "independent_phase_audit","final_remeasurement_max_error","phase_remeasurement_max_error"):
            report[key+"_max_error"]=compare(old[key],new[key],key,1e-6)
        old_total=sum(report["baseline_stage_seconds"].values())
        new_total=sum(report["optimized_stage_seconds"].values())
        report.update(parity_pass=True,baseline_recorded_stage_total=old_total,
                      optimized_recorded_stage_total=new_total,recorded_stage_speedup=old_total/new_total,
                      speedups={k:v/report["optimized_stage_seconds"][k] for k,v in report["baseline_stage_seconds"].items()})
    except Exception as exc:
        report.update(parity_pass=False,error=str(exc))
        raise
    finally:
        (out/"performance-parity.json").write_text(json.dumps(report,indent=2,allow_nan=False)+"\n")
    print("matched recorded stage speedup",report["recorded_stage_speedup"],flush=True)

if __name__=="__main__":main(sys.argv[1])
