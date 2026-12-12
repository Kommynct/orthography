"""Outcome-blind CPU inference: matched DINOv2 backbone and verified LoRA."""
import hashlib
import io
import json
import re
import sys
import tarfile
import tempfile
import zipfile
from collections import defaultdict
from pathlib import Path

import numpy as np
import torch
from torch.nn import functional as F
from scipy.ndimage import gaussian_filter
from PIL import Image
from safetensors.torch import load_file
from dinov2.hub.backbones import dinov2_vitb14
from aligned_source import ROOT,M,download,git_blob,safe_path
from aligned_mapping import key

SOURCE=ROOT/"results/aligned-source/aligned-source-20261212-01/source.json"
MAPPING=ROOT/"results/aligned-mapping/aligned-mapping-20261212-02/source.json"
SOURCE_BLOB="04220b43f278aeb0e51145940b1cb7118a93ddad"
MAPPING_BLOB="58105b5cdfb2f15a68232f7966a649d2c6f585d8"
LOCK=ROOT/"results/aligned-mapping/aligned-mapping-20261212-02/runtime.lock"
LOCK_BLOB="b805ae063b669e458f9a77a158168dc0e0e47325"
FAMILIES={"edge":"shape","silhouette":"shape","sketch":"sketch"}
DOMAINS=("edge","silhouette","sketch")

def require(ok,msg):
    if not ok:raise ValueError(msg)

def verified_json(path,blob):
    raw=path.read_bytes()
    require(git_blob(raw)==blob,"source blob")
    return json.loads(raw)

def sources():
    s=verified_json(SOURCE,SOURCE_BLOB);m=verified_json(MAPPING,MAPPING_BLOB)
    require(git_blob(LOCK.read_bytes())==LOCK_BLOB,"runtime lock")
    require(not s["human_outcome_values_read"] and not m["human_outcome_values_read"] and not s["protected_outcomes_read"] and not m["protected_outcomes_read"],"source status")
    require(m["source_blob"]==SOURCE_BLOB,"source linkage")
    for d,n in (("edge",1600),("silhouette",1600),("sketch",5600)):
        groups=m["domains"][d]["groups"]
        require(m["domains"][d]["matched"]==n and all(x["matched"]==x["opportunities"] and x["mismatched_category"]==0 and not x["unresolved_token_examples"] for x in groups),"design join")
    return s,m

def sha_array(a):
    return hashlib.sha256(np.ascontiguousarray(a,dtype="<f4").tobytes()).hexdigest()

def unit(a):
    a=np.asarray(a,dtype=np.float32)
    n=np.linalg.norm(a,axis=-1,keepdims=True)
    require(np.isfinite(a).all() and np.all(n>1e-12),"degenerate feature")
    return a/n

def load_images(root,s):
    all_rows=[];images=[]
    for d in DOMAINS:
        meta=M["domains"][d];source=s["domains"][d]
        path=root/(d+".tar.gz")
        require(download(meta["url"],path,meta["size"])==source["archive_sha256"],"archive hash")
        bymember={x["member"]:x for x in source["assets"]}
        with tarfile.open(path,"r:gz") as z:
            available={m.name:m for m in z.getmembers() if m.isfile()}
            for name,a in sorted(bymember.items()):
                safe_path(name)
                raw=z.extractfile(available[name]).read()
                require(hashlib.sha256(raw).hexdigest()==a["sha256"],"image hash")
                with Image.open(io.BytesIO(raw)) as im:
                    im=im.convert("RGB")
                    require(im.size==(224,224) and hashlib.sha256(im.tobytes()).hexdigest()==a["pixel_sha256"],"native pixels")
                    rgb=np.asarray(im,dtype=np.uint8).copy()
                images.append(rgb)
                all_rows.append({"domain":d,"family":FAMILIES[d],"key":key(a["name"]),
                                 "category":a["category"],"image_sha256":a["sha256"],"member":name})
    require(len(images)==1120,"image count")
    return all_rows,np.stack(images)

