"""Outcome-blind source schema and static task-linkage audit."""
import csv
import hashlib
import json
import re
import subprocess
import sys
import tempfile
import urllib.parse
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from learned_identity_source import SOURCES
from peto_source_schema import WORDS, workbook_structure, error

ROOT = Path(__file__).parent
PRIOR = ROOT/"results/learned-identity-source/learned-identity-source-20261212-01/source.json"
PRIOR_BLOB = "e88364e439666e50e84e1760c252e35a95f91d6c"
EXPECTED = {"jacoby": (8, 6), "diel": (241, 102)}
MAX_BYTES = 12_000_000
SAFE_WORDS = WORDS | set("greeble greebles family individual naming name named correctans corr psychopy frame started stopped onset keyresp resp keys stimulus stimfile imagefile imagepath feedback loop study learned category label participant session block trial order repetition repeat repetitions nreps face faces adaptive nonadaptive comparison testphase learningphase keypressed experiment duration initial final id index".split())
PARAMS = {"allowedKeys","correctAns","store","storeCorrect","forceEndRoutine","image","conditionsFile",
          "conditions","loopType","nReps","startVal","stopVal","units","size","ori","pos","selectedRows","name"}

def require(ok, message):
    if not ok:
        raise ValueError(message)

def manifest():
    raw = PRIOR.read_bytes()
    require(hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()==PRIOR_BLOB, "prior blob")
    source = json.loads(raw)
    require(source["status"]=="LEARNED_IDENTITY_METADATA_ONLY"
            and not source["human_outcome_values_read"] and not source["protected_outcomes_read"]
            and not source["stimuli_downloaded"], "prior source status")
    result = []
    for name, (total, expected) in EXPECTED.items():
        inv=source["sources"][name]["inventory"]
        require(inv["complete"] and not inv["errors"] and not inv["outcomes_read"]
                and len(inv["files"])==total and inv["file_count"]==total, "inventory membership")
        selected=[m for m in inv["files"] if m["extension"]==".csv" or
                  (name=="diel" and (m["extension"]==".psyexp" or
                  (m["extension"]==".xlsx" and m["role_hints"]==["experiment"])))]
        require(len(selected)==expected, "selected membership")
        for m in selected:
            require(m["node"]==SOURCES[name][0] and
                    re.fullmatch(r"[a-z0-9]{5,24}",m["public_file_id"] or "") and
                    re.fullmatch(r"[a-f0-9]{64}",m["sha256"] or "") and
                    type(m["size"]) is int and 0<m["size"]<=4_000_000, "source pin")
            result.append(dict(m,source=name))
    require(len({m["public_file_id"] for m in result})==len(result), "unique file IDs")
    require(sum(m["size"] for m in result)<=MAX_BYTES, "total byte bound")
    return result

def download(m, root):
    ident=m["public_file_id"]
    query=urllib.parse.urlsplit(SOURCES[m["source"]][2]).query
    url=f"https://osf.io/download/{ident}/"+("?"+query if query else "")
    p=root/ident
    subprocess.run(["curl","--fail","--silent","--show-error","--location","--proto","=https",
                    "--proto-redir","=https","--max-time","45","--max-filesize",str(m["size"]),
                    "--output",str(p),url],check=True,capture_output=True)
    require(p.stat().st_size==m["size"] and hashlib.sha256(p.read_bytes()).hexdigest()==m["sha256"],
            "original source hash/size")
    return p

def masked(value):
    if len(value)>180:
        return None
    value=re.sub(r"(?<=[a-z])(?=[A-Z])","_",value)
    tokens=re.findall(r"[A-Za-z]+|[0-9]+",value.lower())
    if not any(x in SAFE_WORDS for x in tokens):
        return None
    return "_".join(x if x in SAFE_WORDS else "#" if x.isdigit() else "?" for x in tokens)

def csv_schema(raw):
    end=re.search(rb"\r\n|\r|\n",raw[:65537])
    require(end is not None and 0<end.start()<=65536,"first-record bound")
    line=raw[:end.start()]
    header=line.decode("utf-8-sig")
    candidates=[]
    for delim in (",",";","\t","|"):
        try:
            fields=next(csv.reader([header],delimiter=delim,strict=True))
        except csv.Error:
            continue
        if 2<=len(fields)<=2000:
            hints=[masked(v) for v in fields]
            candidates.append((sum(v is not None for v in hints),len(fields),delim,fields,hints))
    require(bool(candidates),"unrecognized first-record delimiter")
    candidates.sort(key=lambda x:(x[0],x[1]),reverse=True)
    n,width,delim,fields,hints=candidates[0]
    physical=len(re.findall(rb"\r\n|\r|\n",raw))+int(bool(raw) and raw[-1:] not in (b"\r",b"\n"))
    result={"physical_record_count":physical,"header_sha256":hashlib.sha256(line).hexdigest(),
            "columns":width,"recognized_header_fields":n,"delimiter":repr(delim),
            "masked_header":hints,"participant_data_rows_interpreted":0}
    return result,set(fields)

