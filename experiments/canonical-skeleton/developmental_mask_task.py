"""Static task-role audit using exact files in the prior partial inventory."""
import hashlib
import json
import re
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path

from developmental_mask_source import ROOT, NODE, LEDGERS, LEDGER_BLOBS, PRIOR_HASH, require, sha, probe_script, SCRIPTS, INDEXED, manifest, PRIOR
from learned_identity_schema import task_schema, static_name, static_value
from new_recognition_schema import download
from trove_file_discovery import ledger_matches

PREVIOUS=ROOT/"experiments/canonical-skeleton/results/recognition-task-provenance/recognition-task-provenance-20261213-developmental-mask/source.json"
PREVIOUS_SHA="f51be5a8b8ef21ea79bcf0bf7e9e5e467c2b45ddaf7a7a9239335f13e7f67171"
TASKS=("fe6ch","cxhmu","6q7mz","tcu74","wn4y5","nja4z")
SELECTED={**dict.fromkeys(TASKS,".psyexp"),**dict.fromkeys(SCRIPTS,".r")}
# Only static component configuration, not instruction prose, code or subject values.
EXTRA_PARAMS=("startType","stopType","startVal","stopVal","timeRelativeTo","size","pos","units",
              "opacity","contrast","interpolate","colorSpace","font","letterHeight","store","storeCorrect")
TASK_TERMS={
    "identity":r"(?i)\b(?:identity|identify|recognition|letter|digit|symbol|shape|character|animal)\b|文字|数字|形|動物",
    "location":r"(?i)\b(?:left|right|location|position|side)\b|左|右|位置",
    "visibility":r"(?i)\b(?:visible|visibility|awareness|seen|unseen|confidence|clear|clarity)\b|見え|見える|意識|確信",
    "same_different":r"(?i)\b(?:same|different|match|mismatch)\b|同じ|違う|異なる",
    "color":r"(?i)\b(?:color|colour|red|green|blue)\b|色|赤|青|緑",
    "orientation":r"(?i)\b(?:orientation|vertical|horizontal|direction)\b|向き|縦|横|方向",
}

def plan(prior,previous,ledgers):
    pins=manifest(prior)
    require(previous["status"]=="DEVELOPMENTAL_MASK_SOURCE_ONLY"
            and previous["project"]==NODE and previous["prior_sha256"]==PRIOR_HASH
            and previous["decision"]=="incomplete_inventory_no_payload"
            and previous["metadata_requests"]==18
            and previous["scripts"]==[] and previous["errors"]==[],"previous disposition")
    for k in ("participant_payloads_downloaded","human_outcome_values_interpreted","protected_outcomes_read","independent_qualified","code_executed"):
        require(previous[k] is False,"previous exposure")
    inv=previous["inventory"]
    require(inv["complete"] is False and inv["outcomes_read"] is False and inv["file_count"]==70
            and len(inv["files"])==70 and inv["errors"]==[{"node":NODE,"kind":"storage","exception":"OSError"}],
            "partial inventory scope")
    authors=previous["citation"]["author_names"]
    require(previous["citation"]["id"]==NODE and authors==["Ryoichi Watanabe","Yusuke Moriguchi"]
            and not previous["citation_ledger_matches"],"source citation")
    terms=[NODE,previous["registration_index"],previous["citation"]["title"],
           "10.17605/OSF.IO/RQEHK",*[x.split()[-1] for x in authors],*INDEXED,*TASKS]
    require(not ledger_matches(terms,[ledger.casefold() for ledger in ledgers]),"possible ledger match")
    found={}
    for f in inv["files"]:
        k=f["public_file_id"]
        if k in set(INDEXED)|set(SELECTED):
            require(k not in found,"duplicate exact source ID")
            found[k]=f
    require(set(found)==set(INDEXED)|set(SELECTED),"exact file subset completeness")
    for k,f in found.items():
        require(f["node"]==NODE and f["extension"]=={**INDEXED,**SELECTED}[k]
                and type(f["size"]) is int and 0<f["size"]<=200000
                and re.fullmatch(r"[0-9a-f]{64}",f["sha256"]),"source metadata pin")
        if k in INDEXED:
            require(f["sha256"]==pins[k]["sha256_versions"][0],"prior index digest parity")
    selected=[found[k] for k in (*TASKS,*SCRIPTS)]
    require(sum(f["size"] for f in selected)<=500000,"source byte budget")
    return selected

