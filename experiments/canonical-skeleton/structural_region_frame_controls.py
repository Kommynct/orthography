"""Phase245A3: registered-region versus registered-skeleton diagnostics.

Use archived regions and their independent bidirectional region witnesses.
No new construction, fitting to skeletons, or change to any gate.
"""
import json
import os
from itertools import combinations
from pathlib import Path
import sys
from time import perf_counter

import numpy as np
from PIL import Image, ImageDraw

import structural_identity_foundation as f
import structural_identity_attribution as prior
import structural_region_frames as frames

PHASES=f.PHASES
SIZES=f.sr.SIZES
CHANNELS=f.q.VISIBLE
ARMS=("post_extraction","pre_extraction")

def write(path,value):
    path.write_text(json.dumps(value,indent=2,allow_nan=False)+"\n")

def control(label,state,path):
    s=f.archived.restore(state)
    z=f.q.materialize(s,0,0,"fixed_diagnostic")
    if z["d"] is None:raise ValueError("frozen control extraction failed "+label)
    if f.archived.read_path(path).symmetric_difference(z["d"]["region"]).area>1e-6:
        raise ValueError("frozen control region replay mismatch "+label)
    return {"label":label,"state":s,"region":z["d"]["region"],
            "phases":f.r.phase_descriptions(z,PHASES)}

def load():
    controls={};pairs=[]
    for name,path,source,count in (
        ("P233",f.FOUR,"5b7ea321f083c44c63696b81f10c42f19906d742",4),
        ("P243",prior.EIGHT,"c3ba78d0de3a5402631663e1b0c65a6e980be6bc",8)):
        old=json.loads(path.read_text())
        if old["source_commit"]!=source or len(old["final"]["states"])!=count:
            raise ValueError("wrong frozen source")
        for i,(state,path) in enumerate(zip(old["final"]["states"],old["final"]["paths"],strict=True)):
            label=f"{name}/{i}";controls[label]=control(label,state,path)
        rows=old["final"]["affine"]["pairs"]
        if sorted(tuple(z["pair"]) for z in rows)!=list(combinations(range(count),2)):
            raise ValueError("incomplete frozen affine pairs")
        for row in rows:
            i,j=row["pair"]
            pairs.append({"kind":"between","cohort":name,
                "labels":[f"{name}/{i}",f"{name}/{j}"],"witnesses":row["witnesses"]})
    a1=json.loads((prior.A1/"render-commutation.json").read_text())
    if len(a1)!=8:raise ValueError("incomplete known affine controls")
    for row in a1:
        if "channels" not in row:raise ValueError("missing transformed control")
        label=row["label"]+"/"+row["transform"]
        rec=row["record"];controls[label]=control(label,rec["state"],rec["path"])
        pairs.append({"kind":"same_ink_affine","cohort":"P233",
            "labels":[row["label"],label],"witnesses":row["bounded_region_affine_audit"],
            "known_inverse_region_residual":row["known_inverse_region_residual"]})
    if len(controls)!=20 or len(pairs)!=42:raise ValueError("incomplete fixed controls")
    return controls,pairs

def render(pool,pair_frames):
    tasks=[];regions=[]
    for frame in pair_frames:
        for phase in PHASES:
            g=f.sr.affine.transform(frame.region,np.eye(2),np.asarray(phase))
            regions.append(g);tasks.append(f.deep.region_key(g))
    replies=list(pool.pool.map(f.deep.describe_task,tasks,chunksize=1))
    result=[[],[]];errors=[]
    for k,(g,reply) in enumerate(zip(regions,replies,strict=True)):
        side,phase=divmod(k,len(PHASES))
        if "error" in reply:
            result[side].append(None)
            errors.append({"side":side,"phase":phase,"error":reply["error"]})
        else:
            d=reply["description"];d["region"]=g
            result[side].append(d)
    return result,errors

