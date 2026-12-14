"""Exact previously indexed developmental-masking task audit; no participant payloads."""
import hashlib
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path
from urllib.error import HTTPError

from existing_indexed_provenance import Budget, get, related, summary
from dataset_first_discovery import ProviderStop
from recognition_sources import audit_osf
from arabic_masking_schema import public_citation, static_probe
from new_recognition_schema import download
from trove_file_discovery import LEDGERS, ledger_matches

ROOT=Path(__file__).resolve().parents[2]
PRIOR=ROOT/"experiments/canonical-skeleton/results/recognition-task-provenance/recognition-task-provenance-20261213-troveexpand/source.json"
PRIOR_HASH="7b4a2abfb169ba91b27bf8c5b064a7537826d0a439df0bcb3ab6803ac5d75bb9"
NODE="r4uyx"
REGISTRATION="rqehk"
INDEXED={"rbczq":".pdf","c7b62":".r","q7yxr":".r","cbdnm":".csv","hw73z":".r"}
SCRIPTS=("c7b62","q7yxr","hw73z")
LEDGER_BLOBS=("581126b09add06ee7af3efd753852e9abf094734","5fdbb2b9a4aca4433056507c3d22ab65e5b2b5bc")

def require(ok,reason):
    if not ok: raise ValueError(reason)

def sha(raw):
    return hashlib.sha256(raw).hexdigest()

def manifest(prior):
    require(prior["status"]=="TROVE_FILE_EXPANSION_METADATA_ONLY"
            and prior["participant_payloads_downloaded"] is False
            and prior["human_outcome_values_interpreted"] is False
            and prior["protected_outcomes_read"] is False,"prior scope")
    files={f["id"]:f for f in prior["files"] if any(p["id"]==NODE for p in f["projects"])}
    require(set(files)==set(INDEXED),"exact prior indexed set")
    for ident,ext in INDEXED.items():
        f=files[ident]
        require(f["extension"]==ext and len(f["sha256_versions"])==1
                and re.fullmatch(r"[0-9a-f]{64}",f["sha256_versions"][0]),"indexed file pin")
    registration=[f for f in prior["files"] if f["id"]=="kxub9"
                  and any(p["id"]==REGISTRATION for p in f["projects"])]
    require(len(registration)==1 and registration[0]["sha256_versions"]==files["rbczq"]["sha256_versions"],
            "registration shared document provenance")
    return files

def select_scripts(inventory, pins):
    require(inventory["complete"] is True and inventory["outcomes_read"] is False,"inventory completeness")
    found={}
    for f in inventory["files"]:
        ident=f["public_file_id"]
        if ident in INDEXED:
            require(ident not in found,"duplicate file metadata")
            require(f["extension"]==INDEXED[ident] and f["sha256"]==pins[ident]["sha256_versions"][0],
                    "exact indexed/current file parity")
            found[ident]=f
    require(set(found)==set(INDEXED),"all five indexed files accounted for")
    out=[found[k] for k in SCRIPTS]
    require(all(f["node"]==NODE and f["extension"]==".r" and type(f["size"]) is int and 0<f["size"]<=200000 for f in out)
            and sum(f["size"] for f in out)<=500000,"static script bound")
    return out

def probe_script(f,folder):
    ident=f["public_file_id"]
    require(ident in SCRIPTS and f["extension"]==".r","static R allowlist")
    raw=download("https://osf.io/download/"+ident+"/",folder/ident,f["size"])
    require(len(raw)==f["size"] and sha(raw)==f["sha256"],"original script hash")
    # Only semantic identifier projection. No execution, raw code, paths, values or data rows.
    return {"id":ident,"sha256":f["sha256"],"size":f["size"],**static_probe(raw)}

