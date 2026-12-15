"""Phase239 matched initial-construction controls: old vs measured growth."""
import gzip
import json
import os
from pathlib import Path
import sys
from time import perf_counter

import numpy as np
import shapely as S

import measured_constructive_growth as g
import phase_performance as perf
import phase_performance_next as n
import phase_performance_deep as d
import scalable_joint_search as scale

q=g.q
r=g.r
w=g.w
e=g.e
t=g.t
a=g.a
v=g.v
h=w.h
OFFSET=h.POLL_OFFSET

def write(path,value):
    path.write_text(json.dumps(value,indent=2,allow_nan=False)+"\n")

def baseline(empty,offset,materialize):
    tasks=[];attempts=[]
    for i,s in enumerate(empty):
        for j in range(q.BIRTH_POLLS):
            try:tasks.append((q.birth(s,offset+i*3001+j*151),i,j+1,"blind_birth"))
            except (ValueError,v.engine.InvalidGeometry,S.errors.GEOSException) as exc:
                attempts.append({"identity":i,"number":j+1,"error":str(exc)})
    proposals=[];options=[[] for _ in empty]
    for task,z in zip(tasks,materialize(tasks),strict=True):
        _,i,j,_=task
        if "materialization_error" in z:
            attempts.append({"identity":i,"number":j,"error":z["materialization_error"]});continue
        proposals.append(z)
        if "phases" in z:options[i].append(z)
    return options,proposals,attempts,[]

def local_quality(proposals,attempted_slots):
    records=[z["record"] for z in proposals]
    extracted=[z for z in records if "physical" in z]
    measured=[z for z in proposals if "phases" in z]
    rows=[z["record"] for z in measured]
    diagnostics=[g.diagnosis(z) for z in measured]
    def stat(key):
        values=[z[key] for z in diagnostics if z[key] is not None]
        return {"median":float(np.median(values)),"max":float(max(values))} if values else None
    bad={}
    legacy={}
    for row in extracted:
        for name in row["physical"]["bad"]:bad[name]=bad.get(name,0)+1
        for name in row["physical"]["legacy"] or []:legacy[name]=legacy.get(name,0)+1
    return {"slots":attempted_slots,"materialized":len(proposals),"nominal_extracted":len(extracted),
        "full_phase_measured":len(measured),"unmaterialized":attempted_slots-len(proposals),
        "physical_failures":sum(bool(z["physical"]["bad"]) for z in extracted),
        "legacy_failures":sum(bool(z["physical"]["legacy"]) for z in extracted),
        "missing_axes":sum(not z["physical"]["generated_axis_present"] for z in extracted),
        "disconnected_bodies":sum(z["physical"]["cohesion"][0]>1 for z in extracted),
        "phase_topology_failures":sum(bool(z["phase_topology"]["mismatches"]) for z in rows),
        "locally_admissible":sum(not z["physical"]["bad"] and z["physical"]["legacy"]==[]
            and z["physical"]["generated_axis_present"] and not z["phase_topology"]["mismatches"] for z in rows),
        "junctions_24raw":sum(z["junctions"]["24/raw"]>0 for z in diagnostics),
        "junction_loss_24raw_to_14min":sum(z["junction_loss_24raw_to_14min"] for z in diagnostics),
        "junctions_14min":sum(z["junctions"]["14/minimized"]>0 for z in diagnostics),
        "physical_failure_reasons":bad,"legacy_failure_reasons":legacy,
        "self_rms":stat("worst_self_rms"),"self_distance":stat("worst_self_distance"),
        "unsupported_axis_fraction":stat("unsupported_axis_fraction"),
        "sweep_discrepancy":stat("sweep_discrepancy"),"erosion_opening_loss":stat("erosion_opening_loss"),
        "closing_fill":stat("closing_fill"),
        "actual_topologies":[z["quality"]["vector_topology"] for z in rows]}

def archive_tables(out,table):
    nominal,robust,tensor,keys,counts=table
    np.savez_compressed(out/"phase-pairs.npz",keys=np.asarray(keys),scores=tensor,
                        channels=np.asarray(q.VISIBLE),phases=np.asarray(r.PHASES))
    with gzip.open(out/"pair-tables.json.gz","wt",encoding="utf-8") as f:
        json.dump({"nominal":[{"key":k,"rows":z} for k,z in nominal.items()],
                   "robust":[{"key":k,"rows":z} for k,z in robust.items()]},f,allow_nan=False)

