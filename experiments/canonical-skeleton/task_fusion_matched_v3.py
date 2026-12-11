"""Matched image geometry comparison on two EXPOSED DEVELOPMENT sources only."""
from __future__ import annotations

import argparse
from dataclasses import replace
import hashlib
import io
import json
from pathlib import Path
import urllib.request
import zipfile

import numpy as np
from PIL import Image
from scipy.special import expit, logsumexp

import collins_observer as collins
import geometry_observer as optical
import task_fusion_v1 as v1
import task_fusion_transfer_v2 as v2

HERE = Path(__file__).resolve().parent
PROTOCOL = HERE / "TASK_FUSION_V3_PROTOCOL.json"
V2_PATH = HERE / "results/task-fusion-v2/fusion-v2-exposed-iqr-20261211/results.json"
V2_BLOB = "8a1312ac265c5b32efd6ad2d6f25bb23361a05a2"
PNG_BLOB = "c765355601ad624a60599c71209d9170ef97c1cc"
PNG_BYTES = 210683
SOURCE_NAMES = ("collins", "sable")
MODELS = (
    "prior_separate", "optical_separate", "optical_shared", "optical_C_to_S",
    "optical_S_to_C", "pixel_separate", "pixel_shared", "pixel_C_to_S",
    "pixel_S_to_C", "uniform_wrong",
)
FEATURES = ("prior", "optical", "pixel")


def area_pool(mask: np.ndarray, side: int) -> np.ndarray:
    a = np.asarray(mask, dtype=np.float64)
    if a.ndim != 2 or a.shape[0] != a.shape[1] or side < 1:
        raise ValueError("expected registered square source raster")
    if a.shape[0] < side or a.shape[0] % side:
        raise ValueError("area pooling requires integer source scaling")
    if np.any(a < 0) or np.any(a > 1) or not np.all(np.isfinite(a)):
        raise ValueError("invalid foreground intensities")
    s = a.shape[0] // side
    return a.reshape(side, s, side, s).mean(axis=(1,3))


def png_ink(raw: bytes) -> np.ndarray:
    with Image.open(io.BytesIO(raw)) as im:
        if im.format != "PNG" or im.size != (256,256):
            raise ValueError("unexpected original source image format/size")
        rgba = np.asarray(im.convert("RGBA"), dtype=np.float64)
    luminance = .2126 * rgba[:,:,0] + .7152 * rgba[:,:,1] + .0722 * rgba[:,:,2]
    return np.clip((255.-luminance)*rgba[:,:,3]/(255.*255.),0.,1.)


def read_source_pngs(raw: bytes, paths: tuple[str,...]) -> dict[str,np.ndarray]:
    if len(raw) != PNG_BYTES or v1.git_blob_sha(raw) != PNG_BLOB:
        raise ValueError("pinned original stimuli-only ZIP integrity failed")
    if (len(paths) != 68 or len(set(paths)) != 68 or
            any(not p.startswith("stimuli/cost-") or not p.endswith(".png")
                or len(p.split("/")) != 3 or ".." in p for p in paths)):
        raise ValueError("unexpected frozen source PNG inventory")
    with zipfile.ZipFile(io.BytesIO(raw)) as archive:
        names = archive.namelist()
        if len(set(names)) != len(names):
            raise ValueError("duplicate original source archive members")
        pngs = {n for n in names if n.endswith(".png") and n.startswith("stimuli/cost-")}
        if pngs != set(paths):
            raise ValueError("pinned source PNG inventory changed")
        result = {}
        for name in paths:
            info = archive.getinfo(name)
            if not 0 < info.file_size <= 300_000:
                raise ValueError("unexpected source PNG member length")
            result[name] = area_pool(png_ink(archive.read(info)),128)
    return result


def get_sable_masks() -> tuple[dict[str,np.ndarray],dict]:
    frozen = v1.pinned_json(v1.ROOT / "phase160/FROZEN.json",v1.FROZEN_160_BLOB)
    if (frozen["source"] != v1.SOURCE_REPO or frozen["tree"] != v1.SOURCE_TREE
            or frozen["zip_blob"] != PNG_BLOB or len(frozen["labels"]) != 68):
        raise ValueError("source manifest mismatch")
    url = ("https://raw.githubusercontent.com/" + v1.SOURCE_REPO + "/"
           + v1.SOURCE_TREE + "/2_shape_LoT/stimuli.zip")
    with urllib.request.urlopen(urllib.request.Request(
            url,headers={"User-Agent":"orthography-matched-geometry-v3"}),timeout=30) as response:
        if response.status != 200:
            raise ValueError("stimuli-only archive unavailable")
        raw = response.read(PNG_BYTES+1)
    paths=tuple(frozen["paths"])
    source=read_source_pngs(raw,paths)
    masks={label:source[path] for label,path in zip(frozen["labels"],paths,strict=True)}
    return masks,{"source_url":url,"git_blob":PNG_BLOB,"sha256":hashlib.sha256(raw).hexdigest(),
                  "archive_bytes":len(raw),"original_pngs":len(masks),
                  "source_manifest_blob":v1.FROZEN_160_BLOB,
                  "source_rasters":"256px original PNG dark ink on white/alpha, integer area-pool to 128px; unknown deployed physical geometry"}


