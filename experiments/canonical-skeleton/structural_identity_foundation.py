"""Phase245A1: finite diagnostic capacity and rendering commutation, no synthesis."""
import gzip
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
from itertools import combinations
from time import perf_counter

import numpy as np
import shapely as S
from fontTools.ttLib import TTFont

import benchmark_measured_constructive_growth as b
import latin_shape_access as latin
import persistent_structure_diagnosis as archived
import phase_performance_deep as deep
import phase_performance_next as perf
import scalable_joint_search as scale
import structural_identity_math as math_controls
import structural_identity_orbits as orbit

q=b.q
a=b.a
r=b.r
v=b.v
sr=q.sr
ROOT=Path(__file__).resolve().parent
FOUR=ROOT/"results/measured-joint-feedback/measured-joint-feedback-20261215-01/summary.json"
EIGHT=archived.ARCHIVE/"round-0.json"
ACCESS=ROOT/"results/geometry-access-audit/geometry-access-audit-20261215-01/summary.json"
FAMILY="DejaVu Sans Mono"
LABELS="abcdefghijklmnopqrstuvwxyz0123456789"
PHASES=r.AUDIT_PHASES
ERRORS=(ValueError,v.engine.InvalidGeometry,S.errors.GEOSException)

def write_gzip(path,value):
    with gzip.open(path,"wt",encoding="utf-8") as f:json.dump(value,f,allow_nan=False)

def historical():
    old=json.loads(FOUR.read_text())
    rows=json.loads(EIGHT.read_text())["proposals"]
    if old["source_commit"]!="5b7ea321f083c44c63696b81f10c42f19906d742" or old["selected_state_id"]!=17:
        raise ValueError("wrong Phase233 control")
    if len(rows)!=64 or len(old["final"]["states"])!=4:raise ValueError("incomplete archive")
    items=[(f"P233/{i}",archived.restore(s),old["final"]["paths"][i])
           for i,s in enumerate(old["final"]["states"])]
    items.extend((f'P243/{z["identity"]}:{z["number"]}',archived.restore(z["state"]),z["path"]) for z in rows)
    return items,old

def conventional():
    expected=json.loads((latin.ROOT/"environment.json").read_text())["fonts"][FAMILY]["sha256"]
    file=Path(subprocess.check_output(["fc-match","-f","%{file}",FAMILY],text=True))
    actual=hashlib.sha256(file.read_bytes()).hexdigest()
    if actual!=expected:raise ValueError("font pin mismatch")
    items=[]
    with TTFont(file) as font:
        cmap=font.getBestCmap();glyphset=font.getGlyphSet()
        for label in LABELS:
            z=latin.reference(glyphset,cmap[ord(label)])
            items.append((label,q.f.State(added=z),v.path(z)))
    old=json.loads(ACCESS.read_text());controls=old["fonts"][FAMILY]["controls"]
    if old["fonts"][FAMILY]["sha256"]!=expected:raise ValueError("archived access pin mismatch")
    evidence={"font":FAMILY,"sha256":actual,"labels":LABELS,"all_historical_counts":old["counts"],
        "target_conditioned_only":True,
        "fixed_36_common_grid_target_topology_failures":sum(not controls[x]["stages"]["common_grid"]["same_target_topology"] for x in LABELS),
        "fixed_36_common_grid_skeleton_topology_changes":sum(controls[x]["stages"]["common_grid"]["skeleton_topology_changes"] for x in LABELS),
        "fixed_36_short_coherent_path":sum(controls[x]["regularity"]["coherent_length_below_legacy_edge_limit"] for x in LABELS)}
    return items,evidence

def complete_phases(pool,options):
    tasks=[];regions=[]
    for i,z in enumerate(options):
        if "phases" not in z:continue
        try:
            local=[q.translated(z["s"],np.asarray(phase)).region(v.FINE_TOL)
                   for phase in PHASES[len(r.PHASES):]]
            keys=[deep.region_key(region) for region in local]
        except ERRORS as exc:
            z["record"]["nine_phase_error"]=str(exc);continue
        for region,key in zip(local,keys,strict=True):
            tasks.append((i,key));regions.append(region)
    extras={}
    replies=pool.pool.map(deep.describe_task,(key for _,key in tasks),chunksize=1)
    for (i,_),region,result in zip(tasks,regions,replies,strict=True):
        if "error" in result:options[i]["record"]["nine_phase_error"]=result["error"];continue
        d=result["description"];d["region"]=region
        extras.setdefault(i,[]).append(d)
    for i,z in enumerate(options):
        if "phases" in z and "nine_phase_error" not in z["record"] and len(extras.get(i,[]))==len(PHASES)-len(r.PHASES):
            z["phases"]=[*z["phases"],*extras[i]]
            z["record"]["nine_phase_topology"]=r.topology_profile(z["phases"])

