"""Phase234 scalable joint structural construction, eight empty states."""
import gzip
import json
import os
from pathlib import Path
import sys
from time import perf_counter

import numpy as np
import shapely as S

import constraint_portfolio as t
import whole_path_restoration as c
import conflict_path_restoration as x
import portfolio_exchange as e
import feedback_restoration as f
import scalable_joint_search as scale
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
assert set(f.RESERVED)<=set(OPS) and not (set(f.RESERVED)&set(e.EXCHANGE_SLOTS))
POLL_OFFSET=h.POLL_OFFSET
BUDGET=h.BUDGET

def historic(out):
    # Prior results supply only scalar negative-control metrics.
    root=Path(__file__).parent/"results/measured-joint-feedback/measured-joint-feedback-20261215-01"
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
            "audit_flags":audit["flags"],"audit_worst":audit["worst"],"audit_by_pair":incident,
            "four_identity_passes":[z["id"] for z in old["portfolio_audits"] if z["nine_phase_diagnostic_pass"]],
            "final_portfolio_profiles":[{"id":z["id"],"phase":z["profile"]["phase"],
                "nominal":z["profile"]["nominal"],"axis":z["profile"]["axis"],"legacy":z["profile"]["legacy"]}
                for z in old["final_portfolio"]]}

def group_summary(state):
    return state["summary"]

def state_row(state):
    return {"id":state["id"],"parent":state["parent"],"focus":state["focus"],
            "profile":state["profile"],"affine_residual":state["residual"],
            "failed_families":t.failures(state["profile"])}

def write_json(path,data):
    path.write_text(json.dumps(data,indent=2,allow_nan=False)+"\n")

