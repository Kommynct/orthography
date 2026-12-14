"""Final bounded workbook design diagnostic; reuse verified PDF, no outcome cells."""
import hashlib
import json
import re
import subprocess
import sys
import tempfile
import unicodedata
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict
from pathlib import Path

from marzouki_design import (DESIGN, HEADER, STRATUM, PLAN, manifest as previous_manifest,
                            design_rows, summarize_design, design_cell, worksheet_name)
from marzouki_source import workbook
from retained_response_schema import ROOT, REL, M, bounded_zip, require, text_of
from new_recognition_schema import download

PRIOR = "recognition-task-provenance-20261213-marzouki-project"
PIN = "a630fc2983baddad8e460e63870b3705869e69d99e958420d81f6fbdb38f8c9b"
SAFE_REASONS = {
    "literal header parity", "one sheet", "worksheet relationship", "worksheet path",
    "validation metadata bound", "row index", "cell reference", "duplicate design cell",
    "design formula", "design shared-string index", "design cell type",
    "design shared-string parity", "design value bound", "header row", "design cardinality bound",
    "source byte parity", "sheet count", "exact prior header", "container bound",
    "duplicate member", "header width", "literal header grammar", "shared header parity",
}

def reason(exc):
    # Never export exception messages containing cell data or source identifiers.
    if type(exc) is ValueError and str(exc) in SAFE_REASONS:
        return str(exc)
    return type(exc).__name__

def manifest():
    previous_manifest()
    raw = (ROOT / REL / PRIOR / "source.json").read_bytes()
    require(hashlib.sha256(raw).hexdigest() == PIN, "prior digest")
    j = json.loads(raw)
    require(j["status"] == "MARZOUKI_DESIGN_AND_STIMULUS_LIST_PARTIAL"
            and j["errors"] == [{"id":"925ns","exception":"ValueError"}]
            and j["human_outcomes_interpreted"] is False
            and j["protected_outcomes_read"] is False, "prior partial status")
    require(len(j["files"]) == 1, "prior file count")
    pdf = j["files"][0]
    require(pdf["id"] == "8pt3w"
            and (pdf["size"],pdf["sha256"]) == PLAN["8pt3w"]
            and pdf["status"] == "STIMULUS_LIST_DOCUMENT_STRUCTURE_ONLY"
            and pdf["deployed_rasters_certified"] is False, "prior PDF parity")
    return PLAN["925ns"]

