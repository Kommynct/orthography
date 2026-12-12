"""Source design join and CPU dependency wheel acquisition, no responses or model execution."""
import hashlib
import json
import re
import sys
import tempfile
from collections import Counter
from pathlib import Path
from urllib.parse import quote
from aligned_source import ROOT,M,download,git_blob,project

SOURCE=ROOT/"results/aligned-source/aligned-source-20261212-01/source.json"
BLOB="04220b43f278aeb0e51145940b1cb7118a93ddad"

def key(name):
    # Author's analyses.py uses final underscore-delimited image token.
    # Ignore a filename extension only; do not use approximate string matching.
    b=Path(name).name.split("_")[-1]
    stem=Path(b).stem if Path(b).suffix.lower() in {".png",".jpg",".jpeg",".bmp"} else b
    if not re.fullmatch(r"[a-z]+[a-z0-9-]*",stem,re.I):
        raise ValueError("unverified image token grammar")
    return stem

def join(domain,rows,assets):
    lookup={}
    for a in assets:
        k=key(a["name"])
        if k in lookup:raise ValueError("asset token collision")
        lookup[k]=a
    matched=[];missing=[];bad=0
    for _,_,name,category,_ in rows:
        k=key(name)
        a=lookup.get(k)
        if a is None:
            if len(missing)<10:missing.append(k)
            continue
        if a["category"]!=category:bad+=1;continue
        matched.append(a["sha256"])
    complete=len(matched)==len(rows)==len(assets) and len(set(matched))==len(assets)
    return {"matched":len(matched),"opportunities":len(rows),"unique":len(set(matched)),
            "mismatched_category":bad,"unresolved_token_examples":missing,
            "complete_bijection":bool(complete),"asset_order_sha256":hashlib.sha256("\n".join(matched).encode()).hexdigest()}

def mapping(dest):
    raw=SOURCE.read_bytes()
    if git_blob(raw)!=BLOB:raise ValueError("source blob")
    src=json.loads(raw)
    if src["human_outcome_values_read"] or src["protected_outcomes_read"]:raise ValueError("source status")
    out={"status":"SOURCE_DESIGN_ONLY","source_blob":BLOB,"human_outcome_values_read":False,
         "protected_outcomes_read":False,"independent_qualified":False,"domains":{}}
    with tempfile.TemporaryDirectory() as t:
        for k,v in M["domains"].items():
            rows=[]
            try:
                for i,f in enumerate(v["files"]):
                    path=Path(t)/"design.csv"
                    url=f"https://raw.githubusercontent.com/{M['repo']}/{M['commit']}/"+quote(f["path"],safe="/")
                    sha=download(url,path,f["size"])
                    b=path.read_bytes()
                    if git_blob(b)!=f["blob"] or sha!=src["domains"][k]["design"][i]["sha256"]:
                        raise ValueError("trial source drift")
                    rec=join(k,project(b),src["domains"][k]["assets"])
                    rows.append({"group":i,**rec})
                out["domains"][k]={"groups":rows,"all_complete":all(x["complete_bijection"] for x in rows),
                                    "matched":sum(x["matched"] for x in rows)}
            except Exception as e:out["domains"][k]={"exception":type(e).__name__,"error":str(e)[:100]}
    Path(dest).write_text(json.dumps(out,indent=2,allow_nan=False)+"\n")

if __name__=="__main__":mapping(sys.argv[1])
