"""Verify frozen correspondence arrays and certify a new design, without interpreting responses."""
import ast
import csv
import hashlib
import itertools
import json
import re
import sys
import tempfile
from collections import Counter,defaultdict
from pathlib import Path

import numpy as np
from aligned_source import download as bounded_download,git_blob
from recognition_source_followup import download
from learning_design import CSV_IDS,CONDITIONS,FIELDS,link,number,read_pinned
from new_learning_schema import csv_schema

ROOT=Path(__file__).parent
PRESCORE=ROOT/"results/mooney-local/mooney-local-20261212-01"
PRESCORE_BLOB="00e5b5fe5ed290ff42988a3ffd121749ba3172f0"
DESIGN=ROOT/"results/hobj-source/hobj-source-20261212-01/design.json"
DESIGN_BLOB="f3976050a1b44118120869616b42a1dfebd67de5"
META=ROOT/"results/new-learning-sources/new-learning-sources-20261212-01/source.json"
META_BLOB="b86736bd087f15186aebc8c49d06546791a93057"
HOBJ=ROOT/"results/hobj-source/hobj-source-20261212-01/source.json"
HOBJ_BLOB="811ee67bd57774dba348c8e625eda760c9264339"
MODELS=("optical","dinov2","dreamsim")
FEATURES=("global_cosine","registered_mean","local_symmetric_mean")
HASHES={
    "optical":"fbd09e6dc151bffcb04c883e9e1cca3a06c2561a7b57bc949d34eae61b53670f",
    "dinov2":"94c83482084691bfbb748035d9c03216bd2c0c6a7bd7b83553a1b61f27182b24",
    "dreamsim":"3ab44186f35de62799258304e38e83c1332bfa88b235ed9a00550f9bd055c84a"
}
DOC_IDS=("adk7m","g9v6w","aw6n2","8jw9g")
def require(ok,msg):
    if not ok:raise ValueError(msg)

def sha(b):return hashlib.sha256(b).hexdigest()

def parity(prefix,token):
    return hashlib.sha256(prefix+b"\0"+token.encode("utf-8")).digest()[0]&1