def projection(raw):
    basic=task_schema(raw)
    root=ET.fromstring(raw)
    # Reuse original static grammar. Ignore all CodeComponent bodies.
    extras=[]; instructions=[]
    for routine in root.iter("Routine"):
        for comp in routine:
            if comp.tag not in ("KeyboardComponent","ImageComponent","TextComponent","MouseComponent"):
                continue
            name=static_name(comp.get("name"))
            params={p.get("name"):p.get("val") for p in comp if p.tag=="Param"}
            extras.append({"routine":static_name(routine.get("name")),"kind":comp.tag,"name":name,
                           "settings":{k:static_value(params[k]) for k in EXTRA_PARAMS if k in params}})
            if comp.tag=="TextComponent":
                val=params.get("text","")
                # Static vocabulary hints only, no free text, variable values or code.
                if val and len(val)<=2000 and not val.startswith("$"):
                    instructions.append({"routine":static_name(routine.get("name")),"name":name,
                                         "literal_text_sha256":sha(val.encode()),
                                         "hints":[k for k,p in TASK_TERMS.items() if re.search(p,val)]})
    flow=[]
    for f in root.findall("./Flow/*"):
        if f.tag in ("Routine","LoopInitiator","LoopTerminator"):
            flow.append({"kind":f.tag,"name":static_name(f.get("name"))})
    require(len(extras)<=200 and len(flow)<=200,"static projection bound")
    return {**basic,"component_timing":extras,"literal_instruction_hints":instructions,"flow":flow}

def run(prior,previous,ledgers,reader=download,script_reader=probe_script):
    chosen=plan(prior,previous,ledgers)
    result={"status":"DEVELOPMENTAL_MASK_TASK_DEFINITIONS_ONLY","project":NODE,
            "prior_sha256":PREVIOUS_SHA,"inventory_complete":False,
            "all_original_indexed_files_verified":True,
            "participant_payloads_downloaded":False,"human_outcome_values_interpreted":False,
            "protected_outcomes_read":False,"independent_qualified":False,"code_executed":False,
            "planned_files":[{"id":f["public_file_id"],"extension":f["extension"],"size":f["size"],"sha256":f["sha256"]} for f in chosen],
            "tasks":[],"scripts":[],"errors":[],"choice_semantics_certified":False,
            "decision":"review_static_task_roles_only"}
    with tempfile.TemporaryDirectory() as tmp:
        folder=Path(tmp)
        for f in chosen:
            ident=f["public_file_id"]
            try:
                if f["extension"]==".psyexp":
                    raw=reader("https://osf.io/download/"+ident+"/",folder/ident,f["size"])
                    require(len(raw)==f["size"] and sha(raw)==f["sha256"],"exact task bytes")
                    result["tasks"].append({"id":ident,"sha256":f["sha256"],**projection(raw)})
                elif f["extension"]==".r":
                    result["scripts"].append(script_reader(f,folder))
                else:
                    raise ValueError("unapproved payload")
            except (OSError,ValueError,KeyError,TypeError,ET.ParseError,subprocess.CalledProcessError) as exc:
                result["errors"].append({"id":ident,"error":type(exc).__name__})
                result["status"]="DEVELOPMENTAL_MASK_TASK_DEFINITIONS_PARTIAL"
                break
    return result

def main(output):
    previous=PREVIOUS.read_bytes()
    prior=PRIOR.read_bytes()
    require(sha(previous)==PREVIOUS_SHA and sha(prior)==PRIOR_HASH,"archive digest")
    ledgers=[(ROOT/p).read_bytes() for p in LEDGERS]
    for data,blob in zip(ledgers,LEDGER_BLOBS,strict=True):
        require(hashlib.sha1(b"blob "+str(len(data)).encode()+b"\0"+data).hexdigest()==blob,"ledger pin")
    result=run(json.loads(prior),json.loads(previous),[v.decode() for v in ledgers])
    result["ledger_sha256"]={p:sha(v) for p,v in zip(LEDGERS,ledgers,strict=True)}
    Path(output).write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")

if __name__=="__main__":
    main(sys.argv[1])
