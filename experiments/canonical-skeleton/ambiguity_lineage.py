"""Outcome-blind exact-lineage and archive metadata audit."""
import hashlib, io, json, tempfile, zipfile
from collections import Counter, defaultdict
from pathlib import Path, PurePosixPath
import numpy as np
from PIL import Image, UnidentifiedImageError
from human_ambiguity_source_audit import ATT, ATT_COMMIT, ATT_REPO, HF, HF_BASE, get, gitsha, prov
from rtnet_geometry_audit import get_mnist, idx_images

REV="565c85e74f1a5d44c4c89f2784d6d9c85d5582b5"
SOFT={
    "README.md":(5190,"4c2f6465e9787862cf3f7e68db2978ab87a714d2a02694a86348735970588d7c"),
    "croissant.json":(21456,"537b203013d798beab9ace3f0dc014ddf5f7a61e8c83fd5db265ab97f6d3d3f2"),
    "image_level.parquet":(3481291,"af7ac3156dd87923e567b30f0e5690f719b32faa924c04761fd16735dcdc372d"),
}
DESIGN=("images","indices","original_labels","file_name","source","split")
GROUPS=("MNIST","EMNIST_UPPERCASE","EMNIST_LOWERCASE")

def verified(root,name,url,size,digest,git=False):
    path=root/Path(name).name
    raw=get(url,path,size+1)
    if len(raw)!=size or (gitsha(raw) if git else hashlib.sha256(raw).hexdigest())!=digest:
        raise ValueError("source checksum mismatch: "+name)
    return path

def pixels(values,mode):
    a=np.asarray(values,dtype=np.float64)
    if a.size!=784 or not np.isfinite(a).all(): return None
    a=a.reshape(28,28)
    if mode=="unit":
        if a.min()<0 or a.max()>1: return None
        a=a*255
    elif mode=="byte":
        if a.min()<0 or a.max()>255: return None
    else: raise ValueError("unknown encoding")
    r=np.rint(a)
    # Only exact integer pixels represented with floating-point serialization error.
    if np.max(np.abs(a-r))>2e-5: return None
    return r.astype(np.uint8)

def bank_index(native):
    index=defaultdict(list)
    for i,a in enumerate(native):
        index[hashlib.sha256(a.tobytes()).digest()].append(i)
    return index

def membership(values,idx,index,native):
    hits=[]
    if not isinstance(idx,int) or isinstance(idx,bool): return hits
    for mode in ("unit","byte"):
        a=pixels(values,mode)
        if a is None: continue
        ids=index.get(hashlib.sha256(a.tobytes()).digest(),[])
        # Hash lookup alone does not establish source index correspondence.
        for offset in (0,1):
            i=idx-offset
            if i in ids and np.array_equal(a,native[i]):
                hits.append((mode,offset,i))
    return hits

