"""Header-only source audit, no participant outcome values or protected data."""
import csv
import hashlib
import heapq
import json
import posixpath
import re
import subprocess
import sys
import tempfile
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path

from recognition_sources import get, file_meta, next_page
from recognition_source_followup import csv_header

ROOT = Path(__file__).parent
M = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
R = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"
P = "{http://schemas.openxmlformats.org/package/2006/relationships}"
HEADER = re.compile(r"[A-Za-z_][A-Za-z0-9_. :()/+-]{1,119}")
HEADER_HINT = re.compile(r"^(?:id|subj(?:ect)?|participant|trial|block|condition|target|response|resp|accuracy|correct|stim(?:ulus)?|item|foil|distractor|choice|language|native|group|position|rt|experiment|session|key|onset|letter|order|duration|probe|answer|age|gender|sequence|targ|rsvp|lag|acc|test)(?:$|[_. :0-9A-Z-].*)",re.I)
EXPERIMENT = re.compile(r"(?:^|[^a-z0-9])(?:experiment|exp|e)[ _.-]*([346])(?:[^a-z0-9]|$)", re.I)
DATA_FILES = {"data_raw_anon.csv", "data_preprocessed_anon.csv", "data_log_anon.csv"}
FIG = {"id": 67400445, "size": 2284058, "md5": "62359613f858f2b9b9a2f3b65b19130a"}

def first_row(z, name):
    with z.open(name) as f:
        for _, e in ET.iterparse(f, events=("end",)):
            if e.tag == M+"row":
                return e
    return None

def text_of(e):
    return "".join(t.text or "" for t in e.iter(M+"t"))

def read_headers(p):
    with zipfile.ZipFile(p) as z:
        if len(z.infolist()) > 150 or sum(m.file_size for m in z.infolist()) > 100_000_000:
            raise ValueError("archive bound")
        book = ET.fromstring(z.read("xl/workbook.xml"))
        rels = ET.fromstring(z.read("xl/_rels/workbook.xml.rels"))
        links = {e.get("Id"): e.get("Target") for e in rels.iter(P+"Relationship")
                 if e.get("Type","").endswith("/worksheet") and e.get("TargetMode") != "External"}
        sheets, wanted = [], set()
        for i, sh in enumerate(book.iter(M+"sheet"),1):
            name = links[sh.get(R+"id")]
            name = name.lstrip("/") if name.startswith("/") else posixpath.normpath("xl/"+name)
            if not re.fullmatch(r"xl/worksheets/sheet[0-9]+\.xml",name):
                raise ValueError("worksheet path")
            row = first_row(z, name)
            cells = []
            if row is not None:
                for c in row.iter(M+"c"):
                    v = c.findtext(M+"v")
                    k = c.get("t")
                    if k == "s" and v is not None:
                        idx = int(v)
                        if idx < 0 or idx > 2_000_000: raise ValueError("shared-string index")
                        wanted.add(idx)
                        cells.append(("shared",idx))
                    elif k == "inlineStr":
                        cells.append(("inline",text_of(c)))
                    elif k == "str" and v is not None:
                        cells.append(("inline",v))
                    else:
                        cells.append(("redacted",None))
            if len(cells)>400: raise ValueError("header width")
            title=sh.get("name","")
            if not re.fullmatch(r"(?:[Ee]xp(?:eriment)?[ ._-]*[123]|Sheet[0-9]+|Data(?:[ _.-]*[123])?|README|Codebook|Variables)",title):
                title=None
            sheets.append({"index":i,"sheet_name":title,"first_row":cells})
        found={}
        if wanted:
            with z.open("xl/sharedStrings.xml") as f:
                n=0
                for _,e in ET.iterparse(f,events=("end",)):
                    if e.tag==M+"si":
                        if n in wanted:
                            found[n]=text_of(e)
                            if wanted.issubset(found): break
                        n+=1
                        e.clear()
        for sh in sheets:
            vals=[]
            for kind, val in sh.pop("first_row"):
                s = found.get(val,"") if kind=="shared" else (val or "")
                vals.append(s if HEADER.fullmatch(s) else None)
            # Require the exact verified schema signature of the three experiment sheets.
            known = sh["sheet_name"] in {"Experiment 1","Experiment 2","Experiment 3"} and {"Subject","Trial","Target","Response","Accuracy","RSVP_01"}.issubset(vals)
            generic = [v if v is not None and HEADER_HINT.fullmatch(v) else None for v in vals]
            sh["header"] = vals if known else (generic if sum(x is not None for x in generic)>=2 else None)
            sh["participant_rows_read"] = 0
        return sheets

