"""Public, source-only acquisition. No protected outcomes or response-value statistics."""
from collections import Counter
import hashlib, io, json, re, subprocess, tempfile, zipfile
from pathlib import Path, PurePosixPath
import urllib.parse
import numpy as np
from PIL import Image
from scipy.io import whosmat
from rtnet_source_audit import download
from rtnet_geometry_audit import get_mnist, idx_images

ATT_COMMIT="24e91c2f1abd679013e851a139063a842d50c033"
ATT_REPO="Murchana/AttentionMNIST"
ATT={
 "Stimuli.zip":(4368524,"dc14193728a17274f88bffd8c3fe568f960bb89a"),
 "Data/mnist.json":(2327010,"fb0b56e93c20f3f62bda2cf43da370dc802726e9"),
 "Data/emnist_uppercase.json":(5939203,"83a50fd10edba8e0251db76407643191d07d6d31"),
 "Data/emnist_lowercase.json":(5788873,"6c3120d5edc1c7d480a08ec8663b44c70c31ed2c"),
}
HF="majapavlo/image-level-soft-label-digits"
HF_BASE="https://huggingface.co"
ROOT=Path(__file__).resolve().parent
INV=ROOT/"evidence/acquisition/COMPLEMENTARY_EVIDENCE_INVENTORY_20261211.json"
YEON_MODELS={"7apk3","z84xs","sdr43","dc7m3"}
YEON_RAW={"5e3d9bc1032a4d0173e711c4","a6wd2","5e3d9bc4f1369e019b8ad380","5e3d9bc5f1369e019d8ad206","9pvwu","5e3d9bc7f1369e019d8ad214","5e3d9bcdf1369e019d8ad226","bt7s5","5e3d9bcff1369e019b8ad3a0","976vc"}

def get(url,path,limit):
    if not url.startswith("https://"): raise ValueError("non-HTTPS source")
    subprocess.run(["curl","--fail","--silent","--show-error","--location","--proto","=https","--proto-redir","=https",
                    "--max-time","100","--max-filesize",str(limit),"--output",str(path),url],check=True)
    if path.stat().st_size>limit: raise ValueError("source bound exceeded")
    return path.read_bytes()

def gitsha(raw):
    return hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw,usedforsecurity=False).hexdigest()

