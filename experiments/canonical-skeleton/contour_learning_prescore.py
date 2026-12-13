"""Freeze optical, DINOv2 and sequential-encoding evidence without response decoding."""
import hashlib
import io
import itertools
import json
import re
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path, PurePosixPath

import numpy as np
import torch
from PIL import Image

from aligned_prescore import sources, load_model, verified_json
from hobj_prescore import optical, archive
from contour_dat_design import metadata, pinned_format, scan, signature
from contour_dat_format import manifest
from contour_learning_linkage import load_design
from contour_learning_design import require
from recognition_source_followup import download

ROOT = Path(__file__).parent
DESIGN = ROOT / "results/contour-dat-design/contour-dat-design-20261212-01/source.json"
DESIGN_BLOB = "43bf7943e179176dbe68fb1838829cccf1f249ea"
ASSETS = ROOT / "results/contour-learning-linkage/contour-learning-linkage-20261212-01/source.json"
ASSET_BLOB = "1463fdb63aa8b98b125a854724355f44847c6713"
VERIFIED_DESIGN = ROOT / "results/contour-learning-prescore/contour-learning-prescore-20261212-02/source.json"
VERIFIED_DESIGN_BLOB = "3f5c3e5539ae7e7042380f78aaa73b52c8d73024"
SCORES = ("optical_global_exposure_mean", "dinov2_global_exposure_mean",
          "dinov2_global_distinct_exemplar_mean", "dinov2_local_uniform",
          "dinov2_local_sequential")


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def pinned():
    d = verified_json(DESIGN, DESIGN_BLOB)
    require(d["status"] == "SOURCE_DAT_DESIGN_DIAGNOSTIC_ONLY" and
            not d["human_outcome_values_read"] and not d["protected_outcomes_read"], "design status")
    require(d["summary"]["verified_files"] == 77 and d["summary"]["asset_rows"] == 51332 and
            d["summary"]["complete_structural_schedules"] == 75 and
            d["summary"]["complete_test_image_sets"] == 150, "design summary")
    a = verified_json(ASSETS, ASSET_BLOB)
    require(a["status"] == "SOURCE_LINKAGE_DIAGNOSTIC_ONLY" and a["verified_asset_count"] == 192
            and not a["human_outcome_values_read"] and not a["protected_outcomes_read"], "asset provenance")
    rows = load_design()["assets"]
    verified = {x["path"]: x for x in a["assets"]}
    require(len(rows) == len(verified) == 192 and all(
        x["sha256"] == verified[x["path"]]["sha256"] and
        x["size"] == verified[x["path"]]["bytes"] and
        x["public_file_id"] == verified[x["path"]]["public_file_id"] and
        [verified[x["path"]][k] for k in ("width","height")] == [340,400] for x in rows), "asset lineage")
    return d,rows


def first_difference(actual, expected, path):
    """Return the first exact structural/value mismatch path, never values."""
    if type(actual) is not type(expected):
        return path
    if isinstance(actual, dict):
        if actual.keys() != expected.keys():
            return path + ".<keys>"
        for key in sorted(actual):
            mismatch = first_difference(actual[key], expected[key], f"{path}.{key}")
            if mismatch is not None:
                return mismatch
    elif isinstance(actual, list):
        if len(actual) != len(expected):
            return path + ".<length>"
        for i, (a, b) in enumerate(zip(actual, expected)):
            mismatch = first_difference(a, b, f"{path}[{i}]")
            if mismatch is not None:
                return mismatch
    elif actual != expected:
        return path
    return None


def verify_frozen_design(actual, expected, file_index):
    """Compare all pinned fields; normalize only generated run-length histogram keys."""
    for field in ("source_row_filename_sha256", "structural_phase_runs"):
        mismatch = first_difference(actual[field], expected[field], field)
        require(mismatch is None, f"frozen design drift: file[{file_index}].{mismatch}")
    phases = actual["phase_diagnostics"]
    canonical = []
    normalized = []
    for h, phase in enumerate(phases):
        blocks = []
        for b, block in enumerate(phase["study_block_diagnostics"]):
            histogram = block["category_run_lengths_histogram"]
            path = f"phase_diagnostics[{h}].study_block_diagnostics[{b}].category_run_lengths_histogram"
            require(all(type(k) is int and k > 0 for k in histogram),
                    f"invalid live histogram key: file[{file_index}].{path}")
            normalized_histogram = {str(k): v for k, v in histogram.items()}
            if histogram != normalized_histogram:
                normalized.append(path)
            blocks.append({**block, "category_run_lengths_histogram": normalized_histogram})
        canonical.append({**phase, "study_block_diagnostics": blocks})
    mismatch = first_difference(canonical, expected["phase_diagnostics"], "phase_diagnostics")
    require(mismatch is None, f"frozen design drift: file[{file_index}].{mismatch}")
    return normalized