def run_arm(name,out,budget,constructor=None,*,constructor_pool=False,proposal_budget=0):
    out.mkdir(parents=True,exist_ok=True)
    started=perf_counter();times={};optical_calls=[];materializations=[]
    result={"name":name,"empty_identities":q.N,"slots_per_identity":q.BIRTH_POLLS,
            "selected":None,"groups":[],"stage_seconds":times}
    empty=q.joint_empty()
    if not 0<=proposal_budget<budget:raise ValueError("invalid proposal cache reserve")
    with d.VisiblePool(fast_dp=True) as pool,d.PackedChannels(budget=budget-proposal_budget) as fast:
        last_table=None
        def measure(options):
            nonlocal last_table
            start=perf_counter();last_table=fast.measure(options)
            optical_calls.append({"seconds":perf_counter()-start,
                "option_counts":[len(z) for z in options],"stats":fast.stats.copy()})
            return last_table
        def materialize(tasks):
            start=perf_counter()
            out=pool.materialize(tasks,capture_errors=True)
            materializations.append({"tasks":len(tasks),"seconds":perf_counter()-start,
                                     **pool.last})
            return out
        start=perf_counter()
        if constructor is not None:
            kwargs={"pool":pool} if constructor_pool else {}
            if proposal_budget:kwargs["proposal_budget"]=proposal_budget
            options,proposals,attempts,trace=constructor(empty,OFFSET,measure,materialize,**kwargs)
        elif name=="blind_birth":options,proposals,attempts,trace=baseline(empty,OFFSET,materialize)
        else:options,proposals,attempts,trace=g.construct(empty,OFFSET,measure,materialize)
        if all(options) and last_table is None:measure(options)
        times["construction_and_measurement"]=perf_counter()-start
        result.update(local=local_quality(proposals,q.N*q.BIRTH_POLLS),
                      option_counts=[len(z) for z in options],
                      attempts=attempts,growth_trace=trace,optical_calls=optical_calls,
                      materialization_calls=materializations)
        if trace:
            result["local_by_stage"]=[local_quality(
                [z for z in proposals if z["record"]["growth_stage"]==k],q.N*row["slots_per_identity"])
                for k,row in enumerate(trace)]
            result["transactions"]=[{"identity":z["record"]["identity"],
                "number":z["record"]["number"],"guide":z["record"]["constructive_guide"],
                "measured":z["record"].get("measured_structure")} for z in proposals]
        if all(options):
            start=perf_counter()
            nominal,robust,tensor,keys,_=last_table
            archive_tables(out,last_table)
            choices,stats=scale.shortlist(options,nominal,robust,None)
            result["joint_search"]=stats
            from whole_path_growth import support_report
            result["domain_support"]=support_report(options,nominal,robust)
            trials=[[options[i][j] for i,j in enumerate(row["choice"])] for row in choices]
            times["archive_and_joint_selection"]=perf_counter()-start
            if len(trials)>h.BUDGET:raise RuntimeError("affine trial budget changed")
            start=perf_counter()
            originals=pool.original_groups(trials)
            cache={};retained=[]
            for j,(row,trial,original) in enumerate(zip(choices,trials,originals,strict=True)):
                rr,pp,scores,parity=perf.verify_trial(trial,row["choice"],nominal,robust,tensor,keys,original=original)
                profile=w.profile(rr,pp,[z["record"] for z in trial])
                affine=q.audit_affine([z["d"] for z in trial],cache)
                summary=r.summary(trial,rr,affine,pp,scores)
                summary["constraint_families"]=profile
                summary["phase_persistence"]=[z["record"]["phase_persistence"] for z in trial]
                entry={"id":j,"choice":row["choice"],"focus":row["focus"],
                       "independent_optical_verification":parity,"summary":summary,
                       "exact_gate_pass":h.valid_audit(affine),"affine_residual":h.residual(affine)}
                result["groups"].append(entry)
                if entry["exact_gate_pass"]:retained.append(entry)
            times["independent_shortlist_and_affine"]=perf_counter()-start
            selected=min(retained,key=lambda z:(e.order(z["summary"]["constraint_families"],
                                                        "balanced",z["affine_residual"]),z["id"])) if retained else None
            result["selected"]=None if selected is None else selected["id"]
            if selected is not None:
                for z in trials[selected["id"]]:z["record"]["decision"]="selected"
            # Selection is frozen before all independent nine-phase audits.
            start=perf_counter()
            probes=[[{**z,"phases":r.phase_descriptions(z,r.AUDIT_PHASES)} for z in trial] for trial in trials]
            audits=pool.original_groups(probes,r.AUDIT_PHASES)
            chart_rows=[]
            for entry,trial,checked,table in zip(result["groups"],trials,probes,audits,strict=True):
                _,rp,rt,rk,_=table
                scores=r.group_scores(rt,rk,(0,)*q.N);rows=q.group_rows(rp,(0,)*q.N)
                audit=r.phase_summary(rows,scores,r.AUDIT_PHASES)
                audit["topology"]=[r.topology_profile(z["phases"]) for z in checked]
                audit["self_persistence"]=[w.persistence(z["phases"],r.AUDIT_PHASES) for z in checked]
                k=len(r.PHASES)
                error=float(np.max(abs(scores[:,:,:k,:k]-np.asarray(entry["summary"]["independent_phase"]["scores"]))))
                if error>1e-6:raise RuntimeError("independent nine-phase remeasurement parity")
                entry["audit"]=audit;entry["audit_remeasurement_max_error"]=error
                entry["nine_phase_diagnostic_pass"]=bool(entry["summary"]["structurally_feasible_at_measured_phases"]
                    and entry["exact_gate_pass"] and not audit["flags"] and not any(z["mismatches"] for z in audit["topology"]))
                label=f'group-{entry["id"]}'
                r.phase_charts(checked,out,label+"-phases",r.AUDIT_PHASES)
                chart_rows.append((label+(" selected" if entry["id"]==result["selected"] else " rejected"),
                                   [z["s"].graph for z in trial],[z["d"] for z in trial]))
            if chart_rows:a.charts(chart_rows,out)
            if selected is not None:result["selected_legacy_phase_audit"]=q.phase_audit(trials[selected["id"]])
            times["independent_final_audits"]=perf_counter()-start
        else:result["incomplete_joint_pool"]=True
        if proposals:q.galleries(proposals,out,0)
        write(out/"proposals.json",[z["record"] for z in proposals])
    result["end_to_end_seconds"]=perf_counter()-started
    write(out/"summary.json",result)
    return result