def soft(root,native,index):
    import pyarrow.parquet as pq
    sources={}
    for name,(size,digest) in SOFT.items():
        path=verified(root,name,f"{HF_BASE}/datasets/{HF}/resolve/{REV}/{name}",size,digest)
        sources[name]=prov(path.read_bytes())
    # Metadata schema and explicitly allowlisted non-response columns only.
    parquet=pq.ParquetFile(root/"image_level.parquet")
    columns=parquet.schema_arrow.names
    out={"revision":REV,"sources":sources,"row_count":parquet.metadata.num_rows,
         "schema":str(parquet.schema_arrow),"design_columns":list(DESIGN),
         "outcome_values_interpreted":False,"fit_admitted":False,
         "original_mnist_split_lineage_verified":False}
    if not set(DESIGN)<=set(columns):
        out["status"]="DESIGN_SCHEMA_MISMATCH"
        return out
    rows=parquet.read(columns=list(DESIGN)).to_pylist()
    groups=Counter(); counts=Counter(); candidates=Counter(); index_ranges={}; label_shapes=Counter()
    for row in rows:
        source=str(row["source"]); split=str(row["split"])
        groups[(source,split)]+=1
        idx=row["indices"]
        if not isinstance(idx,int): raise ValueError("noninteger index")
        old=index_ranges.get(source,(idx,idx))
        index_ranges[source]=[min(old[0],idx),max(old[1],idx)]
        label_shapes[(source,str(np.asarray(row["original_labels"]).shape))]+=1
        # Only source explicitly named MNIST, not Ambiguous-MNIST or synthetic.
        if source.strip().casefold()!="mnist":
            counts[(source,"excluded_unverified_source")]+=1
            continue
        hits=membership(row["images"],idx,index,native)
        if not hits:
            counts[(source,"unverified_train_lineage")]+=1
            continue
        for mode,offset,_ in hits: candidates[(mode,offset)]+=1
        counts[(source,"unique_exact_index_pixel_match" if len(hits)==1 else "ambiguous_encoding_or_offset")]+=1
    out.update(status="DESIGN_PROJECTED",source_split_counts=[{"source":s,"split":t,"rows":n} for (s,t),n in sorted(groups.items())],
               source_index_ranges=index_ranges,
               original_label_shapes=[{"source":s,"shape":t,"rows":n} for (s,t),n in sorted(label_shapes.items())],
               lineage_counts=[{"source":s,"status":t,"rows":n} for (s,t),n in sorted(counts.items())],
               candidate_conventions=[{"encoding":s,"index_offset":t,"rows":n} for (s,t),n in sorted(candidates.items())],
               documented_count_discrepancy={"card":7190,"paper":5530,"actual":len(rows)},
               individual_annotation_fields_present=[x for x in columns if x.lower() in {"annotations","annotator_id","annotator_ids","num_annotations","n_annotations","annotation_count"}])
    return out

def metadata_kind(rel,raw):
    # AppleDouble metadata is not an experimental image, even with JPEG suffix.
    if ("__MACOSX" in rel.parts or rel.name.startswith("._")) and raw[:4]==b"\x00\x05\x16\x07":
        return "appledouble"
    if rel.name==".DS_Store" and raw[4:8]==b"Bud1": return "ds_store"
    return None

def group_for(rel):
    return next((v.upper() for v in rel.parts[:-1] if v.upper() in GROUPS),None)