def design_rows(root, prior, assets):
    names = {PurePosixPath(a["path"]).name for a in assets}
    paths = {a["path"]: i for i,a in enumerate(assets)}
    files = manifest()
    previous = pinned_format()
    stored = {x["public_file_id"]:x for x in prior["files"]}
    meta = metadata(files)
    require(set(stored) == set(previous) == set(meta), "file membership")
    out = []
    info = []
    complete = 0
    for n,m in enumerate(files):
        ident = m["public_file_id"]
        p = download(m,root)
        result = scan(p,names,previous[ident],meta[ident])
        old = stored[ident]
        normalized = verify_frozen_design(result, old, n)
        # Exact author folder label only; header tokens and numeric condition codes cannot resolve the join.
        folder_labels = meta[ident]["folder_similarity_signals"]
        folder_literal = meta[ident]["literal_condition_folders"]
        structure = folder_labels[0] if len(folder_labels)==1 and len(folder_literal)==1 else None
        require(not result["conflicting_literal_similarity_signals"],"conflicting source metadata")
        eligible = old["complete_published_schedule_candidate"] and structure is not None
        info.append({"file_index":n,"public_file_id":ident,"sha256":m["sha256"],
                     "literal_condition_folders":folder_literal,
                     "structure":structure,"complete_schedule":old["complete_published_schedule_candidate"],
                     "source_row_filename_sha256":old["source_row_filename_sha256"],
                     "verified_json_histogram_key_paths":normalized,
                     "eligible_for_design_prescore":eligible})
        if not eligible:
            continue
        complete += 1
        folder = {"high":"HighSimilarity","low":"LowSimilarity"}[structure]
        records = []
        with p.open("rb") as f:
            for raw_index,raw in enumerate(f):
                tok = raw.decode("utf-8-sig").split()
                if len(tok)!=12 or tok[9] not in names:
                    continue
                name = tok[9]
                key = f"{folder}/{name[0]}/{name}"
                require(key in paths,"exact asset path")
                records.append((raw_index,paths[key],signature(tok),ord(name[0])-97))
        require(len(records)==672,"complete trial count")
        phases = [r[2] for r in records]
        require(phases==list("S"*288+"T"*48+"S"*288+"T"*48),"physical phase order")
        for half in range(2):
            part=records[half*336:(half+1)*336]
            cats=sorted({r[3] for r in part[:288]})
            require(len(cats)==3 and set(cats)=={r[3] for r in part[288:]},"three-category membership")
            require(len({r[1] for r in part[288:]})==48,"complete test asset membership")
            for t,(raw_index,asset,phase,category) in enumerate(part):
                out.append((n,half,t,raw_index,asset,category,int(phase=="T"),*cats))
    values=np.asarray(out,dtype=np.int32).reshape(-1,10)
    require(len(values)==672*complete,"design prescore coverage")
    return values,info


def verify_design_archive(path, stage):
    require(stage["file"] == "design.npz" and path.name == stage["file"], "design archive name")
    require(sha(path.read_bytes()) == stage["sha256"], "design archive hash")
    with np.load(path, allow_pickle=False) as z:
        require(z.files == ["records"] and set(stage["arrays"]) == {"records"}, "design array membership")
        rows = z["records"]
    meta = stage["arrays"]["records"]
    require(list(rows.shape) == meta["shape"] == [50400, 10] and
            rows.dtype.str == meta["dtype"] == "<i4" and
            sha(np.ascontiguousarray(rows).tobytes()) == meta["sha256"], "design array integrity")
    require(int(np.sum(rows[:,6] == 1)) == 7200, "design test count")
    return rows


def reuse_design(dest, prior):
    previous = verified_json(VERIFIED_DESIGN, VERIFIED_DESIGN_BLOB)
    require(previous["status"] == "FAILED_BEFORE_RESPONSE_ACCESS" and
            previous["design_blob"] == DESIGN_BLOB and previous["asset_blob"] == ASSET_BLOB and
            not previous["human_outcome_values_read"] and not previous["protected_outcomes_read"] and
            set(previous["stages"]) == {"design"}, "verified design provenance")
    summary = previous["source_summary"]
    require(summary == {"verified_files":77, "literal_structure_counts":{"high":44,"low":33,"unresolved":0},
                        "complete_structure_linked_files":75, "design_rows":50400, "test_rows":7200,
                        "verified_json_histogram_key_count":600}, "verified design summary")
    info = previous["source_files"]
    old = {x["public_file_id"]: x for x in prior["files"]}
    require(len(info) == len(old) == 77 and {x["public_file_id"] for x in info} == set(old), "design file membership")
    for i, entry in enumerate(info):
        orig = old[entry["public_file_id"]]
        require(entry["file_index"] == i and entry["sha256"] == orig["sha256"] and
                entry["source_row_filename_sha256"] == orig["source_row_filename_sha256"] and
                entry["complete_schedule"] == orig["complete_published_schedule_candidate"] and
                entry["eligible_for_design_prescore"] == entry["complete_schedule"] and
                entry["literal_condition_folders"] == [{"high":"High Sim Condition","low":"Low Sim Condition"}[entry["structure"]]],
                f"verified source lineage: file[{i}]")
    stage = previous["stages"]["design"]
    path = VERIFIED_DESIGN.parent / stage["file"]
    rows = verify_design_archive(path, stage)
    shutil.copyfile(path, dest.parent / stage["file"])
    require(sha((dest.parent / stage["file"]).read_bytes()) == stage["sha256"], "copied design archive hash")
    return rows, info, summary, stage