def galleries(out,labels,controls,pair_frames,rendered):
    # Actual transformed vector paths and original generating axes in the
    # common cell. A filled-only transformed archive has no generating axes.
    axis=Image.new("L",(284,154),255);draw=ImageDraw.Draw(axis)
    for i,(z,frame) in enumerate(zip(controls,pair_frames,strict=True)):
        ox=142*i
        for points,_ in f.a.curves(z["state"].graph):
            points=f.v.curves.flatten(points,.02)@frame.matrix.T+frame.offset
            draw.line([tuple(x) for x in points*112/24+[ox+10,24]],fill=0,width=1)
        draw.text((ox+5,6),labels[i][:23],fill=0)
        if not z["state"].graph.edges:draw.text((ox+6,70),"No generating axis",fill=0)
    axis.save(out/"registered-generating-axes.png")
    for kind in ("filled","raw","minimized"):
        sizes=(0,) if kind=="filled" else SIZES
        tile=76;cols=2*len(sizes)
        im=Image.new("L",(100+cols*tile,26+len(PHASES)*88),255);d=ImageDraw.Draw(im)
        d.text((6,5),kind+" | left: "+labels[0]+" | right: "+labels[1],fill=0)
        for phase,delta in enumerate(PHASES):
            y=26+phase*88;d.text((6,y+6),str(delta),fill=0)
            for side in range(2):
                z=rendered[side][phase]
                if kind=="filled":
                    g=f.sr.affine.transform(pair_frames[side].region,np.eye(2),np.asarray(delta))
                    ink=z["ink"] if z is not None else f.v.raster(f.v.path(g),112)
                    pic=Image.fromarray(np.uint8(np.rint(255*(1-ink)))).resize((64,64))
                    im.paste(pic,(100+side*tile,y))
                elif z is not None:
                    for j,_ in enumerate(SIZES):
                        mask=z["stages"][j][0 if kind=="raw" else 1]
                        im.paste(Image.fromarray(np.uint8(255-255*mask)),
                                 (100+(side*len(sizes)+j)*tile,y))
                else:
                    d.text((100+side*len(sizes)*tile,y+10),"Extraction unavailable",fill=0)
        im.save(out/(kind+"-phases.png"))

def view_series(descriptions,frame,scale,arm,size_index,kind_index):
    size=SIZES[size_index];result=[]
    for phase,d in zip(PHASES,descriptions,strict=True):
        if d is None:raise ValueError("missing extraction")
        physical=f.a.vc.inverse_frame(d["ink"],size)
        result.append(frames.embed(d["stages"][size_index][kind_index],physical,phase,scale,
            frame.matrix if arm=="post_extraction" else None,
            frame.offset if arm=="post_extraction" else None))
    return result

def compare_frame(pool,case,controls,direction,scale,out):
    # a_to_b is source a -> target b; reverse reference frame is independent.
    a,b=case["labels"]
    labels=[b,a] if direction=="a_to_b" else [a,b]
    z=[controls[label] for label in labels]
    pair_frames,region=frames.shared_frames(z[0]["region"],z[1]["region"],
                                          case["witnesses"][direction],scale)
    result={"kind":case["kind"],"cohort":case["cohort"],"labels":labels,
        "direction":direction,"scale":scale,"region":region,
        "transforms":[{"matrix":x.matrix.tolist(),"offset":x.offset.tolist(),
                       "path":f.v.path(x.region)} for x in pair_frames],
        "arms":{}}
    write(out/"frame.json",result)
    pre,errors=render(pool,pair_frames)
    result["pre_extraction_errors"]=errors
    galleries(out,labels,z,pair_frames,pre)
    archive={};features={}
    for arm in ARMS:
        views=[x["phases"] for x in z] if arm=="post_extraction" else pre
        metrics={}
        for j,size in enumerate(SIZES):
            for k,kind in enumerate(("raw","minimized")):
                name=f"{size}/{kind}"
                try:
                    left,right=[view_series(d,fr,scale,arm,j,k)
                                for d,fr in zip(views,pair_frames,strict=True)]
                except ValueError as exc:
                    metrics[name]={"available":False,"error":str(exc)};continue
                B,W,BI,WI=frames.matrices(left,right)
                key=arm+"_"+name.replace("/","_")
                archive.update({key+"_between":B,key+"_within":W,
                                key+"_between_incidence":BI,key+"_within_incidence":WI})
                features[key]=[[v.features for v in side] for side in (left,right)]
                metrics[name]={"available":True,**frames.summarize(B,W,BI,WI)}
        result["arms"][arm]=metrics
    np.savez_compressed(out/"distances.npz",**archive)
    write(out/"path-incidence.json",features)
    write(out/"frame.json",result)
    return {k:v for k,v in result.items() if k!="transforms"}