def main(out,fast=None,affine=None,materializer=None,*,joint_native_budget=0):
    if joint_native_budget and (fast is None or materializer is None):
        raise ValueError("joint native initializer requires validated full backends")
    out=Path(out);out.mkdir(parents=True,exist_ok=True)
    fixture=historic(out);write_json(out/"historical-four-qualification.json",fixture)
    empty=q.joint_empty()
    result={"status":"EIGHT_IDENTITY_SCALING_CONTROLS_ONLY","source_commit":os.environ.get("GITHUB_SHA"),
            "alphabet_generated":False,"formal_synthesis_authorized":False,
            "protected_outcomes_read":False,"historical_seed_used":False,"reference_used_for_synthesis":False,
            "autonomous_search_tested":True,"empty_identities":len(empty),"poll_offset":POLL_OFFSET,
            "historical_four_control":fixture,"inventory_size":q.N,"pair_count":len(q.PAIRS),
            "beam_width":scale.BEAM,"beam_leaves":scale.LEAVES,"feasibility_node_cap":scale.NODE_CAP,"feasibility_solution_cap":scale.SOLUTION_CAP,"feedback_operations":f.OPS,"reserved_operations":f.RESERVED,"replaced_operations":x.REPLACED,"birth_polls":q.BIRTH_POLLS,"rounds":q.ROUNDS,
            "affine_trials":BUDGET,"portfolio_cap":len(e.FOCI),"operations":OPS,
            "construction_phases":r.PHASES,"audit_phases":r.AUDIT_PHASES,
            "trace":[],"accepted_transactions":0,"initial":None,"final":None}
    measure=r.phase_tables if fast is None else fast.measure
    audit_affine=q.audit_affine if affine is None else affine.audit
    result["optimized_backend"]=fast is not None
    result["parallel_affine"]=affine is not None
    result["deep_optimized"]=materializer is not None
    if joint_native_budget:
        result["initializer"]="joint_native_growth"
        result["partial_cache_reserve_bytes"]=joint_native_budget
        result["parallel_original_final_audits"]=True
    def materialize_tasks(tasks):
        if materializer is not None:
            return materializer.materialize(tasks,capture_errors=True)
        output=[]
        for task in tasks:
            try:output.append(c.materialize(*task))
            except (ValueError,v.engine.InvalidGeometry,S.errors.GEOSException) as exc:
                output.append({"materialization_error":str(exc)})
        return output
    archive=[];cache={};history=[];serial=0
    for step in range(q.ROUNDS+1):
        if step and not archive:break
        stage_start=perf_counter();timings={}
        def mark(name):
            nonlocal stage_start
            now=perf_counter();timings[name]=now-stage_start;stage_start=now
            print("round",step,"stage",name,round(timings[name],3),"seconds",flush=True)
        focus="balanced" if step==0 else e.ROUND_FOCUS[(step-1)%len(e.ROUND_FOCUS)]
        parent=None if not archive else e.pick_state(archive,focus)
        group=None if parent is None else parent["group"]
        rows=None if parent is None else parent["rows"]
        pr=None if parent is None else parent["phase_rows"]
        w=None if parent is None else parent["summary"]["affine"]
        options=[];proposals=[];attempts=[];exchange_slots=[];plans=[];pending=[]
        initial_table=None;initial_stats=None;initial_measure_seconds=0.
        if step==0 and joint_native_budget:
            import joint_native_growth as growth
            import benchmark_measured_constructive_growth as control
            def measure_initial(domain):
                nonlocal initial_table,initial_stats,initial_measure_seconds
                start=perf_counter()
                initial_table=measure(domain);initial_stats=fast.stats.copy()
                initial_measure_seconds+=perf_counter()-start
                return initial_table
            options,proposals,attempts,initial_trace=growth.construct(
                empty,POLL_OFFSET,measure_initial,materialize_tasks,
                pool=materializer,proposal_budget=joint_native_budget)
            if len(proposals)+len(attempts)!=q.N*q.BIRTH_POLLS:
                raise RuntimeError("initial full-slot coverage")
            if max(map(len,options))>q.BIRTH_POLLS:
                raise RuntimeError("initial full option budget exceeded")
            result["initial_local_quality"]=control.local_quality(proposals,q.N*q.BIRTH_POLLS)
            result["initial_growth_stages"]=[
                {k:v for k,v in row.items() if k!="joint_preflight_batches"}
                for row in initial_trace]
            # Keep the complete direction ledger and partial response tensors
            # once, losslessly. Subsequent exchanges use references rather
            # than copying megabytes of old partial evidence into each round.
            name="initial-construction.json.gz"
            with gzip.open(out/name,"wt",encoding="utf-8") as stream:
                json.dump({"trace":initial_trace,"proposals":[z["record"] for z in proposals],
                           "attempts":attempts},stream,allow_nan=False)
            result["initial_construction_file"]=name
            for row in [*[z["record"] for z in proposals],*attempts]:
                key="constructive_guide" if "constructive_guide" in row else "guide"
                if key in row:
                    row[key]={"archive":name,"identity":row["identity"],"number":row["number"]}
            for i in range(q.N):
                exchange_slots.append({"identity":i,"count":0,"skipped":[],"sources":[]})
        else:
            for i in range(q.N):
                block=[] if group is None else [group[i]]
                trees=r.robust_conflicts(i,group,pr)
                ops=["birth"]*q.BIRTH_POLLS if group is None else OPS
                exchanges,skipped=e.exchange_options(archive,parent,i,step,ops)
                exchange_slots.append({"identity":i,"count":len(exchanges),"skipped":sorted(skipped),
                                       "sources":[z["record"]["constructive_guide"]["retained_source_state"] for z in exchanges]})
                local=[]
                for j,op in enumerate(ops):
                    if op in skipped or (group is not None and op in f.RESERVED):continue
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
                        local.append((len(pending),guide))
                        pending.append((s,i,j+1,op))
                    except (ValueError,v.engine.InvalidGeometry,S.errors.GEOSException) as exc:
                        attempts.append({"identity":i,"number":j+1,"operation":op,"error":str(exc)})
                plans.append((block,local,exchanges,len(ops)+(1 if group is not None else 0)))
            measured=materialize_tasks(pending)
            if len(measured)!=len(pending):raise RuntimeError("materialization task coverage")
            for block,local,exchanges,cap in plans:
                for k,guide in local:
                    z=measured[k]
                    _,i,num,op=pending[k]
                    if "materialization_error" in z:
                        attempts.append({"identity":i,"number":num,"operation":op,"error":z["materialization_error"]})
                        continue
                    if guide is not None:z["record"]["constructive_guide"]=guide
                    proposals.append(z)
                    if "phases" in z:block.append(z)
                proposals.extend(exchanges);block.extend(exchanges)
                if len(block)>cap:raise ValueError("local option budget exceeded")
                options.append(block)
        attempts.sort(key=lambda z:(z["identity"],z["number"]))
        record={"round":step,"focus":focus,"parent":None if parent is None else parent["id"],
                "option_counts":[len(z) for z in options],"attempts":attempts,"exchange_slots":exchange_slots,"affine_trials":[],"feedback":[]}
        fresh=[];mark("proposals")
        if initial_table is not None:
            timings["initial_full_measurement"]=initial_measure_seconds
            timings["proposals"]=max(0.,timings["proposals"]-initial_measure_seconds)
        if all(options):
            if initial_table is not None:
                table,robust,tensor,keys,counts=initial_table
                record["first_measurement_stats"]=initial_stats
                timings["first_measurement"]=0.
            else:
                table,robust,tensor,keys,counts=measure(options)
                mark("first_measurement")
                if fast is not None:record["first_measurement_stats"]=fast.stats.copy()
            if group is not None:
                first_table,first_tensor,first_keys=table,tensor,keys
                record["first_stage_option_counts"]=[len(z) for z in options]
                used=set()
                # The options list grows after each feedback operation, but
                # every source below uses the frozen first-stage responses.
                source_choices,source_stats=scale.sources(options,table,robust,parent["profile"])
                record["first_stage_search"]=source_stats
                mark("feedback_source_search")
                for slot,(op,source) in enumerate(source_choices):
                    choice=tuple(source["choice"])
                    provisional=[options[i][j] for i,j in enumerate(choice)]
                    pp=q.group_rows(robust,choice)
                    rec={"operation":op,"source_focus":source["focus"],"source_choice":choice,
                         "source_profile":source["profile"],"source_worst_rows":pp,"attempts":[]}
                    if choice not in used:
                        used.add(choice)
                        history.append((f"r{step} provisional {source['focus']}",
                                       [z["s"].graph for z in provisional],
                                       [z["d"] for z in provisional]))
                    pending=[];guides=[]
                    for i in range(q.N):
                        k=POLL_OFFSET+step*100003+i*3001+31007+slot*151
                        num=len(OPS)+len(e.FOCI)+slot+1
                        try:
                            s,guide=f.edit(provisional,pp,i,k,op,2./(1.+.35*(step-1)))
                            if s is None:
                                rec["attempts"].append({"identity":i,"unavailable":True,"guide":guide})
                                continue
                            pending.append((s,i,num,op));guides.append(guide)
                        except (ValueError,v.engine.InvalidGeometry,S.errors.GEOSException) as exc:
                            rec["attempts"].append({"identity":i,"error":str(exc)})
                    for task,guide,z in zip(pending,guides,materialize_tasks(pending),strict=True):
                        _,i,num,_=task
                        if "materialization_error" in z:
                            rec["attempts"].append({"identity":i,"error":z["materialization_error"]})
                            continue
                        z["record"]["constructive_guide"]={"source_choice":choice,
                            "source_focus":source["focus"],"source_local_option":choice[i],
                            "source_geometry":provisional[i]["record"]["state"],"feedback":guide}
                        proposals.append(z)
                        rec["attempts"].append({"identity":i,"proposal_number":num,"measured":"phases" in z})
                        if "phases" in z:options[i].append(z)
                    rec["attempts"].sort(key=lambda z:z["identity"])
                    record["feedback"].append(rec)
                record["option_counts"]=[len(z) for z in options]
                if max(record["option_counts"])>len(OPS)+1:raise ValueError("feedback option budget exceeded")
                mark("feedback_proposals")
                table,robust,tensor,keys,counts=measure(options)
                mark("expanded_measurement")
                if fast is not None:record["expanded_measurement_stats"]=fast.stats.copy()
                record["first_stage_remeasurement_max_error"]=f.parity(
                    first_table,first_tensor,first_keys,table,tensor,keys)
            np.savez_compressed(out/f"phase-pairs-{step}.npz",keys=np.asarray(keys),
                                scores=tensor,phases=np.asarray(r.PHASES),channels=np.asarray(q.VISIBLE))
            # Keep complete measured response tables, compact losslessly.
            tablefile=f"pair-tables-{step}.json.gz"
            with gzip.open(out/tablefile,"wt",encoding="utf-8") as stream:
                json.dump({"nominal":[{"key":key,"rows":rr} for key,rr in table.items()],
                           "robust":[{"key":key,"rows":rr} for key,rr in robust.items()]},stream,allow_nan=False)
            mark("response_archive")
            choices,stats=scale.shortlist(options,table,robust,None if parent is None else parent["profile"])
            mark("joint_search")
            record.update(**stats,unique_phase_descriptions=counts,pair_table_file=tablefile)
            if joint_native_budget:
                from whole_path_growth import support_report
                record["domain_support"]=support_report(options,table,robust)
            originals=None
            if materializer is not None:
                trials=[[options[i][j] for i,j in enumerate(row["choice"])] for row in choices]
                originals=materializer.original_groups(trials)
                if len(originals)!=len(choices):raise RuntimeError("independent shortlist coverage")
                mark("parallel_original_shortlist")
            for trial_index,choice_row in enumerate(choices):
                choice=choice_row["choice"];trial=[options[i][j] for i,j in enumerate(choice)]
                dd=[z["d"] for z in trial];rr=q.group_rows(table,choice)
                pp=q.group_rows(robust,choice);scores=r.group_scores(tensor,keys,choice)
                serial+=1;entry={"id":serial,"choice":choice,"focus":choice_row["focus"],"decision":"not_retained",
                                  "conflict_support":choice_row["conflict_support"],
                                  "exchange_sources":[z["record"].get("constructive_guide") for j,z in zip(choice,trial) if group is not None and j!=0 and z["record"]["operation"]=="portfolio_exchange"],
                                  "feedback_sources":[{"identity":i,"operation":z["record"]["operation"],"source_choice":z["record"]["constructive_guide"]["source_choice"]} for i,(j,z) in enumerate(zip(choice,trial)) if group is not None and j!=0 and z["record"]["operation"] in f.OPS]}
                if fast is not None:
                    import phase_performance as perf
                    rr,pp,scores,verification=perf.verify_trial(trial,choice,table,robust,tensor,keys,
                        original=None if originals is None else originals[trial_index])
                    entry["independent_optical_verification"]=verification
                    choice_row={**choice_row,"profile":c.profile(rr,pp,[z["record"] for z in trial])}
                    if not t.protected(None if parent is None else parent["profile"],choice_row["profile"]):
                        raise RuntimeError("independent shortlist verification regressed a passing constraint")
                mark(f"trial_{serial}_optical")
                try:
                    ww=audit_affine(dd,cache)
                    if affine is not None:entry["affine_performance"]=affine.last.copy()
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
                mark(f"trial_{serial}_affine")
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
        mark("portfolio")
        q.galleries(proposals,out,step)
        mark("proposal_galleries")
        record["stage_seconds"]=timings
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
                                 "exchange_sources":z["exchange_sources"],"feedback_sources":z["feedback_sources"],
                                 "affine_residual":h.residual(z["group"]["affine"]) if "group" in z else None}
                                for z in record["affine_trials"]]
        result["trace"].append(trace)
        if history:a.charts(history,out)
        mark("history_galleries")
        write_json(out/"summary.json",result)
        print("round",step,"focus",focus,"parent",record["parent"],"retained",sorted(retained),flush=True)
        if not archive:break
    audit_started=perf_counter()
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
        audit_inputs={};audit_tables={}
        if joint_native_budget:
            for state in archive:
                audit_inputs[state["id"]]=[{**z,"phases":r.phase_descriptions(z,r.AUDIT_PHASES)}
                                           for z in state["group"]]
            tables=materializer.original_groups(list(audit_inputs.values()),r.AUDIT_PHASES)
            audit_tables=dict(zip(audit_inputs,tables,strict=True))
            checked=audit_inputs[best["id"]]
            _,rp,rt,rk,_=audit_tables[best["id"]]
        else:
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
        # Audit every retained final trajectory without feeding the
        # additional diagonal phases back into construction or selection.
        result["portfolio_audits"]=[]
        for state in archive:
            candidate=state["group"];summary=state["summary"]
            if state["id"]==best["id"]:
                audit=result["independent_phase_audit"];error=result["phase_remeasurement_max_error"]
                directory="."
            else:
                directory=f"retained-{state['id']}"
                target=out/directory;target.mkdir(exist_ok=True)
                a.charts([("retained",[z["s"].graph for z in candidate],[z["d"] for z in candidate])],target)
                if joint_native_budget:
                    probes=audit_inputs[state["id"]]
                    _,rp,rt,rk,_=audit_tables[state["id"]]
                else:
                    probes=[{**z,"phases":r.phase_descriptions(z,r.AUDIT_PHASES)} for z in candidate]
                    _,rp,rt,rk,_=r.phase_tables([[z] for z in probes],r.AUDIT_PHASES)
                scores=r.group_scores(rt,rk,(0,)*q.N)
                rr=q.group_rows(rp,(0,)*q.N)
                audit=r.phase_summary(rr,scores,r.AUDIT_PHASES)
                audit["topology"]=[r.topology_profile(z["phases"]) for z in probes]
                audit["self_persistence"]=[c.persistence(z["phases"],r.AUDIT_PHASES) for z in probes]
                expected=np.asarray(summary["independent_phase"]["scores"])
                error=float(np.max(abs(scores[:,:,:n,:n]-expected)))
                if error>1e-6:raise ValueError("retained-state phase parity")
                write_json(target/"audit.json",audit)
                r.phase_charts(probes,target,"final-phases",r.AUDIT_PHASES)
            result["portfolio_audits"].append({"id":state["id"],"directory":directory,
                "tested":audit["tested"],"flags":audit["flags"],"worst":audit["worst"],
                "topology_mismatches":sum(z["mismatches"] for z in audit["topology"]),
                "remeasurement_max_error":error,
                "nine_phase_diagnostic_pass":bool(summary["structurally_feasible_at_measured_phases"] and
                    audit["flags"]==0 and not any(z["mismatches"] for z in audit["topology"]))})
    result["final_audit_seconds"]=perf_counter()-audit_started
    result["limits"]=[
        "Eight fresh empty states; no Phase233 geometry seed. Four local rounds, one active portfolio trajectory per round, four measured affine trial groups per round.",
        "Exact finite-domain feasibility with explicit node/solution caps; bounded multi-focus restoration beams use optimistic componentwise minima of measured factors. Complete choices re-evaluated from all 28 pair responses. No claim that the Cartesian product or continuous shape space has been exhausted.",
        "Larger measured pair tensors and audit/geometry galleries require a larger free public CPU and archive cap; no increase in per-identity option/round/affine-group caps.",
        "Separate feasibility families, bounded family-extreme shortlist, actual nondominated portfolio, no weighted pooling or global Pareto completeness claim.",
        "Already feasible families cannot regress within a trajectory; another retained trajectory may have different deficits.",
        "Coherence/cohesion/center preferences separate; no topology quotas, no arbitrary size pruning, no old rejected seeds.",
        "Whole coherent path refit is an explicit geometry change, preserves junction incidence and uses existing cubic bounds; fallback minimizes sampled deviation when the old fit tolerance is not attainable.",
        "Compound refit, bend and link options receive actual exported measurements. Self-persistence is a separate physical diagnostic, not a recognition threshold.",
        "Actual worst-phase incident witnesses guide whole coherent path rewrite, terminal relocation and free links. Frozen clearance is proposal-only.",
        "Worst optical excess and violation count are independent componentwise Pareto coordinates. Distinct retained trajectories receive separate count, severity and repair objectives.",
        "Only currently retained trajectories generated in this fresh run can contribute exchanges; every exchange is remeasured jointly. Rotate displaced local polls; no increase in option or affine trial cap.",
        "Three reserved local slots are generated from actual measured provisional joint choices; all incident rival witnesses and actual weak terminal support guide the next edits. Provisional choices have no independent admission or historical seed.",
        ("Exact cached directional responses are reused across feedback and rounds; each shortlisted group receives uncached full-grid optical verification." if fast is not None else "First-stage pair responses are independently remeasured in the final joint table."),
        "Serial cached affine fitting; same original continuous objective and exact gate. Local geometry and affine budgets unchanged.",
        "All final retained trajectories receive the nine-phase independent audit, with the balanced selection frozen before seeing diagonal phases.",
        "Fresh replacement is an explicit joint choice from empty geometry, not a restart or rejected seed.",
        "Five construction phases and nine diagnostic audit phases, not exhaustive native optical qualification. Formal gates unchanged."
    ]
    write_json(out/"summary.json",result)