def asset_error(a, exc):
    error = {"path":a["path"], "public_file_id":a["public_file_id"],
             "exception":type(exc).__name__}
    if isinstance(exc, subprocess.CalledProcessError):
        error["curl_exit_code"] = exc.returncode
        stderr = exc.stderr or b""
        if isinstance(stderr, bytes):
            stderr = stderr.decode("utf-8", errors="replace")
        http = re.search(r"returned error: ([1-5][0-9]{2})\b", stderr)
        if http:
            error["http_status"] = int(http[1])
    elif isinstance(exc, ValueError) and str(exc) in ("source hash/size", "original GIF bytes", "static GIF source"):
        error["check"] = str(exc)
    return error


def acquire(root, assets):
    def one(item):
        i,a = item
        try:
            p = download(a,root)
            raw = p.read_bytes()
            require(sha(raw)==a["sha256"],"original GIF bytes")
            with Image.open(io.BytesIO(raw)) as im:
                require(im.format=="GIF" and im.size==(340,400) and im.n_frames==1,"static GIF source")
                rgb=im.convert("RGB")
                resized=np.asarray(rgb.resize((224,224),Image.Resampling.BICUBIC),dtype=np.uint8).copy()
                return i,resized,{"path":a["path"],"sha256":a["sha256"],"rgb_sha256":sha(rgb.tobytes()),
                                  "resized_sha256":sha(resized.tobytes())},None
        except Exception as exc:
            return i,None,None,asset_error(a,exc)
    # One transfer per exact manifest asset; no automatic retries.
    with ThreadPoolExecutor(max_workers=4) as pool:
        data=list(pool.map(one,enumerate(assets)))
    good=[x for x in data if x[3] is None]
    indices=np.asarray([x[0] for x in good],dtype=np.int32)
    images=np.stack([x[1] for x in good]) if good else np.empty((0,224,224,3),dtype=np.uint8)
    return indices,images,[x[2] for x in good],[x[3] for x in data if x[3] is not None]


def center_unit(a):
    a=np.asarray(a,dtype=np.float32)
    a=a-a.mean(axis=-1,keepdims=True)
    n=np.linalg.norm(a,axis=-1,keepdims=True)
    require(np.isfinite(a).all() and np.all(n>1e-12),"nondegenerate neural feature")
    return a/n


def neural(model,images):
    cls=[]
    regions=[]
    mean=torch.tensor([.485,.456,.406]).reshape(1,3,1,1)
    std=torch.tensor([.229,.224,.225]).reshape(1,3,1,1)
    require(model.num_register_tokens==0 and model.embed_dim==768,"model token layout")
    with torch.inference_mode():
        for i in range(0,len(images),16):
            x=torch.from_numpy(images[i:i+16]).permute(0,3,1,2).float()/255
            t=model.forward_features((x-mean)/std)["x_prenorm"].cpu().numpy()
            require(t.shape==(len(x),257,768),"patch layout")
            cls.append(center_unit(t[:,0]))
            # Fixed 4x4 regions of 4x4 native patches; no learned feature/region selection.
            region=t[:,1:].reshape(len(x),4,4,4,4,768).mean(axis=(2,4)).reshape(len(x),16,768)
            regions.append(center_unit(region))
    return np.concatenate(cls),np.concatenate(regions)


def pair_cosine(features):
    return np.clip(features@features.T,-1,1).astype(np.float32)


def local_cosine(regions):
    z=regions.transpose(1,0,2)
    return np.clip((z@z.transpose(0,2,1)).transpose(1,2,0),-1,1).astype(np.float32)


def sequential_weights(local,study,cats):
    """Fixed SAT-M-inspired encoding, using only the preceding labeled training stimulus."""
    weight=np.full((len(study),local.shape[2]),1/local.shape[2],np.float32)
    if len(study)>1:
        sim=np.clip((local[study[1:],study[:-1]]+1)*.5,0,1)
        salience=np.where((cats[1:]==cats[:-1])[:,None],sim,1-sim)+.25
        weight[1:]=salience/salience.sum(axis=1,keepdims=True)
    return weight