def pixel_distances(masks:dict[str,np.ndarray],labels:tuple[str,...])->np.ndarray:
    if set(masks)!=set(labels) or len(set(labels))!=len(labels):
        raise ValueError("pixel source identity inventory mismatch")
    x=np.stack([area_pool(masks[name],64).ravel() for name in labels])
    d=np.asarray([[float(np.mean((a-b)**2)) for b in x] for a in x])
    positive=d[np.triu_indices(len(labels),1)]
    positive=positive[positive>0]
    if not len(positive) or not np.all(np.isfinite(d)):
        raise ValueError("ABSTAIN: pixel distance collapse")
    return d/float(np.median(positive))


def mask_digest(masks,labels):
    h=hashlib.sha256()
    for name in labels:
        h.update(name.encode("utf-8")+b"\0")
        h.update(np.asarray(masks[name],dtype="<f8").tobytes(order="C"))
    return h.hexdigest()


def build_geometry(masks,prior):
    n=len(prior.labels)
    if any(np.shape(x)!=(128,128) for x in masks.values()):
        raise ValueError("shared 128px source canvas required")
    d={"prior":prior.distances,
       "optical":optical.optical_distances(masks,labels=prior.labels),
       "pixel":pixel_distances(masks,prior.labels)}
    if any(a.shape!=(n,n) or np.any(a<0) or not np.all(np.isfinite(a)) or
           not np.allclose(a,a.T,atol=1e-10) or np.any(np.diag(a)!=0)
           for a in d.values()):
        raise ValueError("invalid matched distance matrix")
    geometry={k:replace(prior,distances=a) for k,a in d.items()}
    for e in geometry.values():
        e.validate()
    parity=float(np.max(np.abs(
        d["optical" if prior.name=="collins" else "pixel"]-d["prior"])))
    if parity>2e-6:
        raise ValueError(f"canonical {prior.name} baseline parity failed: {parity:.9g}")
    provenance={"raster_sha256":mask_digest(masks,prior.labels),
                "baseline_distance_max_abs_delta":parity,
                "features":{
                    k:{"distance_sha256":hashlib.sha256(np.asarray(a,dtype="<f8").tobytes()).hexdigest(),
                       **v2.source_scale(geometry[k])}
                    for k,a in d.items()}}
    return geometry,provenance


def predict(prior,geometry,episode,risk,beta,scale):
    """Wrong-event and omission fit remain the original task-specific baseline."""
    error=float(expit(risk[0]-risk[1]*v1.nearest(prior,episode)))
    x=v2.rival_features(geometry,episode,"iqr",scale)
    w=np.exp(-beta*x-logsumexp(-beta*x))
    p=np.zeros(len(episode.offered))
    positions=[i for i,j in enumerate(episode.offered) if j!=episode.target]
    p[positions]=error*w
    p[episode.offered.index(episode.target)]=1.-error
    if not np.isclose(p.sum(),1.,atol=1e-10) or np.any(p<0):
        raise ValueError("invalid actual-offer choice probability")
    return p


def design_rank(cells:tuple[tuple[int,int],...])->dict:
    x=np.asarray([[1,f,t,f*t] for f,t in cells],dtype=float)
    if not len(cells) or any(f not in (0,1) or t not in (0,1) for f,t in cells):
        raise ValueError("invalid binary family-task design")
    return {"cells":[list(c) for c in cells],
            "additive_rank":int(np.linalg.matrix_rank(x[:,:3])),
            "interaction_rank":int(np.linalg.matrix_rank(x))}