def orbit_views(group):
    cache={};views=[]
    for z in group:
        channels={}
        for k,size in enumerate(sr.SIZES):
            for j,kind in enumerate(("raw","minimized")):
                data={}
                for phase,d in enumerate(z["phases"]):
                    rep=math_controls.mask_orbit(d["stages"][k][j],cache)
                    data.setdefault(rep.key,(phase,rep))
                channels[f"{size}/{kind}"]=data
        views.append(channels)
    return views,len(cache)

def pair_orbits(x,y):
    rows=[]
    for name in q.VISIBLE:
        for key,(phase,rep) in x[name].items():
            if key in y[name]:
                other,target=y[name][key]
                rows.append({"channel":name,"source_phase":phase,"target_phase":other,
                             "witness":orbit.witness(rep,target)})
                break
    return rows

def add_edge(adj,i,j):
    adj[i]|=1<<j;adj[j]|=1<<i

def local_pass(z):
    p=z["record"]["physical"]
    return not p["bad"] and p["legacy"]==[] and p["generated_axis_present"] and not z["record"]["nine_phase_topology"]["mismatches"]

def audit_clique(name,ids,group,table,pool,out,cache):
    selected=[group[i] for i in ids]
    labels=[z["record"]["control_label"] for z in selected]
    result={"labels":labels,"affine":None,"uncached_parity":None}
    if len(ids)<2:return result
    nominal,robust,tensor,keys,_=table;lookup={k:j for j,k in enumerate(keys)}
    with scale.inventory_size(len(ids)):
        n,br,t,k,_=pool.original_groups([selected],PHASES)[0]
        indices=[lookup[ids[i],ids[j],0,0] for i,j,_,_ in k]
        error=float(np.max(abs(t-tensor[indices])))
        flags=bool(np.array_equal(t>sr.LIMIT,tensor[indices]>sr.LIMIT))
        row_error=0.
        for i,j,u,w in k:
            orig=(ids[i],ids[j],u,w)
            for left,right in ((n,nominal),(br,robust)):
                x={z["channel"]:z["similarity"] for z in left[i,j,u,w]}
                y={z["channel"]:z["similarity"] for z in right[orig]}
                if x.keys()!=y.keys():raise RuntimeError("independent channel coverage changed")
                row_error=max(row_error,max((abs(x[z]-y[z]) for z in x),default=0.))
                if any((x[z]>sr.LIMIT)!=(y[z]>sr.LIMIT) for z in x):
                    raise RuntimeError("independent nominal/robust flags changed")
        if error>1e-6 or row_error>1e-6 or not flags:raise RuntimeError("capacity parity failure")
        result["uncached_parity"]={"tensor_max_error":error,"row_max_error":row_error,"flags_identical":flags}
        result["affine"]=q.audit_affine([z["d"] for z in selected],cache)
        r.phase_charts(selected,out,name+"-phases",PHASES)
        charts=out/name;charts.mkdir(exist_ok=True)
        a.charts([(name,[z["s"].graph for z in selected],[z["d"] for z in selected])],charts)
    return result

