"""Inspect only schemas and physical structure of the six pinned author-share files."""
import csv
import hashlib
import json
import re
import subprocess
import sys
import tempfile
import urllib.parse
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path

from peto_published_share import PUBLISHED_SHARE
from recognition_targeted_schema import read_headers, M

ROOT=Path(__file__).parent
PRIOR=ROOT/"results/peto-published-share/peto-published-share-20261212-01/source.json"
PRIOR_BLOB="31a717aee96768064ab505fdaa04e6a3cb34f6d4"
EXPECTED={"tsf3m":(".csv",5699),"mjcu2":(".csv",4308),"dg849":(".csv",5558),
          "aszuv":(".csv",9361),"d6tsw":(".xlsx",14652),"62553fc5a5e8aa0378bfa5e6":(".csv",27572)}
WORDS=set("""
    id subject subj sub participant reader participantid subjectid trial trials trialid trialnum trialnumber
    exp experiment task practice practise training learning test phase block blocks session group condition
    type stimulus stimuli stim stimid symbol symbols image images filename file shape shapes visual orientation
    key keys keypress pressed selected response responses resp choice choices answer correct incorrect hit acc accuracy
    rt rts reaction time latency duration onset offset position location mapping map label labels category categories
    target targ foil lure distractor option options offered alternative alternatives order sequence counterbalance
    counterbalanced congruent incongruent congruency compatible incompatible compatibility
    compatible incompatible compatibility cue cues association associative match matching mismatch
    name code index number num count n mean median avg average sd se sum total prop proportion percent percentage
    correctresp corrresp correctresponse responsekey correctkey correctanswer score performance
    practiceacc practicert trainingacc trainingrt testacc testrt trialtype
    symbolid symbolname stimtype stimname stimulusid stimulusname targetid targetname responseid
    responsecode responseposition responsemapping item itemid items participantnumber subjectnumber
    first second third fourth left right top bottom up down horizontal vertical rotated rotation
    age gender sex handedness language native education exclusion excluded included inclusion
    x y z v var variable variables data sheet readme codebook valid invalid
    before after pre post within between experimental control baseline experimentalcondition
    action motor space spatial identity identities identitycode identitylabel
    sound sounds auditory speech word words pseudoword pseudowords letter letters
    trialindex blockindex trialcount blocknum blocknumber yes no true false
    verb verbs noun nouns adjective adjectives sentence sentences semantic meaning meanings
    motoric iconic iconicity learningphase responseaccuracy responselatency responsecorrect
""".split())


def require(ok,msg):
    if not ok:
        raise ValueError(msg)


def manifest():
    raw=PRIOR.read_bytes()
    require(hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()==PRIOR_BLOB,
            "prior blob mismatch")
    j=json.loads(raw)
    require(j["status"]=="PUBLISHED_SHARE_METADATA_ONLY" and not j["human_outcome_values_read"]
            and not j["protected_outcomes_read"] and j["inventory"]["complete"]
            and not j["inventory"]["errors"],"prior source status")
    files=j["inventory"]["files"]
    require(len(files)==6 and {m["public_file_id"] for m in files}==set(EXPECTED),"exact file membership")
    for m in files:
        require(m["node"]=="kb9qc" and (m["extension"],m["size"])==EXPECTED[m["public_file_id"]]
                and re.fullmatch(r"[a-f0-9]{64}",m["sha256"]),"file metadata")
    return files


def download(m,root):
    ident=m["public_file_id"]
    require(ident in EXPECTED and (m["extension"],m["size"])==EXPECTED[ident],"pinned download membership")
    token=urllib.parse.parse_qs(urllib.parse.urlsplit(PUBLISHED_SHARE).query)["view_only"][0]
    url=f"https://osf.io/download/{ident}/?"+urllib.parse.urlencode({"view_only":token})
    p=root/ident
    subprocess.run(["curl","--fail","--silent","--show-error","--location","--proto","=https",
                    "--proto-redir","=https","--max-time","60","--max-filesize",str(m["size"]),
                    "--output",str(p),url],check=True,capture_output=True)
    require(p.stat().st_size==m["size"] and hashlib.sha256(p.read_bytes()).hexdigest()==m["sha256"],
            "original source hash/size")
    return p


def masked(value):
    if value is None:
        return None
    # Only export fixed semantic terms. Unknown runs and numbers are never exported.
    value=value.strip()
    if len(value)>120:
        return None
    value=re.sub(r"(?<=[a-z])(?=[A-Z])","_",value)
    tokens=re.findall(r"[A-Za-z]+|[0-9]+",value.lower())
    if not tokens or not any(x in WORDS for x in tokens):
        return None
    return "_".join(x if x in WORDS else "#" if x.isdigit() else "?" for x in tokens)


