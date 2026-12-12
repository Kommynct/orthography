"""Verified HOBJ image-only and prequential design prescore; no response access."""
import hashlib
import io
import itertools
import json
import re
import subprocess
import sys
import tarfile
import tempfile
from collections import Counter
from pathlib import Path,PurePosixPath

import numpy as np
import torch
from PIL import Image
from aligned_prescore import sources,load_model,embed
from learning_design import read_pinned

ROOT=Path(__file__).parent
DESIGN=ROOT/"results/hobj-design/hobj-design-20261212-01"
DESIGN_BLOB="3384210ef5a1bedda8359885dea09d60a59d66f5"
MANIFEST_HASH="1a013ee484631df2463855ffb9f631503d8f886a6e20c48b1e7da573abe12ae0"
DESIGN_HASH="85bd87189c01f8d6bc2eabe0afd1f70704d952d4038789891977747457255a40"
IMAGE_ARCHIVE_ID="69c5ee3e91d336981f1fe424"
IMAGE_ARCHIVE_SIZE=486221457
IMAGE_ARCHIVE_SHA="cb8a8ddf92e109701718c57dcab90c3908568c1ec7f0ed3d33ca42c860eb7e6a"
ONESHOT_MANIFEST="69c5ebc1eb5e5146a1253dd0"
HISTORY_FIELDS=("trial","prior_same_count","prior_other_count","both_categories_seen")
VISUAL_FIELDS=("oracle_margin","support_mean_margin","all_prior_mean_margin","support_nearest_margin","all_prior_nearest_margin")
def require(ok,message):
    if not ok:raise ValueError(message)
def sha(b):return hashlib.sha256(b).hexdigest()
def file_sha(p):
    with p.open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()
def array_sha(a):return sha(np.ascontiguousarray(a).tobytes())

def inputs(folder=DESIGN):
    d=read_pinned(folder/"source.json",DESIGN_BLOB)
    require(d["status"]=="SOURCE_DESIGN_ONLY" and not d["human_outcome_values_read"] and not d["protected_outcomes_read"],"design status")
    require(d["images"]["manifest_rows"]==17106 and d["images"]["oneshot_base_linkage"]=={"transformed":3840,"exact_original_link":3840,"original":64},"image source")
    path=folder/"images.json"
    require(file_sha(path)==MANIFEST_HASH==d["images"]["manifest_sha256"],"image manifest hash")
    assets=json.loads(path.read_text())
    require(len(assets)==17106 and len({a["image_id"] for a in assets})==len(assets),"manifest size")
    p=folder/"design.npz"
    require(file_sha(p)==DESIGN_HASH==d["design"]["sha256"],"design hash")
    with np.load(p,allow_pickle=False) as z:
        require(set(z.files)=={"oneshot","highvar"},"design keys")
        for k,v in d["design"]["arrays"].items():
            a=z[k]
            require(list(a.shape)==v["shape"] and a.dtype.str==v["dtype"] and array_sha(a)==v["sha256"],"design array")
        records=z["oneshot"]
    require(records.shape==(50940,6) and len(np.unique(records[:,0]))==50940 and np.all(records>=0),"record locators")
    require(np.array_equal(np.sort(records[:,0]),np.arange(len(records))) and np.all(records[:,4]<len(assets)),"row and asset bounds")
    chosen=np.asarray([i for i,a in enumerate(assets) if a["manifest_id"]==ONESHOT_MANIFEST],np.int32)
    require(len(chosen)==3904 and np.isin(records[:,4],chosen).all(),"one-shot image membership")
    pairs=[tuple(x["categories"]) for x in d["oneshot"]["category_pair_counts"]]
    require(len(pairs)==32 and len({c for p in pairs for c in p})==64 and all(len(p)==2 for p in pairs),"disjoint object pairs")
    require(sum(x["sessions"] for x in d["oneshot"]["category_pair_counts"])==2547,"session inventory")
    return d,assets,records,chosen,pairs

def download_archive(path):
    subprocess.run(["curl","--fail","--silent","--show-error","--location","--proto","=https","--proto-redir","=https",
                    "--max-time","480","--max-filesize",str(IMAGE_ARCHIVE_SIZE),"--output",str(path),
                    f"https://osf.io/download/{IMAGE_ARCHIVE_ID}/"],check=True,capture_output=True)
    require(path.stat().st_size==IMAGE_ARCHIVE_SIZE and file_sha(path)==IMAGE_ARCHIVE_SHA,"original image archive SHA256")