def static_value(value):
    if value is None or len(value)>180 or value.startswith(("/", "\\")) or ".." in value:
        return None
    # Only literal configuration fragments / simple variable references; never code bodies.
    if not re.fullmatch(r"[A-Za-z0-9_$ .,'\"/\\\[\]()+:-]*",value):
        return None
    if re.match(r"^[A-Za-z]:",value):
        return None
    return value

def static_name(value):
    return value if value and re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]{0,100}",value) else None

def task_schema(raw):
    require(len(raw)<=500_000 and b"<!DOCTYPE" not in raw.upper()
            and b"<!ENTITY" not in raw.upper(),"static XML bound")
    root=ET.fromstring(raw)
    require(root.tag=="PsychoPy2experiment","PsychoPy root")
    components=[]
    for routine in root.iter("Routine"):
        rname=static_name(routine.get("name"))
        for comp in routine:
            tag=comp.tag
            if tag not in {"KeyboardComponent","ImageComponent","TextComponent","MouseComponent"}:
                continue
            settings={p.get("name"):static_value(p.get("val")) for p in comp
                      if p.tag=="Param" and p.get("name") in PARAMS}
            name=static_name(comp.get("name") or settings.get("name"))
            components.append({"routine":rname,"kind":tag,"name":name,"settings":settings})
    loops=[]
    for loop in root.iter("LoopInitiator"):
        settings={p.get("name"):static_value(p.get("val")) for p in loop
                  if p.tag=="Param" and p.get("name") in PARAMS}
        loops.append({"name":static_name(loop.get("name") or settings.get("name")),"settings":settings})
    return {"components":components,"loops":loops,
            "code_components_ignored":sum(1 for _ in root.iter("CodeComponent")),
            "task_code_executed":False}

def selected_key_links(fields, tasks):
    linked=[]
    for task in tasks:
        for comp in task["components"]:
            name=comp["name"]
            if comp["kind"]=="KeyboardComponent" and name and name+".keys" in fields:
                linked.append({"task_id":task["id"],"routine":comp["routine"],"component":name,
                               "correctness_field_present":name+".corr" in fields,
                               "rt_field_present":name+".rt" in fields})
    return linked

def inspect_one(m, root):
    ident=m["public_file_id"]
    meta={"source":m["source"],"id":ident,"extension":m["extension"],
          "size":m["size"],"sha256":m["sha256"],"role_hints":m["role_hints"]}
    try:
        path=download(m,root)
        if m["extension"]==".csv":
            result,fields=csv_schema(path.read_bytes())
        elif m["extension"]==".psyexp":
            result=task_schema(path.read_bytes())
            fields=set()
        elif m["extension"]==".xlsx":
            result=workbook_structure(path)
            fields=set()
        else:
            raise ValueError("unexpected extension")
        return dict(meta,**result),fields,None
    except Exception as exc:
        return None,set(),dict(error(ident,exc),source=m["source"],extension=m["extension"])

def inspect():
    report={"status":"LEARNED_IDENTITY_SCHEMA_PARTIAL","prior_blob":PRIOR_BLOB,
            "human_outcome_values_read":False,"protected_outcomes_read":False,
            "stimuli_downloaded":False,"independent_qualified":False,"files":[],"errors":[]}
    try:
        files=manifest()
        report["expected_files"]=len(files)
        report["expected_bytes"]=sum(m["size"] for m in files)
        with tempfile.TemporaryDirectory() as t, ThreadPoolExecutor(max_workers=4) as pool:
            root=Path(t)
            results=list(pool.map(lambda m:inspect_one(m,root),files))
        tasks=[r for r,_,_ in results if r and r["extension"]==".psyexp"]
        for result,fields,err in results:
            if err is not None:
                report["errors"].append(err)
                continue
            if result["source"]=="diel" and result["extension"]==".csv":
                result["exact_task_keyboard_field_links"]=selected_key_links(fields,tasks)
            report["files"].append(result)
        report["status"]="LEARNED_IDENTITY_SCHEMA_ONLY" if len(report["files"])==len(files) and not report["errors"] else "LEARNED_IDENTITY_SCHEMA_PARTIAL"
    except Exception as exc:
        report["exception"]=type(exc).__name__
    return report

if __name__=="__main__":
    Path(sys.argv[1]).write_text(json.dumps(inspect(),indent=2,allow_nan=False)+"\n")