def aggregate(rows):
    groups={}
    for row in rows:
        for arm,channels in row["arms"].items():
            for channel,x in channels.items():
                key="/".join((row["cohort"],row["kind"],arm,channel))
                groups.setdefault(key,[]).append(x)
    answer={}
    for key,values in groups.items():
        ok=[x for x in values if x["available"]]
        answer[key]={"expected":len(values),"complete":len(ok),
            "minimum_between_lower":min((x["between_min_lower"] for x in ok),default=None),
            "maximum_between_upper":max((x["between_max_upper"] for x in ok),default=None),
            "maximum_within_upper":max((x["within_max_upper"] for x in ok),default=None),
            "positive_pairwise_margin":sum(x["separation_margin"]>0 for x in ok),
            "minimum_pairwise_margin":min((x["separation_margin"] for x in ok),default=None),
            "worst_matched_phase_sampled":max((x["between_matched_phase_max_sampled"] for x in ok),default=None),
            "median_nominal_sampled":float(np.median([x["between_nominal_sampled"] for x in ok])) if ok else None,
            "incidence_within":{k:sum(x["within_incidence"][k] for x in ok)
                                for k in ("equal","different","unknown")},
            "incidence_between":{k:sum(x["between_incidence"][k] for x in ok)
                                for k in ("equal","different","unknown")}}
        item=answer[key]
        item["global_separation_margin"]=(item["minimum_between_lower"]-item["maximum_within_upper"]
                                          if ok else None)
    return answer

def main(out):
    start=perf_counter();out=Path(out);out.mkdir(parents=True,exist_ok=True)
    previous=json.loads((prior.ROOT/"results/structural-identity-attribution/structural-identity-attribution-20261215-01/summary.json").read_text())
    if previous["source_commit"]!="962bbb1d7028e034980e3c0e8f9d9fc8db6cbd10" or previous["native"]["tested"]!=414:
        raise ValueError("wrong A2 evidence")
    controls,pairs=load()
    scale=frames.global_scale([z["region"] for z in controls.values()])
    report={"status":"STRUCTURAL_REGION_FRAME_CONTROLS_ONLY",
        "source_commit":os.environ.get("GITHUB_SHA"),"archive_source":previous["source_commit"],
        "alphabet_generated":False,"formal_synthesis_authorized":False,
        "protected_outcomes_read":False,"historical_seed_used":False,
        "reference_used_for_synthesis":False,"gate_changed":False,
        "threshold":f.sr.LIMIT,"fixed_controls":len(controls),
        "fixed_pairs":len(pairs),"common_scale":scale,"phases":PHASES,
        "frames":[]}
    with f.deep.VisiblePool(fast_dp=True) as pool:
        for i,case in enumerate(pairs):
            for direction in ("a_to_b","b_to_a"):
                name=f"pair-{i:02d}-{direction}";directory=out/name;directory.mkdir()
                row=compare_frame(pool,case,controls,direction,scale,directory)
                row["directory"]=name
                report["frames"].append(row)
            print(i,case["labels"],flush=True)
            write(out/"summary.json",report)
    report["aggregate"]=aggregate(report["frames"])
    report["end_to_end_seconds"]=perf_counter()-start
    report["limits"]=[
        "Each common frame uses an archived moment-constrained region witness, not a skeleton fit or globally canonical single orientation. Both directions retained.",
        "Area whitening before extraction is diagnostic and changes the optical geometry; it cannot replace native physical observations or waive their gates.",
        "Independent phases reapplied after registration; post arm maps actual extracted edges to the same frame and removes known phase translation.",
        "Distances compare continuous represented pixel segments at a fixed alignment with discretization bounds and numerical allowance, not exact curve or human identity certificates.",
        "Incidence isomorphism contracts degree-two subdivisions only; no persistent feature correspondence proven by incidence equality, and bounded unknowns are explicit.",
        "All groups are immutable diagnostic controls; no new candidate generation, threshold or solver."]
    write(out/"summary.json",report)

if __name__=="__main__":main(sys.argv[1])
