"""Source-only inspection of pinned public schemas and experimental code."""
import collections
import csv
import io
import json
import re
import sys
import tempfile
import zipfile
from pathlib import Path
from xml.etree import ElementTree as ET

from defusedxml.ElementTree import fromstring
from scipy.io import whosmat
from recognition_sources import audit_osf
from recognition_source_followup import download, csv_header
from patchwork_source import workbook

ROOT=Path(__file__).parent
PRIOR=ROOT/"results/novel-choice-source/novel-choice-source-20261212-01/source.json"
DOCS={
 "viviani_fribble":{"s6vuy","rx92z","4t8qa"},
 "developmental_visual_world":{"mq5ag","64ayu","ny58v","6rqxa","6925d","jc3ms","4yx3n","nvtxd","d5emn","5mcn3","64de707158c3ca1833e477c1"},
 "jang_tong_noise":{"67234bdbfa10f567f982d0ab","h5ugp","krz3q","uf7ns","frg5p","uwjce","ftznc","qw3n8"}}
TABLES={
 "viviani_fribble":{"ryg56","662248909a6104046bbfa638"},
 "developmental_visual_world":{"n7fqy","fkvx4","37qwg","8gz92","9peks","vfap6","pfetr"},
 "jang_tong_noise":{"s9a7z","67233ad4b1261db8a082d3b2","9vfwm"}}
SAFE_HEADER=re.compile(r"^[\w .:/?()+\-]{0,100}$",re.UNICODE)
RELEVANT=re.compile(r"\b(?:response|resp|type_of_resp|timedout|choice|chosen|answer|correct|trialtype|trial_type|target|foil|distractor|stimulus|stimuli|shape|category|testing|learning|frequency|condition|block|keycode|key|filename|read[._]csv|read[._]table|readmatrix|load|save|imread|readtable|xlsread|matfile|response_key|resp_key|choice_key|image)\b",re.I)
# Only study code, not participant data. Avoid inline published numerical outcomes or free text.
SUMMARY=re.compile(r"\b(?:mean|median|sd|accuracy|acc|beta|pvalue|p_value|summary|result|estimate|print)\s*[=:]\s*[-+]?\d",re.I)

def header_probe(raw):
    for enc in ("utf-8-sig","utf-16","latin-1"):
        try:
            s=raw.decode(enc)
        except UnicodeError:
            continue
        first=s.splitlines()[0] if s.splitlines() else ""
        if len(first)>8192:continue
        if "\0" in first:continue
        for sep in (",","\t",";"):
            try: h=next(csv.reader([first],delimiter=sep))
            except csv.Error:continue
            if 2<=len(h)<=400 and all(SAFE_HEADER.fullmatch(c) for c in h):
                return {"encoding":enc,"delimiter":sep,"header":h,"rows_opened":0}
    raise ValueError("unverified header")

def source_lines(raw):
    s=raw.decode("utf-8-sig",errors="replace")
    result=[]
    for n,l in enumerate(s.splitlines(),1):
        if len(l)>1000 or not RELEVANT.search(l) or SUMMARY.search(l):continue
        # Ignore comments, print/export summaries and embedded data literals.
        line=l.strip()
        if line.startswith(("#","%","//")) or re.search(r"\b(?:print|cat|summary|write\.csv|writetable)\s*\(",line,re.I):continue
        if re.search(r"(?:\d[\s,;]+){12,}\d",line):continue
        result.append({"line":n,"code":line[:350]})
    return result[:150]

def inspect(k,src):
    files={m["public_file_id"]:m for m in src["files"]}
    selected=sorted(DOCS[k]|TABLES[k])
    out=[]
    with tempfile.TemporaryDirectory() as t:
        root=Path(t)
        for ident in selected:
            m=files[ident]
            record={"id":ident,"size":m["size"],"sha256":m["sha256"],"extension":m["extension"],"role_hints":m["role_hints"]}
            try:
                path=download(m,root)
                if ident in DOCS[k]:
                    record["relevant_code"]=source_lines(path.read_bytes())
                elif m["extension"]==".csv":
                    # read the header only; never decode later rows
                    with path.open("rb") as f: b=f.read(8192)
                    if b.startswith((b"\xff\xfe",b"\xfe\xff")):
                        # decode only through first LF aligned on UTF16 code units
                        mark=b"\n\0" if b[:2]==b"\xff\xfe" else b"\0\n"
                        stop=next((i+2 for i in range(2,len(b)-1,2) if b[i:i+2]==mark),len(b))
                        b=b[:stop]
                    else:
                        b=b.split(b"\n",1)[0]
                    record.update(header_probe(b))
                elif m["extension"]==".xlsx":
                    record["sheets"]=workbook(path.read_bytes())
                elif m["extension"]==".mat":
                    record["variables"]=[{"name":n,"shape":list(s),"type":t} for n,s,t in whosmat(path)]
                else:raise ValueError("unexpected extension")
            except Exception as e:record["exception"]=type(e).__name__
            out.append(record)
    return out

def main(dest):
    prior=json.loads(PRIOR.read_text())
    if prior["human_outcome_values_read"] or prior["protected_outcomes_read"]:raise ValueError("prior status")
    out={"status":"SOURCE_SCHEMA_ONLY","human_outcome_values_read":False,"protected_outcomes_read":False,"independent_qualified":False}
    for k in DOCS:out[k]=inspect(k,prior[k])
    for k,root in {"gronau_smithson":"hy763","smithson_medical":"yaqs8"}.items():
        try:out[k]=audit_osf(root)
        except Exception as e:out[k]={"root":root,"exception":type(e).__name__}
    Path(dest).write_text(json.dumps(out,indent=2,allow_nan=False)+"\n")
if __name__=="__main__":main(sys.argv[1])
