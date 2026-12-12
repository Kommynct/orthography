"""Outcome-blind exact HOBJ image-manifest and binary learning design certification."""
import csv
import hashlib
import json
import re
import sys
import tempfile
from collections import Counter,defaultdict
from pathlib import Path,PurePosixPath
import numpy as np
from aligned_source import download
from learning_design import read_pinned,number

ROOT=Path(__file__).parent
META=ROOT/"results/hobj-source/hobj-source-20261212-01/source.json"
META_BLOB="811ee67bd57774dba348c8e625eda760c9264339"
SCHEMA=ROOT/"results/mooney-precheck/mooney-precheck-20261212-01/source.json"
SCHEMA_BLOB="9daeedc8edc9240510208b363811ef6fe48d601d"
IMAGE_IDS=("69c5eb7cb74f46620e253dc5","69c5eb7cb74f46620e253dc7","69c5eb7e965e9b42f25ec842","69c5ebc1eb5e5146a1253dd0")
BEHAVIOR_IDS=("2r5eu","qvfea")
AUTHOR={
    "repository":"himjl/hobj","commit":"95e0136ea405cd89bca4d3b9ed99195606cb765a",
    "highvar_benchmark_blob":"ca213cedcb51a4dfb04fad6798ebcc69811f5b22",
    "oneshot_benchmark_blob":"0240a563f8160ec6eacda03bea12b9d377b87c0e",
    "image_manifest_loader_blob":"810d0a82dc72e9aa87b6f782782f3f674a4e8425"
}
def require(ok,msg):
    if not ok:raise ValueError(msg)
def sha(raw):return hashlib.sha256(raw).hexdigest()

def load_csv(m,root):
    ident=m["public_file_id"]
    require(re.fullmatch(r"[a-z0-9]{5,24}",ident) and m["extension"]==".csv" and 0<m["size"]<=70_000_000,"bounded file")
    p=root/ident
    require(download(f"https://osf.io/download/{ident}/",p,m["size"])==m["sha256"],"file SHA256")
    return p

def reader(path):
    f=path.open(encoding="utf-8-sig",newline="")
    r=csv.DictReader(f,strict=True)
    if not r.fieldnames or len(r.fieldnames)!=len(set(r.fieldnames)):
        f.close();raise ValueError("duplicate CSV columns")
    return f,r

def image_manifest(paths):
    assets={};summaries=[]
    for ident,path in zip(IMAGE_IDS,paths):
        f,r=reader(path)
        counts=Counter();categories=set();transforms=Counter()
        try:
            require({"image_id","sha256","relpath"}<=set(r.fieldnames),"image header")
            for a in r:
                require(None not in a and all(v is not None for v in a.values()),"image row width")
                key=a["image_id"];rel=PurePosixPath(a["relpath"])
                require(key and key not in assets and re.fullmatch(r"[0-9a-f]{64}",a["sha256"]),"image identity")
                require(not rel.is_absolute() and ".." not in rel.parts and "\\" not in a["relpath"] and len(rel.parts)>0,"image path")
                row={k:a[k] for k in ("image_id","sha256","relpath")}
                row["manifest_id"]=ident
                for k in ("category","base_image_id","transformation","transformation_level","rx","ry","rz","s","u","v","tx","ty"):
                    if k in a:row[k]=a[k]
                assets[key]=row;counts["rows"]+=1
                if "category" in a and a["category"]:categories.add(a["category"])
                if "transformation" in a:transforms[a["transformation"]]+=1
        finally:f.close()
        summaries.append({"id":ident,"rows":counts["rows"],"categories":len(categories),"transformation_counts":dict(transforms)})
    require(len({a["relpath"] for a in assets.values()})==len(assets),"duplicate asset paths")
    base=Counter()
    for a in assets.values():
        if "transformation" not in a:continue
        if a["transformation"]=="original":
            base["original"]+=1
        else:
            base["transformed"]+=1
            b=assets.get(a["base_image_id"])
            if b and b.get("category")==a.get("category") and b.get("transformation")=="original":
                base["exact_original_link"]+=1
            else:base["unresolved_original_link"]+=1
    return assets,summaries,dict(base)