def diagnostic(raw):
    require(workbook(raw)["sheets"][0]["literal_header"] == HEADER, "literal header parity")
    rows, seen, wanted = [], set(), set()
    counts = defaultdict(Counter)
    with bounded_zip(raw) as z:
        with z.open(worksheet_name(z)) as f:
            for _, row in ET.iterparse(f, events=("end",)):
                if row.tag != M+"row":
                    continue
                idx = int(row.get("r"))
                require(1 <= idx <= 5761 and idx not in seen, "row index")
                seen.add(idx)
                if idx == 1:
                    row.clear()
                    continue
                selected = {}
                visited = set()
                for cell in row.findall(M+"c"):
                    ref = re.fullmatch(r"([A-Z]{1,3})([0-9]+)", cell.get("r", ""))
                    require(ref and int(ref[2]) == idx, "cell reference")
                    col = ref[1]
                    if col not in DESIGN:
                        continue
                    field = DESIGN[col]
                    require(field not in visited, "duplicate design cell")
                    visited.add(field)
                    counts[field]["present"] += 1
                    if cell.find(M+"f") is not None:
                        counts[field]["formula_not_read"] += 1
                        continue
                    try:
                        kind, value = design_cell(cell)
                    except (ValueError, TypeError, OverflowError) as exc:
                        counts[field]["unresolved_"+reason(exc)] += 1
                        continue
                    selected[field] = (kind,value)
                    if kind == "shared":
                        wanted.add(value)
                for field in set(DESIGN.values())-visited:
                    counts[field]["absent_cell"] += 1
                rows.append(selected)
                row.clear()
        found = {}
        if wanted:
            with z.open("xl/sharedStrings.xml") as f:
                for n, (_, element) in enumerate(v for v in ET.iterparse(f, events=("end",))
                                                  if v[1].tag == M+"si"):
                    if n in wanted:
                        found[n] = text_of(element)
                        if wanted == found.keys():
                            break
                    element.clear()
    require(1 in seen, "header row")
    resolved = []
    for row in rows:
        values = {}
        for field, (kind, val) in row.items():
            if kind == "shared" and val not in found:
                counts[field]["unresolved_shared_index"] += 1
                continue
            value = found[val] if kind == "shared" else val
            if not value:
                counts[field]["empty_value"] += 1
                continue
            if len(value) > 120:
                counts[field]["overlength_value"] += 1
                continue
            # Preserve exact Unicode target codepoints (including formatting marks).
            # Other design labels with controls are not emitted or silently normalized.
            if not all(c.isprintable() for c in value):
                counts[field]["nonprinting_value"] += 1
                if field != "target" or not all(c.isprintable() or unicodedata.category(c)=="Cf"
                                                for c in value):
                    counts[field]["unresolved_nonprinting_value"] += 1
                    continue
            counts[field]["resolved_nonempty"] += 1
            values[field] = value
        resolved.append(values)
    reader = Counter(r["subject_nr"] for r in resolved if "subject_nr" in r)
    complete = [r for r in resolved if all(k in r for k in DESIGN.values())]
    levels = {k:len({r[k] for r in resolved if k in r}) for k in DESIGN.values()}
    # Report opportunities for reader-independent strata even if target/reader incomplete.
    strata = Counter(tuple(r[k] for k in STRATUM) for r in resolved
                     if all(k in r for k in STRATUM))
    by_lang = defaultdict(Counter)
    for r in resolved:
        if "language" in r and "target" in r:
            by_lang[r["language"]][r["target"]] += 1
    out = {
        "physical_data_rows":len(rows), "nominal_rows":5760,
        "complete_design_rows":len(complete),
        "distinct_resolved_reader_keys":len(reader),
        "rows_per_reader_histogram":dict(sorted(Counter(reader.values()).items())),
        "field_status_counts":{k:dict(sorted(counts[k].items())) for k in DESIGN.values()},
        "distinct_resolved_design_values":levels,
        "stratum_rows":sum(strata.values()), "distinct_strata":len(strata),
        "language_target_rows":sum(sum(c.values()) for c in by_lang.values()),
        "design_columns":list(DESIGN.values()),
        "unread_columns":[h for h in HEADER if h not in DESIGN.values()],
        "raw_reader_keys_exported":False, "outcome_rows_interpreted":0,
        "valid_response_trials_certified":False, "offered_response_set_certified":False,
        "warning":"Partial design rows are counted, not outcome-based exclusions. No inferred mappings, no formula evaluation.",
    }
    if len(strata)<=200 and len(by_lang)<=10:
        out["condition_opportunities"] = [
            {**dict(zip(STRATUM,k)), "rows":n} for k,n in sorted(strata.items())]
    if len(by_lang)<=10 and all(len(c)<=200 for c in by_lang.values()):
        out["target_field_codes_by_language"] = {
            lang:[{"codepoints":["U+%04X"%ord(c) for c in value],"opportunities":n}
                  for value,n in sorted(counter.items())] for lang,counter in sorted(by_lang.items())}
    return out

def main(dest):
    size, sha = manifest()
    result = {"status":"MARZOUKI_OPPORTUNITIES_ONLY", "prior_sha256":PIN,
              "prior_pdf_reused":True, "files":[], "errors":[],
              "human_outcomes_interpreted":False, "protected_outcomes_read":False,
              "response_mapping_certified":False, "deployed_geometry_certified":False,
              "independent_qualified":False}
    with tempfile.TemporaryDirectory() as d:
        try:
            raw = download("https://osf.io/download/925ns/",Path(d)/"925ns",size)
            require(len(raw)==size and hashlib.sha256(raw).hexdigest()==sha,"source byte parity")
            try:
                original = summarize_design(*design_rows(raw))
            except (ValueError, TypeError, KeyError, IndexError, ET.ParseError) as exc:
                original = {"status":"ORIGINAL_PROJECTION_FAILED","reason":reason(exc)}
            result["original_projection"] = original
            result["files"].append({"id":"925ns","size":size,"sha256":sha,**diagnostic(raw)})
        except (OSError, ValueError, TypeError, KeyError, IndexError, ET.ParseError,
                subprocess.SubprocessError) as exc:
            result["status"]="MARZOUKI_OPPORTUNITIES_PARTIAL"
            result["errors"].append({"id":"925ns","reason":reason(exc)})
    Path(dest).write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")

if __name__=="__main__":
    main(sys.argv[1])