def verify_prescore(folder=PRESCORE):
    d=read_pinned(folder/"source.json",PRESCORE_BLOB)
    require(d["status"]=="FROZEN_IMAGE_ONLY" and d["asset_bytes_verified"] and
            not d["human_outcome_values_read"] and not d["protected_outcomes_read"] and d["design_blob"]==DESIGN_BLOB,"prescore status")
    rows=d["rows"]
    require(len(rows)==1024 and d["selected_pairs"]==512 and d["native_size_mismatches"]==0,"paired count")
    concepts=[];assets={}
    for a,b in zip(rows[::2],rows[1::2]):
        require(a["concept"]==b["concept"] and (a["kind"],b["kind"])==("gray","mooney") and a["native_size"]==b["native_size"],"pair layout")
        concepts.append(a["concept"])
        for r in (a,b):
            require(all(re.fullmatch(r"[0-9a-f]{64}",r[k]) for k in ("sha256","native_rgb_sha256","resized_rgb_sha256")) and re.fullmatch(r"[0-9a-f]{40}",r["git_blob"]),"image hashes")
            assets[r["kind"],r["concept"]]=r["git_blob"]
    require(len(set(concepts))==512 and concepts==sorted(concepts,key=lambda k:(sha(b"mooney-local-v1\0"+k.encode()),k)),"selection order")
    require(len(d["merge_checks"])==12 and all(x["max_equivalence_error"]<=2e-5 for x in d["merge_checks"]),"merge checks")
    summaries={};features=[]
    for model in MODELS:
        m=d["stages"][model]
        p=folder/(model+".npz")
        require(m["file"]==p.name and sha(p.read_bytes())==m["sha256"]==HASHES[model],"archive hash")
        with np.load(p,allow_pickle=False) as z:
            require(set(z.files)==set(m["arrays"]),"array inventory")
            for k,v in m["arrays"].items():
                a=z[k]
                require(list(a.shape)==v["shape"] and a.dtype.str==v["dtype"] and np.isfinite(a).all() and
                        sha(np.ascontiguousarray(a).tobytes())==v["sha256"],"array hash")
            reg=z["registered_cosine"];f=z["local_forward"];r=z["local_reverse"]
            require(reg.shape==f.shape==r.shape==(512,256) and np.max(np.abs([reg,f,r]))<=1.00001,"cosine bounds")
            require(np.all(f+1e-6>=reg) and np.all(r+1e-6>=reg),"local maxima")
            require(np.allclose(reg.mean(axis=1),z["registered_mean"],atol=1e-7) and
                    np.allclose((f.mean(axis=1)+r.mean(axis=1))/2,z["local_symmetric_mean"],atol=1e-7),"summary identity")
            for k in ("local_forward_index","local_reverse_index"):
                ix=z[k];grid=np.arange(256)[None,:]
                require(ix.shape==(512,256) and np.all((ix>=0)&(ix<256)) and
                        np.all(np.abs(ix//16-grid//16)<=1) and np.all(np.abs(ix%16-grid%16)<=1),"spatial bound")
            if model!="optical":
                emb=z["global_embeddings"]
                require(emb.shape==(512,2,768) and np.allclose(np.linalg.norm(emb,axis=-1),1,atol=1e-5) and
                        np.allclose(np.sum(emb[:,0]*emb[:,1],axis=1),z["global_cosine"],atol=1e-6),"global embedding identity")
            else:
                require(z["zero_global"].shape==(1024,) and z["zero_patch_count"].shape==(1024,),"optical zero audit")
            matrix=np.stack([z[k] for k in FEATURES],axis=1)
            require(matrix.shape==(512,3) and np.max(np.abs(matrix))<=1.00001,"feature range")
            features.append(matrix)
            summaries[model]={k:{"min":float(matrix[:,i].min()),"max":float(matrix[:,i].max()),
                                 "mean":float(matrix[:,i].mean()),"sd":float(matrix[:,i].std())} for i,k in enumerate(FEATURES)}
    return concepts,assets,np.stack(features,axis=1),summaries

def selected_design(paths,concepts,assets,design):
    ci={k:i for i,k in enumerate(concepts)}
    records=[];keys=set();reader_files=defaultdict(set);triplets=[];incomplete=[]
    expected={f["file_id"]:f for f in design["mooney"]["files"]}
    for fi,(ident,path) in enumerate(zip(CSV_IDS,paths)):
        groups=defaultdict(list);n=0
        with path.open(encoding="utf-8-sig",newline="") as f:
            rd=csv.reader(f,strict=True);header=next(rd)
            require(len(header)==len(set(header)) and set(FIELDS+("subj_recog","verbal_id"))<=set(header),"CSV header")
            ix=[header.index(k) for k in FIELDS]
            for ri,row in enumerate(rd):
                n+=1
                require(len(row)==len(header),"CSV width")
                subject,dm,trial,run,cond,filename,image=(row[i] for i in ix)
                if image not in ci:continue
                require(subject and dm and number(run) is not None and number(trial) is not None and
                        link(cond,filename,image,assets)=="matched","selected exact link")
                key=(subject,dm,trial,run,cond,filename,image)
                require(key not in keys,"duplicate design key")
                keys.add(key);reader_files[subject].add(fi)
                idx=len(records)
                records.append((fi,ri,subject,ci[image],CONDITIONS.index(cond),number(run),number(trial)))
                groups[subject,image].append(idx)
        require(n==expected[ident]["counts"]["recorded_rows"],"recorded file row count")
        for g in groups.values():
            conds=[records[i][4] for i in g]
            if len(g)==3 and sorted(conds)==[0,1,2]:
                ix=sorted(g,key=lambda i:records[i][4])
                require(all((records[a][5],records[a][6])<(records[b][5],records[b][6]) for a,b in zip(ix,ix[1:])),"presentation order")
                triplets.append(ix)
            else:incomplete.extend(g)
    require(len(records)==len(keys) and 3*len(triplets)+len(incomplete)==len(records),"opportunity accounting")
    tokens=sorted(reader_files)
    ids={s:i for i,s in enumerate(tokens)}
    reader_parity=np.asarray([parity(b"mooney-reader-v1",s) for s in tokens],np.uint8)
    concept_parity=np.asarray([parity(b"mooney-concept-v1",s) for s in concepts],np.uint8)
    data=np.array([(fi,ri,ids[s],c,cond,run,trial) for fi,ri,s,c,cond,run,trial in records],np.int32)
    tr=np.array(triplets,np.int32).reshape(-1,3)
    require(len(tr)>0,"no complete triplets")
    first=data[tr[:,0]]
    folds=[];held=np.zeros(len(tr),np.int32)
    for rp,cp in itertools.product(range(2),repeat=2):
        r=reader_parity[first[:,2]];c=concept_parity[first[:,3]]
        train=(r!=rp)&(c!=cp);test=(r==rp)&(c==cp)
        held+=test
        require(train.sum()>100 and test.sum()>100,"fold support")
        require(not set(first[train,2])&set(first[test,2]) and not set(first[train,3])&set(first[test,3]),"crossed fold leakage")
        folds.append({"reader_parity":rp,"concept_parity":cp,"train":int(train.sum()),"test":int(test.sum()),
                      "train_readers":len(set(first[train,2])),"test_readers":len(set(first[test,2])),
                      "train_concepts":len(set(first[train,3])),"test_concepts":len(set(first[test,3]))})
    require(np.all(held==1),"held coverage")
    stats={"selected_recorded_rows":len(data),"complete_triplets":len(tr),"incomplete_recorded_rows":len(incomplete),
           "selected_reader_tokens":len(tokens),"selected_concepts_with_trials":len(set(data[:,3])),
           "reader_tokens_in_multiple_files":sum(len(v)>1 for v in reader_files.values()),
           "file_local_reader_groups":sum(map(len,reader_files.values())),"folds":folds,
           "condition_counts":{k:int((data[:,4]==i).sum()) for i,k in enumerate(CONDITIONS)},
           "reader_linkage":"Identical study-local subject tokens conservatively grouped across files; distinct tokens not certified distinct humans."}
    return {"records":data,"triplets":tr,"incomplete_rows":np.asarray(incomplete,np.int32),
            "reader_parity":reader_parity,"concept_parity":concept_parity},stats

def static_semantics(p):
    source=p.read_text(encoding="utf-8-sig")
    tree=ast.parse(source)
    out=[]
    for node in ast.walk(tree):
        if not isinstance(node,(ast.If,ast.Compare)):continue
        expr=node.test if isinstance(node,ast.If) else node
        s=ast.get_source_segment(source,expr) or ""
        if len(s)<=400 and re.search(r"\b(?:subj_recog|recog)\b",s) and re.search(r"\b[01]\b|[Ii]sna|[Ii]snull",s):
            out.append({"line":node.lineno,"expression":s})
    return sorted(out,key=lambda x:(x["line"],x["expression"]))[:80]

def hobj_headers(root):
    s=read_pinned(HOBJ,HOBJ_BLOB)
    require(s["inventory"]["complete"] and not s["human_outcome_values_read"],"HOBJ metadata")
    out=[]
    for m in s["inventory"]["files"]:
        if m["extension"]!=".csv":continue
        entry={"file_id":m["public_file_id"],"size":m["size"],"sha256":m["sha256"]}
        out.append(entry)
        try:
            ident=m["public_file_id"]
            require(re.fullmatch(r"[a-z0-9]{5,24}",ident) and 0<m["size"]<=70_000_000,"bounded HOBJ CSV")
            p=root/ident
            require(bounded_download(f"https://osf.io/download/{ident}/",p,m["size"])==m["sha256"],"HOBJ SHA256")
            entry.update(csv_schema(p))
            p.unlink()
        except Exception as e:entry["exception"]=type(e).__name__
    return {"files":out,"archive_downloaded":False,"rows_interpreted":0}

def main(dest):
    dest=Path(dest)
    report={"status":"PRECHECK","human_outcome_values_read":False,"protected_outcomes_read":False,
            "independent_qualified":False,"prescore_blob":PRESCORE_BLOB}
    def save():dest.write_text(json.dumps(report,indent=2,allow_nan=False)+"\n")
    try:
        concepts,assets,features,summary=verify_prescore()
        report["array_hashes_verified"]=True
        report["feature_summary"]=summary
        design=read_pinned(DESIGN,DESIGN_BLOB)
        prior=read_pinned(META,META_BLOB)
        require(not design["human_outcome_values_read"] and not prior["human_outcomes_read"],"source status")
        manifest={m["public_file_id"]:m for m in prior["sources"]["things_mooney_trials"]["files"]}
        with tempfile.TemporaryDirectory() as t:
            root=Path(t)
            paths=[download(manifest[i],root) for i in CSV_IDS]
            arrays,stats=selected_design(paths,concepts,assets,design)
            arrays["features"]=features
            p=dest.parent/"design.npz"
            np.savez_compressed(p,**arrays)
            report["design"]={"sha256":sha(p.read_bytes()),"stats":stats,
                              "arrays":{k:{"shape":list(v.shape),"dtype":v.dtype.str,"sha256":sha(np.ascontiguousarray(v).tobytes())} for k,v in arrays.items()}}
            report["source_files"]=[{"id":i,"sha256":manifest[i]["sha256"]} for i in CSV_IDS]
            report["status"]="FROZEN_DESIGN_ONLY"
            save()
            report["author_semantics"]=[{"id":i,"sha256":manifest[i]["sha256"],"expressions":static_semantics(download(manifest[i],root))} for i in DOC_IDS]
            report["hobj"]=hobj_headers(root)
    except Exception as e:
        report.update(status="FAILED_PRECHECK",exception=type(e).__name__,error=str(e)[:160])
    save()
if __name__=="__main__":main(sys.argv[1])
