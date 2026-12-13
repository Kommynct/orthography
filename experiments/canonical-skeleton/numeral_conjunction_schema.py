"""Pinned source-only numeral schema audit; no participant row or MAT payload decoding."""
import hashlib
import json
import re
import subprocess
import sys
import tempfile
import urllib.error
import zipfile
from collections import Counter, deque
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path, PurePosixPath

from recognition_sources import file_meta, get, next_page, role_info
from numeral_conjunction_source import osf_url
from learned_identity_schema import csv_schema
from peto_source_schema import error

ROOT=Path(__file__).parent
PRIOR=ROOT/"results/numeral-conjunction-source/numeral-conjunction-source-20261212-01/source.json"
PRIOR_BLOB="3e647af126b19bb9465c1e803793696f378f0724"
GARRETT="8sgy3"
SAMPLE_IDS={"ah48u","6gd8k","nws3k","ycag8","b9rf5","612d9a69af610c0067dfcb46","612d9a74ab8bca006aedc85b"}
FIG_ID=44511569
FIG_SIZE=1361838
FIG_MD5="420cc8e559f0870eb72d23069a285bcf"
SIGNALS=re.compile(r"(?i)\b(?:readtable|readmatrix|readcell|csvread|textscan|fopen|load|save|writetable|csvwrite|dlmread|Screen|DrawFormattedText|DrawText|TextFont|TextSize|MakeTexture|DrawTexture|GetSecs|KbCheck|GetMouse|response|resp|choice|selected|target|stim(?:ulus|uli)?|contrast|correct|trial|confusion|font|wheel|threshold|noise|arabic|chinese|thai|dots|numeral)\b")
FIELD=re.compile(r"\b[A-Za-z_]\w*\.[A-Za-z_]\w*\b")
IDENT=re.compile(r"[A-Za-z_][A-Za-z0-9_]{0,100}")
GROUP_WORDS=("arabic","chinese","thai","dots","english","experiment","data","analysis","script","stimuli","response","raw","code","behavior","behaviour","training","practice")

def require(ok,msg):
    if not ok:raise ValueError(msg)

def prior_manifest():
    raw=PRIOR.read_bytes()
    require(hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()==PRIOR_BLOB,"prior blob")
    j=json.loads(raw)
    require(j["status"]=="NEW_NUMERAL_CONJUNCTION_METADATA_PARTIAL" and not j["human_outcome_values_read"] and not j["protected_outcomes_read"] and not j["stimuli_downloaded"],"prior status")
    g=j["sources"]["garrett"]; k=j["sources"]["karami"]
    require(g["root"]==GARRETT and g["pages"]==32 and len(g["files"])==206 and not g["complete"] and not g["errors"],"Garrett prior")
    require(k["complete"] and k["article_id"]==21268509 and k["files"]==[{"id":FIG_ID,"size":FIG_SIZE,"extension":".zip","md5":FIG_MD5}],"Figshare prior")
    pins=g["files"]
    require(len({m["public_file_id"] for m in pins})==len(pins),"unique prior IDs")
    selected=[m for m in pins if m["extension"] in {".m",".r"} or m["public_file_id"] in SAMPLE_IDS]
    require(len(selected)==41 and {m["public_file_id"] for m in selected if m["extension"]==".csv"}==SAMPLE_IDS,"sample membership")
    require(sum(m["size"] for m in selected)<10_000_000 and all(type(m["size"]) is int and 0<m["size"]<2_000_000 and re.fullmatch(r"[a-f0-9]{64}",m["sha256"] or "") for m in selected),"sample size/hash")
    return pins,selected

def group_hints(name):
    return [word for word in GROUP_WORDS if word in name.lower()]