def inspect(prior,ledgers,fetch=get,probe=probe_script):
    pins=manifest(prior)
    result={"status":"DEVELOPMENTAL_MASK_SOURCE_ONLY","project":NODE,
            "registration_index":REGISTRATION,"shared_registration_document_hash":pins["rbczq"]["sha256_versions"][0],
            "participant_payloads_downloaded":False,"human_outcome_values_interpreted":False,
            "protected_outcomes_read":False,"independent_qualified":False,
            "code_executed":False,"scripts":[],"errors":[],"decision":"unqualified_source_provenance_only"}
    if ledger_matches([NODE,REGISTRATION,*INDEXED],ledgers):
        result["decision"]="possible_prior_exposure_no_payload"
        return result
    guard=ProviderStop(fetch)
    budget=Budget(guard)
    cache={}
    def cached(url):
        if url not in cache: cache[url]=budget(url)
        return cache[url]
    try:
        node=cached("https://api.osf.io/v2/nodes/"+NODE+"/")["data"]
        require(node["id"]==NODE,"source identity")
        result["citation"]=public_citation(NODE,cached)
        result["metadata"]=summary(node,ledgers)
        result["lineage"]=[]
        for key in ("parent","root"):
            href=related(node,key)
            if href:
                parent=cached(href).get("data")
                if parent is not None:
                    result["lineage"].append(summary(parent,ledgers))
        authors=result["citation"]["author_names"]
        # Registration identifier is indexed, not a second experimental lineage.
        terms=[result["citation"]["title"],"10.17605/OSF.IO/RQEHK",*[a.split()[-1] for a in authors if a.strip()]]
        matches=ledger_matches(terms,ledgers)
        result["citation_ledger_matches"]=matches
        if matches or any(x["ledger_matches"] for x in result["lineage"]) or result["metadata"]["ledger_matches"]:
            result["decision"]="possible_prior_exposure_no_payload"
            return result
        result["inventory"]=audit_osf(NODE,fetch=cached)
        if guard.stopped:
            result["decision"]="provider_stopped_no_payload"
            return result
        if not result["inventory"]["complete"]:
            result["decision"]="incomplete_inventory_no_payload"
            return result
        if not any(a.strip() for a in authors):
            result["decision"]="author_lineage_unverified_no_payload"
            return result
        plan=select_scripts(result["inventory"],pins)
        result["planned_script_ids"]=[f["public_file_id"] for f in plan]
        with tempfile.TemporaryDirectory() as tmp:
            for f in plan:
                try:
                    result["scripts"].append(probe(f,Path(tmp)))
                except (OSError,ValueError,KeyError,TypeError,subprocess.CalledProcessError) as exc:
                    result["errors"].append({"id":f["public_file_id"],"error":type(exc).__name__})
                    break
        result["decision"]="static_schema_review_required" if len(result["scripts"])==3 and not result["errors"] else "partial_static_source_no_data_access"
    except (OSError,ValueError,KeyError,TypeError) as exc:
        result["status"]="DEVELOPMENTAL_MASK_SOURCE_PARTIAL"
        result["errors"].append({"error":type(exc).__name__,**({"http":exc.code} if isinstance(exc,HTTPError) else {})})
    finally:
        result["metadata_requests"]=budget.calls
    return result

def main(output):
    raw=PRIOR.read_bytes()
    require(sha(raw)==PRIOR_HASH,"prior archive digest")
    ledger_raw=[(ROOT/p).read_bytes() for p in LEDGERS]
    for data,blob in zip(ledger_raw,LEDGER_BLOBS,strict=True):
        require(hashlib.sha1(b"blob "+str(len(data)).encode()+b"\0"+data).hexdigest()==blob,"exposure ledger pin")
    result=inspect(json.loads(raw),[v.decode("utf-8").casefold() for v in ledger_raw])
    result["prior_sha256"]=PRIOR_HASH
    result["ledger_sha256"]={p:sha(v) for p,v in zip(LEDGERS,ledger_raw,strict=True)}
    Path(output).write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")

if __name__=="__main__":
    main(sys.argv[1])