def evaluate(experiments,geometry,provenance,protocol):
    if tuple(e.name for e in experiments)!=SOURCE_NAMES or tuple(protocol["models"])!=MODELS:
        raise ValueError("source/model registry changed")
    if protocol["status"]!="EXPOSED_DEVELOPMENT_ONLY":
        raise ValueError("protocol not exposed-only")
    old=v1.pinned_json(V2_PATH,V2_BLOB)
    accum={name:{e.name:v2.Accumulator(e) for e in experiments} for name in MODELS}
    fold_params=[]
    for held in range(5):
        train=[v1._train(e,held) for e in experiments]
        test=[v1._test(e,held) for e in experiments]
        risk=[v1.fit_error(e,tr) for e,tr in zip(experiments,train,strict=True)]
        omission=[v2.omission_from_train(tr) for tr in train]
        params={}
        for feature in FEATURES:
            terms=[v2._terms(geometry[e.name][feature],rows,"iqr",
                        provenance[e.name]["features"][feature]["scale"])
                   for e,rows in zip(experiments,train,strict=True)]
            separate=[v2.fit_beta(t) for t in terms]
            params[feature+"_separate"]=separate
            if feature!="prior":
                shared=v2.shared_beta(*terms)
                params[feature+"_shared"]=[shared,shared]
                params[feature+"_C_to_S"]=[separate[0],separate[0]]
                params[feature+"_S_to_C"]=[separate[1],separate[1]]
        params["uniform_wrong"]=[0.,0.]
        if set(params)!=set(MODELS):
            raise ValueError("unexpected comparison set")
        fold_params.append({"held_fold":held,"betas":params,
                            "task_error":risk,"task_omission":omission})
        for i,e in enumerate(experiments):
            if set(x.reader for x in train[i]) & set(x.reader for x in test[i]):
                raise ValueError("reader-fold leakage")
            for item in test[i]:
                for name in MODELS:
                    feature="prior" if name=="uniform_wrong" else name.split("_")[0]
                    p=predict(e,geometry[e.name][feature],item,risk[i],
                              params[name][i],provenance[e.name]["features"][feature]["scale"])
                    accum[name][e.name].observe(item,p,omission[i])
    metrics={name:{e.name:accum[name][e.name].summary() for e in experiments}
             for name in MODELS}
    for name in MODELS:
        for e in experiments:
            metric=metrics[name][e.name]
            metric["paired_vs_prior_separate"]=v2.reader_bootstrap(
                accum[name][e.name],accum["prior_separate"][e.name])
            feature=name.split("_")[0]
            if feature in ("optical","pixel"):
                metric["paired_vs_same_feature_separate"]=v2.reader_bootstrap(
                    accum[name][e.name],accum[feature+"_separate"][e.name])
    for e in experiments:
        prior=metrics["prior_separate"][e.name]
        baseline=old["comparisons"]["iqr_separate"][e.name]
        for key in ("responses","wrong","presentations","omissions"):
            if prior[key]!=baseline[key]:
                raise ValueError("v2 baseline response totals differ")
        for key in ("full_choice_nll","conditional_wrong_nll","multiclass_brier",
                    "directed_pair_l1_per_response"):
            if abs(prior[key]-baseline[key])>5e-7:
                raise ValueError(f"v2 baseline score parity failed: {e.name}/{key}")
    return {
        "schema":3,"status":"EXPOSED_ONLY_MATCHED_GEOMETRY_CONTROL",
        "protocol_sha256":hashlib.sha256(PROTOCOL.read_bytes()).hexdigest(),
        "v2_result_blob":V2_BLOB,"source_geometry":provenance,
        "comparisons":metrics,"fold_parameters":fold_params,
        "design_identifiability":{
            "actual":design_rank(((0,0),(1,1))),
            "hypothetical_additive_bridge":design_rank(((0,0),(1,1),(0,1))),
            "hypothetical_crossed":design_rank(((0,0),(1,1),(0,1),(1,0))),
            "note":"Same feature extraction removes one methodological difference; no observed new task/family cell. A third cell identifies additive terms only under no interaction; 2x2 identifies interaction in this limited design."},
        "error_event":"fixed task-specific v2 baseline, not transferred",
        "omissions":"distinct task-specific likelihood, not wrong identity",
        "sources":[{"name":e.name,"family":e.family,"task":e.task,"readers":e.readers,
                    "exposure":"EXPOSED_DEV"} for e in experiments],
        "protected_outcomes_read":False,"independent_qualified":False,
        "solver_qualified":False,"alphabet_synthesis_paused":True,
        "historical_hold_note":"75 previously exposed former HOLD files not reread; German outcomes sealed; protected reserves untouched",
    }


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--exposed-development",action="store_true")
    parser.add_argument("--output",type=Path)
    args=parser.parse_args()
    if not args.exposed_development or args.output is None:
        parser.error("explicit exposed-only request and output required")
    p=json.loads(PROTOCOL.read_text())
    a,b=v1.collins_evidence(),v1.sable_evidence()
    masks={name:collins.image_mask(name) for name in a.labels}
    sable,source=get_sable_masks()
    ag,ap=build_geometry(masks,a)
    bg,bp=build_geometry(sable,b)
    ap["source_rasters"]="existing hypothetical Collins circle/line geometry; exact display pixels unavailable"
    bp.update(source)
    result=evaluate([a,b],{"collins":ag,"sable":bg},{"collins":ap,"sable":bp},p)
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps(result,sort_keys=True,indent=2)+"\n")
    print(json.dumps({"status":result["status"],"geometry":result["source_geometry"]},sort_keys=True))
    for name in MODELS:
        m=result["comparisons"][name]
        print(name,*[e+":"+str(round(m[e]["conditional_wrong_nll"],7)) for e in SOURCE_NAMES])


if __name__=="__main__":
    main()
