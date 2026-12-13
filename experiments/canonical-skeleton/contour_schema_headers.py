"""Outcome-blind original Experiment 1 header and aggregate-schema certification aid."""
import csv
import hashlib
import json
import re
import subprocess
import sys
import tempfile
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path, PurePosixPath

from contour_dat_format import manifest
from contour_dat_design import SAFE_WORDS
from contour_learning_design import require
from contour_learning_linkage import load_design
from contour_raw_source import prior_manifest
from recognition_source_followup import download

ROOT = Path(__file__).parent
PRESCORE = ROOT / "results/contour-learning-prescore/contour-learning-prescore-20261212-03/source.json"
PRESCORE_BLOB = "b5135e05e258b8d597d0d2ec17d6e733e21a8084"
AGGREGATES = {
    "65sv6": (14862, "34b8b5889f82219522df5a7d353320bf49a5a5e8955d932559700dcb453ee8ca"),
    "yqv33": (37366, "a2bdc840a175248caecae22d0135470848d8c159aa582645225f3b55d1b87f86"),
}
WORDS = SAFE_WORDS | set("""
    data log information report record records results for from this these those
    belongs belong assigned assignment assign allocation allocated random randomized
    order first second third fourth fifth sixth experiment experimental experiment1
    labels keys key keyboard letters letter species cell cells alien organisms
    subjects participant participants group groups half halves category categories
    stimulus stimuli exemplars exemplar set sets included excluded exclusion eligible
    phase phases study learning training generalization generalisation transfer
    block blocks blocked interleaved interleave sequence schedule high low similarity
    percentage percent proportion prop correct incorrect correctness accuracy acc
    response responses resp corr corrresp corrresponse selected choice choices
    score performance mean average total count counts n num number id subj sub subject
    cond condition sim structure seq sched old new studied novel test trial trials
    rt time reaction latency general gen gen1 gen2 datafile filename file path
    session order counterbalanced code coding codebook presented presentation
    were was had has have been being both other each all same different not
    only with using by into as at is in on to of and or the a an are it
    start starts started end ended before after between during across
    categoriesincondition cat cat1 cat2 cat3 cat4 cat5 cat6 c1 c2 c3 c4 c5 c6
    x y block1 block2 block3 block4 learning1 learning2
""".split())
SUBJECT = re.compile(r"\bsubject\s+([0-9]+)\s+in\s+condition\s+([0-9]+)\b", re.I)


def pin():
    raw = PRESCORE.read_bytes()
    require(hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()==PRESCORE_BLOB, "prescore blob")
    j=json.loads(raw)
    require(j["status"]=="FROZEN_IMAGE_AND_DESIGN_ONLY" and not j["human_outcome_values_read"]
            and not j["protected_outcomes_read"] and j["verified_asset_count"]==192
            and j["source_summary"]["test_rows"]==7200, "prescore status")
    require(set(j["stages"])=={"design","optical","neural","test_prescore"}, "complete stages")
    for stage in j["stages"].values():
        name=stage["file"]
        require(re.fullmatch(r"[a-z-]+\.npz",name), "archive path")
        require(hashlib.sha256((PRESCORE.parent/name).read_bytes()).hexdigest()==stage["sha256"],"archive SHA256")
    return j


def mask_header(line):
    # Output only fixed schema vocabulary and punctuation, never arbitrary strings or numbers.
    parts=re.findall(r"[A-Za-z]+[0-9]*|[0-9]+|[.,:;=()/+-]",line)
    return " ".join(p.lower() if p.lower() in WORDS or p in ".,:;=()/+-" else
                    "#" if p.isdigit() else "?" for p in parts)


def first_record(path):
    # Stop at the first physical line ending, including classic Mac CR-only files.
    # Never decode subsequent data records or silently relax the original 8192-byte bound.
    with path.open("rb") as f:
        raw=bytearray()
        for _ in range(8192):
            b=f.read(1)
            if b in (b"\r",b"\n"):
                require(bool(raw),"empty aggregate first record")
                return bytes(raw), "CR" if b==b"\r" else "LF"
            require(bool(b),"unterminated aggregate first record")
            raw.extend(b)
    raise ValueError("aggregate first-line bound")


def csv_schema(path):
    raw,ending=first_record(path)
    line=raw.decode("utf-8-sig")
    options=[]
    for delim in (",","\t",";","|"):
        try:
            fields=next(csv.reader([line],delimiter=delim,strict=True))
        except csv.Error:
            continue
        if 2<=len(fields)<=200:
            options.append((len(fields),delim,fields))
    require(options, "unrecognized aggregate delimiter")
    _,delimiter,fields=max(options,key=lambda x:x[0])
    require(all(len(f)<=200 for f in fields),"aggregate field width")
    masked=[]
    for f in fields:
        w=f.strip().lower()
        # Allow complete known semantic field names or compounds of known terms;
        # no participant IDs, outcome values, or unknown raw tokens.
        parts=re.split(r"[\s_.:/()-]+",w)
        masked.append(w if w and all(x in WORDS for x in parts if x)
                      and any(x in WORDS for x in parts) else "?" if w else "")
    return {"first_record_terminator":ending,"first_record_bytes":len(raw),
            "delimiter":repr(delimiter),"columns":len(fields),"masked_header":masked,
            "recognized_fields":sum(x not in ("?","") for x in masked),"data_rows_interpreted":0}


