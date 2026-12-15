"""Phase230 whole coherent path restoration, four empty states."""
import gzip
import json
import os
from pathlib import Path
import sys

import numpy as np
import shapely as S

import constraint_portfolio as t
import whole_path_restoration as c
from shapely.geometry import Polygon

r=t.r
m=t.m
h=t.h
q=t.q
a=q.a
v=q.v
OPS=h.OPS+m.OPS+t.OPS+c.OPS
POLL_OFFSET=h.POLL_OFFSET
BUDGET=h.BUDGET

def historic(out):
    # Geometry is opened only for a frozen negative control. Return scalar
    # metrics, never a state, path, witness or candidate for fresh search.
    root=Path(__file__).parent/"results/constraint-portfolio/constraint-portfolio-20261215-01"
    old=json.loads((root/"summary.json").read_text());final=old["final"]
    rows=[];before=[];after=[]
    for i,state in enumerate(final["states"]):
        g=state["graph"]
        graph=a.Graph(np.asarray(g["nodes"],float).reshape(-1,3),
                      tuple(tuple(e) for e in g["edges"]),np.asarray(g["handles"],float).reshape(-1,2,2))
        parse=lambda z:q.sr.affine.parse_path(z) if z else Polygon()
        s=q.f.State(graph,parse(state["added"]),parse(state["cut"]),state["precision"])
        d=q.a.describe(graph,allow_disconnected=True,region_override=s.region(v.FINE_TOL))
        before.append((s,d))
        record={"identity":i,"old_cubics":len(graph.edges),"old_legacy":q.physical(s,d)["legacy"],
                "old_shortest":d["quality"]["generated_axis"]["shortest_edge"]}
        try:
            if record["old_legacy"]:
                hstate,guide=c.regularize(s)
                if hstate is None:raise ValueError("no whole path option")
                d2=a.describe(hstate.graph,allow_disconnected=True,region_override=hstate.region(v.FINE_TOL))
                record.update(guide=guide,new_legacy=q.physical(hstate,d2)["legacy"],
                              new_shortest=d2["quality"]["generated_axis"]["shortest_edge"],
                              new_cubics=len(hstate.graph.edges),
                              region_discrepancy=q.sr.affine.distance(d["region"],d2["region"]),
                              old_topology=d["quality"]["vector_topology"],new_topology=d2["quality"]["vector_topology"])
                after.append((hstate,d2))
            else:after.append((s,d))
        except (ValueError,v.engine.InvalidGeometry,S.errors.GEOSException) as exc:
            record["error"]=str(exc);after.append((s,d))
        rows.append(record)
    directory=out/"historical-refit";directory.mkdir(exist_ok=True)
    a.charts([(label,[s.graph for s,d in group],[d for s,d in group]) for label,group in
              (("historical negative",before),("explicit refit control",after))],directory)
    return {"purpose":"historical refit control only; never a seed",
            "phase_flags":final["independent_phase"]["flags"],
            "phase_worst":final["independent_phase"]["worst"],
            "nominal_flags":sum(final["channels"][k]["flags"] for k in q.VISIBLE),
            "legacy_flags":sum(len(x["legacy"] or []) for x in final["physical"]),
            "audit_flags":old["independent_phase_audit"]["flags"],"refit_controls":rows}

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
    fixture=historic(out);write_json(out/"historical-refit-audit.json",fixture)
    empty=q.joint_empty()
    result={"status":"WHOLE_PATH_RESTORATION_CONTROLS_ONLY","source_commit":os.environ.get("GITHUB_SHA"),
            "alphabet_generated":False,"formal_synthesis_authorized":False,
            "protected_outcomes_read":False,"historical_seed_used":False,"reference_used_for_synthesis":False,
            "autonomous_search_tested":True,"empty_identities":len(empty),"poll_offset":POLL_OFFSET,
            "historical_refit_control":fixture,"birth_polls":q.BIRTH_POLLS,"rounds":q.ROUNDS,
            "affine_trials":BUDGET,"portfolio_cap":len(t.FOCI),"operations":OPS,
            "construction_phases":r.PHASES,"audit_phases":r.AUDIT_PHASES,
            "trace":[],"accepted_transactions":0,"initial":None,"final":None}
    archive=[];cache={};history=[];serial=0
    for step in range(q.ROUNDS+1):
        if step and not archive:break
        focus="balanced" if step==0 else t.ROUND_FOCUS[(step-1)%len(t.ROUND_FOCUS)]
        parent=None if not archive else c.pick_state(archive,focus)
        group=None if parent is None else parent["group"]
        rows=None if parent is None else parent["rows"]
        pr=None if parent is None else parent["phase_rows"]
        w=None if parent is None else parent["summary"]["affine"]
        options=[];proposals=[];attempts=[]
        for i in range(q.N):
            block=[] if group is None else [group[i]]
            trees=r.robust_conflicts(i,group,pr)
            ops=["birth"]*q.BIRTH_POLLS if group is None else OPS
            for j,op in enumerate(ops):
                k=POLL_OFFSET+step*100003+i*3001+j*151
                guide=None
                try:
                    if group is None:s=q.birth(empty[i],k)
                    elif op.startswith("affine_"):s,guide=h.guided_edit(group,w,i,k,op=="affine_fill")
                    elif op in m.OPS:s,guide=m.edit(group,i,k,op,trees,1.4/(1.+.35*(step-1)))
                    elif op in t.OPS:s,guide=t.edit(group,i,k,op,trees)
                    elif op in c.OPS:s,guide=c.edit(group,i,k,op,trees,1.4/(1.+.35*(step-1)))
                    else:s=q.edit(group[i]["s"],k,op,trees,1.4/(1.+.35*(step-1)))
                    if s is None:
                        attempts.append({"identity":i,"number":j+1,"operation":op,"unavailable":True,"guide":guide});continue
                    z=c.materialize(s,i,j+1,op)
                    if guide is not None:z["record"]["constructive_guide"]=guide
                    proposals.append(z)
                    if "phases" in z:block.append(z)
                except (ValueError,v.engine.InvalidGeometry,S.errors.GEOSException) as exc:
                    attempts.append({"identity":i,"number":j+1,"operation":op,"error":str(exc)})
            options.append(block)
        record={"round":step,"focus":focus,"parent":None if parent is None else parent["id"],
                "option_counts":[len(z) for z in options],"attempts":attempts,"affine_trials":[]}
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
            choices,stats=c.shortlist(options,table,robust,None if parent is None else parent["profile"])
            record.update(**stats,unique_phase_descriptions=counts,pair_table_file=tablefile)
            for choice_row in choices:
                choice=choice_row["choice"];trial=[options[i][j] for i,j in enumerate(choice)]
                dd=[z["d"] for z in trial];rr=q.group_rows(table,choice)
                pp=q.group_rows(robust,choice);scores=r.group_scores(tensor,keys,choice)
                serial+=1;entry={"id":serial,"choice":choice,"focus":choice_row["focus"],"decision":"not_retained"}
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
        archive,front=c.representatives(archive+fresh)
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
            best=t.pick_state(archive,"balanced")
            result["final"]=group_summary(best)
            result["selected_state_id"]=best["id"]
            if result["initial"] is None:result["initial"]=group_summary(best)
        trace={k:z for k,z in record.items() if k not in ("proposals","attempts","affine_trials")}
        trace["affine_trials"]=[{"id":z["id"],"choice":z["choice"],"focus":z["focus"],
                                 "decision":z["decision"],"profile":z.get("group",{}).get("constraint_families"),
                                 "phase_flags":z.get("group",{}).get("independent_phase",{}).get("flags"),
                                 "phase_worst":z.get("group",{}).get("independent_phase",{}).get("worst"),
                                 "affine_residual":h.residual(z["group"]["affine"]) if "group" in z else None}
                                for z in record["affine_trials"]]
        result["trace"].append(trace)
        if history:a.charts(history,out)
        write_json(out/"summary.json",result)
        print("round",step,"focus",focus,"parent",record["parent"],"retained",sorted(retained),flush=True)
        if not archive:break
    if archive:
        best=t.pick_state(archive,"balanced")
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
        "Distinct hard response profiles, rather than option IDs alone, allocate the four affine trials.",
        "Five construction phases and nine diagnostic audit phases, not exhaustive native optical qualification. Formal gates unchanged."
    ]
    write_json(out/"summary.json",result)

if __name__=="__main__":
    main(sys.argv[1])
