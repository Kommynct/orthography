"""Source-only certification of public Geirhos images/design and DreamSim checkpoint."""
import csv
import hashlib
import io
import json
import re
import subprocess
import sys
import tarfile
import tempfile
import zipfile
from collections import Counter, defaultdict
from pathlib import Path, PurePosixPath
from urllib.parse import quote
from PIL import Image

ROOT=Path(__file__).parent
M=json.loads((ROOT/"DREAMSIM_SOURCE.json").read_text())
HEADER=["subj","session","trial","rt","object_response","category","condition","imagename"]

def download(url,path,size):
    if not 0<size<=350_000_000:raise ValueError("download size bound")
    subprocess.run(["curl","--fail","--silent","--show-error","--location",
                    "--proto","=https","--proto-redir","=https","--max-time","240",
                    "--max-filesize",str(size),"--output",str(path),url],
                   check=True,capture_output=True)
    if path.stat().st_size!=size:raise ValueError("release size")
    with path.open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()

def git_blob(raw):
    return hashlib.sha1(f"blob {len(raw)}\0".encode()+raw).hexdigest()

def safe_path(name):
    q=PurePosixPath(name)
    if q.is_absolute() or ".." in q.parts or "\\" in name:raise ValueError("unsafe member")
    return q

def images(path,domain):
    out=[]
    with tarfile.open(path,"r:gz") as z:
        entries=z.getmembers()
        if len(entries)>10000 or sum(m.size for m in entries)>200_000_000:
            raise ValueError("image archive bound")
        for m in entries:
            q=safe_path(m.name)
            if m.isdir():continue
            if not m.isfile():raise ValueError("nonregular member")
            if q.suffix.lower() not in {".png",".jpg",".jpeg",".bmp"}:continue
            if m.size>3_000_000:raise ValueError("image size")
            if domain=="sketch":
                fields=q.name.split("_")
                if len(fields)<6:raise ValueError("sketch filename grammar")
                category=fields[4]
                session=q.parent.name
                condition=fields[3]
            else:
                category=q.parent.name
                session="session-1"
                condition=None
            if category not in M["categories"]:raise ValueError("image category")
            raw=z.extractfile(m).read()
            with Image.open(io.BytesIO(raw)) as im:
                if im.width*im.height>4_000_000:raise ValueError("image dimensions")
                dimensions=list(im.size);mode=im.mode
                pixels=hashlib.sha256(im.convert("RGB").tobytes()).hexdigest()
            out.append({"name":q.name,"session":session,"category":category,"condition":condition,
                        "dimensions":dimensions,"mode":mode,"sha256":hashlib.sha256(raw).hexdigest(),
                        "pixel_sha256":pixels,"member":str(q)})
    if not out:raise ValueError("empty images")
    return out

def project(raw):
    rr=csv.DictReader(io.StringIO(raw.decode("utf-8-sig")))
    if rr.fieldnames!=HEADER:raise ValueError("trial schema")
    seen=set();result=[]
    for row in rr:
        # Only non-response design columns. Neither RT nor response is interpreted.
        item=(row["session"],row["trial"],row["imagename"],row["category"],row["condition"])
        if item[:2] in seen:raise ValueError("duplicate trial design")
        seen.add(item[:2])
        if item[3] not in M["categories"]:raise ValueError("trial category")
        result.append(item)
    return result

def design(path,domain,assets):
    byname=defaultdict(list)
    for a in assets:byname[a["name"]].append(a)
    out=[]
    for i,f in enumerate(M["domains"][domain]["files"]):
        url=f"https://raw.githubusercontent.com/{M['repo']}/{M['commit']}/"+quote(f["path"],safe="/")
        sha=download(url,path,f["size"])
        raw=path.read_bytes()
        if git_blob(raw)!=f["blob"]:raise ValueError("trial blob")
        rows=project(raw)
        matched=[];missing=0;ambiguous=0;category_mismatch=0
        for session,trial,name,category,condition in rows:
            options=byname.get(name,[])
            if len(options)>1:options=[a for a in options if a["session"]==session]
            if not options:missing+=1;continue
            if len(options)!=1:ambiguous+=1;continue
            a=options[0]
            if a["category"]!=category:category_mismatch+=1;continue
            matched.append(a["sha256"])
        out.append({"group":i,"blob":f["blob"],"sha256":sha,"opportunities":len(rows),
                    "matched":len(matched),"missing":missing,"ambiguous":ambiguous,
                    "category_mismatch":category_mismatch,"sessions":dict(Counter(r[0] for r in rows)),
                    "categories":dict(Counter(r[3] for r in rows)),
                    "unique_matched_assets":len(set(matched))})
    return out

def checkpoint(path):
    out=[]
    with zipfile.ZipFile(path) as z:
        entries=[m for m in z.infolist() if not m.is_dir()]
        if len(entries)>50 or sum(m.file_size for m in entries)>500_000_000:
            raise ValueError("checkpoint archive bound")
        configs=[]
        for m in entries:
            q=safe_path(m.filename)
            if m.file_size>400_000_000:raise ValueError("checkpoint member bound")
            with z.open(m) as f:sha=hashlib.file_digest(f,"sha256").hexdigest()
            out.append({"member":str(q),"size":m.file_size,"sha256":sha})
            if q.name=="adapter_config.json":
                if m.file_size>100_000:raise ValueError("adapter config bound")
                a=json.loads(z.read(m))
                configs.append({k:a.get(k) for k in ("r","lora_alpha","lora_dropout","bias","target_modules","peft_type","use_rslora","use_dora","rank_pattern","alpha_pattern","fan_in_fan_out")})
    return {"members":out,"adapter_configs":configs,"weights_loaded":False,"remote_code_executed":False}

def main(dest):
    report={"status":"SOURCE_AND_CHECKPOINT_ONLY","human_outcome_values_read":False,
            "protected_outcomes_read":False,"independent_qualified":False,
            "source_commit":M["commit"],"domains":{}}
    with tempfile.TemporaryDirectory() as t:
        p=Path(t)
        for domain,meta in M["domains"].items():
            try:
                a=p/"images.tar.gz"
                sha=download(meta["url"],a,meta["size"])
                assets=images(a,domain)
                groups=design(p/"trials.csv",domain,assets)
                report["domains"][domain]={"archive_sha256":sha,"assets":assets,
                    "design":groups,"total_opportunities":sum(x["opportunities"] for x in groups),
                    "matched_opportunities":sum(x["matched"] for x in groups)}
            except Exception as e:
                report["domains"][domain]={"exception":type(e).__name__,"error":str(e)[:120]}
        try:
            a=p/"checkpoint.zip";m=M["checkpoint"]
            sha=download(m["url"],a,m["size"])
            report["checkpoint"]={"archive_sha256":sha,**checkpoint(a)}
        except Exception as e:
            report["checkpoint"]={"exception":type(e).__name__,"error":str(e)[:120]}
    Path(dest).write_text(json.dumps(report,indent=2,allow_nan=False)+"\n")
if __name__=="__main__":main(sys.argv[1])
