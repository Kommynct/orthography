"""Phase227: coherent axis/region joint restoration, fresh empty geometry."""
import json
import math
import os
from pathlib import Path
import sys

import numpy as np
import shapely as S
from shapely.geometry import Polygon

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

def historical_coherence():
    # Read-only diagnostic. The archived graph and regions are destroyed on
    # return; only scalar measurements are retained in the fresh experiment.
    root=Path(__file__).parent/"results/affine-joint-selection/affine-joint-selection-20261215-01"
    final=json.loads((root/"summary.json").read_text())["final"]
    records=[]
    for i,(state,path) in enumerate(zip(final["states"],final["paths"])):
        try:
            graph=state["graph"]
            g=a.Graph(np.asarray(graph["nodes"],float).reshape(-1,3),
                      tuple(tuple(e) for e in graph["edges"]),
                      np.asarray(graph["handles"],float).reshape(-1,2,2))
            parse=lambda z:q.sr.affine.parse_path(z) if z else Polygon()
            s=q.f.State(g,parse(state["added"]),parse(state["cut"]),state["precision"])
            z=parse(path)
            d=a.describe(g,allow_disconnected=True,region_override=z) if g.edges else q.visible_description(z)
            records.append({"identity":i,"profile":m.coherence(s,d)})
        except (ValueError,S.errors.GEOSException) as exc:
            records.append({"identity":i,"error":str(exc)})
    return {"purpose":"historical negative geometry control only; never a seed",
            "measured":sum("profile" in x for x in records),"rows":records}

def main(out):
    out=Path(out);out.mkdir(parents=True,exist_ok=True)
    fixture=historical_coherence()
    (out/"historical-coherence-audit.json").write_text(json.dumps(fixture,indent=2,allow_nan=False)+"\n")
    empty=q.joint_empty()
    result={"status":"COHERENT_FREE_GEOMETRY_CONTROLS_ONLY","source_commit":os.environ.get("GITHUB_SHA"),
            "alphabet_generated":False,"formal_synthesis_authorized":False,"protected_outcomes_read":False,
            "historical_seed_used":False,"reference_used_for_synthesis":False,
            "autonomous_search_tested":True,"empty_identities":len(empty),
            "birth_polls":q.BIRTH_POLLS,"rounds":q.ROUNDS,"affine_trials":BUDGET,
            "point_polls":POINT_POLLS,"poll_offset":POLL_OFFSET,"operations":OPS,
            "historical_coherence_control":{k:v for k,v in fixture.items() if k!="rows"},
            "trace":[],"accepted_transactions":0,"initial":None,"final":None}
    group=None;rows=None;w=None;cache={};history=[]
    for step_index in range(q.ROUNDS+1):
        if step_index and group is None:break
        options=[];proposals=[];attempts=[]
        for i in range(q.N):
            block=[] if group is None else [group[i]]
            trees=q.conflicts(i,None if group is None else [z["d"] for z in group],rows)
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
                    z=m.materialize(s,i,j+1,op)
                    if guide is not None:z["record"]["constructive_guide"]=guide
                    proposals.append(z)
                    if z["d"] is not None:block.append(z)
                except (ValueError,v.engine.InvalidGeometry,S.errors.GEOSException) as exc:
                    attempts.append({"identity":i,"number":j+1,"operation":op,"error":str(exc)})
            options.append(block)
        record={"round":step_index,"option_counts":[len(z) for z in options],
                "attempts":attempts,"affine_trials":[]}
        if all(options):
            table=q.pair_tables(options)
            ranked=m.ranked_choices(options,table,group,rows)
            predicted,frozen=predict(options,ranked,w)
            choices,front=shortlist(ranked,predicted)
            record.update(joint_combinations=math.prod(map(len,options)),
                          improving_combinations=len(ranked),predicted_combinations=len(predicted),
                          predicted_frontier=front,frozen_pair_table=[{"key":k,"residual":z} for k,z in frozen.items()],
                          pair_table=[{"key":key,"rows":rr} for key,rr in table.items()])
            trial_states={}
            for choice in choices:
                trial=[options[i][j] for i,j in enumerate(choice)]
                dd=[z["d"] for z in trial];rr=q.group_rows(table,choice)
                entry={"choice":choice,"decision":"not_selected"}
                trial_states[choice]=(trial,dd,rr)
                try:
                    ww=q.audit_affine(dd,cache)
                    entry.update(group=m.group_summary(trial,rr,ww),
                                 old_strict_pass=q.affine_ok(ww,w),
                                 exact_gate_pass=valid_audit(ww))
                    if not entry["exact_gate_pass"]:entry["decision"]="exact_affine_reject"
                except (ValueError,S.errors.GEOSException) as exc:
                    entry.update(decision="affine_audit_error",error=str(exc))
                record["affine_trials"].append(entry)
            selected,actual_front=actual_selection(record["affine_trials"],result["final"])
            record["actual_frontier"]=actual_front;record["selected"]=selected
            for entry in record["affine_trials"]:
                choice=tuple(entry["choice"]);trial,dd,rr=trial_states[choice]
                if choice==selected:
                    entry["decision"]="accepted"
                    for i,j in enumerate(choice):
                        if group is None or j!=0:trial[i]["record"]["decision"]="selected"
                    group,rows,w=trial,rr,entry["group"]["affine"]
                    result["accepted_transactions"]+=1
                    if result["initial"] is None:result["initial"]=entry["group"]
                    result["final"]=entry["group"]
                history.append((f"r{step_index} {'selected' if choice==selected else 'rejected'}",[z["s"].graph for z in trial],dd))
        record["proposals"]=[z["record"] for z in proposals]
        q.galleries(proposals,out,step_index)
        (out/f"round-{step_index}.json").write_text(json.dumps(record,allow_nan=False)+"\n")
        result["trace"].append({k:z for k,z in record.items() if k not in
            ("proposals","pair_table","frozen_pair_table","attempts","affine_trials","predicted_frontier","actual_frontier")})
        result["trace"][-1]["affine_trials"]=[{"choice":z["choice"],"decision":z["decision"],
            "rank":z.get("group",{}).get("rank"),
            "affine_residual":residual(z["group"]["affine"]) if "group" in z else None,
            "old_strict_pass":z.get("old_strict_pass"),"exact_gate_pass":z.get("exact_gate_pass")} for z in record["affine_trials"]]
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
    result["limits"]=[
        "Fresh bounded four-state search; no archived geometry or glyph seeds. Same Phase226 poll offset for paired birth/control direction comparison.",
        "Axis/region reconciliation explicitly changes exported ink; missing axes remain representable but are explicit completeness deficits.",
        "Raw/minimized discrepancy and generated/actual distance are physical diagnostics, not calibrated perceptual scores or hard thresholds.",
        "Morphological opening/closing are measurement only, never hidden geometry pruning or hole filling.",
        "All visible .74 rows and applicable generated axes independently evaluated; a fully feasible structural family cannot regress.",
        "Legacy guards, full-region exact affine tolerance and formal criteria unchanged. Phase robustness remains post-hoc diagnostic until Phase228.",
        "No formal qualification, human performance claim or global optimum."
    ]
    (out/"summary.json").write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")

if __name__=="__main__":
    main(sys.argv[1])