def safe_member(name):
    p=PurePosixPath(name)
    require(not p.is_absolute() and ".." not in p.parts and "\\" not in name,"unsafe tar member")
    return p.as_posix()

def read_archive(path,assets,chosen):
    bypath={}
    for i,a in enumerate(assets):
        key=safe_member(a["relpath"])
        require(key not in bypath and re.fullmatch(r"[0-9a-f]{64}",a["sha256"]),"manifest path/hash")
        bypath[key]=i
    local={int(v):i for i,v in enumerate(chosen)}
    images=np.empty((len(chosen),224,224,3),np.uint8)
    selected=[None]*len(chosen)
    seen=set();total=0;entries=0
    with tarfile.open(path,"r|gz") as z:
        for member in z:
            entries+=1;total+=member.size
            require(entries<=40000 and total<=2_000_000_000 and 0<=member.size<=5_000_000,"archive bounds")
            key=safe_member(member.name)
            if member.isdir():continue
            require(member.isfile() and key in bypath and key not in seen,"unexpected, repeated or nonregular image member")
            seen.add(key)
            i=bypath[key]
            raw=z.extractfile(member).read()
            require(len(raw)==member.size and sha(raw)==assets[i]["sha256"],"image member SHA256")
            if i not in local:continue
            j=local[i]
            with Image.open(io.BytesIO(raw)) as im:
                require(im.width*im.height<=4_000_000,"image pixel bounds")
                rgb=im.convert("RGB")
                a=np.asarray(rgb.resize((224,224),Image.Resampling.BICUBIC),dtype=np.uint8)
                images[j]=a
                selected[j]={"asset_index":i,"native_size":list(rgb.size),
                             "source_rgb_sha256":sha(rgb.tobytes()),"resized_rgb_sha256":sha(a.tobytes())}
    require(len(seen)==len(assets) and all(x is not None for x in selected),"complete asset coverage")
    return images,selected,{"verified_members":len(seen),"archive_entries":entries,"uncompressed_bytes":total}

def optical(images):
    parts=[]
    for im in images:
        gray=Image.fromarray(im).convert("L")
        bands=[]
        for n in (16,32,64):
            a=np.asarray(gray.resize((n,n),Image.Resampling.LANCZOS),np.float32).ravel()
            a-=a.mean()
            norm=np.linalg.norm(a)
            bands.append(a/norm if norm>1e-12 else np.zeros_like(a))
        parts.append(np.concatenate(bands)/np.sqrt(3.0))
    a=np.asarray(parts,np.float32)
    require(np.isfinite(a).all() and np.all(np.linalg.norm(a,axis=1)<=1.00001),"optical feature bounds")
    return a