def full_inventory(prior,fetch=get):
    queue=deque([("children",GARRETT,f"https://api.osf.io/v2/nodes/{GARRETT}/children/?page[size]=100",(),()),
                 ("storage",GARRETT,f"https://api.osf.io/v2/nodes/{GARRETT}/files/osfstorage/?page[size]=100",(),())])
    seen=set(); nodes={GARRETT}; files=[]; errors=[]
    while queue and len(seen)<96 and len(files)<1200:
        kind,node,url,parts,roles=queue.popleft()
        if url in seen:continue
        seen.add(url)
        try:j=fetch(osf_url(url))
        except urllib.error.HTTPError as exc:
            errors.append({"kind":kind,"http":exc.code});continue
        except Exception as exc:
            errors.append({"kind":kind,"exception":type(exc).__name__});continue
        for v in j.get("data",[]):
            a=v.get("attributes",{})
            if kind=="children":
                n=v.get("id","")
                if re.fullmatch(r"[a-z0-9]{5,24}",n) and a.get("public") and n not in nodes:
                    nodes.add(n)
                    queue.extend([("children",n,f"https://api.osf.io/v2/nodes/{n}/children/?page[size]=100",(),()),
                                  ("storage",n,f"https://api.osf.io/v2/nodes/{n}/files/osfstorage/?page[size]=100",(),())])
            elif a.get("kind")=="folder":
                link=v.get("relationships",{}).get("files",{}).get("links",{}).get("related",{})
                href=link.get("href") if isinstance(link,dict) else link
                if not isinstance(href,str):
                    errors.append({"kind":"folder","exception":"MissingLink"});continue
                name=a.get("name","")
                _,r=role_info(name)
                queue.append(("storage",node,href,parts+(name,),tuple(sorted(set(roles+tuple(r))))))
            elif a.get("kind")=="file":
                m=file_meta(v,node,list(roles))
                name=a.get("name","")
                folder_digest=hashlib.sha256(json.dumps([node,*parts],ensure_ascii=False,separators=(",",":")).encode()).hexdigest()
                m["folder_sha256"]=folder_digest
                m["folder_hints"]=group_hints("/".join(parts))
                m["name_hints"]=group_hints(name)
                # Public program filenames only; participant data filenames are never exported.
                if m["extension"] in {".m",".r",".py",".js",".html",".md",".txt"} and re.fullmatch(r"[A-Za-z0-9_. -]{1,160}",name):
                    m["source_name"]=name
                files.append(m)
                if len(files)>=1200:break
        nxt=next_page(j)
        if nxt:queue.append((kind,node,nxt,parts,roles))
    idx={m["public_file_id"]:m for m in files}
    old_mismatch=[]
    for m in prior:
        match=idx.get(m["public_file_id"])
        if match is None or any(match.get(k)!=m.get(k) for k in ("node","size","sha256","extension","role_hints")):
            old_mismatch.append(m["public_file_id"])
    counts=Counter(m["extension"] for m in files)
    return {"root":GARRETT,"pages":len(seen),"nodes":sorted(nodes),"file_count":len(files),"extensions":dict(counts),
            "files":files,"prior_verified":len(prior)-len(old_mismatch),"prior_mismatches":old_mismatch,
            "errors":errors,"remaining_pages":len(queue),
            "complete":not queue and not errors and not old_mismatch and len(idx)==len(files) and len(files)<1200,
            "outcomes_read":False}

def acquire(url,dest,size,sha256=None,md5=None):
    subprocess.run(["curl","--fail","--silent","--show-error","--location","--proto","=https","--proto-redir","=https",
                    "--max-time","45","--max-filesize",str(size),"--output",str(dest),url],check=True,capture_output=True)
    raw=dest.read_bytes()
    require(len(raw)==size,"original source hash/size")
    if sha256 is not None:require(hashlib.sha256(raw).hexdigest()==sha256,"original source hash/size")
    if md5 is not None:require(hashlib.md5(raw).hexdigest()==md5,"original source MD5")
    return raw

def static_lines(text,extension=".m"):
    """Conservatively isolate code from strings and comments; do not export literals."""
    quote=None
    block_comment=False
    for line_no,line in enumerate(text.splitlines(),1):
        out=[]
        literal_signals=[]
        if block_comment:
            if line.strip()=="%}":block_comment=False
            continue
        if quote is None and extension==".m" and line.strip()=="%{":
            block_comment=True
            continue
        i=0
        while i<len(line):
            c=line[i]
            if quote is not None:
                if extension==".r" and c=="\\":
                    i+=2
                    continue
                if c==quote:
                    if extension==".m" and i+1<len(line) and line[i+1]==quote:
                        i+=2
                        continue
                    quote=None
                i+=1
                continue
            if c==("%" if extension==".m" else "#"):
                break
            if c in {"'",'"'}:
                # MATLAB adjacent apostrophes following an expression are transpose.
                if extension==".m" and c=="'" and i>0 and re.fullmatch(r"[\w)\]}.]",line[i-1]):
                    out.append(" ")
                    i+=1
                    continue
                # Retain only explicit allowlisted command labels, not arbitrary literals.
                match=re.match(r"['\"]([A-Za-z]+)['\"]",line[i:])
                if match and SIGNALS.fullmatch(match[1]):
                    literal_signals.append(match[1].lower())
                quote=c
                out.append(" ")
                i+=1
                continue
            out.append(c)
            i+=1
        yield line_no,"".join(out),literal_signals