def load_model(root,s):
    path=root/"checkpoint.zip";c=M["checkpoint"];v=s["checkpoint"]
    require(download(c["url"],path,c["size"])==v["archive_sha256"],"checkpoint hash")
    paths={}
    with zipfile.ZipFile(path) as z:
        for e in v["members"]:
            q=safe_path(e["member"]);dest=root/q.name
            require(q.name not in paths,"checkpoint member basename")
            info=z.getinfo(e["member"])
            require(info.file_size==e["size"],"checkpoint member size")
            with z.open(info) as f,dest.open("wb") as o:
                while b:=f.read(1024*1024):o.write(b)
            with dest.open("rb") as f:require(hashlib.file_digest(f,"sha256").hexdigest()==e["sha256"],"checkpoint member hash")
            paths[q.name]=dest
    cfg=json.loads(paths["adapter_config.json"].read_text())
    expect={"r":16,"lora_alpha":16,"lora_dropout":0,"bias":"none","peft_type":"LORA",
            "use_rslora":False,"use_dora":False,"rank_pattern":{},"alpha_pattern":{},"fan_in_fan_out":False}
    require(all(cfg.get(k)==v for k,v in expect.items()) and set(cfg["target_modules"])=={"qkv"},"adapter config")
    base=torch.load(paths["dinov2_vitb14_pretrain.pth"],map_location="cpu",weights_only=True)
    require(isinstance(base,dict) and all(isinstance(t,torch.Tensor) for t in base.values()),"base tensor dict")
    model=dinov2_vitb14(pretrained=False)
    model.load_state_dict(base,strict=True)
    del base
    model.eval().requires_grad_(False)
    require(len(model.blocks)==12 and model.embed_dim==768,"backbone architecture")
    adapter=load_file(paths["adapter_model.safetensors"],device="cpu")
    return model,adapter

def adapter_pairs(adapter):
    groups={}
    for name,t in adapter.items():
        m=re.fullmatch(r"base_model\.model\.extractor_list\.0\.model\.blocks\.(\d+)\.attn\.qkv\.lora_([AB])\.weight",name)
        require(m is not None,"unexpected adapter tensor key")
        block=int(m[1]);part=m[2]
        require(0<=block<12 and (block,part) not in groups,"adapter key")
        require(tuple(t.shape)==((16,768) if part=="A" else (2304,16)) and torch.isfinite(t).all(),"adapter tensor shape")
        groups[block,part]=t
    require(set(groups)=={(i,k) for i in range(12) for k in "AB"},"adapter coverage")
    return [(groups[i,"A"],groups[i,"B"]) for i in range(12)]

def merge(model,adapter):
    pairs=adapter_pairs(adapter)
    checks=[]
    with torch.no_grad():
        x=torch.linspace(-1,1,768).reshape(1,768)
        for i,(a,b) in enumerate(pairs):
            layer=model.blocks[i].attn.qkv
            require(tuple(layer.weight.shape)==(2304,768),"qkv weight")
            a=a.to(layer.weight.dtype);b=b.to(layer.weight.dtype)
            expected=F.linear(x,layer.weight,layer.bias)+F.linear(F.linear(x,a),b)
            delta=b@a
            require(torch.isfinite(delta).all() and torch.count_nonzero(delta)>0,"adapter delta")
            layer.weight.add_(delta)
            actual=F.linear(x,layer.weight,layer.bias)
            require(torch.allclose(expected,actual,rtol=1e-4,atol=2e-5),"merge equivalence")
            checks.append({"block":i,"delta_norm":float(torch.linalg.vector_norm(delta)),
                           "max_equivalence_error":float((expected-actual).abs().max())})
    return checks

def embed(model,images):
    mean=torch.tensor([.485,.456,.406]).reshape(1,3,1,1)
    std=torch.tensor([.229,.224,.225]).reshape(1,3,1,1)
    out=[]
    with torch.inference_mode():
        for start in range(0,len(images),16):
            x=torch.from_numpy(images[start:start+16]).permute(0,3,1,2).float()/255
            x=(x-mean)/std
            e=model.forward_features(x)["x_prenorm"][:,0]
            e=e-e.mean(dim=1,keepdim=True)
            e=F.normalize(e,dim=1)
            out.append(e.cpu().numpy().copy())
    v=np.concatenate(out)
    require(v.shape==(len(images),768) and np.isfinite(v).all() and np.allclose(np.linalg.norm(v,axis=1),1,atol=1e-5),"embedding")
    return v

def optical(images):
    out=[];zero=[]
    for i,rgb in enumerate(images):
        a=np.asarray(Image.fromarray(rgb).convert("L").resize((96,96),Image.Resampling.LANCZOS),dtype=np.float32)/255
        bg=np.median(a[[0,0,-1,-1],[0,-1,0,-1]])
        a=np.abs(a-bg)
        bands=[gaussian_filter(a,s).ravel() for s in (.85,1.8,3.2)]
        norms=[float(np.linalg.norm(b)) for b in bands]
        require(np.isfinite(norms).all(),"nonfinite optical feature")
        if all(n<=1e-12 for n in norms):
            require(np.max(a)<=1e-12,"unexpected zero optical bands")
            # Zero luminance contrast provides no category evidence.
            out.append(np.zeros(3*a.size,dtype=np.float32))
            zero.append({"index":i,"corner_luminance":float(bg),
                         "rgb_min":rgb.reshape(-1,3).min(axis=0).tolist(),
                         "rgb_max":rgb.reshape(-1,3).max(axis=0).tolist()})
        else:
            require(all(n>1e-12 for n in norms),"partially degenerate optical bands")
            out.append(np.concatenate([unit(b) for b in bands])/np.sqrt(3))
    return np.stack(out).astype(np.float32),zero

