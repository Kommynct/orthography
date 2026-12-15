"""Phase226: full-region witness exchange in target-free joint restoration.

Actual affine duplicate checks remain mandatory. Frozen alignment predictions
only propose/shortlist moves; independently fitted witnesses decide.
"""
import json
import math
import os
from pathlib import Path
import sys

import numpy as np
import shapely as S
from shapely import affinity
from shapely.geometry import Point

import autonomous_free_geometry as q

a=q.a
v=q.v
affine=q.sr.affine
OPS=q.OPS+("affine_fill","affine_cut")
POLL_OFFSET=226001
POINT_POLLS=48
BUDGET=q.AFFINE_TRIALS

def centroid(z):
    return np.array([z.centroid.x,z.centroid.y])

def residual(w):
    return min(row["residual"] for row in w["pairs"])

def valid_audit(w):
    if w["tested"]!=len(q.PAIRS) or w["expected"]!=len(q.PAIRS):
        return False
    if {tuple(row["pair"]) for row in w["pairs"]}!=set(q.PAIRS):
        return False
    if w["exact_flags"]!=0:
        return False
    for row in w["pairs"]:
        witnesses=row["witnesses"]
        if set(witnesses)!={"a_to_b","b_to_a"}:
            return False
        values=[z["residual"] for z in witnesses.values()]
        if not all(np.isfinite(z) and q.sr.EXACT_CONTROL_TOL<z<=1. for z in values):
            return False
        if row["exact_control_tolerance_flag"] or abs(row["residual"]-min(values))>1e-12:
            return False
    return True

def pareto(items):
    """Rank is the existing lexicographic structural restoration order;
    affine residual is independently maximized. Equal points need one trial.
    """
    front=[];best=-math.inf
    for rank,choice,d in sorted(items,key=lambda z:(z[0],-z[2],z[1])):
        if d>best:
            front.append((rank,choice,d))
            best=d
    return front

def frozen_distance(target,source,witness):
    # Preserve the previous adversarial linear map, with exact centroid
    # alignment of the changed operands. A translation alone cannot help.
    M=np.asarray(witness["matrix"],float)
    t=centroid(target)-M@centroid(source)
    return affine.distance(target,affine.transform(source,M,t))

def frozen_pair(one,two,row):
    w=row["witnesses"]
    return min(frozen_distance(two,one,w["a_to_b"]),
               frozen_distance(one,two,w["b_to_a"]))

def predict(options,ranked,old):
    """Exact polygon differences at old maps, NOT fresh affine minima."""
    if old is None:return [],{}
    prior={tuple(row["pair"]):row for row in old["pairs"]}
    cache={};predicted=[]
    for rank,choice in ranked:
        values=[]
        for i,j in q.PAIRS:
            key=i,j,choice[i],choice[j]
            if key not in cache:
                one=options[i][choice[i]]["d"]["region"]
                two=options[j][choice[j]]["d"]["region"]
                try:
                    cache[key]=frozen_pair(one,two,prior[i,j])
                except (ValueError,S.errors.GEOSException):
                    cache[key]=None
            if cache[key] is None:break
            values.append(cache[key])
        else:
            predicted.append((rank,choice,min(values)))
    return predicted,cache

def shortlist(ranked,predicted,budget=BUDGET):
    if not ranked:return [],[]
    front=pareto(predicted)
    selected=[]
    def add(choice):
        if choice not in selected and len(selected)<budget:selected.append(choice)
    # Always test structural extreme, then both ends and interior of the
    # predicted trade-off frontier; remaining slots use structural order.
    add(ranked[0][1])
    if front:
        add(front[-1][1]);add(front[0][1])
        for k in np.linspace(0,len(front)-1,num=min(budget,len(front)),dtype=int):
            add(front[k][1])
    for _,choice in ranked:
        if len(selected)==budget:break
        add(choice)
    return selected,front

def rival_views(group,old,i):
    views=[]
    for row in old["pairs"]:
        x,y=row["pair"]
        if i not in (x,y):continue
        for name,target,source in (("a_to_b",y,x),("b_to_a",x,y)):
            w=row["witnesses"][name]
            M=np.asarray(w["matrix"],float);t=np.asarray(w["offset"],float)
            if target==i:
                other=source
            else:
                other=target;M=np.linalg.inv(M);t=-M@t
            z=affine.transform(group[other]["d"]["region"],M,t)
            views.append((tuple(row["pair"]),name,z))
    return views

def patch_location(own,views,k,add):
    # First variation of d=1-2I/(A+B) under signed infinitesimal
    # area change at each point, evaluated against every incident map.
    points=np.stack([q.disk(q.poll(k+31*j)) for j in range(POINT_POLLS)])
    inside=S.contains_xy(own,points)
    points=points[~inside if add else inside]
    if not len(points) or not views:return None,None
    slopes=[]
    for _,_,rival in views:
        total=own.area+rival.area
        intersection=own.intersection(rival).area
        occupied=S.contains_xy(rival,points).astype(float)
        derivative=2*intersection/total**2-2*occupied/total
        slopes.append(derivative if add else -derivative)
    response=np.stack(slopes,axis=1)
    # Maximin then lexicographic across all six directed witnesses; no
    # arbitrary metric weights and no inference about human recognition.
    def priority(j):
        proximity=-own.distance(Point(points[j])) if add else own.boundary.distance(Point(points[j]))
        return tuple(sorted(response[j]))+(proximity,-j)
    j=max(range(len(points)),key=priority)
    return points[j],response[j].tolist()

