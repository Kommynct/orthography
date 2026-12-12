"""Source and design-only Loaiza audit. No response, correctness, RT, or demographic values."""
import csv
import hashlib
import json
import re
import struct
import subprocess
import sys
import tempfile
import zipfile
from collections import Counter
from pathlib import Path, PurePosixPath

from recognition_sources import get, file_meta, next_page
from recognition_source_followup import download

ROOT=Path(__file__).parent
PRIOR=ROOT/"results/recognition-source/recognition-source-20261212-04/source.json"
OLD=ROOT/"results/recognition-source/recognition-source-20261212-01/source.json"
DESIGN=("CB","ID","nMoveWindow","blockOrder","ltmCond","block","retroCueCond","trial","setSize","RI",
        "retroCueItem1","retroCueItem2","lure_neighbor","lure_cued1","test_col","test_1targ","test_2lure","test_3new",
        *(f"study_shapes{i}" for i in range(1,11)),*(f"study_colors{i}" for i in range(1,10)))
REQUIRED={"ID","block","trial","setSize","test_1targ","test_2lure","test_3new","study_shapes1"}
PREPROCESSED={"z7nc8","64415dd518ff9114ff0483a0"}
MISSING={"","NA","NaN","NULL","null"}
SOURCE_EXT={".r",".py",".m",".js",".html",".json",".jas",".zip",".md",".txt"}
CONTEXT=re.compile(r"test_[123]|resp_options|resp_order|recall_(?:targ|lure|new)|study_shapes|study_colors|lure_neighbor|lure_cued1|retroCueItem|retroCueCond|task\.nTestOptions|presRateEnc|test_col|shape(?:Num|ID|Type)|img(?:Width|Height)|image(?:Width|Height)|nTrials_(?:total|test)|filter\(|read_csv",re.I)
# Report only short excerpts of public task source, not subject values or execution output.
SAFE_MEMBER=re.compile(r"^[A-Za-z0-9 _./()&+,-]{1,220}$")


def path_meta():
    queue=[("https://api.osf.io/v2/nodes/a5wbv/files/osfstorage/?page[size]=100",())]
    seen=set();files=[];skipped=Counter()
    while queue and len(seen)<90:
        url,parts=queue.pop(0)
        if url in seen:continue
        seen.add(url)
        j=get(url)
        for v in j.get("data",[]):
            a=v["attributes"];name=a.get("name","")
            path=(*parts,name)
            if a.get("kind")=="folder":
                if not parts and name not in ("03_ExperimentMaterials","04_Data&Analysis"):
                    skipped["other_root"]+=1;continue
                if parts and parts[0]=="03_ExperimentMaterials" and re.search(r"^(?:0[1-6]_.*(?:shape|object|abstract|concrete|jpeg|png|final)|(?:stimuli|images|shapes|objects)(?:$|[ _-]))",name,re.I):
                    skipped["large_image_directory"]+=1;continue
                if parts and parts[0]=="04_Data&Analysis" and name.lower() in ("output","results","figures","plots"):
                    skipped["analysis_output"]+=1;continue
                if parts and len(parts)>5:
                    skipped["depth"]+=1;continue
                rel=v.get("relationships",{}).get("files",{}).get("links",{}).get("related",{})
                href=rel.get("href") if isinstance(rel,dict) else rel
                if not isinstance(href,str):raise ValueError("missing folder endpoint")
                queue.append((href,path))
            elif a.get("kind")=="file":
                ext=PurePosixPath(name).suffix.lower()
                if name.lower() in {"data_raw_anon.csv","data_preprocessed_anon.csv","data_log_anon.csv"} or (ext in SOURCE_EXT and parts and (parts[0]=="03_ExperimentMaterials" or ext in {".r",".py",".m",".md"})):
                    # Paths are author source/material and canonical aggregate filenames only.
                    if not SAFE_MEMBER.fullmatch("/".join(path)):continue
                    m=file_meta(v,"a5wbv",[])
                    files.append({**m,"path":"/".join(path)})
        nxt=next_page(j)
        if nxt:queue.append((nxt,parts))
    return {"files":files,"pages":len(seen),"unvisited_pages":len(queue),"skipped":dict(skipped)}


