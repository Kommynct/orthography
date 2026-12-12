"""Bounded source-schema audit. Never evaluate human choices or execute source code."""
import ast
import csv
import hashlib
import io
import json
import re
import sys
import tempfile
import zipfile
from pathlib import Path
from defusedxml import ElementTree as ET
from recognition_source_followup import download

ROOT=Path(__file__).parent
PRIOR=ROOT/"results/new-learning-sources/new-learning-sources-20261212-01/source.json"
PRIOR_BLOB="b86736bd087f15186aebc8c49d06546791a93057"
NS="{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
SCHEMA=re.compile(r"stim|trial|resp|choice|answer|button|key|categor|condition|subject|participant|session|run|block|target|correct|accuracy|reaction|(^|_)rt($|_)|image|word|label|onset|duration|timing|feedback|time|identif|disambig|familiar|learning|hierarch|press|event|task|(^|_)id($|_)",re.I)
FIELD=re.compile(r"[A-Za-z_][A-Za-z0-9_. :()/+%?,-]{0,119}")

def labels_or_none(values):
    if not values or not all(isinstance(s,str) and FIELD.fullmatch(s) for s in values):
        return None
    if not any(SCHEMA.search(s) for s in values):
        return None
    return values

def sheet_schema(z,name,shared):
    first=None
    dimension=None
    with z.open(name) as f:
        for _,node in ET.iterparse(f,events=("end",)):
            if node.tag==NS+"dimension":
                dimension=node.get("ref")
            if node.tag==NS+"row":
                first=node
                break
    if first is None:
        return {"dimension":dimension,"first_row_columns":[],"header_labels":None}
    cols=[];values=[]
    for cell in first.findall(NS+"c"):
        typ=cell.get("t","n")
        ref=cell.get("r","")
        if not re.fullmatch(r"[A-Z]{1,3}[0-9]{1,7}",ref):
            raise ValueError("invalid worksheet cell reference")
        cols.append({"column":re.match(r"[A-Z]+",ref).group(),"type":typ,
                     "formula":cell.find(NS+"f") is not None})
        if typ=="s":
            value=shared[int(cell.findtext(NS+"v"))]
        elif typ=="inlineStr":
            value="".join(t.text or "" for t in cell.iter(NS+"t"))
        else:
            value=None
        values.append(value)
    return {"dimension":dimension,"first_row_columns":cols,"header_labels":labels_or_none(values)}

def workbook_schema(p):
    with zipfile.ZipFile(p) as z:
        infos=z.infolist()
        if len(infos)>128 or sum(i.file_size for i in infos)>8_000_000:
            raise ValueError("workbook size bound")
        shared=[]
        if "xl/sharedStrings.xml" in z.namelist():
            with z.open("xl/sharedStrings.xml") as f:
                for _,node in ET.iterparse(f,events=("end",)):
                    if node.tag==NS+"si":
                        shared.append("".join(t.text or "" for t in node.iter(NS+"t")))
                        node.clear()
        names=sorted(n for n in z.namelist() if re.fullmatch(r"xl/worksheets/sheet[0-9]+\.xml",n))
        if not names or len(names)>64:raise ValueError("worksheet inventory")
        return {"sheets":[{"member":n,**sheet_schema(z,n,shared)} for n in names],
                "shared_string_count":len(shared),"nonheader_rows_interpreted":0}

def csv_schema(p):
    with p.open(encoding="utf-8-sig",newline="") as f:
        line=f.readline(65536)
    if not line.endswith(("\r","\n")):raise ValueError("CSV header bound")
    row=next(csv.reader([line],strict=True))
    if not 1<=len(row)<=400:raise ValueError("CSV column count")
    # Pandas index export may have an empty first column name.
    row=[("Unnamed index" if i==0 and x=="" else x) for i,x in enumerate(row)]
    return {"column_count":len(row),"header_labels":labels_or_none(row),"nonheader_rows_interpreted":0}

def script_schema(p):
    source=p.read_text(encoding="utf-8-sig")
    ast.parse(source)
    lines=[]
    for i,line in enumerate(source.splitlines(),1):
        if SCHEMA.search(line) and re.search(r"read_csv|read_table|read_excel|to_csv|columns|DataFrame|\.loc\[|\[['\"]|\.get\(|\.append\(|\.write\(|key|response|choice|stimulus|disambig|vocab|synonym",line,re.I):
            lines.append({"line":i,"source":line.strip()[:400]})
    return {"schema_related_source_lines":lines[:100],"matching_line_count":len(lines),"executed":False}

def audit(fetch=download):
    raw=PRIOR.read_bytes()
    blob=hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()
    if blob!=PRIOR_BLOB:raise ValueError("metadata archive drift")
    manifest=json.loads(raw)
    if manifest["status"]!="SOURCE_METADATA_ONLY" or manifest["human_outcomes_read"]:
        raise ValueError("metadata status")
    result={"status":"SOURCE_SCHEMA_ONLY","prior_blob":blob,"human_outcome_values_read":False,
            "protected_outcomes_read":False,"independent_qualified":False,"sources":{}}
    with tempfile.TemporaryDirectory() as t:
        for source,inventory in manifest["sources"].items():
            entries=[];total=0
            result["sources"][source]={"files":entries,"complete_inventory":inventory["complete"]}
            for m in inventory["files"]:
                ext=m["extension"]
                if source=="frank_hierarchical_shapes":
                    fn=workbook_schema if ext==".xlsx" else None
                else:
                    fn=script_schema if ext==".py" else csv_schema if ext==".csv" and ("raw" in m["role_hints"] or m["size"]<10000) else None
                if fn is None:continue
                entry={k:m[k] for k in ("public_file_id","size","sha256","extension","role_hints")}
                entries.append(entry)
                try:
                    total+=m["size"]
                    if total>25_000_000:raise ValueError("source byte budget")
                    p=fetch(m,Path(t))
                    entry.update(fn(p))
                except Exception as e:
                    entry["exception"]=type(e).__name__
            result["sources"][source]["requested_bytes"]=total
    return result

if __name__=="__main__":
    dest=Path(sys.argv[1])
    try:
        result=audit()
    except Exception as e:
        result={"status":"FAILED_SOURCE_SCHEMA","exception":type(e).__name__,"human_outcome_values_read":False,
                "protected_outcomes_read":False,"independent_qualified":False}
    dest.write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")
