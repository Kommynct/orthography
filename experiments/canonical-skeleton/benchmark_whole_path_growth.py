"""Matched Phase239 vs whole-path/domain-guided construction."""
import os
from pathlib import Path
import sys

import benchmark_measured_constructive_growth as b
import whole_path_growth as n
import measured_constructive_growth as g
import phase_performance as perf
import phase_performance_next as p
import scalable_joint_search as scale

def main(out):
    out=Path(out);out.mkdir(parents=True,exist_ok=True)
    budget=min(6144*p.MIB,p.memory_limit()*2//5)
    report={"status":"WHOLE_PATH_GROWTH_CONTROLS_ONLY","source_commit":os.environ.get("GITHUB_SHA"),
            "alphabet_generated":False,"formal_synthesis_authorized":False,"protected_outcomes_read":False,
            "historical_seed_used":False,"reference_used_for_synthesis":False,
            "inventory_size":g.q.N,"slots_per_identity":g.q.BIRTH_POLLS,
            "stages":{"measured_growth":g.STAGES,"whole_path_growth":n.STAGES},
            "full_transforms":len(g.a.old.FINE),"workers":perf.workers(),"cache_budget_bytes":budget,
            "poll_offset":b.OFFSET,"arms":{}}
    for arm,constructor in (("measured_growth",None),("whole_path_growth",n.construct)):
        data=b.run_arm(arm,out/arm,budget,constructor)
        report["arms"][arm]={"local":data["local"],"local_by_stage":data.get("local_by_stage"),
            "option_counts":data["option_counts"],"selected":data["selected"],
            "joint_search":data.get("joint_search"),"stage_seconds":data["stage_seconds"],
            "end_to_end_seconds":data["end_to_end_seconds"],
            "domain_support":data["growth_trace"][-1].get("domain_support"),
            "groups":[{"id":z["id"],"focus":z["focus"],"choice":z["choice"],
                "profile":z["summary"]["constraint_families"],"exact_gate_pass":z["exact_gate_pass"],
                "audit_flags":z["audit"]["flags"],"audit_worst":z["audit"]["worst"],
                "nine_phase_diagnostic_pass":z["nine_phase_diagnostic_pass"]} for z in data["groups"]]}
        b.write(out/"summary.json",report)
    report["limits"]=["Same eight slots and seed; both arms freshly regenerate all geometry.",
        "Whole-path arm uses 2+3+3 instead of 3+3+2 scheduling, not a topology quota.",
        "Complete native phase, affine and original independent verification unchanged.",
        "Normalized full-grid generating-axis proxy ranks analytic direction polls only; it is not a native similarity or admission.",
        "Measured domain support guides source and rival selection; all measured options remain available.",
        "One matched cohort; no qualification claim absent complete measured constraints and audits.",
        "No historical seeds, automatic retries, recognition optimization or larger synthesis."]
    b.write(out/"summary.json",report)

if __name__=="__main__":
    with scale.inventory_size(8):main(sys.argv[1])