def geometry(records,chosen,assets,pairs):
    local={int(v):i for i,v in enumerate(chosen)}
    cats={a["category"]:[] for a in (assets[i] for i in chosen)}
    support={}
    for i in chosen:
        a=assets[i];c=a["category"];j=local[int(i)]
        cats[c].append(j)
        if a["transformation"]=="original":
            require(c not in support,"duplicate original support")
            support[c]=j
    require(set(cats)==set(support)=={c for p in pairs for c in p} and all(len(v)==61 for v in cats.values()),"exact support families")
    pair_ix={c:i for i,p in enumerate(pairs) for c in p}
    pair_members=np.array([cats[a]+cats[b] for a,b in pairs],np.int32)
    pair_pos=np.full(len(chosen),-1,np.int32)
    pair_num=np.full(len(chosen),-1,np.int32)
    for i,row in enumerate(pair_members):
        pair_num[row]=i
        pair_pos[row]=np.arange(len(row))
    require(np.all(pair_num>=0) and np.all(pair_pos>=0),"pair coverage")
    supports=np.array([[pair_pos[support[a]],pair_pos[support[b]]] for a,b in pairs],np.int32)
    order=np.lexsort((records[:,3],records[:,2]))
    ordered=records[order]
    require(len(ordered)%20==0,"session count")
    blocks=ordered.reshape(-1,20,6)
    require(len(blocks)==2547 and np.all(blocks[:,:,2]==blocks[:,:1,2]) and np.all(blocks[:,:,1]==blocks[:,:1,1]),"session identity")
    require(np.array_equal(blocks[:,:,3],np.tile(np.arange(20),(len(blocks),1))),"trial order")
    require(len(np.unique(blocks[:,0,2]))==len(blocks),"session duplication")
    require(np.array_equal(blocks[:,:,5],np.tile([2]*9+[3,4,4,4,4,3,4,4,4,4,3],(len(blocks),1))),"phase order")
    local_index=np.array([local[int(i)] for i in ordered[:,4]],np.int32).reshape(-1,20)
    pnum=pair_num[local_index]
    pos=pair_pos[local_index]
    require(np.all(pnum==pnum[:,:1]),"session crosses pair")
    category=(pos>=61).astype(np.int8)
    original_mask=np.isin(blocks[:,:,5],[2,3])
    expected=np.where(category==0,supports[pnum,0],supports[pnum,1])
    require(np.array_equal(original_mask,pos==expected),"support/test phase source")
    # Pair split depends only on sorted pair identity hash; worker split only on certified numeric token.
    rank=sorted(range(len(pairs)),key=lambda i:(sha(b"hobj-pair-v1\0"+("\0".join(pairs[i])).encode()),i))
    pair_parity=np.empty(len(pairs),np.uint8)
    pair_parity[rank]=np.arange(len(pairs))%2
    worker=np.repeat(blocks[:,0,1],20)
    worker_parity=np.array([hashlib.sha256(f"hobj-worker-v1\0{i}".encode()).digest()[0]&1 for i in sorted(set(map(int,worker)))],np.uint8)
    worker_ids=np.asarray(sorted(set(map(int,worker))),np.int32)
    wp=worker_parity[np.searchsorted(worker_ids,worker)]
    pp=pair_parity[pnum.ravel()]
    held=np.zeros(len(ordered),np.int8);folds=[]
    for a,b in itertools.product(range(2),repeat=2):
        train=(wp!=a)&(pp!=b);test=(wp==a)&(pp==b);held+=test
        require(train.sum()>100 and test.sum()>100 and not set(worker[train])&set(worker[test]) and
                not set(pnum.ravel()[train])&set(pnum.ravel()[test]),"crossed fold")
        folds.append({"worker_parity":a,"pair_parity":b,"train":int(train.sum()),"test":int(test.sum()),
                      "train_workers":len(set(worker[train])),"test_workers":len(set(worker[test])),
                      "train_pairs":len(set(pnum.ravel()[train])),"test_pairs":len(set(pnum.ravel()[test]))})
    require(np.all(held==1),"held coverage")
    history=np.zeros((len(blocks),20,4),np.float32)
    for t in range(20):
        same=(category[:,:t]==category[:,t,None]).sum(axis=1)
        other=t-same
        history[:,t]=np.stack([np.full(len(blocks),t),same,other,(same>0)&(other>0)],axis=1)
    out={"records":ordered,"local_asset_indices":chosen,"pair_members":pair_members,"support_positions":supports,
         "trial_pair":pnum.ravel(),"trial_position":pos.ravel(),"trial_category":category.ravel(),
         "worker_parity":wp,"pair_parity":pp,"history":history.reshape(-1,4)}
    return out,folds

