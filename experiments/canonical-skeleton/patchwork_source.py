"""Patchwork source-only audit: exact Git objects, workbook headers, no outcomes."""
import hashlib
import io
import json
import re
import sys
import subprocess
import tempfile
import urllib.parse
import urllib.request
import zipfile
from pathlib import Path
from collections import Counter
from defusedxml.ElementTree import fromstring

REPO="feature-blindness/patchwork"
COMMIT="f6d40d96375c79a60a2fbbcac42b9e02a2e4c741"
TREE="e8532bfcb46cf793947aaba0517a0996bb90246d"
DATA="f843179c6134d428c065897b89804e37557e6ac3"
STIM="a3a580ad1d2711236d9365d26098988ca3e22ba2"
API=f"https://api.github.com/repos/{REPO}/git/trees/"
NS="{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
R="{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"
P="{http://schemas.openxmlformats.org/package/2006/relationships}"
FIELD=re.compile(r"^(?:subject|subj|participant|id|user|worker|trial|block|phase|condition|experiment|session|test|train|stimulus|stim|image|img|file|filename|category|cat|target|correct|answer|response|resp|key|choice|accuracy|acc|rt|reaction|time|type|shape|color|colour|patch|segment|size|index|number|position|label|order|feedback|congruen|error|selected|actual|expected|data|name|trialtype|subjectid|participantid|testtype|groundtruth)[a-z0-9 _./():+-]{0,60}$",re.I)

def blob_sha(b):
    return hashlib.sha1(f"blob {len(b)}\0".encode()+b).hexdigest()

def fetch_blob(path,entry):
    limit=2_000_000
    url=f"https://raw.githubusercontent.com/{REPO}/{COMMIT}/"+urllib.parse.quote(path,safe="/")
    req=urllib.request.Request(url,headers={"User-Agent":"orthography-source-audit/1"})
    with urllib.request.urlopen(req,timeout=45) as f:
        b=f.read(limit+1)
    if len(b)>limit or blob_sha(b)!=entry["sha"]:raise ValueError("blob mismatch")
    return b

def git(*args):
    return subprocess.check_output(["git",*args],stderr=subprocess.PIPE,timeout=180)

def tree(root,sha,recursive=False):
    args=["-C",str(root),"ls-tree","-z"]
    if recursive:args.append("-r")
    records=git(*args,sha).split(b"\0")
    out=[]
    for rec in records:
        if not rec:continue
        meta,path=rec.decode("utf-8").split("\t",1)
        mode,kind,blob=meta.split(" ")
        out.append({"mode":mode,"type":kind,"sha":blob,"path":path})
    return out

def workbook(b):
    with zipfile.ZipFile(io.BytesIO(b)) as z:
        if len(z.infolist())>300 or sum(x.file_size for x in z.infolist())>30_000_000:
            raise ValueError("workbook bound")
        wb=fromstring(z.read("xl/workbook.xml"))
        rel=fromstring(z.read("xl/_rels/workbook.xml.rels"))
        links={x.get("Id"):x.get("Target") for x in rel.iter(P+"Relationship") if x.get("Type","").endswith("/worksheet") and x.get("TargetMode")!="External"}
        ss=[]
        if "xl/sharedStrings.xml" in z.namelist():
            # Index shared strings internally, but only emit recognized field names in header.
            ss=["".join(t.text or "" for t in x.iter(NS+"t")) for x in fromstring(z.read("xl/sharedStrings.xml"))]
        out=[]
        for i,sh in enumerate(wb.iter(NS+"sheet"),1):
            path=links[sh.get(R+"id")]
            path=path.lstrip("/") if path.startswith("/") else "xl/"+path
            if not re.fullmatch(r"xl/worksheets/sheet[0-9]+\.xml",path):raise ValueError("sheet path")
            # Read XML structure but never retrieve outcome cells from data rows.
            root=fromstring(z.read(path))
            first=root.find(NS+"sheetData/"+NS+"row")
            cells=[]
            if first is not None:
                for c in first.findall(NS+"c"):
                    kind=c.get("t")
                    v=c.findtext(NS+"v","")
                    s=ss[int(v)] if kind=="s" and v else ("".join(t.text or "" for t in c.iter(NS+"t")) if kind=="inlineStr" else v if kind=="str" else "")
                    cells.append({"column":re.sub(r"\d+$","",c.get("r","")),"header":s if FIELD.fullmatch(s) else None,"type":kind or "numeric"})
            dim=root.find(NS+"dimension")
            name=sh.get("name","")
            out.append({"sheet_index":i,"sheet_name":name if re.fullmatch(r"(?:Sheet\d+|(?:Experiment|Data|Train|Test|Raw|Trial|Block|Summary|Accuracy)[ a-z0-9_-]{0,30})",name,re.I) else None,
                        "dimension":dim.get("ref") if dim is not None else None,"first_row":cells,
                        "row_elements":len(root.findall(NS+"sheetData/"+NS+"row")),"outcome_values_interpreted":0})
        return out