def static_code(raw,extension=".m"):
    require(len(raw)<=100_000,"static code bound")
    text=raw.decode("utf-8-sig")
    signals=Counter(); fields=Counter(); statements=[]
    for line_no,line,literal_signals in static_lines(text,extension):
        matches=SIGNALS.findall(line)+literal_signals
        if not matches:continue
        signals.update(x.lower() for x in matches)
        fields.update(FIELD.findall(line))
        # Only tokens and syntactic facts, never arbitrary string literals, comments or numeric arrays.
        identifiers=[v for v in IDENT.findall(line) if SIGNALS.search(v)]
        column_refs=re.findall(r"\b([A-Za-z_]\w*)\s*\(\s*:\s*,\s*([0-9]{1,3})\s*\)",line)
        if len(statements)<150:
            statements.append({"line":line_no,"signals":sorted(set(x.lower() for x in matches)),
                               "field_refs":sorted(set(FIELD.findall(line)))[:30],
                               "column_refs":[[a,int(b)] for a,b in column_refs][:20],
                               "identifiers":sorted(set(identifiers))[:30]})
    return {"line_count":len(text.splitlines()),"signals":dict(signals),"field_refs":dict(fields.most_common(100)),
            "statement_index":statements,"source_executed":False}

def sample_one(m,root):
    ident=m["public_file_id"]
    meta={k:m[k] for k in ("public_file_id","extension","size","sha256","role_hints")}
    try:
        raw=acquire(f"https://osf.io/download/{ident}/",root/ident,m["size"],sha256=m["sha256"])
        if m["extension"]==".csv":
            result,_=csv_schema(raw)
        else:
            result=static_code(raw,m["extension"])
        return dict(meta,**result),None
    except Exception as exc:
        return None,error(ident,exc)

def zip_directory(path):
    with zipfile.ZipFile(path) as z:
        infos=z.infolist()
        require(len(infos)<=2000 and sum(x.file_size for x in infos)<=200_000_000,"zip bounds")
        files=[]
        for x in infos:
            if x.is_dir():continue
            p=PurePosixPath(x.filename)
            require(not p.is_absolute() and ".." not in p.parts and "\\" not in x.filename,"zip path")
            ext,roles=role_info(p.name)
            files.append({"extension":ext,"bytes":x.file_size,"compressed":x.compress_size,
                          "crc32":f"{x.CRC:08x}","role_hints":sorted(set(roles+group_hints(str(p)))),
                          "path_sha256":hashlib.sha256(x.filename.encode()).hexdigest(),
                          **({"source_name":p.name} if ext in {".m",".r",".py",".md",".txt"} and re.fullmatch(r"[A-Za-z0-9_. -]{1,160}",p.name) else {})})
        return {"members":files,"file_count":len(files),"extensions":dict(Counter(x["extension"] for x in files)),
                "members_opened":0,"total_uncompressed_bytes":sum(x["bytes"] for x in files)}

def inspect():
    report={"status":"NUMERAL_CONJUNCTION_SCHEMA_PARTIAL","prior_blob":PRIOR_BLOB,
            "human_outcome_values_read":False,"protected_outcomes_read":False,"stimuli_decoded":False,
            "independent_qualified":False,"garrett_samples":[],"errors":[]}
    try:
        prior,selected=prior_manifest()
        report["inventory"]=full_inventory(prior)
        with tempfile.TemporaryDirectory() as t,ThreadPoolExecutor(max_workers=4) as pool:
            root=Path(t)
            results=list(pool.map(lambda m:sample_one(m,root),selected))
            for result,err in results:
                if err:report["errors"].append(err)
                else:report["garrett_samples"].append(result)
            try:
                p=root/"karami.zip"
                raw=acquire(f"https://api.figshare.com/v2/file/download/{FIG_ID}",p,FIG_SIZE,md5=FIG_MD5)
                report["karami_zip"]={"id":FIG_ID,"size":FIG_SIZE,"md5":FIG_MD5,"sha256":hashlib.sha256(raw).hexdigest(),**zip_directory(p)}
            except Exception as exc:
                report["errors"].append(dict(error(str(FIG_ID),exc),source="karami"))
        if report["inventory"]["complete"] and len(report["garrett_samples"])==len(selected) and "karami_zip" in report and not report["errors"]:
            report["status"]="NUMERAL_CONJUNCTION_SCHEMA_ONLY"
    except Exception as exc:
        report["exception"]=type(exc).__name__
    return report

if __name__=="__main__":
    Path(sys.argv[1]).write_text(json.dumps(inspect(),indent=2,allow_nan=False)+"\n")