def wyllie():
    with tempfile.TemporaryDirectory() as t:
        p=Path(t)/"source.xlsx"
        subprocess.run(["curl","--fail","--silent","--show-error","--location","--proto","=https",
                        "--proto-redir","=https","--max-time","90","--max-filesize",str(FIG["size"]),
                        "--output",str(p),f"https://api.figshare.com/v2/file/download/{FIG['id']}"],
                        check=True,capture_output=True)
        with p.open("rb") as f: md5=hashlib.file_digest(f,"md5").hexdigest()
        with p.open("rb") as f: sha=hashlib.file_digest(f,"sha256").hexdigest()
        if p.stat().st_size != FIG["size"] or md5 != FIG["md5"]:
            raise ValueError("workbook pin mismatch")
        return {"source":FIG,"sha256":sha,"sheets":read_headers(p),"outcome_values_read":False}

def priority(path):
    joined="/".join(path)
    if EXPERIMENT.search(joined):return 0
    if re.search(r"data|analysis|experiment",joined,re.I):return 1
    if re.search(r"stimuli|materials|image|jpeg|png|shape|object",joined,re.I):return 4
    return 2

def discover_loaiza():
    # E4 preregistration label maps to published E3 / sixth conducted experiment.
    q=[];serial=0
    def add(url,path):
        nonlocal serial
        serial+=1;heapq.heappush(q,(priority(path),serial,url,path))
    add("https://api.osf.io/v2/nodes/a5wbv/files/osfstorage/?page[size]=100",())
    seen=set(); files=[]; roots=[]; skipped=0;errors=[]
    while q and len(seen)<80:
        rank,_,url,path=heapq.heappop(q)
        if url in seen:continue
        if path and path[0]!="04_Data&Analysis":
            skipped+=1
            continue
        seen.add(url)
        try: j=get(url)
        except Exception as e:
            errors.append(type(e).__name__);continue
        for v in j.get("data",[]):
            a=v.get("attributes",{});name=a.get("name","")
            if a.get("kind")=="folder":
                if len(path)<2: roots.append(name if re.fullmatch(r"[A-Za-z0-9 _&().-]{1,100}",name) else "<redacted>")
                link=v.get("relationships",{}).get("files",{}).get("links",{}).get("related",{})
                href=link.get("href") if isinstance(link,dict) else link
                if isinstance(href,str):add(href,(*path,name))
            elif a.get("kind")=="file" and name.lower() in DATA_FILES:
                m=file_meta(v,"a5wbv",[])
                if path and path[0]=="04_Data&Analysis":
                    # Only known aggregate public data filenames; no participant path exports.
                    files.append(dict(m,filename=name,experiment_labels=EXPERIMENT.findall("/".join(path)),dataset_folder=path[1] if len(path)>1 and re.fullmatch(r"[A-Za-z0-9 _&().-]{1,100}",path[1]) else None))
        nxt=next_page(j)
        if nxt:add(nxt,path)
    return {"root_folder_labels":roots,"pages":len(seen),"unvisited":len(q),"skipped_material_folders":skipped,
            "errors":errors,"candidates":files}

def loaiza():
    found=discover_loaiza()
    schemas=[]
    with tempfile.TemporaryDirectory() as t:
        for m in found["candidates"]:
            if m["filename"].lower() not in {"data_raw_anon.csv","data_preprocessed_anon.csv"}:continue
            if len(schemas)>=16:break
            try: schemas.append({"id":m["public_file_id"],"labels":m["experiment_labels"],"dataset_folder":m["dataset_folder"],"sha256":m["sha256"],
                                 "header":csv_header(m,Path(t)),"rows_opened":0})
            except Exception as e:schemas.append({"id":m["public_file_id"],"exception":type(e).__name__})
    found["schemas"]=schemas
    return found

def main(output):
    obj={"status":"TARGETED_SCHEMA_ONLY","protected_outcomes_read":False,"outcome_values_read":False,
         "independent_qualified":False}
    for name,fn in [("wyllie",wyllie),("loaiza",loaiza)]:
        try:obj[name]=fn()
        except Exception as e:obj[name]={"exception":type(e).__name__}
    Path(output).write_text(json.dumps(obj,indent=2,allow_nan=False)+"\n")

if __name__=="__main__":main(sys.argv[1])