def analyze(name,items,pool,scorer,out):
    out.mkdir(parents=True,exist_ok=True);start=perf_counter()
    measured=pool.materialize([(s,i,1,name) for i,(_,s,_) in enumerate(items)],capture_errors=True)
    options=[];failures=[];replay_errors=[]
    for (label,state,path),z in zip(items,measured,strict=True):
        if "record" not in z:
            failures.append({"label":label,"error":z.get("materialization_error"),"state":q.serial(state),"path":path})
            continue
        z["record"].update(control_label=label,decision="diagnostic_only")
        if z["d"] is not None:
            err=float(archived.read_path(path).symmetric_difference(z["d"]["region"]).area)
            replay_errors.append(err)
            if err>1e-6:raise RuntimeError("fixed control region replay mismatch "+label)
        options.append(z)
    if options:q.galleries(options,out,0)
    complete_phases(pool,options)
    group=[]
    for z in options:
        if len(z.get("phases",()))==len(PHASES):group.append(z)
        else:failures.append({"label":z["record"]["control_label"],"record":z["record"]})
    write_gzip(out/"records.json.gz",{"records":[z["record"] for z in options],"failures":failures})
    if len(group)<2:raise RuntimeError("insufficient complete fixed controls")
    for start_index in range(0,len(group),8):
        batch=group[start_index:start_index+8]
        if len(batch)<2:continue
        with scale.inventory_size(len(batch)):
            r.phase_charts(batch,out,f"all-controls-{start_index//8}",PHASES)
    labels=[z["record"]["control_label"] for z in group]
    with scale.inventory_size(len(group)):
        table=scorer.measure([[z] for z in group],PHASES)
    nominal,robust,tensor,keys,counts=table
    np.savez_compressed(out/"phase-pairs.npz",keys=np.asarray(keys),scores=tensor,
                        phases=np.asarray(PHASES),channels=np.asarray(q.VISIBLE),labels=np.asarray(labels))
    reps,unique=orbit_views(group)
    n=len(group)
    adj={k:[0]*n for k in ("nominal_visible","nine_phase_visible","nine_phase_axis","nine_phase_axis_no_exact_PL")}
    records=[];conflicts=[0]*n;missed_orbits=0;all_exact_pairs=0
    for i,j,u,w in keys:
        key=(i,j,u,w);nrows=nominal[key];brows=robust[key]
        visible=[z for z in nrows if z["channel"]!="axis"]
        axis=[z for z in nrows if z["channel"]=="axis"]
        good_nominal=all(z["similarity"]<=sr.LIMIT for z in visible)
        good_phase=not any(z["flags"] for z in brows)
        good_axis=len(axis)==1 and axis[0]["similarity"]<=sr.LIMIT
        exact=pair_orbits(reps[i],reps[j]);all_exact_pairs+=bool(exact)
        minimized_exact=any(z["channel"].endswith("/minimized") for z in exact)
        missed_orbits+=bool(exact and good_phase)
        if good_nominal:add_edge(adj["nominal_visible"],i,j)
        else:add_edge(conflicts,i,j)
        if good_phase:add_edge(adj["nine_phase_visible"],i,j)
        if good_phase and good_axis:
            add_edge(adj["nine_phase_axis"],i,j)
            if not minimized_exact:add_edge(adj["nine_phase_axis_no_exact_PL"],i,j)
        records.append({"pair":[labels[i],labels[j]],"nominal":nrows,"nine_phase":brows,
                        "exact_PL":exact,"complete_axis":len(axis)==1})
    write_gzip(out/"pair-details.json.gz",records)
    nontransitive=None
    for i,j,k in combinations(range(n),3):
        for x,y,z in ((i,j,k),(j,i,k),(i,k,j)):
            if conflicts[x]&(1<<y) and conflicts[y]&(1<<z) and not conflicts[x]&(1<<z):
                nontransitive=[labels[x],labels[y],labels[z]];break
        if nontransitive:break
    eligible=sum(1<<i for i,z in enumerate(group) if local_pass(z))
    domains={"all":(1<<n)-1}
    if name=="historical":
        for domain in ("P233","P243"):
            domains[domain]=sum(1<<i for i,x in enumerate(labels) if x.startswith(domain+"/"))
    capacities={};cache={};audited={}
    for domain,mask in domains.items():
        for tier in adj:
            allowed=mask if tier.endswith("visible") else mask&eligible
            answer=orbit.maximum_clique(adj[tier],allowed)
            ids=tuple(answer["indices"]);answer["labels"]=[labels[i] for i in ids]
            key=domain+"-"+tier
            if ids not in audited:audited[ids]=audit_clique(key,ids,group,table,pool,out,cache)
            audit=audited[ids]
            if audit["affine"] is None:answer["verified_region_witness_size"]=answer["size"]
            else:
                valid=[0]*len(ids)
                for row in audit["affine"]["pairs"]:
                    if not row["exact_control_tolerance_flag"]:add_edge(valid,*row["pair"])
                sub=orbit.maximum_clique(valid)
                answer["verified_region_witness_size"]=sub["size"]
                answer["region_verified_labels"]=[audit["labels"][i] for i in sub["indices"]]
            answer["audit"]=audit;capacities[key]=answer
    result={"name":name,"requested":len(items),"measured":n,"labels":labels,
        "local_eligible":[labels[i] for i in range(n) if eligible&(1<<i)],
        "failed":[x["label"] for x in failures],"max_region_replay_error":max(replay_errors,default=0.),
        "unique_PL_masks":unique,"pairs_measured":len(keys),"exact_PL_pairs":all_exact_pairs,
        "exact_PL_pairs_missed_by_nine_phase_visible":missed_orbits,
        "nominal_conflict_nontransitive_example":nontransitive,"unique_descriptions":counts,
        "capacities":capacities,"end_to_end_seconds":perf_counter()-start}
    b.write(out/"summary.json",result)
    print(name,{k:(v["size"],v["verified_region_witness_size"]) for k,v in capacities.items()},flush=True)
    return result,group,table