def prov(raw):
    return {"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest(),"git_blob_sha1":gitsha(raw)}

def att_source(root):
    files={}; sources={}
    for name,(size,sha) in ATT.items():
        path=root/Path(name).name
        raw=get(f"https://raw.githubusercontent.com/{ATT_REPO}/{ATT_COMMIT}/{name}",path,size)
        if len(raw)!=size or gitsha(raw)!=sha: raise ValueError("AttentionMNIST Git blob mismatch")
        files[name]=path; sources[name]=prov(raw)
    train,train_source=get_mnist(root,"train-images-idx3-ubyte.gz")
    native=idx_images(train,60000)
    # Exact decoded byte matching only. No clean test data or approximate identity.
    trainhash={hashlib.sha256(row.tobytes()).digest() for row in native}
    image_index={}; geometry=Counter(); ext=Counter(); matches=Counter(); archive_n=Counter()
    with zipfile.ZipFile(files["Stimuli.zip"]) as z:
        members=[m for m in z.infolist() if not m.is_dir()]
        if len(members)>5000 or sum(m.file_size for m in members)>100000000: raise ValueError("ZIP bounds")
        for m in members:
            rel=PurePosixPath(m.filename)
            if rel.is_absolute() or ".." in rel.parts or "\\" in m.filename: raise ValueError("unsafe ZIP member")
            ext[rel.suffix.lower()]+=1
            if rel.suffix.lower() not in (".jpeg",".jpg",".png"): continue
            group=next((v for v in rel.parts[:-1] if v.upper() in ("MNIST","EMNIST_UPPERCASE","EMNIST_LOWERCASE")),None)
            if group is None: continue
            group=group.upper(); key=(group,rel.stem)
            if key in image_index: raise ValueError("duplicate stimulus")
            with Image.open(io.BytesIO(z.read(m))) as img:
                if img.width*img.height>2000000: raise ValueError("image bound")
                a=np.asarray(img.convert("L"),dtype=np.uint8)
                geometry[f"{group}:{img.width}x{img.height}:{img.mode}"]+=1
            image_index[key]=True; archive_n[group]+=1
            if group=="MNIST":
                exact=a.shape==(28,28) and hashlib.sha256(a.tobytes()).digest() in trainhash
                matches["exact_native_train_match" if exact else "unverified"]+=1
    out={"commit":ATT_COMMIT,"sources":sources,"mnist_train_source":train_source,"image_geometry":dict(geometry),
         "archive_extensions":dict(ext),"archive_images":dict(archive_n),"native_mnist_train_exact_matches":dict(matches),
         "clean_test_images_read":False,"outcome_values_interpreted":False,"datasets":{}}
    for group,file in (("MNIST","mnist"),("EMNIST_UPPERCASE","emnist_uppercase"),("EMNIST_LOWERCASE","emnist_lowercase")):
        rows=json.loads(files["Data/"+file+".json"].read_text(encoding="utf-8-sig"))
        if not isinstance(rows,list): raise ValueError("expected JSON sequence")
        rowkeys=Counter(); episodekeys=Counter(); labelschema=Counter(); response_types=Counter()
        durationschema=Counter(); coordtypes=Counter(); lengths=Counter(); stim_counts=Counter()
        cx=[]; cy=[]; missing=0
        for row in rows:
            if not isinstance(row,dict): raise ValueError("sequence schema")
            rowkeys["|".join(sorted(row))]+=1
            stim=row.get("Stimuli")
            if not isinstance(stim,str): raise ValueError("stimulus key")
            stim_counts[stim]+=1
            if (group,stim) not in image_index: missing+=1
            labelschema[type(row.get("Label")).__name__]+=1
            data=row.get("Data")
            if not isinstance(data,dict): raise ValueError("missing glimpse data")
            lengths[str(len(data))]+=1
            if set(data)!={f"Glimpse_{i}" for i in range(1,13)}: raise ValueError("unexpected episode keys")
            for key,e in data.items():
                if not isinstance(e,dict): raise ValueError("episode schema")
                episodekeys["|".join(sorted(e))]+=1
                response_types[type(e.get("Class")).__name__]+=1
                durationschema[type(e.get("Duration (seconds)")).__name__]+=1
                x,y=e.get("x-coordinate"),e.get("y-coordinate")
                coordtypes[f"{type(x).__name__}:{type(y).__name__}"]+=1
                if isinstance(x,(int,float)) and isinstance(y,(int,float)):
                    if not np.isfinite(x) or not np.isfinite(y): raise ValueError("coordinate nonfinite")
                    cx.append(float(x)); cy.append(float(y))
        out["datasets"][group]={"sequences":len(rows),"distinct_stimuli":len(stim_counts),
            "missing_stimulus_join_sequences":missing,"sequence_lengths":dict(lengths),
            "row_schema":dict(rowkeys),"episode_schema":dict(episodekeys),
            "label_types":dict(labelschema),"response_types_only":dict(response_types),
            "duration_types":dict(durationschema),"coordinate_types":dict(coordtypes),
            "coordinate_ranges":([min(cx),max(cx),min(cy),max(cy)] if cx else None),
            "reader_id_verified":False}
    out["fit_admitted"]=False
    return out

def soft_source(root):
    api=f"{HF_BASE}/api/datasets/{HF}"
    meta_raw=get(api,root/"hf_meta.json",2000000)
    meta=json.loads(meta_raw)
    rev=meta.get("sha")
    if not isinstance(rev,str) or not re.fullmatch(r"[0-9a-f]{40}",rev): raise ValueError("HF immutable revision unavailable")
    if meta.get("private") or meta.get("gated") not in (None,False): raise ValueError("HF source not unrestricted public")
    tree_raw=get(f"{api}/tree/{rev}?recursive=true&expand=true",root/"hf_tree.json",5000000)
    tree=json.loads(tree_raw)
    if not isinstance(tree,list) or len(tree)>500: raise ValueError("unexpected HF tree")
    result={"repository":HF,"revision":rev,"metadata_sha256":prov(meta_raw)["sha256"],
            "tree_sha256":prov(tree_raw)["sha256"],"files":[],"fit_admitted":False,
            "original_mnist_split_lineage_verified":False,"outcome_values_interpreted":False}
    card=meta.get("cardData") or {}
    result["card_metadata"]={k:card[k] for k in ("license","dataset_info","configs") if k in card}
    for i,item in enumerate(tree):
        if item.get("type")!="file": continue
        name=item["path"]; size=item.get("size"); oid=item.get("oid"); lfs=item.get("lfs") or {}
        rel=PurePosixPath(name)
        if rel.is_absolute() or ".." in rel.parts or not isinstance(size,int) or size<0: raise ValueError("unsafe file metadata")
        record={"path":name,"bytes":size,"git_oid":oid,"lfs":{k:lfs[k] for k in ("oid","size") if k in lfs}}
        result["files"].append(record)
        if size>25000000 or rel.suffix.lower() not in (".parquet",".csv",".json",".jsonl",".md",".yaml",".yml",".zip",".txt"):
            record["status"]="metadata_only"; continue
        raw=get(f"{HF_BASE}/datasets/{HF}/resolve/{rev}/"+urllib.parse.quote(name,safe="/"),root/f"hf_{i}",size+1)
        hashes=prov(raw)
        if len(raw)!=size: raise ValueError("HF byte size mismatch")
        if lfs:
            digest=lfs.get("oid")
            if not digest or hashes["sha256"]!=digest: raise ValueError("HF LFS digest mismatch")
        elif hashes["git_blob_sha1"]!=oid:
            raise ValueError("HF Git blob mismatch")
        record.update(hashes=hashes,status="bytes_verified")
        if rel.suffix.lower()==".parquet":
            record["parquet_magic_verified"]=raw[:4]==raw[-4:]==b"PAR1"
            if not record["parquet_magic_verified"]: raise ValueError("invalid Parquet container")
        if name=="README.md":
            text=raw.decode("utf-8")
            record["documentation_markers"]={k:bool(re.search(p,text,re.I)) for k,p in {
                "original_labels":r"original_labels","indices":r"indices","mnist":r"MNIST",
                "mukhoti":r"Mukhoti","unsure":r"unsure","yes_no":r"yes.{0,40}no",
                "split":r"split","license":r"CC.BY.SA"}.items()}
    return result

def yeon_source(root):
    inv=json.loads(INV.read_text())
    spec={}
    for run in inv["runs"]:
        for x in run["records"]:
            if x.get("root")!="d2b9v" or x.get("kind")!="file": continue
            url=x.get("download_url") or ""
            ident=url.rstrip("/").split("/")[-1]
            if ident in YEON_MODELS|YEON_RAW:
                spec[ident]=x
    if set(spec)!=YEON_MODELS|YEON_RAW: raise ValueError("Yeon source manifest incomplete")
    models=[]; raw_schemas=Counter(); raw_sources=[]
    for i,(ident,x) in enumerate(sorted(spec.items())):
        path,p=download(root,f"yeon_{i}",ident,x["size"],x["hashes"]["sha256"])
        fields=[{"name":name,"shape":list(shape),"mat_type":kind} for name,shape,kind in whosmat(path)]
        if ident in YEON_MODELS:
            models.append({"download_id":ident,"provenance":p,"mat_headers":fields})
        else:
            # No per-reader raw filenames or response array values.
            raw_schemas[json.dumps(fields,sort_keys=True)]+=1
            raw_sources.append(p)
    return {"modeling_files":models,"raw_file_count":len(raw_sources),
            "raw_sources":raw_sources,"raw_schema_groups":[{"schema":json.loads(k),"count":v} for k,v in raw_schemas.items()],
            "outcome_values_interpreted":False,"schedule_verified":False,"fit_admitted":False}

def main(output):
    out={"status":"HUMAN_AMBIGUITY_SOURCE_ONLY","protected_outcomes_read":False,
         "independent_qualified":False,"alphabet_synthesis_paused":True,"sources":{}}
    with tempfile.TemporaryDirectory() as t:
        for name,func in (("attentionmnist",att_source),("soft_digits",soft_source),("yeon_rahnev",yeon_source)):
            root=Path(t)/name; root.mkdir()
            try:
                out["sources"][name]={"status":"verified_source_preflight",**func(root)}
                print("SOURCE_PREFLIGHT_COMPLETE",name,flush=True)
            except Exception as e:
                out["sources"][name]={"status":"FAILED","exception_type":type(e).__name__,
                                      "detail":str(e)[:180]}
                print("SOURCE_PREFLIGHT_FAILED",name,type(e).__name__,flush=True)
    output=Path(output)
    output.write_text(json.dumps(out,indent=2,allow_nan=False)+"\n")
    print("SOURCE_PREFLIGHT_SHA256",hashlib.sha256(output.read_bytes()).hexdigest(),flush=True)

if __name__=="__main__":
    import sys
    main(sys.argv[1])