def score_condition(optical_cos,global_cos,local,group):
    require(group.shape==(336,10) and np.array_equal(group[:,2],np.arange(336)) and
            np.array_equal(group[:,6],np.r_[np.zeros(288),np.ones(48)]),"frozen condition layout")
    study=group[:288,4]
    labels=group[:288,5]
    query=group[288:,4]
    offers=group[0,7:10]
    require(np.all(group[:,7:10]==offers) and len(set(offers))==3,"condition offers")
    weight=sequential_weights(local,study,labels)
    reg=local[query[:,None],study[None,:]]
    uniform=reg.mean(axis=2)
    adaptive=np.sum(reg*weight[None,:,:],axis=2)
    out=np.empty((48,3,len(SCORES)),np.float32)
    for j,c in enumerate(offers):
        take=labels==c
        require(take.any(),"learned category coverage")
        unique=np.unique(study[take])
        out[:,j,0]=optical_cos[query[:,None],study[take][None,:]].mean(axis=1)
        out[:,j,1]=global_cos[query[:,None],study[take][None,:]].mean(axis=1)
        out[:,j,2]=global_cos[query[:,None],unique[None,:]].mean(axis=1)
        out[:,j,3]=uniform[:,take].mean(axis=1)
        out[:,j,4]=adaptive[:,take].mean(axis=1)
    require(np.isfinite(out).all() and np.max(np.abs(out))<=1.00001,"score bounds")
    return out


def main(dest):
    dest=Path(dest)
    report={"status":"PRE_INFERENCE","design_blob":DESIGN_BLOB,"asset_blob":ASSET_BLOB,
            "human_outcome_values_read":False,"protected_outcomes_read":False,"independent_qualified":False,
            "response_semantics_certified":False,"offer_set_semantics_certified":False,
            "physical_order_not_independently_certified_chronological":True,
            "reader_eligibility_unverified":True,"stages":{},"score_fields":list(SCORES)}
    def save():
        dest.write_text(json.dumps(report,indent=2,allow_nan=False)+"\n")
    try:
        prior,assets=pinned()
        torch.set_num_threads(4)
        torch.set_num_interop_threads(1)
        require(torch.__version__=="2.8.0+cpu","pinned CPU torch")
        with tempfile.TemporaryDirectory() as t:
            root=Path(t)
            rows,info,summary,stage=reuse_design(dest,prior)
            report["design_reused_from_blob"]=VERIFIED_DESIGN_BLOB
            report["source_files"]=info
            report["source_summary"]=summary
            report["stages"]["design"]=stage
            save()
            indices,images,meta,errors=acquire(root,assets)
            report["assets"]=meta
            report["asset_errors"]=errors
            report["verified_asset_count"]=len(images)
            report["asset_attempt_count"]=len(images)+len(errors)
            save()
            require(len(images)>0,"no verified GIFs")
            op_features=optical(images)
            complete=len(images)==len(assets) and not errors
            if not complete:
                report["stages"]["partial_optical"]=archive(dest,"partial-optical",{
                    "asset_indices":indices,"embeddings":op_features})
                save()
            else:
                require(np.array_equal(indices,np.arange(len(assets))),"full asset order")
                op=pair_cosine(op_features)
                report["stages"]["optical"]=archive(dest,"optical",{"cosine":op})
                save()
            source,_=sources()
            model,_=load_model(root,source)
            global_emb,regions=neural(model,images)
            if not complete:
                report["stages"]["partial_neural"]=archive(dest,"partial-neural",{
                    "asset_indices":indices,"global_embeddings":global_emb,"region_embeddings":regions})
                save()
                raise ValueError("incomplete original GIF acquisition; partial features preserved")
            gl=pair_cosine(global_emb)
            local=local_cosine(regions)
            report["stages"]["neural"]=archive(dest,"neural",{
                "global_embeddings":global_emb,"global_cosine":gl,"local_cosine":local})
            save()
            if len(rows):
                groups=rows.reshape(-1,336,10)
                scores=np.stack([score_condition(op,gl,local,g) for g in groups]).reshape(-1,3,len(SCORES))
                test_rows=groups[:,288:,:].reshape(-1,10)
                report["stages"]["test_prescore"]=archive(dest,"test-prescore",{
                    "records":test_rows,"scores":scores})
                require(len(scores)==96*report["source_summary"]["complete_structure_linked_files"],
                        "complete test coverage")
            report["status"]="FROZEN_IMAGE_AND_DESIGN_ONLY"
    except Exception as exc:
        report.update(status="FAILED_BEFORE_RESPONSE_ACCESS",exception=type(exc).__name__,error=str(exc)[:180])
    save()


if __name__=="__main__":
    main(sys.argv[1])