def audit(root,path):
    out={"status":"SOURCE_SCHEMA_ONLY","repo":REPO,"commit":COMMIT,"tree":TREE,"protected_outcomes_read":False,"human_outcome_values_read":False,"independent_qualified":False,"experiments":{}}
    data=tree(root,DATA,True)
    for e in data:
        if e["type"]!="blob" or not re.fullmatch(r"Experiment [1-5][ab]?/Experiment [1-5][ab]?\.xlsx",e["path"]):continue
        exp=e["path"].split("/")[0]
        try:
            b=fetch_blob("human_experiments/Data/"+e["path"],e)
            out["experiments"][exp]={"workbook_git_blob":e["sha"],"workbook_sha256":hashlib.sha256(b).hexdigest(),"sheets":workbook(b)}
        except Exception as exc:
            out["experiments"][exp]={"workbook_git_blob":e["sha"],"exception":type(exc).__name__}
    for e in tree(root,STIM):
        exp=e["path"]
        if exp not in out["experiments"] or e["type"]!="tree":continue
        try:
            assets=[v for v in tree(root,e["sha"],True) if v["type"]=="blob" and v["path"].lower().endswith(".png")]
            groups=Counter("/".join(v["path"].split("/")[:-1]) for v in assets)
            canonical=sorted((v["path"],v["sha"]) for v in assets)
            out["experiments"][exp]["stimuli"]={"tree":e["sha"],"count":len(assets),"groups":dict(groups),"manifest_sha256":hashlib.sha256(json.dumps(canonical,separators=(",",":")).encode()).hexdigest(),"first_paths":[x[0] for x in canonical[:8]],"last_paths":[x[0] for x in canonical[-8:]]}
        except Exception as exc:
            out["experiments"][exp]["stimuli"]={"exception":type(exc).__name__}
    Path(path).write_text(json.dumps(out,indent=2,allow_nan=False)+"\n")

def main(path):
    with tempfile.TemporaryDirectory() as t:
        root=Path(t)
        git("-C",t,"init","--quiet")
        git("-C",t,"-c","protocol.version=2","fetch","--quiet","--depth=1","--filter=blob:none",f"https://github.com/{REPO}.git",COMMIT)
        if git("-C",t,"rev-parse","FETCH_HEAD").decode().strip()!=COMMIT:raise ValueError("commit mismatch")
        if git("-C",t,"rev-parse","FETCH_HEAD^{tree}").decode().strip()!=TREE:raise ValueError("tree mismatch")
        for sub,expected in [("Data",DATA),("Stimuli",STIM)]:
            if git("-C",t,"rev-parse",f"FETCH_HEAD:human_experiments/{sub}").decode().strip()!=expected:raise ValueError("subtree mismatch")
        audit(root,path)

if __name__=="__main__":
    main(sys.argv[1])
