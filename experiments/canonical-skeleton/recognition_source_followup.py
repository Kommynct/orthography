"""Source-only followup. Read selected documentation, never response values."""
import csv, hashlib, json, re, subprocess, sys, tempfile, urllib.request, urllib.error, zipfile
from pathlib import Path, PurePosixPath
from collections import Counter
from recognition_sources import role_info

PRIOR=Path(__file__).parent/"results/recognition-source/recognition-source-20261212-01/source.json"
DOC_IDS={"bszy5","a3qw7","s5mg7","7jzeh","57p6d","u3h4b","t94wm","4v3sz","v3csp","g7wes","c46az","x7ebc"}
SOURCE_ZIP="vu6pq"
FIGSHARE="https://api.figshare.com/v2/articles/31026025"
KANJI=["https://lars.yencken.org/datasets/kanji-confusion/kanjitester_responses_2010_04_22.yaml.bz2","https://lars.yencken.org/datasets/kanji-confusion/kanjitester_users_2010_04_22.yaml.bz2"]

def fetch(url, max_bytes=2_000_000):
    req=urllib.request.Request(url,headers={"User-Agent":"orthography-public-source-audit/1","Accept":"application/json"})
    with urllib.request.urlopen(req,timeout=30) as f:
        b=f.read(max_bytes+1)
    if len(b)>max_bytes:raise ValueError("metadata bound")
    return json.loads(b)

def figshare():
    j=fetch(FIGSHARE)
    files=[]
    for f in j.get("files",[]):
        ext,roles=role_info(f.get("name",""))
        files.append({"id":f.get("id"),"extension":ext,"role_hints":roles,"size":f.get("size"),"computed_md5":f.get("computed_md5"),"supplied_md5":f.get("supplied_md5"),"is_link_only":f.get("is_link_only")})
    return {"id":j.get("id"),"title":j.get("title"),"doi":j.get("doi"),"version":j.get("version"),"published_date":j.get("published_date"),"license":j.get("license",{}).get("name"),"files":files,"outcomes_read":False}

def download(m,root):
    ident=m["public_file_id"];size=m["size"]
    if not re.fullmatch(r"[a-z0-9]{5,24}",ident) or not isinstance(size,int) or not 0<size<=25_000_000:
        raise ValueError("source manifest")
    p=root/ident
    subprocess.run(["curl","--fail","--silent","--show-error","--location","--proto","=https","--proto-redir","=https","--max-time","90","--max-filesize",str(size),"--output",str(p),f"https://osf.io/download/{ident}/"],check=True,capture_output=True)
    with p.open("rb") as f:sha=hashlib.file_digest(f,"sha256").hexdigest()
    if p.stat().st_size!=size or sha!=m["sha256"]:raise ValueError("source hash/size")
    return p

def csv_header(m,root):
    p=download(m,root)
    with p.open(encoding="utf-8-sig",newline="") as f:
        line=f.readline(8192)
    if not line.endswith(("\n","\r")):raise ValueError("header bound")
    h=next(csv.reader([line]))
    if len(h)>400 or any(len(c)>120 for c in h):raise ValueError("header shape")
    # Column names only; never read or export participant rows.
    if not all(re.fullmatch(r"[A-Za-z0-9_. :()/+-]*",c) for c in h):raise ValueError("non-schema-like header")
    return h

def metadata_zip(p):
    with zipfile.ZipFile(p) as z:
        entries=[x for x in z.infolist() if not x.is_dir()]
        if len(entries)>4000 or sum(x.file_size for x in entries)>300_000_000:raise ValueError("archive bound")
        counts=Counter()
        for x in entries:
            q=PurePosixPath(x.filename)
            if q.is_absolute() or ".." in q.parts:raise ValueError("archive path")
            counts[q.suffix.lower()]+=1
        return {"entries":len(entries),"extensions":dict(counts),"uncompressed_size":sum(x.file_size for x in entries),"members_opened":False}

def loaiza():
    j=json.loads(PRIOR.read_text())["loaiza"]
    result={"documents":[],"csv_schemas":[],"stimulus_archive":None,"outcome_values_read":False}
    with tempfile.TemporaryDirectory() as t:
        root=Path(t)
        for m in j["files"]:
            ident=m["public_file_id"]
            try:
                if ident in DOC_IDS:
                    p=download(m,root);raw=p.read_text(encoding="utf-8-sig")
                    if m["extension"] in (".txt",".md"):
                        lines=[{"line":n,"text":l[:400]} for n,l in enumerate(raw.splitlines(),1) if not re.search(r"\b(?:accuracy|mean|sd)\s*[=:]\s*\d",l,re.I)]
                    else:
                        lines=[{"line":n,"text":l[:400]} for n,l in enumerate(raw.splitlines(),1) if re.search(r"read\.csv|read_csv|read\.table|read_delim|response|choice|target|lure|foil|stim|shape|correct|trial|select\(",l,re.I)]
                    result["documents"].append({"id":ident,"sha256":m["sha256"],"lines":lines[:100]})
                elif m["extension"]==".csv":
                    result["csv_schemas"].append({"id":ident,"sha256":m["sha256"],"header":csv_header(m,root),"rows_opened":0})
                elif ident==SOURCE_ZIP:
                    result["stimulus_archive"]={"id":ident,"sha256":m["sha256"],**metadata_zip(download(m,root))}
            except Exception as e:result.setdefault("errors",[]).append({"id":ident,"exception":type(e).__name__})
    return result

def kanji():
    out=[]
    for u in KANJI:
        try:
            with urllib.request.urlopen(urllib.request.Request(u,method="HEAD"),timeout=30) as r:
                out.append({"url":u,"http":r.status,"bytes":r.headers.get("Content-Length"),"content_type":r.headers.get("Content-Type")})
        except urllib.error.HTTPError as e:out.append({"url":u,"http":e.code})
        except Exception as e:out.append({"url":u,"exception":type(e).__name__})
    return out

def main(output):
    result={"status":"SOURCE_SCHEMA_ONLY","human_outcome_values_read":False,"protected_outcomes_read":False,"independent_qualified":False}
    for name,fn in [("wyllie",figshare),("loaiza",loaiza),("yencken",kanji)]:
        try:result[name]=fn()
        except urllib.error.HTTPError as e:result[name]={"http":e.code}
        except Exception as e:result[name]={"exception":type(e).__name__}
    Path(output).write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")
if __name__=="__main__":main(sys.argv[1])