def project(path,task,assets,asset_id):
    f,r=reader(path);sessions=defaultdict(list);workers=set();counts=Counter();types=Counter();unmapped=set();records=[]
    fields={"trial","assignment_id","worker_id","subtask","image_id","trial_type","stimulus_duration_msec"}
    if task=="oneshot":fields.add("slot")
    try:
        require(fields<=set(r.fieldnames),"behavior header")
        for rownum,row in enumerate(r):
            require(None not in row and all(row[k] is not None for k in fields),"behavior row width")
            counts["recorded_rows"]+=1
            # Never access perf, timed_out, reaction_time_msec, timestamp_start.
            worker=row["worker_id"];assignment=row["assignment_id"];slot=row.get("slot","")
            trial=number(row["trial"])
            key=row["image_id"];a=assets.get(key);typ=row["trial_type"]
            require(worker and assignment and trial is not None and (task!="oneshot" or slot!=""),"design tokens")
            require(len(typ)<=80 and re.fullmatch(r"[A-Za-z0-9_ .-]+",typ),"trial type")
            workers.add(worker);types[typ]+=1
            if a is None:
                counts["unmapped_image_rows"]+=1;unmapped.add(key)
            else:counts["matched_image_rows"]+=1
            if task=="highvar":
                phase=0 if typ=="probe" else 1
            else:
                phase=2 if trial in range(9) else 3 if trial in (9,14,19) else 4
            idx=len(records)
            records.append((rownum,worker,trial,asset_id.get(key,-1),phase))
            sessions[assignment,slot].append((idx,worker,trial,key,typ,row["subtask"],a,phase))
    finally:f.close()
    summaries=Counter();pairs=Counter();manifest_usage=Counter();worker_sessions=Counter();session_indices=[]
    for group in sessions.values():
        group.sort(key=lambda x:x[2])
        worker_set={x[1] for x in group}
        if len(worker_set)!=1:summaries["mixed_worker_sessions"]+=1
        for w in worker_set:worker_sessions[w]+=1
        trials=[x[2] for x in group]
        if len(set(trials))!=len(trials):summaries["duplicate_trial_sessions"]+=1
        if len(set(x[5] for x in group))!=1:summaries["mixed_subtask_sessions"]+=1
        for x in group:
            if x[6] is not None:manifest_usage[x[6]["manifest_id"]]+=1
        if task=="highvar":
            core=[x for x in group if x[7]==1]
            if len(core)==100:summaries["100_nonprobe_sessions"]+=1
            else:summaries["other_nonprobe_count_sessions"]+=1
            if len(set(x[3] for x in core))!=len(core):summaries["repeated_nonprobe_asset_sessions"]+=1
            cats={x[6].get("category","") for x in core if x[6] is not None}
            if len(cats)==2 and "" not in cats and all(x[6] is not None for x in core):
                pair=tuple(sorted(cats));pairs[pair]+=1
                summaries["two_category_sessions"]+=1
            else:summaries["unresolved_category_sessions"]+=1
        else:
            if trials==list(range(20)):summaries["exact_20_trial_sessions"]+=1
            else:summaries["incomplete_or_other_schedule_sessions"]+=1
            declared=tuple(sorted(group[0][5].split(",")))
            if len(declared)==2 and declared[0]!=declared[1] and all(declared):
                pairs[declared]+=1
                if all(x[6] is not None and x[6].get("category") in declared for x in group):
                    summaries["declared_pair_matched_sessions"]+=1
                else:summaries["declared_pair_mismatch_sessions"]+=1
            else:summaries["unresolved_category_sessions"]+=1
            for x in group:
                if x[6] is None:continue
                if (x[7] in (2,3))!=(x[6].get("transformation")=="original"):
                    summaries["phase_asset_mismatch_rows"]+=1
        session_indices.append([x[0] for x in group])
    # Numeric locator arrays only; no worker tokens or assignment IDs serialized.
    return records,session_indices,workers,{"counts":dict(counts),"trial_type_counts":dict(types),
             "sessions":len(sessions),"worker_tokens":len(workers),"session_checks":dict(summaries),
             "distinct_unmapped_asset_ids":len(unmapped),"category_pair_counts":[{"categories":list(k),"sessions":v} for k,v in sorted(pairs.items())],
             "manifest_usage":dict(manifest_usage),"worker_tokens_multiple_sessions":sum(v>1 for v in worker_sessions.values())}

