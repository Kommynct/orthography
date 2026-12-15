"""Phase232 coupled portfolio exchange, four empty states."""
import gzip
import json
import os
from pathlib import Path
import sys

import numpy as np
import shapely as S

import constraint_portfolio as t
import whole_path_restoration as c
import conflict_path_restoration as x
import portfolio_exchange as e
from shapely.geometry import Polygon

r=t.r
m=t.m
h=t.h
q=t.q
a=q.a
v=q.v
BASE_OPS=h.OPS+m.OPS+t.OPS+c.OPS
OPS=tuple(op for op in BASE_OPS if op not in x.REPLACED)+x.OPS
assert len(OPS)==len(BASE_OPS)
POLL_OFFSET=h.POLL_OFFSET
BUDGET=h.BUDGET

def historic(out):
    # Prior results supply only scalar negative-control metrics.
    root=Path(__file__).parent/"results/active-conflict-path/active-conflict-path-20261215-01"
    old=json.loads((root/"summary.json").read_text());final=old["final"]
    audit=old["independent_phase_audit"]
    incident={}
    for row in audit["rows"]:
        key="/".join(map(str,row["pair"]))
        incident[key]=incident.get(key,0)+row["flags"]
    return {"purpose":"read-only historical metrics; never a seed",
            "phase_flags":final["independent_phase"]["flags"],
            "phase_worst":final["independent_phase"]["worst"],
            "nominal_flags":sum(final["channels"][k]["flags"] for k in q.VISIBLE),
            "legacy_flags":sum(len(z["legacy"] or []) for z in final["physical"]),
            "audit_flags":audit["flags"],"audit_by_pair":incident}

def group_summary(state):
    return state["summary"]

def state_row(state):
    return {"id":state["id"],"parent":state["parent"],"focus":state["focus"],
            "profile":state["profile"],"affine_residual":state["residual"],
            "failed_families":t.failures(state["profile"])}

def write_json(path,data):
    path.write_text(json.dumps(data,indent=2,allow_nan=False)+"\n")

