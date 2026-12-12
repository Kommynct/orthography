"""Frozen image-only Mooney/gray pair compatibility; no behavior payload access."""
import concurrent.futures
import hashlib
import io
import json
import re
import sys
import tempfile
from pathlib import Path
from urllib.parse import quote

import numpy as np
import torch
from PIL import Image
from aligned_prescore import sources,load_model,merge,require
from aligned_source import download,git_blob
from recognition_sources import get

ROOT=Path(__file__).parent
DESIGN=ROOT/"results/hobj-source/hobj-source-20261212-01/design.json"
DESIGN_BLOB="f3976050a1b44118120869616b42a1dfebd67de5"
COMMIT="6ba507b76983f691de3070cd5e1d5dd39736b35d"
TREE="89c1b5ea946e4e19e85eae9efce3d4b255e4c4e8"
REPO="wobc/things-mooney"
N=512
SIDE=16
PATCH=14
SIZE=SIDE*PATCH
CONDITIONS=("gray","mooney")
CHANNELS=("optical","dinov2","dreamsim")

def sha(raw):
    return hashlib.sha256(raw).hexdigest()

def select_assets(tree,n=N):
    require(tree["sha"]==TREE and not tree["truncated"],"source tree")
    assets={}
    for a in tree["tree"]:
        m=re.fullmatch(r"stim/(gray|mooney)/([^/]+)_\1\.jpg",a["path"])
        if a["type"]!="blob" or m is None:continue
        kind,key=m.groups()
        require((key,kind) not in assets and re.fullmatch(r"[0-9a-f]{40}",a["sha"]) and
                isinstance(a["size"],int) and 0<a["size"]<=2_000_000,"asset metadata")
        assets[key,kind]={"path":a["path"],"git_blob":a["sha"],"size":a["size"]}
    gray={key for key,kind in assets if kind=="gray"}
    mooney={key for key,kind in assets if kind=="mooney"}
    require(len(gray)==1854 and gray==mooney,"source inventory")
    chosen=sorted(gray,key=lambda k:(sha(b"mooney-local-v1\0"+k.encode("utf-8")),k))[:n]
    require(len(chosen)==n,"sample size")
    rows=[{"concept":k,"kind":kind,**assets[k,kind]} for k in chosen for kind in CONDITIONS]
    require(sum(x["size"] for x in rows)<=250_000_000,"selected byte bound")
    return rows

def acquire(root,rows):
    def one(pair):
        i,r=pair
        p=root/f"image-{i}.jpg"
        url=f"https://raw.githubusercontent.com/{REPO}/{COMMIT}/"+quote(r["path"],safe="/")
        digest=download(url,p,r["size"])
        raw=p.read_bytes()
        require(sha(raw)==digest and git_blob(raw)==r["git_blob"],"asset bytes")
        with Image.open(io.BytesIO(raw)) as im:
            require(im.format=="JPEG" and im.width*im.height<=20_000_000,"image format/size")
            rgb=im.convert("RGB")
            out=np.asarray(rgb.resize((SIZE,SIZE),Image.Resampling.BICUBIC),dtype=np.uint8).copy()
            meta={**r,"sha256":digest,"native_size":list(rgb.size),"native_rgb_sha256":sha(rgb.tobytes()),
                  "resized_rgb_sha256":sha(out.tobytes())}
        p.unlink()
        return meta,out
    with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:
        items=list(pool.map(one,enumerate(rows)))
    return [x[0] for x in items],np.stack([x[1] for x in items])

def centered_unit(x,allow_zero=False):
    x=np.asarray(x,dtype=np.float32)
    x=x-x.mean(axis=-1,keepdims=True)
    n=np.linalg.norm(x,axis=-1,keepdims=True)
    require(np.isfinite(x).all() and np.isfinite(n).all(),"nonfinite feature")
    if not allow_zero:require(np.all(n>1e-12),"degenerate neural token")
    return np.divide(x,n,out=np.zeros_like(x),where=n>1e-12)

def correspondence(a,b,side=SIDE):
    """Normalized token arrays, one spatially registered pair; radius one Chebyshev."""
    require(a.shape==b.shape and a.ndim==2 and len(a)==side*side,"patch shape")
    cos=np.clip(a@b.T,-1,1)
    grid=np.stack(np.unravel_index(np.arange(side*side),(side,side)),axis=-1)
    allowed=np.max(np.abs(grid[:,None,:]-grid[None,:,:]),axis=-1)<=1
    c=np.where(allowed,cos,-np.inf)
    f=np.argmax(c,axis=1)
    r=np.argmax(c,axis=0)
    return (cos.diagonal().copy(),c[np.arange(len(a)),f].copy(),c[r,np.arange(len(b))].copy(),
            f.astype(np.int16),r.astype(np.int16))

