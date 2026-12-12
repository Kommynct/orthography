"""Exhaustive Greeble CSV headers and executed task flow; no response rows interpreted."""
import csv
import hashlib
import json
import re
import sys
import tempfile
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from defusedxml.ElementTree import fromstring
from recognition_source_followup import download
from recognition_sources import audit_osf
from training_source_followup import inventory

ROOT=Path(__file__).parent
OLD=ROOT/"results/training-source/training-source-20261212-01/source.json"
OLD_BLOB="c822a13c04da9babfb0c0b835a33d8cf246bfcc8"
NEW=ROOT/"results/training-source/training-source-20261212-02/source.json"
NEW_BLOB="d4f8311b3bc5c68f5c7404f19b2dd7ffaff66457"
SAFE_HEADER=re.compile(r"[A-Za-z0-9_. :()/+\[\]#?%-]{0,160}")

def verified_json(path,expected):
    b=path.read_bytes()
    if hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()!=expected:
        raise ValueError("prior blob mismatch")
    return json.loads(b)

def task_flow(raw):
    root=fromstring(raw)
    flow=root.find("Flow")
    routines=root.find("Routines")
    if flow is None or routines is None:raise ValueError("missing task flow")
    definitions={}
    for routine in routines.findall("Routine"):
        name=routine.attrib.get("name","")
        if name in definitions:raise ValueError("duplicate routine")
        elements=[]
        for comp in routine:
            if comp.tag not in ("KeyboardComponent","ImageComponent","TextComponent","CodeComponent","MouseComponent","SoundComponent"):continue
            params={p.attrib.get("name"):p.attrib.get("val","") for p in comp.findall("Param")}
            keep={"allowedKeys","correctAns","storeCorrect","store","forceEndRoutine","image","text","startType","startVal","stopType","stopVal","Begin Routine","Each Frame","End Routine","Begin Experiment","size","pos","units"}
            elements.append({"type":comp.tag,"name":comp.attrib.get("name",params.get("name","")),"params":{k:v[:2000] for k,v in params.items() if k in keep}})
        definitions[name]=elements
    entries=[]
    stack=[]
    for el in flow:
        name=el.attrib.get("name","")
        if el.tag=="LoopInitiator":
            p={x.attrib.get("name"):x.attrib.get("val","") for x in el.findall("Param")}
            entries.append({"start_loop":name,"params":{k:v[:1000] for k,v in p.items() if k in {"conditions","conditionsFile","nReps","loopType","Selected rows","seed"}}})
            stack.append(name)
        elif el.tag=="LoopTerminator":
            if not stack or stack.pop()!=name:raise ValueError("loop mismatch")
            entries.append({"end_loop":name})
        elif el.tag=="Routine":
            if name not in definitions:raise ValueError("undefined routine")
            entries.append({"routine":name,"loops":list(stack),"components":definitions[name]})
        else:raise ValueError("unexpected flow element")
    if stack:raise ValueError("unclosed loop")
    return entries

def schema(m):
    ident=m["public_file_id"]
    try:
        with tempfile.TemporaryDirectory() as tmp:
            p=download(m,Path(tmp))
            with p.open(encoding="utf-8-sig",newline="") as f:
                line=f.readline(65537)
            if len(line)>65536 or not line.endswith(("\n","\r")):raise ValueError("header bound")
            h=next(csv.reader([line]))
            if not 1<=len(h)<=600 or any(not SAFE_HEADER.fullmatch(c) for c in h):
                raise ValueError("header shape")
            return {"id":ident,"sha256":m["sha256"],"columns":h,"rows_opened":0}
    except Exception as e:
        return {"id":ident,"error":type(e).__name__}

def main(out):
    old=verified_json(OLD,OLD_BLOB);recent=verified_json(NEW,NEW_BLOB)
    candidates=old["diel_greeble_training"]["files"]
    csvs=[m for m in candidates if m["extension"]==".csv"]
    tasks=[m for m in candidates if m["extension"]==".psyexp"]
    if len(csvs)!=75 or len(tasks)!=7:raise ValueError("unexpected manifest size")
    # All previously uninspected CSVs plus known headers; do not read any data rows.
    prior={x["id"]:x for x in recent["diel_greeble_training"]["headers"]}
    pending=[m for m in csvs if m["public_file_id"] not in prior]
    with ThreadPoolExecutor(max_workers=6) as ex:
        headers=list(prior.values())+list(ex.map(schema,pending))
    expected={m["public_file_id"] for m in csvs}
    if {x["id"] for x in headers}!=expected or len(headers)!=75:raise ValueError("incomplete CSV universe")
    names={x["id"]:x["name"] for x in recent["diel_greeble_training"]["task_sources"] if x["name"].endswith(".psyexp")}
    flows=[]
    for m in tasks:
        ident=m["public_file_id"]
        with tempfile.TemporaryDirectory() as tmp:
            p=download(m,Path(tmp))
            flows.append({"id":ident,"name":names.get(ident),"sha256":m["sha256"],"flow":task_flow(p.read_bytes())})
    # Classify header sets, not outcomes. Do not expose row identifiers.
    groups=defaultdict(list)
    for x in headers:
        if "columns" in x:groups[tuple(x["columns"])].append(x["id"])
    schemas=[{"columns":list(k),"file_count":len(v),"ids":sorted(v)} for k,v in groups.items()]
    result={"status":"SOURCE_SCHEMA_ONLY","protected_outcomes_read":False,"human_outcome_values_read":False,
            "independent_qualified":False,"greeble":{"csv_count":75,"verified_headers":sum(len(v) for v in groups.values()),
            "schemas":schemas,"errors":[x for x in headers if "error" in x],"task_flows":flows}}
    for name,node in (("schmalz_aol","muhve"),):
        try:result[name]=audit_osf(node)
        except Exception as e:result[name]={"error":type(e).__name__}
    Path(out).write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")
if __name__=="__main__":main(sys.argv[1])