def main(out):
    out=Path(out);out.mkdir(parents=True,exist_ok=True)
    fixture=historic(out);write_json(out/"historical-exchange-audit.json",fixture)
    empty=q.joint_empty()
    result={"status":"COUPLED_PORTFOLIO_EXCHANGE_CONTROLS_ONLY","source_commit":os.environ.get("GITHUB_SHA"),
            "alphabet_generated":False,"formal_synthesis_authorized":False,
            "protected_outcomes_read":False,"historical_seed_used":False,"reference_used_for_synthesis":False,
            "autonomous_search_tested":True,"empty_identities":len(empty),"poll_offset":POLL_OFFSET,
            "historical_exchange_control":fixture,"replaced_operations":x.REPLACED,"birth_polls":q.BIRTH_POLLS,"rounds":q.ROUNDS,
            "affine_trials":BUDGET,"portfolio_cap":len(e.FOCI),"operations":OPS,
            "construction_phases":r.PHASES,"audit_phases":r.AUDIT_PHASES,
            "trace":[],"accepted_transactions":0,"initial":None,"final":None}
    archive=[];cache={};history=[];serial=0
    for step in range(q.ROUNDS+1):
        if step and not archive:break
        focus="balanced" if step==0 else e.ROUND_FOCUS[(step-1)%len(e.ROUND_FOCUS)]
        parent=None if not archive else e.pick_state(archive,focus)
        group=None if parent is None else parent["group"]
        rows=None if parent is None else parent["rows"]
        pr=None if parent is None else parent["phase_rows"]
        w=None if parent is None else parent["summary"]["affine"]
        options=[];proposals=[];attempts=[];exchange_slots=[]
        for i in range(q.N):
            block=[] if group is None else [group[i]]
            trees=r.robust_conflicts(i,group,pr)
            ops=["birth"]*q.BIRTH_POLLS if group is None else OPS
            exchanges,skipped=e.exchange_options(archive,parent,i,step,ops)
            exchange_slots.append({"identity":i,"count":len(exchanges),"skipped":sorted(skipped),
                                   "sources":[z["record"]["constructive_guide"]["retained_source_state"] for z in exchanges]})
            for j,op in enumerate(ops):
                if op in skipped:continue
                k=POLL_OFFSET+step*100003+i*3001+j*151
                guide=None
                try:
                    if group is None:s=q.birth(empty[i],k)
                    elif op.startswith("affine_"):s,guide=h.guided_edit(group,w,i,k,op=="affine_fill")
                    elif op in m.OPS:s,guide=m.edit(group,i,k,op,trees,1.4/(1.+.35*(step-1)))
                    elif op in t.OPS:s,guide=t.edit(group,i,k,op,trees)
                    elif op in c.OPS:s,guide=c.edit(group,i,k,op,trees,1.4/(1.+.35*(step-1)))
                    elif op in x.OPS:s,guide=x.edit(group,pr,i,k,op)
                    else:s=q.edit(group[i]["s"],k,op,trees,1.4/(1.+.35*(step-1)))
                    if s is None:
                        attempts.append({"identity":i,"number":j+1,"operation":op,"unavailable":True,"guide":guide});continue
                    z=c.materialize(s,i,j+1,op)
                    if guide is not None:z["record"]["constructive_guide"]=guide
                    proposals.append(z)
                    if "phases" in z:block.append(z)
                except (ValueError,v.engine.InvalidGeometry,S.errors.GEOSException) as exc:
                    attempts.append({"identity":i,"number":j+1,"operation":op,"error":str(exc)})
            proposals.extend(exchanges);block.extend(exchanges)
            if len(block)>(len(ops)+(1 if group is not None else 0)):raise ValueError("local option budget exceeded")
            options.append(block)
        record={"round":step,"focus":focus,"parent":None if parent is None else parent["id"],
                "option_counts":[len(z) for z in options],"attempts":attempts,"exchange_slots":exchange_slots,"affine_trials":[]}
        fresh=[]
        if all(options):
            table,robust,tensor,keys,counts=r.phase_tables(options)
            np.savez_compressed(out/f"phase-pairs-{step}.npz",keys=np.asarray(keys),
                                scores=tensor,phases=np.asarray(r.PHASES),channels=np.asarray(q.VISIBLE))
            # Keep complete measured response tables, compact losslessly.
            tablefile=f"pair-tables-{step}.json.gz"
            with gzip.open(out/tablefile,"wt",encoding="utf-8") as f:
                json.dump({"nominal":[{"key":key,"rows":rr} for key,rr in table.items()],
                           "robust":[{"key":key,"rows":rr} for key,rr in robust.items()]},f,allow_nan=False)
            choices,stats=e.shortlist(options,table,robust,None if parent is None else parent["profile"])
            record.update(**stats,unique_phase_descriptions=counts,pair_table_file=tablefile)
            for choice_row in choices:
                choice=choice_row["choice"];trial=[options[i][j] for i,j in enumerate(choice)]
                dd=[z["d"] for z in trial];rr=q.group_rows(table,choice)
                pp=q.group_rows(robust,choice);scores=r.group_scores(tensor,keys,choice)
                serial+=1;entry={"id":serial,"choice":choice,"focus":choice_row["focus"],"decision":"not_retained",
                                  "conflict_support":choice_row["conflict_support"],
                                  "exchange_sources":[z["record"].get("constructive_guide") for j,z in zip(choice,trial) if group is not None and j!=0 and z["record"]["operation"]=="portfolio_exchange"]}
                try:
                    ww=q.audit_affine(dd,cache)
                    summary=r.summary(trial,rr,ww,pp,scores)
                    summary["constraint_families"]=choice_row["profile"]
                    summary["phase_persistence"]=[z["record"]["phase_persistence"] for z in trial]
                    summary["failed_families"]=t.failures(choice_row["profile"])
                    entry.update(group=summary,exact_gate_pass=h.valid_audit(ww))
                    if not entry["exact_gate_pass"]:entry["decision"]="exact_affine_reject"
                    else:
                        fresh.append({"id":serial,"parent":record["parent"],"focus":choice_row["focus"],
                                      "profile":choice_row["profile"],"residual":h.residual(ww),
                                      "group":trial,"rows":rr,"phase_rows":pp,"summary":summary})
                except (ValueError,S.errors.GEOSException) as exc:
                    entry.update(decision="affine_audit_error",error=str(exc))
                record["affine_trials"].append(entry)
        archive,front=e.representatives(archive+fresh)
        retained={x["id"] for x in archive}
        record["frontier"]=[state_row(x) for x in front]
        record["retained"]=[state_row(x) for x in archive]
        if any(x["id"] in retained for x in fresh):result["accepted_transactions"]+=1
        for entry in record["affine_trials"]:
            choice=entry["choice"];trial=[options[i][j] for i,j in enumerate(choice)]
            if entry["id"] in retained:
                entry["decision"]="portfolio_retained"
                for i,j in enumerate(choice):
                    if group is None or j!=0:trial[i]["record"]["decision"]="selected"
            history.append((f"r{step} {entry['id']} {entry['decision']}",[z["s"].graph for z in trial],[z["d"] for z in trial]))
        record["proposals"]=[z["record"] for z in proposals]
        q.galleries(proposals,out,step)
        (out/f"round-{step}.json").write_text(json.dumps(record,allow_nan=False)+"\n")
        if archive:
            best=e.pick_state(archive,"balanced")
            result["final"]=group_summary(best)
            result["selected_state_id"]=best["id"]
            if result["initial"] is None:result["initial"]=group_summary(best)
        trace={k:z for k,z in record.items() if k not in ("proposals","attempts","affine_trials")}
        trace["affine_trials"]=[{"id":z["id"],"choice":z["choice"],"focus":z["focus"],
                                 "decision":z["decision"],"profile":z.get("group",{}).get("constraint_families"),
                                 "phase_flags":z.get("group",{}).get("independent_phase",{}).get("flags"),
                                 "phase_worst":z.get("group",{}).get("independent_phase",{}).get("worst"),
                                 "exchange_sources":z["exchange_sources"],
                                 "affine_residual":h.residual(z["group"]["affine"]) if "group" in z else None}
                                for z in record["affine_trials"]]
        result["trace"].append(trace)
        if history:a.charts(history,out)
        write_json(out/"summary.json",result)
        print("round",step,"focus",focus,"parent",record["parent"],"retained",sorted(retained),flush=True)
        if not archive:break
    if archive:
        best=e.pick_state(archive,"balanced")
        group=best["group"];rows=best["rows"]
        result["final_portfolio"]=[state_row(z) for z in archive]
        result["selected_state_id"]=best["id"]
        # Separate final charts, not implied from the last trial's status.
        final_dir=out/"final-group";final_dir.mkdir(exist_ok=True)
        a.charts([("selected",[z["s"].graph for z in group],[z["d"] for z in group])],final_dir)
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
        result["independent_phase_audit"]["self_persistence"]=[c.persistence(z["phases"],r.AUDIT_PHASES) for z in checked]
        expected=np.asarray(result["final"]["independent_phase"]["scores"])
        n=len(r.PHASES)
        err=float(np.max(abs(audit_scores[:,:,:n,:n]-expected)))
        result["phase_remeasurement_max_error"]=err
        if err>1e-6:raise ValueError("independent-phase pair table parity")
        r.phase_charts(checked,out,"final-phases",r.AUDIT_PHASES)
    result["limits"]=[
        "Four fresh empty states. Four local rounds, one active portfolio trajectory per round, four freshly measured affine trial groups per round.",
        "Separate feasibility families, bounded family-extreme shortlist, actual nondominated portfolio, no weighted pooling or global Pareto completeness claim.",
        "Already feasible families cannot regress within a trajectory; another retained trajectory may have different deficits.",
        "Coherence/cohesion/center preferences separate; no topology quotas, no arbitrary size pruning, no old rejected seeds.",
        "Whole coherent path refit is an explicit geometry change, preserves junction incidence and uses existing cubic bounds; fallback minimizes sampled deviation when the old fit tolerance is not attainable.",
        "Compound refit, bend and link options receive actual exported measurements. Self-persistence is a separate physical diagnostic, not a recognition threshold.",
        "Actual worst-phase incident witnesses guide whole coherent path rewrite, terminal relocation and free links. Frozen clearance is proposal-only.",
        "Worst optical excess and violation count are independent componentwise Pareto coordinates. Distinct retained trajectories receive separate count, severity and repair objectives.",
        "Only currently retained trajectories generated in this fresh run can contribute exchanges; every exchange is remeasured jointly. Rotate displaced local polls; no increase in option or affine trial cap.",
        "Fresh replacement is an explicit joint choice from empty geometry, not a restart or rejected seed.",
        "Five construction phases and nine diagnostic audit phases, not exhaustive native optical qualification. Formal gates unchanged."
    ]
    write_json(out/"summary.json",result)

if __name__=="__main__":
    main(sys.argv[1])