def summarize(global_score,patch_a,patch_b):
    n=len(global_score)
    require(patch_a.shape==patch_b.shape and patch_a.shape[:2]==(n,SIDE*SIDE),"pair array shape")
    rows=[correspondence(a,b) for a,b in zip(patch_a,patch_b)]
    registered,forward,reverse,fi,ri=[np.stack(x) for x in zip(*rows)]
    values={"global_cosine":np.asarray(global_score,dtype=np.float32),
            "registered_cosine":registered,"local_forward":forward,"local_reverse":reverse,
            "local_forward_index":fi,"local_reverse_index":ri}
    values["registered_mean"]=registered.mean(axis=1)
    values["local_symmetric_mean"]=(forward.mean(axis=1)+reverse.mean(axis=1))/2
    require(all(np.isfinite(v).all() for v in values.values()),"nonfinite correspondence")
    require(np.all(values["local_symmetric_mean"]+1e-6>=values["registered_mean"]),"local lower bound")
    return values

def optical(images):
    a=np.stack([np.asarray(Image.fromarray(x).convert("L"),dtype=np.float32)/255 for x in images])
    global_vectors=centered_unit(a.reshape(len(a),-1),True)
    patch=centered_unit(a.reshape(len(a),SIDE,PATCH,SIDE,PATCH).transpose(0,1,3,2,4).reshape(len(a),SIDE*SIDE,PATCH*PATCH),True)
    global_cosine=np.sum(global_vectors[0::2]*global_vectors[1::2],axis=1)
    values=summarize(global_cosine,patch[0::2],patch[1::2])
    values["zero_global"]=np.linalg.norm(global_vectors,axis=1)==0
    values["zero_patch_count"]=(np.linalg.norm(patch,axis=-1)==0).sum(axis=1)
    return values

def neural(model,images):
    mean=torch.tensor([.485,.456,.406]).reshape(1,3,1,1)
    std=torch.tensor([.229,.224,.225]).reshape(1,3,1,1)
    require(model.num_register_tokens==0 and model.embed_dim==768,"backbone token layout")
    global_parts=[]
    parts=[]
    with torch.inference_mode():
        for i in range(0,len(images),16):
            x=torch.from_numpy(images[i:i+16]).permute(0,3,1,2).float()/255
            tokens=model.forward_features((x-mean)/std)["x_prenorm"]
            require(tuple(tokens.shape)==(len(x),1+SIDE*SIDE,768),"patch token count")
            cls=centered_unit(tokens[:,0].cpu().numpy())
            patch=centered_unit(tokens[:,1:].cpu().numpy())
            require(len(x)%2==0,"paired batch")
            values=summarize(np.sum(cls[0::2]*cls[1::2],axis=1),patch[0::2],patch[1::2])
            global_parts.append(cls.reshape(-1,2,768))
            parts.append(values)
    out={k:np.concatenate([p[k] for p in parts],axis=0) for k in parts[0]}
    out["global_embeddings"]=np.concatenate(global_parts)
    require(out["global_embeddings"].shape==(len(images)//2,2,768),"global archive shape")
    return out

def archive(dest,name,values):
    path=dest.parent/(name+".npz")
    np.savez_compressed(path,**values)
    return {"file":path.name,"sha256":sha(path.read_bytes()),
            "arrays":{k:{"shape":list(v.shape),"dtype":v.dtype.str,
                         "sha256":sha(np.ascontiguousarray(v).tobytes())} for k,v in values.items()}}

def main(dest):
    dest=Path(dest)
    report={"status":"PRE_INFERENCE","design_blob":DESIGN_BLOB,"asset_commit":COMMIT,"asset_tree":TREE,
            "human_outcome_values_read":False,"protected_outcomes_read":False,"independent_qualified":False,
            "selected_pairs":N,"selection":"sha256('mooney-local-v1\\0'+concept_utf8) ascending","stages":{}}
    def save():dest.write_text(json.dumps(report,indent=2,allow_nan=False)+"\n")
    try:
        raw=DESIGN.read_bytes()
        require(git_blob(raw)==DESIGN_BLOB,"design archive")
        design=json.loads(raw)
        require(not design["human_outcome_values_read"] and not design["protected_outcomes_read"] and
                design["mooney"]["all_files_projected"] and design["mooney"]["paired_concepts"]==1854,"design status")
        require(all(x["counts"]["link_matched"]==x["counts"]["recorded_rows"] for x in design["mooney"]["files"]),"design links")
        torch.set_num_threads(4);torch.set_num_interop_threads(1)
        require(torch.__version__=="2.8.0+cpu","CPU torch version")
        source,_=sources()
        tree=get(f"https://api.github.com/repos/{REPO}/git/trees/{TREE}?recursive=1")
        rows=select_assets(tree)
        with tempfile.TemporaryDirectory() as t:
            root=Path(t)
            rows,images=acquire(root,rows)
            report.update(rows=rows,asset_bytes_verified=True,
                          native_size_mismatches=sum(rows[i]["native_size"]!=rows[i+1]["native_size"] for i in range(0,len(rows),2)))
            save()
            report["stages"]["optical"]=archive(dest,"optical",optical(images))
            save()
            model,adapter=load_model(root,source)
            report["stages"]["dinov2"]=archive(dest,"dinov2",neural(model,images))
            save()
            report["merge_checks"]=merge(model,adapter)
            report["stages"]["dreamsim"]=archive(dest,"dreamsim",neural(model,images))
            report["status"]="FROZEN_IMAGE_ONLY"
    except Exception as e:
        report.update(status="FAILED_BEFORE_RESPONSE_ACCESS",exception=type(e).__name__,error=str(e)[:180])
    save()

if __name__=="__main__":main(sys.argv[1])