def visual_features(emb,g):
    members=g["pair_members"];supports=g["support_positions"]
    e=emb[members]
    gram=np.clip(e@e.transpose(0,2,1),-1,1).astype(np.float32)
    pos=g["trial_position"].reshape(-1,20);cat=g["trial_category"].reshape(-1,20)
    pair=g["trial_pair"].reshape(-1,20)
    phase=g["records"][:,5].reshape(-1,20)
    n=len(pos);out=np.zeros((n,20,len(VISUAL_FIELDS)),np.float32)
    for t in range(20):
        p=pair[:,t];x=pos[:,t];c=cat[:,t]
        s=supports[p,c];r=supports[p,1-c]
        out[:,t,0]=gram[p,x,s]-gram[p,x,r]
        if t==0:continue
        sim=gram[p[:,None],x[:,None],pos[:,:t]]
        same=cat[:,:t]==c[:,None]
        other=~same
        for support_only,mc,nc in ((True,1,3),(False,2,4)):
            allowed=np.isin(phase[:,:t],[2,3]) if support_only else np.ones_like(same)
            a=same&allowed;b=other&allowed
            na=a.sum(axis=1);nb=b.sum(axis=1);ok=(na>0)&(nb>0)
            # Two-class label knowledge is idealized; zero margin before both represented.
            ma=np.divide((sim*a).sum(axis=1),na,out=np.zeros(n,np.float32),where=na>0)
            mb=np.divide((sim*b).sum(axis=1),nb,out=np.zeros(n,np.float32),where=nb>0)
            out[:,t,mc]=np.where(ok,ma-mb,0)
            max_a=np.max(np.where(a,sim,-2),axis=1);max_b=np.max(np.where(b,sim,-2),axis=1)
            out[:,t,nc]=np.where(ok,max_a-max_b,0)
    require(np.isfinite(out).all() and np.max(np.abs(out))<=2.00001,"visual margin bounds")
    require(np.all(out[:,0,1:]==0),"no future history")
    return {"embeddings":emb,"pair_cosines":gram,"trial_visual":out.reshape(-1,len(VISUAL_FIELDS))}

def archive(dest,name,arrays):
    path=dest.parent/(name+".npz")
    np.savez_compressed(path,**arrays)
    return {"file":path.name,"sha256":file_sha(path),
            "arrays":{k:{"shape":list(a.shape),"dtype":a.dtype.str,"sha256":array_sha(a)} for k,a in arrays.items()}}

def main(dest):
    dest=Path(dest)
    report={"status":"PRE_INFERENCE","human_outcome_values_read":False,"protected_outcomes_read":False,
            "independent_qualified":False,"design_blob":DESIGN_BLOB,"design_sha256":DESIGN_HASH,
            "source_archive":{"id":IMAGE_ARCHIVE_ID,"size":IMAGE_ARCHIVE_SIZE,"sha256":IMAGE_ARCHIVE_SHA},
            "history_fields":list(HISTORY_FIELDS),"visual_fields":list(VISUAL_FIELDS),"stages":{}}
    def save():dest.write_text(json.dumps(report,indent=2,allow_nan=False)+"\n")
    try:
        torch.set_num_threads(4);torch.set_num_interop_threads(1)
        require(torch.__version__=="2.8.0+cpu","CPU torch version")
        d,assets,records,chosen,pairs=inputs()
        g,folds=geometry(records,chosen,assets,pairs)
        report.update(folds=folds,pairs=[list(p) for p in pairs],one_shot_trials=len(records),image_count=len(chosen))
        report["stages"]["design"]=archive(dest,"design",g);save()
        with tempfile.TemporaryDirectory() as t:
            root=Path(t);path=root/"images.tar.gz"
            download_archive(path)
            images,selected,stats=read_archive(path,assets,chosen)
            report["asset_verification"]=stats
            report["selected_assets"]=selected
            path.unlink();save()
            report["stages"]["optical"]=archive(dest,"optical",visual_features(optical(images),g));save()
            source,_=sources()
            model,_=load_model(root,source)
            # Matched unaligned backbone, identical preprocessing to prior frozen work.
            # Preserve completed neural embedding chunks without changing the model.
            chunks=[]
            for start in range(0,len(images),256):
                chunks.append(embed(model,images[start:start+256]))
                report["neural_progress"]={"embedded":sum(len(x) for x in chunks),
                                            **archive(dest,"partial-dinov2",{"embeddings":np.concatenate(chunks)})}
                save()
            e=np.concatenate(chunks)
            require(e.shape==(3904,768),"DINOv2 embedding shape")
            report["stages"]["dinov2"]=archive(dest,"dinov2",visual_features(e,g))
            (dest.parent/"partial-dinov2.npz").unlink()
            report.pop("neural_progress",None)
            report["status"]="FROZEN_IMAGE_AND_HISTORY_ONLY"
    except Exception as e:
        report.update(status="FAILED_BEFORE_RESPONSE_ACCESS",exception=type(e).__name__,error=str(e)[:160])
    save()
if __name__=="__main__":main(sys.argv[1])