def csv_structure(path):
    raw=path.read_bytes()
    # Count physical records via delimiters only, not row interpretation.
    physical=len(re.findall(rb"\r\n|\r|\n",raw))
    physical+=int(bool(raw) and raw[-1:] not in (b"\r",b"\n"))
    m=re.search(rb"\r\n|\r|\n",raw[:8193])
    require(m is not None and 0<m.start()<=8192,"first-record bound")
    header=raw[:m.start()].decode("utf-8-sig")
    candidates=[]
    for delim in (",",";","\t","|"):
        try:
            cells=next(csv.reader([header],delimiter=delim,strict=True))
        except csv.Error:
            continue
        if 2<=len(cells)<=400 and all(len(v)<=120 for v in cells):
            hints=[masked(v) for v in cells]
            candidates.append((sum(v is not None for v in hints),len(cells),delim,hints))
    require(candidates,"unrecognized first-record delimiter")
    candidates.sort(key=lambda a:(a[0],a[1]),reverse=True)
    n,width,delimiter,hints=candidates[0]
    return {"physical_record_count":physical,"first_record_bytes":m.start(),
            "delimiter":repr(delimiter),"columns":width,"recognized_header_fields":n,
            "masked_first_record":hints,"participant_data_rows_interpreted":0}


def workbook_structure(path):
    with zipfile.ZipFile(path) as z:
        files=z.infolist()
        require(len(files)<=150 and sum(v.file_size for v in files)<=4_000_000,"workbook bound")
        media=sum(v.filename.startswith("xl/media/") and not v.is_dir() for v in files)
        sheets=[]
        for name in sorted(v.filename for v in files if re.fullmatch(r"xl/worksheets/sheet[0-9]+\.xml",v.filename)):
            dimension=None
            with z.open(name) as f:
                for _,e in ET.iterparse(f,events=("start",)):
                    if e.tag==M+"dimension":
                        ref=e.get("ref","")
                        require(re.fullmatch(r"[A-Z]{1,3}[0-9]{1,7}(?::[A-Z]{1,3}[0-9]{1,7})?",ref) is not None,
                                "worksheet dimension grammar")
                        dimension=ref
                        break
                    if e.tag==M+"sheetData":
                        break
            sheets.append({"worksheet":name,"declared_dimension":dimension})
    headers=read_headers(path)
    for h in headers:
        h["header"]=[masked(v) for v in h["header"]] if h["header"] is not None else None
    return {"worksheet_dimensions":sheets,"headers":headers,"embedded_media_count":media,
            "participant_data_rows_interpreted":0}


def error(ident,exc):
    result={"id":ident,"exception":type(exc).__name__}
    if isinstance(exc,subprocess.CalledProcessError):
        result["curl_exit_code"]=exc.returncode
        match=re.search(rb"returned error: ([1-5][0-9]{2})\b",exc.stderr or b"")
        if match:
            result["http_status"]=int(match[1])
    elif isinstance(exc,ValueError) and str(exc) in (
        "original source hash/size","first-record bound","unrecognized first-record delimiter",
        "workbook bound","worksheet dimension grammar","archive bound","worksheet path","header width"):
        result["check"]=str(exc)
    return result


def main(dest):
    report={"status":"SOURCE_SCHEMA_INCOMPLETE","prior_blob":PRIOR_BLOB,
            "human_outcome_values_read":False,"protected_outcomes_read":False,
            "independent_qualified":False,"files":[],"errors":[]}
    try:
        files=manifest()
        with tempfile.TemporaryDirectory() as t:
            root=Path(t)
            for m in files:
                ident=m["public_file_id"]
                try:
                    path=download(m,root)
                    summary=csv_structure(path) if m["extension"]==".csv" else workbook_structure(path)
                    report["files"].append({"id":ident,"extension":m["extension"],"sha256":m["sha256"],
                                            "size":m["size"],**summary})
                except Exception as exc:
                    report["errors"].append(error(ident,exc))
        report["status"]="SOURCE_SCHEMA_ONLY" if len(report["files"])==6 and not report["errors"] else "SOURCE_SCHEMA_PARTIAL"
    except Exception as exc:
        report["exception"]=type(exc).__name__
    Path(dest).write_text(json.dumps(report,indent=2,allow_nan=False)+"\n")


if __name__=="__main__":
    main(sys.argv[1])