def audit(dest):
    meta=read_pinned(META,META_BLOB);schema=read_pinned(SCHEMA,SCHEMA_BLOB)
    require(meta["inventory"]["complete"] and not meta["human_outcome_values_read"] and
            not schema["human_outcome_values_read"],"source metadata status")
    manifest={m["public_file_id"]:m for m in meta["inventory"]["files"]}
    headers={m["file_id"]:m for m in schema["hobj"]["files"]}
    for ident in IMAGE_IDS+BEHAVIOR_IDS:
        require(manifest[ident]["sha256"]==headers[ident]["sha256"] and headers[ident]["header_labels"],"schema provenance")
    result={"status":"SOURCE_DESIGN_ONLY","human_outcome_values_read":False,"protected_outcomes_read":False,
            "independent_qualified":False,"author":AUTHOR,"source_metadata_blob":META_BLOB,"schema_blob":SCHEMA_BLOB}
    with tempfile.TemporaryDirectory() as t:
        root=Path(t)
        paths=[load_csv(manifest[i],root) for i in IMAGE_IDS]
        assets,summaries,base=image_manifest(paths)
        ordered=sorted(assets);asset_id={k:i for i,k in enumerate(ordered)}
        result["images"]={"manifest_rows":len(assets),"manifests":summaries,"oneshot_base_linkage":base,"asset_bytes_verified":False}
        image_path=dest.parent/"images.json"
        image_path.write_text(json.dumps([assets[k] for k in ordered],separators=(",",":"),allow_nan=False)+"\n")
        result["images"]["manifest_sha256"]=sha(image_path.read_bytes())
        parsed=[]
        for task,ident in zip(("highvar","oneshot"),BEHAVIOR_IDS):
            path=load_csv(manifest[ident],root)
            rec,groups,workers,summary=project(path,task,assets,asset_id)
            parsed.append((rec,groups,workers,summary))
            result[task]=summary
        all_workers=sorted(parsed[0][2]|parsed[1][2]);wid={k:i for i,k in enumerate(all_workers)}
        result["cross_task_worker_token_overlap"]=len(parsed[0][2]&parsed[1][2])
        result["worker_linkage"]="Identical public worker tokens grouped; distinct tokens do not certify distinct individuals."
        values={}
        for task,(rec,groups,workers,summary) in zip(("highvar","oneshot"),parsed):
            session=np.full(len(rec),-1,np.int32)
            for i,g in enumerate(groups):session[g]=i
            require(np.all(session>=0),"session locator coverage")
            a=np.asarray([(row,wid[w],int(session[i]),trial,asset,phase) for i,(row,w,trial,asset,phase) in enumerate(rec)],np.int32)
            values[task]=a
        p=dest.parent/"design.npz";np.savez_compressed(p,**values)
        result["design"]={"sha256":sha(p.read_bytes()),"columns":["source_row","worker_token_index","session_index","trial","asset_index","phase"],
                          "phase_codes":{"0":"highvar_probe","1":"highvar_nonprobe","2":"oneshot_support","3":"oneshot_catch","4":"oneshot_generalization"},
                          "arrays":{k:{"shape":list(v.shape),"dtype":v.dtype.str,"sha256":sha(v.tobytes())} for k,v in values.items()}}
        result["image_archive_downloaded"]=False
    return result

if __name__=="__main__":
    dest=Path(sys.argv[1])
    try:result=audit(dest)
    except Exception as e:result={"status":"FAILED_SOURCE_DESIGN","exception":type(e).__name__,"error":str(e)[:160],
                                 "human_outcome_values_read":False,"protected_outcomes_read":False,"independent_qualified":False}
    dest.write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")