def attention(root,native,index):
    files={}; sources={}
    for name,(size,sha) in ATT.items():
        files[name]=verified(root,name,f"https://raw.githubusercontent.com/{ATT_REPO}/{ATT_COMMIT}/{name}",size,sha,True)
        sources[name]=prov(files[name].read_bytes())
    lookup={}; archive=Counter(); geom=Counter(); problems=Counter(); lineage=Counter(); aliases=Counter()
    with zipfile.ZipFile(files["Stimuli.zip"]) as z:
        members=[m for m in z.infolist() if not m.is_dir()]
        if len(members)>5000 or sum(m.file_size for m in members)>100000000: raise ValueError("ZIP bounds")
        for m in members:
            rel=PurePosixPath(m.filename)
            if rel.is_absolute() or ".." in rel.parts or "\\" in m.filename: raise ValueError("unsafe ZIP path")
            raw=z.read(m)
            kind=metadata_kind(rel,raw)
            if kind:
                archive[kind]+=1
                continue
            suffix=rel.suffix.lower()
            if suffix not in (".jpeg",".jpg",".png"):
                archive["nonimage:"+suffix]+=1
                continue
            group=group_for(rel)
            try:
                with Image.open(io.BytesIO(raw)) as im:
                    if im.width*im.height>2000000: raise ValueError("image bound")
                    a=np.asarray(im.convert("L"),dtype=np.uint8)
                    geom[(group or "UNMAPPED",im.width,im.height,im.mode,im.format)]+=1
            except (UnidentifiedImageError,OSError):
                problems[(group or "UNMAPPED",suffix,raw[:4].hex())]+=1
                continue
            archive["decoded_image"]+=1
            if group is None:
                archive["unmapped_group"]+=1
                aliases["/".join(rel.parts[:-1])]+=1
                continue
            key=(group,rel.stem)
            if key in lookup: raise ValueError("duplicate stimulus key")
            lookup[key]=a.shape
            if group=="MNIST":
                ids=index.get(hashlib.sha256(a.tobytes()).digest(),[]) if a.shape==(28,28) else []
                exact=any(np.array_equal(a,native[i]) for i in ids)
                lineage["exact_native_train_pixels" if exact else "unverified"]+=1
    datasets={}
    for group,file in zip(GROUPS,("mnist","emnist_uppercase","emnist_lowercase")):
        rows=json.loads(files["Data/"+file+".json"].read_text(encoding="utf-8-sig"))
        if not isinstance(rows,list): raise ValueError("sequence schema")
        counts=Counter(); keys=Counter(); episodes=Counter(); types=Counter(); stims=Counter(); ranges=[]
        for row in rows:
            if not isinstance(row,dict): raise ValueError("row schema")
            keys["|".join(sorted(row))]+=1
            stim=row.get("Stimuli")
            if not isinstance(stim,str): raise ValueError("stimulus identifier type")
            stims[stim]+=1
            counts["exact_stem_join" if (group,stim) in lookup else "missing_exact_join"]+=1
            data=row.get("Data")
            if not isinstance(data,dict) or set(data)!={f"Glimpse_{i}" for i in range(1,13)}:
                counts["invalid_episode_schedule"]+=1
                continue
            counts["twelve_glimpses"]+=1
            for e in data.values():
                episodes["|".join(sorted(e))]+=1
                types[type(e.get("Class")).__name__]+=1
                x,y=e.get("x-coordinate"),e.get("y-coordinate")
                if isinstance(x,(int,float)) and isinstance(y,(int,float)) and np.isfinite([x,y]).all():
                    ranges.append((x,y))
                else: counts["invalid_coordinate"]+=1
        a=np.asarray(ranges)
        datasets[group]={"sequences":len(rows),"distinct_stimuli":len(stims),"counts":dict(counts),
                         "row_schema":dict(keys),"episode_schema":dict(episodes),"response_types_only":dict(types),
                         "coordinate_ranges":[float(a[:,0].min()),float(a[:,0].max()),float(a[:,1].min()),float(a[:,1].max())] if len(a) else None}
    return {"status":"ARCHIVE_PROJECTED","commit":ATT_COMMIT,"sources":sources,"archive_counts":dict(archive),
            "image_geometry":[{"group":g,"width":w,"height":h,"mode":m,"format":f,"count":n} for (g,w,h,m,f),n in sorted(geom.items())],
            "unrecognized_images":[{"group":g,"suffix":s,"magic":m,"count":n} for (g,s,m),n in sorted(problems.items())],
            "unmapped_image_directories":dict(aliases),"native_mnist_pixel_match":dict(lineage),
            "datasets":datasets,"outcome_values_interpreted":False,"reader_id_verified":False,
            "fit_admitted":False,"clean_test_images_read":False}

def main(output):
    result={"status":"SOURCE_ONLY","protected_outcomes_read":False,"clean_test_images_read":False,
            "alphabet_synthesis_paused":True,"independent_qualified":False,"sources":{}}
    with tempfile.TemporaryDirectory() as d:
        root=Path(d)
        train,source=get_mnist(root,"train-images-idx3-ubyte.gz")
        native=idx_images(train,60000)
        index=bank_index(native)
        result["mnist_train_source"]=source
        for name,fn in (("soft_digits",soft),("attentionmnist",attention)):
            sub=root/name; sub.mkdir()
            try:
                result["sources"][name]=fn(sub,native,index)
            except Exception as e:
                result["sources"][name]={"status":"FAILED","exception_type":type(e).__name__}
    Path(output).write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")

if __name__=="__main__":
    import sys
    main(sys.argv[1])