def design_rows(path):
    # csv parser tokenizes records but only the fixed allowlist is extracted.
    with path.open(encoding="utf-8-sig",newline="") as f:
        reader=csv.reader(f)
        header=next(reader)
        if len(set(header))!=len(header) or not REQUIRED.issubset(header):
            raise ValueError("design columns")
        cols={n:header.index(n) for n in DESIGN if n in header}
        for values in reader:
            if len(values)!=len(header):
                raise ValueError("ragged row")
            yield {k:values[i] for k,i in cols.items()}


def clean(x):
    # Design labels only. Suppress arbitrary text and paths outside ordinary public shape ids.
    return x if re.fullmatch(r"[A-Za-z0-9_. /+-]{1,90}",x) else "<nonstandard>"


def design_audit(path):
    fields={k:Counter() for k in DESIGN if k!="ID"}
    readers=Counter();groups=Counter();keys=Counter();shapeids=Counter();pairs=Counter()
    study_mismatch=Counter();test_rows=0;rows=0
    design_digests=Counter()
    for row in design_rows(path):
        rows+=1
        ident=row["ID"]
        if not ident or ident in MISSING:raise ValueError("missing reader id")
        readers[ident]+=1
        for k,c in fields.items():
            if k in row:c[row[k]]+=1
        if row["block"]!="test":continue
        test_rows+=1
        groups[ident]+=1
        key=tuple(row.get(k,"") for k in ("ID","blockOrder","ltmCond","block","trial"))
        keys[key]+=1
        offer=tuple(row[k] for k in ("test_1targ","test_2lure","test_3new"))
        if any(x in MISSING for x in offer):study_mismatch["missing_offer"]+=1
        if len(set(offer))!=3:study_mismatch["repeated_offer"]+=1
        study={row.get(f"study_shapes{i}","") for i in range(1,11)}
        study-=MISSING|{"0","-1"}
        if offer[0] not in study:study_mismatch["target_not_literal_study_id"]+=1
        if offer[1] not in study:study_mismatch["lure_not_literal_study_id"]+=1
        if offer[2] in study:study_mismatch["new_literal_study_id"]+=1
        for x in offer:shapeids[x]+=1
        for x in offer[1:]:pairs[(offer[0],x)]+=1
        # Internal only, used for cross-file exact schedule overlap without exporting reader IDs.
        d=hashlib.sha256(json.dumps([row.get(k,"") for k in DESIGN],separators=(",",":")).encode()).digest()
        design_digests[d]+=1
    domains={}
    for k,c in fields.items():
        if c:
            domains[k]={"unique":len(c),"missing":sum(c[x] for x in MISSING)}
            if len(c)<=30:domains[k]["counts"]={clean(x):n for x,n in c.items()}
            elif k.startswith(("test_","study_shapes")):
                domains[k]["sample_design_labels"]=[clean(x) for x in sorted(c)[:12]]
    return {"rows":rows,"reader_groups":len(readers),"test_rows":test_rows,"test_reader_groups":len(groups),
            "test_rows_per_group_histogram":dict(Counter(groups.values())),
            "duplicate_test_keys":sum(n-1 for n in keys.values()),"shape_labels":len(shapeids),
            "shape_id_examples":[clean(x) for x in sorted(shapeids)[:35]],"directed_offer_pairs":len(pairs),
            "pairs_at_least_20_offers":sum(n>=20 for n in pairs.values()),
            "pairs_at_least_5_offers":sum(n>=5 for n in pairs.values()),
            "study_literal_checks":dict(study_mismatch),"design_domains":domains,
            "outcome_fields_projected":False},design_digests,readers


def excerpts(text, limit=35):
    # Keep small matched source expressions, not full libraries or embedded base64 assets.
    out=[]
    for i,line in enumerate(text.splitlines(),1):
        for hit in CONTEXT.finditer(line):
            lo=max(0,hit.start()-65);hi=min(len(line),hit.end()+155)
            s=line[lo:hi].strip()
            if re.search(r"base64,|data:image|https?://",s,re.I):continue
            out.append({"line":i,"source":s})
            if len(out)>=limit:return out
    return out


