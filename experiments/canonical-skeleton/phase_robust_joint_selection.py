"""Phase228: actual independent optical phase robust joint restoration."""
import json
import math
import os
from pathlib import Path
import sys

import numpy as np
import shapely as S

import phase_robust_geometry as r
import coherent_free_geometry as m
import affine_joint_selection as h

q=h.q
a=q.a
v=q.v
OPS=h.OPS+m.OPS
POLL_OFFSET=h.POLL_OFFSET
BUDGET=h.BUDGET
POINT_POLLS=h.POINT_POLLS
predict=h.predict
shortlist=h.shortlist
guided_edit=h.guided_edit
valid_audit=h.valid_audit
actual_selection=h.actual_selection
residual=h.residual

def historical_phase():
    # Read-only stored response metrics, not historical geometry or witnesses.
    root=Path(__file__).parent/"results/coherent-free-geometry/coherent-free-geometry-20261215-01"
    old=json.loads((root/"summary.json").read_text())
    rows=[z for phase in old["phase_audit"] for z in phase["rows"] if z["channel"] in q.VISIBLE]
    return {"purpose":"historical synchronous-phase negative control only; never a seed",
            "tested":len(rows),"flags":sum(z["similarity"]>q.sr.LIMIT for z in rows),
            "worst":max(z["similarity"] for z in rows)}