def prototypes(rows):
    groups=defaultdict(set)
    for r in rows:groups[r["family"],r["category"]].add(r["key"])
    require(set(groups)=={(f,c) for f in ("shape","sketch") for c in M["categories"]},"prototype category coverage")
    chosen={k:set(sorted(v)[::2]) for k,v in groups.items()}
    for (family,category),v in groups.items():
        require(len(v)==(10 if family=="shape" else 50),"source class inventory")
        if family=="shape":
            for d in ("edge","silhouette"):
                require({r["key"] for r in rows if r["domain"]==d and r["category"]==category}==v,"paired base ancestry")
    return np.array([r["key"] in chosen[r["family"],r["category"]] for r in rows],dtype=bool)

def distances(features,rows,proto,family):
    centers=[]
    for c in M["categories"]:
        ix=np.array([r["family"]==family and r["category"]==c for r in rows])&proto
        require(ix.any(),"prototype coverage")
        centers.append(features[ix].mean(axis=0))
    centers=unit(np.stack(centers))
    return np.maximum(0,1-features@centers.T).astype(np.float32)

def main(dest):
    dest=Path(dest)
    report={"status":"PRE_INFERENCE","source_blob":SOURCE_BLOB,"mapping_blob":MAPPING_BLOB,"runtime_lock_blob":LOCK_BLOB,
            "human_outcome_values_read":False,"protected_outcomes_read":False,"independent_qualified":False}
    try:
        torch.set_num_threads(4);torch.set_num_interop_threads(1)
        require(torch.__version__=="2.8.0+cpu","CPU torch version")
        s,m=sources()
        with tempfile.TemporaryDirectory() as t:
            root=Path(t)
            rows,images=load_images(root,s)
            proto=prototypes(rows)
            # Fail before expensive inference if source/optical prototypes are invalid.
            opt,zero=optical(images)
            report.update(rows=rows,categories=M["categories"],prototype_count=int(proto.sum()),
                          optical_zero_contrast=[{**r,**rows[r["index"]]} for r in zero],
                          features={"optical":{"shape":list(opt.shape),"sha256":sha_array(opt)}},
                          distance_matrices={})
            values={"prototype_mask":proto}
            def record_distances(name,f):
                for family in ("shape","sketch"):
                    k=name+"_from_"+family
                    d=distances(f,rows,proto,family);values[k]=d
                    held=np.array([r["family"]!=family for r in rows])
                    target=np.array([M["categories"].index(r["category"]) for r in rows])
                    report["distance_matrices"][k]={"shape":list(d.shape),"sha256":sha_array(d),
                        "source_label_only_held_accuracy":float(np.mean(np.argmin(d[held],axis=1)==target[held])),
                        "nearest_tied_rows":int(np.sum(np.sum(d==d.min(axis=1,keepdims=True),axis=1)>1))}
            record_distances("optical",opt)
            del opt,zero
            partial=dest.parent/"partial-prescore.npz"
            def checkpoint():
                np.savez_compressed(partial,**values)
                report["partial_prescore_sha256"]=hashlib.sha256(partial.read_bytes()).hexdigest()
            checkpoint()
            model,adapter=load_model(root,s)
            # Exact same image preprocessing/backbone before and after alignment.
            base=embed(model,images)
            values["dinov2_embeddings"]=base
            report["features"]["dinov2"]={"shape":list(base.shape),"sha256":sha_array(base)}
            checkpoint()
            record_distances("dinov2",base)
            checkpoint()
            report["merge_checks"]=merge(model,adapter)
            aligned=embed(model,images)
            require(np.mean(1-np.sum(base*aligned,axis=1))>1e-6,"alignment has no effect")
            values["dreamsim_embeddings"]=aligned
            report["features"]["dreamsim"]={"shape":list(aligned.shape),"sha256":sha_array(aligned)}
            report["mean_paired_embedding_cosine_distance"]=float(np.mean(1-np.sum(base*aligned,axis=1)))
            checkpoint()
            record_distances("dreamsim",aligned)
            checkpoint()
            out=dest.parent/"prescore.npz"
            np.savez_compressed(out,**values)
            partial.unlink()
            report.pop("partial_prescore_sha256")
            report.update(status="FROZEN_IMAGE_ONLY",categories=M["categories"],rows=rows,
                          prototype_count=int(proto.sum()),prescore_sha256=hashlib.sha256(out.read_bytes()).hexdigest(),
                          sketch_design_note="800 recorded rows per reader, 793 distinct images; retain all recorded trials, no imputation")
    except Exception as e:
        report.update(status="FAILED_BEFORE_RESPONSE_ACCESS",exception=type(e).__name__,error=str(e)[:200])
    dest.write_text(json.dumps(report,indent=2,allow_nan=False)+"\n")
if __name__=="__main__":main(sys.argv[1])
