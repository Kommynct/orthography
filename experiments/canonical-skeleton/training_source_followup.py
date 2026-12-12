"""Public task/stimulus metadata and header audit. No participant response values."""
import csv, hashlib, json, re, sys, tempfile, urllib.error, xml.etree.ElementTree as ET
from pathlib import Path, PurePosixPath
from collections import Counter, defaultdict
from recognition_sources import get, file_meta, next_page, role_info
from recognition_source_followup import download

PRIOR=Path(__file__).parent/"results/training-source/training-source-20261212-01/source.json"
ROOTS={"diel_greeble_training":"zsnkr","nomt_object_memory":"yaqs8"}
IMAGES={".png",".jpg",".jpeg",".bmp",".tif",".tiff"}
SOURCE={".psyexp",".r",".txt"}
SCHEMA=re.compile(r"^[A-Za-z0-9_. :()/+\[\]#?%-]*$")

def inventory(root):
    queue=[(f"https://api.osf.io/v2/nodes/{root}/files/osfstorage/?page[size]=100",())]
    seen=set(); files=[]; errors=[]
    while queue and len(seen)<96 and len(files)<1600:
        url,parents=queue.pop(0)
        if url in seen:continue
        seen.add(url)
        try:j=get(url)
        except urllib.error.HTTPError as e:errors.append({"http":e.code});continue
        except (OSError,ValueError,KeyError) as e:errors.append({"error":type(e).__name__});continue
        for v in j.get("data",[]):
            a=v.get("attributes",{});name=a.get("name","")
            if a.get("kind")=="folder":
                link=v.get("relationships",{}).get("files",{}).get("links",{}).get("related",{})
                href=link.get("href") if isinstance(link,dict) else link
                if isinstance(href,str):queue.append((href,parents+(name,)))
                else:errors.append({"error":"MissingLink"})
            elif a.get("kind")=="file":
                roles=sorted({role for parent in parents for role in role_info(parent)[1]})
                files.append((file_meta(v,root,roles),name,parents))
        nxt=next_page(j)
        if nxt:queue.append((nxt,parents))
    return files,{"pages":len(seen),"file_count":len(files),"complete":not queue and not errors,"errors":errors}

def header(m,p):
    raw=download(m,p)
    with raw.open(encoding="utf-8-sig",newline="") as f:s=f.readline(32769)
    if len(s)>32768 or not s.endswith(("\n","\r")):raise ValueError("header bound")
    cols=next(csv.reader([s],delimiter="\t" if m["extension"]==".tsv" else ","))
    if not 1<=len(cols)<=400 or any(len(c)>160 or not SCHEMA.fullmatch(c) for c in cols):raise ValueError("header shape")
    # Only column names, no row values or participant IDs.
    return cols

def psyexp(raw):
    if "<!DOCTYPE" in raw.upper() or "<!ENTITY" in raw.upper():raise ValueError("xml declaration")
    root=ET.fromstring(raw)
    result=[]
    for el in root.iter():
        if el.tag=="Param":
            name=el.attrib.get("name","")
            if re.search(r"key|condition|image|stim|correct|response|duration|nReps|loopType|file|start|stop|text|code",name,re.I):
                val=el.attrib.get("val","")
                result.append({"name":name,"value":val[:1200]})
        elif el.tag in ("Routine","LoopInitiator","LoopTerminator","KeyboardComponent","ImageComponent","TextComponent","CodeComponent","MouseComponent"):
            result.append({"element":el.tag,"name":el.attrib.get("name","")})
    return result[:300]

def doc(raw,ext):
    if ext==".psyexp":return psyexp(raw)
    pattern=r"read[._]?csv|read[._]?excel|read[._]?table|read[._]?xlsx|response|choice|target|correct|trial|stim|greeble|name|key|train|test|filter|select"
    return [{"line":n,"text":s[:500]} for n,s in enumerate(raw.splitlines(),1) if re.search(pattern,s,re.I)][:160]

def audit(name,root,prior):
    files,stats=inventory(root);old={m["public_file_id"]:m for m in prior[name]["files"]}
    result={**stats,"assets":[],"task_sources":[],"condition_files":[],"headers":[],"data_file_count":0,"errors_download":[],"outcome_values_read":False}
    groups=defaultdict(list)
    for m,filename,parents in files:
        ident=m["public_file_id"];ext=m["extension"]
        if ident in old and (old[ident]["sha256"]!=m["sha256"] or old[ident]["size"]!=m["size"]):
            result["errors_download"].append({"id":ident,"error":"manifest change"});continue
        if not ident or not m["sha256"]:continue
        if ext in IMAGES:
            result["assets"].append({**m,"name":filename,"directory":"/".join(parents)})
        elif ext==".xlsx":
            # Do not open any XLSX until task source certifies its role.
            result["condition_files"].append({**m,"name":filename if "raw" not in m["role_hints"] and "data" not in m["role_hints"] else None})
        elif ext in (".csv",".tsv"):
            groups[(parents,ext)].append(m)
            result["data_file_count"]+=1
    with tempfile.TemporaryDirectory() as t:
        path=Path(t)
        for m,filename,parents in files:
            ident=m["public_file_id"];ext=m["extension"]
            if not ident or ident not in old or ext not in SOURCE:continue
            if ext==".txt" and not re.search(r"readme|codebook|instruction",filename,re.I):continue
            if ext==".r" and not ("analysis" in m["role_hints"] or "script" in m["role_hints"] or "data" not in m["role_hints"]):continue
            try:
                raw=download(old[ident],path).read_text(encoding="utf-8-sig")
                result["task_sources"].append({"id":ident,"name":filename,"directory":"/".join(parents),"sha256":m["sha256"],"source":doc(raw,ext)})
            except Exception as e:result["errors_download"].append({"id":ident,"error":type(e).__name__})
        # Deterministic bounded representatives per folder and size. IDs only.
        selected=[]
        for key,ms in sorted(groups.items()):
            ms=sorted((m for m in ms if m["public_file_id"] in old),key=lambda m:(m["size"],m["public_file_id"]))
            if ms:
                selected.extend(ms[:1])
                if len(ms)>1:selected.extend(ms[-1:])
        for m in selected[:36]:
            ident=m["public_file_id"]
            try:result["headers"].append({"id":ident,"sha256":m["sha256"],"columns":header(old[ident],path),"rows_opened":0})
            except Exception as e:result["errors_download"].append({"id":ident,"error":type(e).__name__})
        result["header_candidate_count"]=len(selected)
    return result

def main(out):
    prior=json.loads(PRIOR.read_text())
    result={"status":"SOURCE_SCHEMA_ONLY","human_outcome_values_read":False,"protected_outcomes_read":False,"independent_qualified":False}
    for name,root in ROOTS.items():
        try:result[name]=audit(name,root,prior)
        except Exception as e:result[name]={"error":type(e).__name__}
    Path(out).write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")

if __name__=="__main__":main(sys.argv[1])
