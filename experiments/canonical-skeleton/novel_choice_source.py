"""Bounded new public source/schema inventory; never decode participant rows."""
import json, re, sys, tempfile
from pathlib import Path
from recognition_sources import audit_osf
from recognition_source_followup import csv_header, metadata_zip, download

SOURCES={"viviani_fribble":"zh8aj","developmental_visual_world":"2mxfd","jang_tong_noise":"zvd7g"}

def candidates(inventory):
    eligible=[m for m in inventory["files"] if m["extension"] in (".csv",".zip") and isinstance(m["size"],int) and 0<m["size"]<=25_000_000 and re.fullmatch(r"[a-z0-9]{5,24}",m["public_file_id"] or "") and re.fullmatch(r"[0-9a-f]{64}",m["sha256"] or "")]
    csvs=[m for m in eligible if m["extension"]==".csv"]
    zips=[m for m in eligible if m["extension"]==".zip"]
    return sorted(csvs,key=lambda m:(-len(set(m["role_hints"])&{"data","raw","response","trial","behavior","behaviour"}),m["size"],m["public_file_id"]))[:8]+sorted(zips,key=lambda m:(-len(set(m["role_hints"])&{"materials","stimuli","stimulus","design"}),m["size"],m["public_file_id"]))[:2]

def inspect(node):
    result=audit_osf(node)
    result["schemas"]=[]
    with tempfile.TemporaryDirectory() as t:
        root=Path(t)
        for m in candidates(result):
            entry={"id":m["public_file_id"],"sha256":m["sha256"],"extension":m["extension"]}
            try:
                if m["extension"]==".csv":
                    entry.update(header=csv_header(m,root),rows_opened=0)
                else:
                    entry.update(metadata_zip(download(m,root)))
            except Exception as e:
                entry["exception"]=type(e).__name__
            result["schemas"].append(entry)
    return result

def main(output):
    out={"status":"SOURCE_SCHEMA_ONLY","human_outcome_values_read":False,"protected_outcomes_read":False,"independent_qualified":False}
    for name,node in SOURCES.items():
        try:out[name]=inspect(node)
        except Exception as e:out[name]={"root":node,"exception":type(e).__name__}
    Path(output).write_text(json.dumps(out,indent=2,allow_nan=False)+"\n")
if __name__=="__main__":main(sys.argv[1])