def render_commutation(group,out):
    """Transform filled historical controls, not the extracted skeleton."""
    charts=[];rows=[];cache={}
    transforms=(("shear",np.array([[1.,.55],[0.,1.]])),
                ("anisotropic_reflection",np.array([[-.8,.25],[.15,1.2]])))
    for option in group:
        label=option["record"]["control_label"]
        if not label.startswith("P233/"):continue
        base=option["d"];region=base["region"];charts.append(option)
        for name,M in transforms:
            center=np.array([12.,12.]);t=center-M@center
            changed=sr.affine.transform(region,M,t)
            z=q.materialize(q.f.State(added=changed),len(charts),1,name)
            z["record"].update(control_label=label+"/"+name,decision="diagnostic_only")
            charts.append(z)
            if z["d"] is None:
                rows.append({"label":label,"transform":name,"error":z["record"].get("error"),"record":z["record"]});continue
            other=z["d"];channels=[]
            for k,size in enumerate(sr.SIZES):
                for j,kind in enumerate(("raw","minimized")):
                    channel=f"{size}/{kind}"
                    one=math_controls.mask_orbit(base["stages"][k][j],cache)
                    two=math_controls.mask_orbit(other["stages"][k][j],cache)
                    channels.append({"channel":channel,"exact_PL":orbit.witness(one,two),
                        "grid":math_controls.grid_score(base["points"][channel],other["points"][channel])})
            inv=np.linalg.inv(M)
            rows.append({"label":label,"transform":name,"matrix":M.tolist(),"offset":t.tolist(),
                "known_inverse_region_residual":sr.affine.distance(region,sr.affine.transform(changed,inv,-inv@t)),
                "bounded_region_affine_audit":sr.affine.bidirectional(region,changed,72),
                "channels":channels,"record":z["record"]})
    if charts:q.galleries(charts,out,1)
    b.write(out/"render-commutation.json",rows)
    return {"transformed_controls":len(rows),"complete":sum("channels" in z for z in rows),
        "minimized_exact_matches":sum(c["exact_PL"]["equivalent"] for z in rows for c in z.get("channels",[]) if c["channel"].endswith("/minimized")),
        "minimized_comparisons":sum(c["channel"].endswith("/minimized") for z in rows for c in z.get("channels",[]))}

def main(out):
    out=Path(out);out.mkdir(parents=True,exist_ok=True);start=perf_counter()
    report={"status":"STRUCTURAL_IDENTITY_FOUNDATION_CONTROLS_ONLY","source_commit":os.environ.get("GITHUB_SHA"),
        "alphabet_generated":False,"formal_synthesis_authorized":False,"protected_outcomes_read":False,
        "historical_seed_used":False,"reference_used_for_synthesis":False,"autonomous_search_tested":False,
        "threshold":sr.LIMIT,"full_grid":len(a.old.FINE),"phases":PHASES,
        "math":math_controls.run(out),"cohorts":{}}
    b.write(out/"summary.json",report)
    historical_items,old=historical();latin_items,evidence=conventional()
    report["representation_access"]=evidence
    budget=min(6144*perf.MIB,perf.memory_limit()*2//5)
    with deep.VisiblePool(fast_dp=True) as pool,deep.PackedChannels(budget=budget) as scorer:
        result,group,table=analyze("historical",historical_items,pool,scorer,out/"historical")
        report["cohorts"]["historical"]=result
        ids=[result["labels"].index(f"P233/{i}") for i in range(4)]
        _,_,tensor,keys,_=table;lookup={k:j for j,k in enumerate(keys)}
        scores=tensor[[lookup[ids[i],ids[j],0,0] for i,j in combinations(range(4),2)]]
        error=float(np.max(abs(scores-np.asarray(old["independent_phase_audit"]["scores"]))))
        if error>1e-6 or np.any(scores>sr.LIMIT):raise RuntimeError("historical four replay failed")
        report["historical_four_remeasurement_error"]=error
        report["render_commutation"]=render_commutation(group,out)
        b.write(out/"summary.json",report)
        del group,table
        result,_,_=analyze("latin_targets",latin_items,pool,scorer,out/"latin-targets")
        report["cohorts"]["latin_targets"]=result
    report["end_to_end_seconds"]=perf_counter()-start
    report["limits"]=[
        "Exact PL certificates concern represented rational segments, not underlying continuous curves or human identity.",
        "Original .74 six-channel grid unchanged; extra exact PL collision graph is diagnostic only.",
        "Filled-region affine transforms need not commute with skeletonization or rasterization.",
        "Fixed 4+64 historical states and 36 normalized conventional targets, no synthesis or seed reuse.",
        "Conventional targets lack generated-axis qualification; target-conditioned access is not autonomous reachability.",
        "Clique bounds refer only to measured graphs; every nontrivial witness has uncached optical and bounded continuous region verification. Region-verified subclique is a lower bound if a maximum witness fails affine checks.",
        "Missing extraction never passes; no human discrimination or reading claim."]
    b.write(out/"summary.json",report)

if __name__=="__main__":main(sys.argv[1])
