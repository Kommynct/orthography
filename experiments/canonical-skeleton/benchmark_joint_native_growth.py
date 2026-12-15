"""Matched Phase239 vs coupled native direction selection."""
import os
from pathlib import Path
import sys

import benchmark_measured_constructive_growth as b
import joint_native_growth as n
import measured_constructive_growth as g
import phase_performance as perf
import phase_performance_next as p
import scalable_joint_search as scale

def main(out):
    out=Path(out);out.mkdir(parents=True,exist_ok=True)
    budget=min(6144*p.MIB,p.memory_limit()*2//5)
    reserve=min(512*p.MIB,budget//8)
    report={"partial_cache_reserve_bytes":reserve,"preflight_sizes":n.SIZES,
            "preflight_phases":n.PHASES,"directions_per_slot":n.DIRECTIONS,
            "native_finalists_per_slot":n.FINALISTS,"status":"JOINT_NATIVE_GROWTH_CONTROLS_ONLY","source_commit":os.environ.get("GITHUB_SHA"),
            "alphabet_generated":False,"formal_synthesis_authorized":False,"protected_outcomes_read":False,
            "historical_seed_used":False,"reference_used_for_synthesis":False,
            "inventory_size":g.q.N,"slots_per_identity":g.q.BIRTH_POLLS,
            "stages":{"measured_growth":g.STAGES,"joint_native_growth":n.STAGES},
            "full_transforms":len(g.a.old.FINE),"workers":perf.workers(),"cache_budget_bytes":budget,
            "poll_offset":b.OFFSET,"arms":{}}
    for arm,constructor in (("measured_growth",None),("joint_native_growth",n.construct)):
        data=b.run_arm(arm,out/arm,budget,constructor,constructor_pool=constructor is not None,
                       proposal_budget=reserve if constructor is not None else 0)
        report["arms"][arm]={"local":data["local"],"local_by_stage":data.get("local_by_stage"),
            "option_counts":data["option_counts"],"selected":data["selected"],
            "joint_search":data.get("joint_search"),"stage_seconds":data["stage_seconds"],
            "end_to_end_seconds":data["end_to_end_seconds"],
            "domain_support":data.get("domain_support"),
            "groups":[{"id":z["id"],"focus":z["focus"],"choice":z["choice"],
                "profile":z["summary"]["constraint_families"],"exact_gate_pass":z["exact_gate_pass"],
                "audit_flags":z["audit"]["flags"],"audit_worst":z["audit"]["worst"],
                "nine_phase_diagnostic_pass":z["nine_phase_diagnostic_pass"]} for z in data["groups"]]}
        if constructor is not None:
            batches=[z for stage in data["growth_trace"] for z in stage["joint_preflight_batches"]]
            details=[]
            for item in [*data.get("transactions",[]),*data["attempts"]]:
                detail=item.get("guide",{}).get("joint_preflight")
                if detail is not None:details.append(detail)
            report["arms"][arm]["preflight"]={
                "joint_batches":len(batches),"slots_logged":len(details),
                "direction_slots":sum(len(z["directions"]) for z in details),
                "actual_geometry_probes":sum("geometry" in row for z in details for row in z["directions"]),
                "native_probes":sum(z["native_finalists"] for z in details),
                "native_extracted":sum(z["native_extracted"] for z in details),
                "geometry_seconds":sum(z["geometry_seconds"] for z in batches),
                "native_seconds":sum(z["native_seconds"] for z in batches),
                "score_and_selection_seconds":sum(z["score_and_selection_seconds"] for z in batches)}
        b.write(out/"summary.json",report)
    report["limits"]=["Same eight full slots and 3+3+2 scheduling, fresh empty states in both arms.",
        "Six geometric direction slots per full slot, at most three actual native finalists; no unlogged filtering.",
        "Partial 14/24 minimized two-phase full-grid bidirectional factors for every competing selectable alternative, not full qualification.",
        "Joint mixed beam and exact all-new completion, not minimax against all alternatives or independent admission.",
        "Same total descriptor cache budget; reserve parent partial cache from full scorer budget.",
        "Full original native, continuous affine, independent shortlist and final nine-phase measurements unchanged.",
        "All partially measured states and scores, full proposal records and actual charts archived.",
        "One matched cohort, no automatic retry, historical seed or larger full synthesis."]
    b.write(out/"summary.json",report)

if __name__=="__main__":
    with scale.inventory_size(8):main(sys.argv[1])