def audit_zip(p):
    with zipfile.ZipFile(p) as z:
        members=[m for m in z.infolist() if not m.is_dir()]
        if len(members)>6000 or sum(m.file_size for m in members)>350_000_000:raise ValueError("archive bound")
        seen=set();images=[];sources=[];counts=Counter()
        for m in members:
            path=PurePosixPath(m.filename)
            if path.is_absolute() or ".." in path.parts or m.filename in seen:raise ValueError("archive path")
            seen.add(m.filename);ext=path.suffix.lower();counts[ext]+=1
            if ext==".png":
                if m.file_size>2_000_000:raise ValueError("image bound")
                b=z.read(m)
                if b[:8]!=b"\x89PNG\r\n\x1a\n" or b[12:16]!=b"IHDR":raise ValueError("PNG signature")
                w,h,depth,ctype=struct.unpack(">IIBB",b[16:26])
                if w*h>4_000_000:raise ValueError("image dimensions")
                images.append({"path":m.filename,"sha256":hashlib.sha256(b).hexdigest(),"w":w,"h":h,"depth":depth,"color_type":ctype})
            elif ext in {".js",".html",".jas",".json"} and m.file_size<=25_000_000 and not re.search(r"(?:jquery|lab\.js|labjs|polyfill|vendor|lodash|min\.js|bundle)",path.name,re.I):
                b=z.read(m)
                try:s=b.decode("utf-8-sig")
                except UnicodeError:continue
                hits=excerpts(s)
                sources.append({"path":m.filename,"bytes":len(b),"sha256":hashlib.sha256(b).hexdigest(),"matches":hits})
        # Export image metadata and public IDs, not original copyrighted pixels.
        return {"entries":len(members),"extensions":dict(counts),"image_count":len(images),
                "unique_png_bytes":len({m["sha256"] for m in images}),
                "image_dimensions":{str(k):v for k,v in Counter((m["w"],m["h"],m["depth"],m["color_type"]) for m in images).items()},
                "images":images,"source_matches":sources}


def main(output):
    obj={"status":"LOAIZA_DESIGN_AND_SOURCE_ONLY","outcome_values_interpreted":False,
         "protected_outcomes_read":False,"independent_qualified":False}
    prior=json.loads(PRIOR.read_text())["loaiza"]["candidates"]
    old=json.loads(OLD.read_text())["loaiza"]["files"]
    with tempfile.TemporaryDirectory() as t:
        root=Path(t)
        try:obj["paths"]=path_meta()
        except Exception as e:obj["paths"]={"exception":type(e).__name__}
        obj["design"]={};internal={}
        for m in prior:
            ident=m["public_file_id"]
            if ident not in PREPROCESSED:continue
            try:
                stats,digests,readers=design_audit(download(m,root))
                obj["design"][ident]=stats
                internal[ident]=(digests,readers)
            except Exception as e:obj["design"][ident]={"exception":type(e).__name__}
        if len(internal)==2:
            a,b=internal.values()
            obj["cross_file"]={"identical_design_rows":sum((a[0]&b[0]).values()),
                               "reader_label_overlap":len(set(a[1])&set(b[1])),
                               "reader_label_overlap_not_person_linkage":True}
        # Inspect the already verified common archive, and up to four E6 author ZIP/JSON exports.
        specs={m["public_file_id"]:m for m in old if m["public_file_id"]=="vu6pq"}
        for m in obj["paths"].get("files",[]):
            if m["extension"] in {".zip",".json",".jas"} and re.search(r"(?:^|[^a-z0-9])(?:e|exp(?:eriment)?)[ _.-]*(?:6|4)(?:[^a-z0-9]|$)",m["path"],re.I):
                if len(specs)>=5:break
                if isinstance(m["size"],int) and 0<m["size"]<=25_000_000 and m["sha256"]:specs[m["public_file_id"]]=m
        obj["materials"]={}
        for ident,m in specs.items():
            try:
                p=download(m,root)
                if m["extension"]==".zip":
                    audit=audit_zip(p)
                    images=audit.pop("images")
                    manifest=Path(output).parent/("images-"+ident+".json")
                    manifest.write_text(json.dumps(images,separators=(",",":"))+"\n")
                    obj["materials"][ident]={"source":m,**audit,"image_manifest":manifest.name,
                        "image_manifest_sha256":hashlib.sha256(manifest.read_bytes()).hexdigest(),
                        "image_path_examples":[v["path"] for v in images[:16]]}
                else:
                    raw=p.read_text(encoding="utf-8-sig")
                    obj["materials"][ident]={"source":m,"matches":excerpts(raw,80)}
            except Exception as e:obj["materials"][ident]={"exception":type(e).__name__}
    Path(output).write_text(json.dumps(obj,indent=2,allow_nan=False)+"\n")

if __name__=="__main__":main(sys.argv[1])