def guided_edit(group,old,i,k,add):
    s=group[i]["s"];own=group[i]["d"]["region"]
    views=rival_views(group,old,i)
    location,slopes=patch_location(own,views,k,add)
    if location is None:return None,{"reason":"no_signed_location"}
    patch=q.patch(k+13)
    if patch.is_empty:return None,{"reason":"empty_patch"}
    shift=location-centroid(patch)
    patch=affinity.translate(patch,xoff=shift[0],yoff=shift[1])
    h=s.surgery(**{("add" if add else "cut"):patch})
    return q.center(h),{"point":location.tolist(),
                        "directed_derivatives":slopes,
                        "witnesses":[{"pair":x,"direction":name} for x,name,_ in views]}

def actual_selection(trials,incumbent=None):
    # Old strict monotonicity is measured but is not a hard feasibility
    # gate in restoration. The exact-duplicate tolerance is unchanged.
    entries=[]
    if incumbent is not None:
        entries.append((tuple(incumbent["rank"]),(-1,)*q.N,residual(incumbent["affine"])))
    for trial in trials:
        g=trial.get("group")
        if g is not None and valid_audit(g["affine"]):
            entries.append((tuple(g["rank"]),tuple(trial["choice"]),residual(g["affine"])))
    front=pareto(entries)
    if not front or front[0][1]==(-1,)*q.N:return None,front
    return front[0][1],front

def historical_audit():
    # Read-only metrics from prior rejected controls. No states, paths,
    # transforms or geometry from this fixture enter the fresh search.
    root=Path(__file__).parent/"results/autonomous-free-geometry/autonomous-free-geometry-20261215-01"
    old=json.loads((root/"summary.json").read_text())
    base=old["final"]
    records=[]
    for r in (2,3,4):
        archive=json.loads((root/f"round-{r}.json").read_text())
        trials=archive["affine_trials"]
        selected,front=actual_selection(trials,base)
        for trial in trials:
            g=trial["group"]
            records.append({"round":r,"choice":trial["choice"],
                            "original_decision":trial["decision"],
                            "old_strict_pass":q.affine_ok(g["affine"],base["affine"]),
                            "exact_gate_pass":valid_audit(g["affine"]),
                            "structural_improvement":tuple(g["rank"])<tuple(base["rank"]),
                            "base_residual":residual(base["affine"]),
                            "trial_residual":residual(g["affine"]),
                            "counterfactual_selected":tuple(trial["choice"])==selected})
    return {"purpose":"negative selection control only; never a seed",
            "rows":records,
            "old_rejects":sum(not z["old_strict_pass"] for z in records),
            "exact_gate_passes":sum(z["exact_gate_pass"] for z in records),
            "counterfactual_selected":sum(z["counterfactual_selected"] for z in records)}

def main(out):
    out=Path(out);out.mkdir(parents=True,exist_ok=True)
    fixture=historical_audit()
    (out/"historical-selection-audit.json").write_text(json.dumps(fixture,indent=2,allow_nan=False)+"\n")
    empty=q.joint_empty()
    result={"status":"AFFINE_JOINT_RESTORATION_CONTROLS_ONLY","source_commit":os.environ.get("GITHUB_SHA"),
            "alphabet_generated":False,"formal_synthesis_authorized":False,"protected_outcomes_read":False,
            "historical_seed_used":False,"reference_used_for_synthesis":False,
            "autonomous_search_tested":True,"empty_identities":len(empty),
            "birth_polls":q.BIRTH_POLLS,"rounds":q.ROUNDS,"affine_trials":BUDGET,
            "point_polls":POINT_POLLS,"poll_offset":POLL_OFFSET,"operations":OPS,
            "historical_selection_control":{k:v for k,v in fixture.items() if k!="rows"},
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
                    else:s=q.edit(group[i]["s"],k,op,trees,1.4/(1.+.35*(step_index-1)))
                    if s is None:
                        attempts.append({"identity":i,"number":j+1,"operation":op,"unavailable":True,"guide":guide});continue
                    z=q.materialize(s,i,j+1,op)
                    if guide is not None:z["record"]["affine_guide"]=guide
                    proposals.append(z)
                    if z["d"] is not None:block.append(z)
                except (ValueError,v.engine.InvalidGeometry,S.errors.GEOSException) as exc:
                    attempts.append({"identity":i,"number":j+1,"operation":op,"error":str(exc)})
            options.append(block)
        record={"round":step_index,"option_counts":[len(z) for z in options],
                "attempts":attempts,"affine_trials":[]}
        if all(options):
            table=q.pair_tables(options)
            ranked=q.ranked_choices(options,table,group,rows,None if group is None else [z["record"]["physical"] for z in group])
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
                    entry.update(group=q.group_summary(trial,rr,ww),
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
        if group is None or result["final"]["structurally_feasible"]:break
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
        "Fresh bounded four-state search; no old glyph initialization or shape catalog.",
        "Phase225 physical, visible and applicable-axis structural ordering unchanged. Missing legacy axes never qualify.",
        "Independent exact affine rejection unchanged. Near-affine minimum residual is a separate uncalibrated preference, not a monotonic restoration veto.",
        "Actual Pareto shortlist has bounded coverage. Frozen witnesses only guide proposals and prioritize trials, never certify actual affine feasibility.",
        "Selection takes structural-rank extreme of actually measured nondominated groups; residual trade-offs reported independently, not pooled.",
        "No formal threshold, physical qualification, reading model, optical observer or acceptance change. Phase stability remains diagnostic."
    ]
    (out/"summary.json").write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")

if __name__=="__main__":
    main(sys.argv[1])