def dat_header(path,names):
    headers=[]
    subjects=[]
    nonblank=0
    with path.open("rb") as f:
        for raw in f:
            require(len(raw)<=8192,"header line bound")
            line=raw.decode("utf-8-sig").strip()
            if not line:
                continue
            nonblank+=1
            require(nonblank<=60,"pretrial prefix bound")
            fields=line.split()
            if len(fields)==12 and fields[9] in names:
                # Do not index or interpret any other trial field.
                break
            if len(headers)<16 and re.match(r"^[A-Za-z]+",line):
                headers.append(mask_header(line))
                m=SUBJECT.search(line)
                if m:
                    subjects.append(m.groups())
        else:
            raise ValueError("no exact trial start")
    require(len(subjects)<=1,"ambiguous explicit subject header")
    return tuple(headers),subjects[0] if subjects else None,nonblank-1


def source_error(ident,exc):
    result={"id":ident,"exception":type(exc).__name__}
    if isinstance(exc,subprocess.CalledProcessError):
        result["curl_exit_code"]=exc.returncode
        stderr=exc.stderr or b""
        if isinstance(stderr,bytes):
            stderr=stderr.decode("utf-8",errors="replace")
        match=re.search(r"returned error: ([1-5][0-9]{2})\b",stderr)
        if match:
            result["http_status"]=int(match[1])
    elif isinstance(exc,ValueError):
        # Only constant messages emitted by bounded parser/checks are allowed.
        allowed={"empty aggregate first record","unterminated aggregate first record",
                 "aggregate first-line bound","unrecognized aggregate delimiter",
                 "aggregate field width","source hash/size","header line bound",
                 "pretrial prefix bound","ambiguous explicit subject header","no exact trial start"}
        if str(exc) in allowed:
            result["check"]=str(exc)
    return result


def main(dest):
    result={"status":"HEADER_SCHEMA_AUDIT_INCOMPLETE","prescore_blob":PRESCORE_BLOB,
            "human_outcome_values_read":False,"protected_outcomes_read":False,
            "independent_qualified":False,"response_semantics_certified":False,
            "offer_set_semantics_certified":False,"reader_eligibility_verified":False,
            "published_key_sets":[["q","y","p"],["a","g","l"]],
            "published_training_eligibility_fraction":.34,
            "aggregate_schemas":[],"aggregate_errors":[],"dat_errors":[],"dat_header_diagnostics":{}}
    try:
        frozen=pin()
        old={x["public_file_id"]:x for x in frozen["source_files"]}
        files=manifest()
        require(len(old)==len(files)==77 and set(old)=={x["public_file_id"] for x in files},"DAT lineage")
        names={PurePosixPath(x["path"]).name for x in load_design()["assets"]}
        prior=prior_manifest()
        with tempfile.TemporaryDirectory() as t:
            root=Path(t)
            for ident,(size,digest) in AGGREGATES.items():
                m=prior[ident]
                require(m["node"]=="t8wzy" and m["extension"]==".csv"
                        and (m["size"],m["sha256"])==(size,digest),"aggregate provenance")
                try:
                    result["aggregate_schemas"].append({"id":ident,"sha256":digest,
                        **csv_schema(download(m,root))})
                except Exception as exc:
                    result["aggregate_errors"].append(source_error(ident,exc))
            def one(m):
                ident=m["public_file_id"]
                require(m["sha256"]==old[ident]["sha256"],"DAT hash lineage")
                try:
                    header,subject,prefix=dat_header(download(m,root),names)
                    return (ident,header,subject,prefix),None
                except Exception as exc:
                    return None,source_error(ident,exc)
            with ThreadPoolExecutor(max_workers=4) as pool:
                acquired=list(pool.map(one,files))
            data=[v for v,e in acquired if e is None]
            result["dat_errors"]=[e for v,e in acquired if e is not None]
        signatures=Counter(x[1] for x in data)
        prefix=Counter(x[3] for x in data)
        # Compute membership counts internally; do not export subject or condition tokens.
        tokens=[(old[ident]["structure"],sub[0]) for ident,_,sub,_ in data if sub]
        bare=[sub[0] for _,_,sub,_ in data if sub]
        result["dat_header_diagnostics"]={
            "verified_files":len(data),"masked_schema_signatures":[
                {"lines":list(k),"files":n} for k,n in sorted(signatures.items())],
            "pretrial_nonblank_record_histogram":dict(sorted(prefix.items())),
            "explicit_subject_condition_headers":len(tokens),
            "distinct_structure_subject_tokens":len(set(tokens)),
            "distinct_subject_tokens_without_structure":len(set(bare)),
            "subject_tokens_exported":False,
            "selected_response_fields_interpreted":0}
        result["status"]=("HEADER_SCHEMA_ONLY" if not result["aggregate_errors"] and not result["dat_errors"]
                          and len(data)==77 and len(result["aggregate_schemas"])==2
                          else "HEADER_SCHEMA_PARTIAL")
    except Exception as exc:
        result.update(exception=type(exc).__name__)
        if isinstance(exc,ValueError):
            result["error"]=str(exc)[:150]
    Path(dest).write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")


if __name__=="__main__":
    main(sys.argv[1])