if __name__=="__main__":
    with scale.inventory_size(8):
        if sys.argv[2:]==["--optimized"]:
            import phase_performance as perf
            # Matched benchmark: optical backend passed; process startup
            # made parallel affine fitting slower than cached serial fitting.
            with perf.Measurements() as fast:
                main(sys.argv[1],fast)
        elif sys.argv[2:] in (["--deep-optimized"],["--joint-native"]):
            import phase_performance_deep as deep
            import phase_performance_next as perf
            budget=min(6144*perf.MIB,perf.memory_limit()*2//5)
            reserve=min(512*perf.MIB,budget//8) if sys.argv[2:]==["--joint-native"] else 0
            start=perf_counter()
            with deep.VisiblePool(fast_dp=True) as materializer,deep.PackedChannels(budget=budget-reserve) as fast:
                main(sys.argv[1],fast,materializer=materializer,joint_native_budget=reserve)
            target=Path(sys.argv[1])/"summary.json"
            result=json.loads(target.read_text())
            result["end_to_end_seconds"]=perf_counter()-start
            result["packed_cache_budget_bytes"]=budget
            try:
                result["cgroup_peak_bytes"]=int(Path("/sys/fs/cgroup/memory.peak").read_text())
            except (OSError,ValueError):result["cgroup_peak_bytes"]=None
            write_json(target,result)
        elif len(sys.argv)==2:main(sys.argv[1])
        else:raise SystemExit("usage: eight_identity_selection.py OUT [--optimized|--deep-optimized|--joint-native]")
