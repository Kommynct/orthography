"""Matched Phase239 vs actual native preflight construction."""
import os
from pathlib import Path
import sys

import benchmark_measured_constructive_growth as b
import native_preflight_growth as n
import measured_constructive_growth as g
import phase_performance as perf
import phase_performance_next as p
import scalable_joint_search as scale

def main(out):
    out=Path(out);out.mkdir(parents=True,exist_ok=True)
    budget=min(6144*p.MIB,p.memory_limit()*2//5)
    report={"status":"NATIVE_PREFLIGHT_GROWTH_CONTROLS_ONLY","source_commit":os.environ.get("GITHUB_SHA"),
            "alphabet_generated":False,"formal_synthesis_authorized":False,"protected_outcomes_read":False,
            "historical_seed_used":False,"reference_used_for_synthesis":False,
            "inventory_size":g.q.N,"slots_per_identity":g.q.BIRTH_POLLS,
            "stages":{"measured_growth":g.STAGES,"native_preflight_growth":n.STAGES},
            "full_transforms":len(g.a.old.FINE),"workers":perf.workers(),"cache_budget_bytes":budget,
            "poll_offset":b.OFFSET,"arms":{}}
    for arm,constructor in (("measured_growth",None),("native_preflight_growth",n.construct)):
        data=b.run_arm(arm,out/arm,budget,constructor,constructor_pool=constructor is not None)
        report["arms"][arm]={"local":data["local"],"local_by_stage":data.get("local_by_stage"),
            "option_counts":data["option_counts"],"selected":data["selected"],
            "joint_search":data.get("joint_search"),"stage_seconds":data["stage_seconds"],
            "end_to_end_seconds":data["end_to_end_seconds"],
            "domain_support":data.get("domain_support"),
            "groups":[{"id":z["id"],"focus":z["focus"],"choice":z["choice"],
                "profile":z["summary"]["constraint_families"],"exact_gate_pass":z["exact_gate_pass"],
                "audit_flags":z["audit"]["flags"],"audit_worst":z["audit"]["worst"],
                "nine_phase_diagnostic_pass":z["nine_phase_diagnostic_pass"]} for z in data["groups"]]}
        if arm=="native_preflight_growth":
            details=[]
            for row in data.get("transactions",[]):
                guide=row["guide"]
                detail=guide.get("activation",guide.get("transaction",{}).get("proposal",{}))
                if "directions" in detail:details.append(detail)
            for row in data["attempts"]:
                guide=row.get("guide",{})
                detail=guide.get("activation",guide.get("transaction",{}).get("proposal",{}))
                if "directions" in detail:details.append(detail)
            report["arms"][arm]["preflight"]={
                "slots_logged":len(details),
                "direction_slots":sum(len(z["directions"]) for z in details),
                "actual_geometry_probes":sum("geometry" in row for z in details for row in z["directions"]),
                "native_probes":sum(row["native_tested"] for z in details for row in z["directions"]),
                "native_extracted":sum(z.get("native_extracted",0) for z in details),
                "geometry_seconds":sum(z.get("geometry_seconds",0.) for z in details),
                "native_seconds":sum(z.get("native_seconds",0.) for z in details),
                "score_seconds":sum(z.get("score_seconds",0.) for z in details)}
        b.write(out/"summary.json",report)
    report["limits"]=["Same eight full slots and 3+3+2 schedule, both arms freshly regenerate geometry.",
        "Each of 12 direction slots is logged, valid geometry actually swept; at most three native finalists.",
        "Preflight uses actual nominal 14/24 raw/minimized extraction, full-grid bidirectional minimized responses; explicitly partial evidence.",
        "Preflight adds measured work; timings separately report it. No increase in fully measured option slots or direction polls.",
        "Full five-phase, six-channel, independent shortlist, continuous affine and nine-phase audits remain mandatory.",
        "One matched cohort; no qualification claim absent complete measured constraints and audits.",
        "No historical seed, hidden pruning, automatic retry, recognition optimization or larger synthesis."]
    b.write(out/"summary.json",report)

if __name__=="__main__":
    with scale.inventory_size(8):main(sys.argv[1])