def main(out):
    out=Path(out);out.mkdir(parents=True,exist_ok=True)
    fixture=historical_phase()
    (out/"historical-phase-audit.json").write_text(json.dumps(fixture,indent=2,allow_nan=False)+"\n")
    empty=q.joint_empty()
    result={"status":"PHASE_ROBUST_GEOMETRY_CONTROLS_ONLY","source_commit":os.environ.get("GITHUB_SHA"),
            "alphabet_generated":False,"formal_synthesis_authorized":False,"protected_outcomes_read":False,
            "historical_seed_used":False,"reference_used_for_synthesis":False,
            "autonomous_search_tested":True,"empty_identities":len(empty),
            "birth_polls":q.BIRTH_POLLS,"rounds":q.ROUNDS,"affine_trials":BUDGET,
            "point_polls":POINT_POLLS,"poll_offset":POLL_OFFSET,"operations":OPS,
            "historical_phase_control":{"tested":fixture["tested"],"flags":fixture["flags"],"worst":fixture["worst"]},
            "construction_phases":r.PHASES,"audit_phases":r.AUDIT_PHASES,
            "trace":[],"accepted_transactions":0,"initial":None,"final":None}
    group=None;rows=None;pr=None;w=None;cache={};history=[]
    for step_index in range(q.ROUNDS+1):
        if step_index and group is None:break
        options=[];proposals=[];attempts=[]
        for i in range(q.N):
            block=[] if group is None else [group[i]]
            trees=r.robust_conflicts(i,group,pr)
            ops=["birth"]*q.BIRTH_POLLS if group is None else OPS
            for j,op in enumerate(ops):
                k=POLL_OFFSET+step_index*100003+i*3001+j*151
                guide=None
                try:
                    if group is None:s=q.birth(empty[i],k)
                    elif op.startswith("affine_"):s,guide=guided_edit(group,w,i,k,op=="affine_fill")
                    elif op in m.OPS:s,guide=m.edit(group,i,k,op,trees,1.4/(1.+.35*(step_index-1)))
                    else:s=q.edit(group[i]["s"],k,op,trees,1.4/(1.+.35*(step_index-1)))
                    if s is None:
                        attempts.append({"identity":i,"number":j+1,"operation":op,"unavailable":True,"guide":guide});continue
                    z=r.materialize(s,i,j+1,op)
                    if guide is not None:z["record"]["constructive_guide"]=guide
                    proposals.append(z)
                    if "phases" in z:block.append(z)
                except (ValueError,v.engine.InvalidGeometry,S.errors.GEOSException) as exc:
                    attempts.append({"identity":i,"number":j+1,"operation":op,"error":str(exc)})
            options.append(block)
        record={"round":step_index,"option_counts":[len(z) for z in options],
                "attempts":attempts,"affine_trials":[]}
        if all(options):
            table,robust,tensor,keys,counts=r.phase_tables(options)
            np.savez_compressed(out/f"phase-pairs-{step_index}.npz",
                                keys=np.asarray(keys),scores=tensor,phases=np.asarray(r.PHASES),
                                channels=np.asarray(q.VISIBLE))
            ranked=r.ranked_choices(options,table,robust,group,rows,pr)
            predicted,frozen=predict(options,ranked,w)
            choices,front=shortlist(ranked,predicted)
            record.update(joint_combinations=math.prod(map(len,options)),
                          improving_combinations=len(ranked),predicted_combinations=len(predicted),
                          predicted_frontier=front,frozen_pair_table=[{"key":k,"residual":z} for k,z in frozen.items()],
                          pair_table=[{"key":key,"rows":rr} for key,rr in table.items()],
                          phase_pair_table=[{"key":key,"rows":rr} for key,rr in robust.items()],
                          unique_phase_descriptions=counts)
            trial_states={}
            for choice in choices:
                trial=[options[i][j] for i,j in enumerate(choice)]
                dd=[z["d"] for z in trial];rr=q.group_rows(table,choice)
                pp=q.group_rows(robust,choice);scores=r.group_scores(tensor,keys,choice)
                entry={"choice":choice,"decision":"not_selected"}
                trial_states[choice]=(trial,dd,rr,pp)
                try:
                    ww=q.audit_affine(dd,cache)
                    entry.update(group=r.summary(trial,rr,ww,pp,scores),
                                 old_strict_pass=q.affine_ok(ww,w),
                                 exact_gate_pass=valid_audit(ww))
                    if not entry["exact_gate_pass"]:entry["decision"]="exact_affine_reject"
                except (ValueError,S.errors.GEOSException) as exc:
                    entry.update(decision="affine_audit_error",error=str(exc))
                record["affine_trials"].append(entry)
            selected,actual_front=actual_selection(record["affine_trials"],result["final"])
            record["actual_frontier"]=actual_front;record["selected"]=selected
            for entry in record["affine_trials"]:
                choice=tuple(entry["choice"]);trial,dd,rr,pp=trial_states[choice]
                if choice==selected:
                    entry["decision"]="accepted"
                    for i,j in enumerate(choice):
                        if group is None or j!=0:trial[i]["record"]["decision"]="selected"
                    group,rows,pr,w=trial,rr,pp,entry["group"]["affine"]
                    result["accepted_transactions"]+=1
                    if result["initial"] is None:result["initial"]=entry["group"]
                    result["final"]=entry["group"]
                history.append((f"r{step_index} {'selected' if choice==selected else 'rejected'}",[z["s"].graph for z in trial],dd))
        record["proposals"]=[z["record"] for z in proposals]
        q.galleries(proposals,out,step_index)
        (out/f"round-{step_index}.json").write_text(json.dumps(record,allow_nan=False)+"\n")
        result["trace"].append({k:z for k,z in record.items() if k not in
            ("proposals","pair_table","phase_pair_table","frozen_pair_table","attempts","affine_trials","predicted_frontier","actual_frontier")})
        result["trace"][-1]["affine_trials"]=[{"choice":z["choice"],"decision":z["decision"],
            "rank":z.get("group",{}).get("rank"),
            "affine_residual":residual(z["group"]["affine"]) if "group" in z else None,
            "old_strict_pass":z.get("old_strict_pass"),"exact_gate_pass":z.get("exact_gate_pass"),
            "phase_flags":z.get("group",{}).get("independent_phase",{}).get("flags"),
            "phase_worst":z.get("group",{}).get("independent_phase",{}).get("worst")} for z in record["affine_trials"]]
        if history:a.charts(history,out)
        (out/"summary.json").write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")
        print("round",step_index,result["trace"][-1],flush=True)
        if group is None:break
    if group is not None:
        direct=q.group_rows(q.pair_tables([[z] for z in group]),(0,)*q.N)
        old={(tuple(z["pair"]),z["channel"]):z["similarity"] for z in rows}
        new={(tuple(z["pair"]),z["channel"]):z["similarity"] for z in direct}
        if old.keys()!=new.keys():raise ValueError("pair table coverage mismatch")
        err=max(abs(old[k]-new[k]) for k in old)
        if err>1e-6:raise ValueError("joint pair table parity")
        result["final_remeasurement_max_error"]=err
        result["phase_audit"]=q.phase_audit(group)
        checked=[{**z,"phases":r.phase_descriptions(z,r.AUDIT_PHASES)} for z in group]
        _,rp,rt,rk,_=r.phase_tables([[z] for z in checked],r.AUDIT_PHASES)
        audit_scores=r.group_scores(rt,rk,(0,)*q.N)
        audit_rows=q.group_rows(rp,(0,)*q.N)
        result["independent_phase_audit"]=r.phase_summary(audit_rows,audit_scores,r.AUDIT_PHASES)
        result["independent_phase_audit"]["topology"]=[r.topology_profile(z["phases"]) for z in checked]
        expected=np.asarray(result["final"]["independent_phase"]["scores"])
        n=len(r.PHASES)
        err=float(np.max(abs(audit_scores[:,:,:n,:n]-expected)))
        result["phase_remeasurement_max_error"]=err
        if err>1e-6:raise ValueError("independent-phase pair table parity")
        r.phase_charts(checked,out,"final-phases",r.AUDIT_PHASES)
    result["limits"]=[
        "Fresh bounded four-state search; same Phase226/227 deterministic poll offset, no archived geometry seeds.",
        "Every available local pair receives all 25 independent five-phase comparisons per visible channel and the unchanged full transform grid in both directions.",
        "Phase topology and worst actual independent-phase similarity enter joint selection; actual worst witnesses guide edits in unshifted physical coordinates.",
        "Nominal, generated-axis and legacy physical gates unchanged; missing axes remain explicit. Coherence diagnostics retained.",
        "Four diagonal phase offsets audited only after selection. This bounded phase set does not qualify arbitrary physical phase, all native sizes or human recognition.",
        "Continuous full-region affine audits on shortlisted groups retained; no formal acceptance, threshold relaxation or global optimum claim."
    ]
    (out/"summary.json").write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")

if __name__=="__main__":
    main(sys.argv[1])