def main(out):
    out=Path(out);out.mkdir(parents=True,exist_ok=True)
    budget=min(6144*n.MIB,n.memory_limit()*2//5)
    report={"status":"MEASURED_CONSTRUCTIVE_GROWTH_CONTROLS_ONLY","source_commit":os.environ.get("GITHUB_SHA"),
            "alphabet_generated":False,"formal_synthesis_authorized":False,"protected_outcomes_read":False,
            "historical_seed_used":False,"reference_used_for_synthesis":False,
            "inventory_size":q.N,"slots_per_identity":q.BIRTH_POLLS,"stages":g.STAGES,
            "full_transforms":len(a.old.FINE),"workers":perf.workers(),"cache_budget_bytes":budget,
            "poll_offset":OFFSET,"arms":{}}
    for arm in ("blind_birth","measured_growth"):
        data=run_arm(arm,out/arm,budget)
        report["arms"][arm]={"local":data["local"],"option_counts":data["option_counts"],
            "selected":data["selected"],"joint_search":data.get("joint_search"),
            "stage_seconds":data["stage_seconds"],"end_to_end_seconds":data["end_to_end_seconds"],
            "groups":[{"id":z["id"],"focus":z["focus"],"choice":z["choice"],
                "profile":z["summary"]["constraint_families"],"exact_gate_pass":z["exact_gate_pass"],
                "audit_flags":z["audit"]["flags"],"audit_worst":z["audit"]["worst"],
                "nine_phase_diagnostic_pass":z["nine_phase_diagnostic_pass"]} for z in data["groups"]]}
        write(out/"summary.json",report)
        print(arm,json.dumps(report["arms"][arm],allow_nan=False),flush=True)
    report["limits"]=["One fresh matched initial-construction cohort; no claim of robustness across seeds.",
        "Both arms have eight slots per identity, same poll numbers and optimized measurement backend.",
        "Growth stages measure full native phase responses, then propose one transaction per slot using frozen joint evidence.",
        "All measurable ancestors and descendants remain in the final joint pool, no independent admission.",
        "Analytic continuous path directions are proposal-only, not extra materialized options or a perceptual threshold.",
        "Exact finite-domain feasibility, original independent full-grid shortlist, serial continuous affine and independent nine-phase audits retained.",
        "Parallel nine-phase scoring uses original uncached scorer; no historical seed or formal admission.",
        "No larger synthesis, no automatic retry, no recognition or width work."]
    write(out/"summary.json",report)

if __name__=="__main__":
    with scale.inventory_size(8):main(sys.argv[1])
