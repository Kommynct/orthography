"""Outcome-blind ALICE source geometry and design projection."""
import csv
import hashlib
import io
import json
import sys
import urllib.parse
import urllib.request
from collections import defaultdict,Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image
from scipy.spatial.distance import cdist
from geometry_observer import optical_distances
from structural_correspondence import matrix

ROOT=Path(__file__).parent
MANIFEST=json.loads((ROOT/"ALICE_SOURCE.json").read_text())

def fetch(entry):
    base=f"https://raw.githubusercontent.com/{MANIFEST['analysis_repo']}/{MANIFEST['analysis_commit']}/"
    req=urllib.request.Request(base+urllib.parse.quote(entry["path"],safe="/"),headers={"User-Agent":"orthography-alice-audit/1"})
    with urllib.request.urlopen(req,timeout=30) as f:b=f.read(entry["size"]+1)
    if len(b)!=entry["size"] or hashlib.sha1(f"blob {len(b)}\0".encode()+b).hexdigest()!=entry["blob"]:
        raise ValueError("source hash/size")
    return b

def raster(b):
    with Image.open(io.BytesIO(b)) as im:
        original={"original_dimensions":list(im.size),"mode":im.mode}
        rgba=np.asarray(im.convert("RGBA").resize((60,60),Image.Resampling.LANCZOS),dtype=float)/255
    alpha=rgba[:,:,3]
    rgb=rgba[:,:,:3]*alpha[:,:,None]+1-alpha[:,:,None]
    if alpha.min()<.5:
        fg=alpha
        mode="alpha"
    else:
        corners=rgb[[0,0,-1,-1],[0,-1,0,-1],:]
        bg=corners.mean(axis=0)
        if np.max(np.abs(corners-bg))>.06:
            raise ValueError("inconsistent background")
        # Color difference detects light or saturated objects on a white/flat canvas.
        fg=np.clip(np.max(np.abs(rgb-bg),axis=2)/.20,0,1)
        mode="corner_background"
    if not (fg>=.5).any() or (fg>=.5).all():raise ValueError("invalid foreground")
    original.update(mask_mode=mode,edge_foreground=bool((fg[[0,-1],:]>=.5).any() or (fg[:,[0,-1]]>=.5).any()),foreground_fraction=float((fg>=.5).mean()))
    luminance=1-rgb@np.array([.2126,.7152,.0722])
    return np.pad(fg,2),np.pad(luminance,2),rgb,original

def hash_matrix(a):
    return hashlib.sha256(np.ascontiguousarray(a,dtype="<f8").tobytes()).hexdigest()

def normal(d):
    v=d[np.triu_indices(len(d),1)]
    med=np.median(v)
    if not np.isfinite(d).all() or np.any(d<0) or not med>1e-12:raise ValueError("matrix normalization")
    return d/med

def design_groups(b):
    groups=defaultdict(set)
    readers=defaultdict(set)
    duplicate_readers=set()
    duplicate_keys=0
    rr=csv.reader(io.StringIO(b.decode("utf-8-sig")))
    if next(rr)!=MANIFEST["trial"]["header"]:raise ValueError("schema")
    rows=0
    for r in rr:
        if not r:continue
        if len(r)!=5:raise ValueError("row width")
        uid,t,i=r[:3];t=int(t);i=int(i)
        if not uid or not 1<=t<=6 or not 1<=i<=30:raise ValueError("design domain")
        if i in groups[(uid,t)]:
            duplicate_readers.add(uid);duplicate_keys+=1
        groups[(uid,t)].add(i);readers[uid].add(t);rows+=1
    # No attempt to select one of several submissions. Keep complete unique readers only.
    eligible={u for u,ts in readers.items() if u not in duplicate_readers and ts==set(range(1,7)) and all(len(groups[(u,t)])==16 for t in ts)}
    kept={k:ids for k,ids in groups.items() if k[0] in eligible}
    return groups,readers,kept,duplicate_readers,duplicate_keys,rows

def design(b):
    groups,readers,kept,duplicates,duplicate_keys,rows=design_groups(b)
    pair_counts=Counter()
    for ids in kept.values():
        v=sorted(ids)
        for n,i in enumerate(v):
            for j in v[n+1:]:pair_counts[i,j]+=1
    if not kept:raise ValueError("no unambiguous complete readers")
    return {"rows":rows,"readers":len(readers),"trials":len(groups),"items_per_trial":dict(Counter(map(len,groups.values()))),"trials_per_reader":dict(Counter(map(len,readers.values()))),"duplicate_reader_count":len(duplicates),"duplicate_key_extra_rows":duplicate_keys,"incomplete_nonduplicate_readers":len(readers)-len(duplicates)-len({u for u,t in kept}),"eligible_readers":len({u for u,t in kept}),"eligible_trials":len(kept),"eligible_item_rows":sum(map(len,kept.values())),"pair_count":len(pair_counts),"pair_opportunities":sum(pair_counts.values()),"minimum_pair_opportunities":min(pair_counts.values()),"maximum_pair_opportunities":max(pair_counts.values())}

def main(path):
    masks={};luma={};colors=[];assets=[]
    with ThreadPoolExecutor(max_workers=5) as pool:
        raw=list(pool.map(fetch,MANIFEST["stimuli"]))
    for e,b in zip(MANIFEST["stimuli"],raw):
        key=f"{e['id']:02d}"
        fg,l,rgb,meta=raster(b)
        masks[key]=fg;luma[key]=l;colors.append(rgb.ravel())
        assets.append(dict(e,sha256=hashlib.sha256(b).hexdigest(),**meta))
    labels,d=matrix(masks)
    mats={k:normal(v) for k,v in zip(("spatial","local","amount"),d)}
    mats["optical_mask"]=optical_distances(masks,labels=labels)
    mats["optical_luma"]=optical_distances(luma,labels=labels)
    mats["rgb"]=normal(cdist(np.array(colors),np.array(colors)))
    mats["pixel_mask"]=normal(cdist(np.stack([masks[k].ravel() for k in labels]),np.stack([masks[k].ravel() for k in labels])))
    out={"status":"FROZEN_SOURCE_GEOMETRY_AND_DESIGN_ONLY","human_outcome_values_read":False,"protected_outcomes_read":False,"independent_qualified":False,"source":MANIFEST,"assets":assets,"labels":labels,"design":design(fetch(MANIFEST["trial"])),"matrices":{k:{"sha256":hash_matrix(v),"values":v.tolist()} for k,v in mats.items()}}
    Path(path).write_text(json.dumps(out,indent=2,allow_nan=False)+"\n")

if __name__=="__main__":main(sys.argv[1])
