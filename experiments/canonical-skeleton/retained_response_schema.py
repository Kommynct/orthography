"""Exact source-header and document-container audit; no participant outcomes."""
import codecs
import csv
import hashlib
import io
import json
import posixpath
import re
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

from new_recognition_schema import download
from recognition_targeted_schema import M, R, P, first_row, text_of
from trove_file_discovery import LEDGERS, ledger_matches

ROOT = Path(__file__).resolve().parents[2]
REL = "experiments/canonical-skeleton/results/recognition-task-provenance/"
PINS = {
    "recognition-task-provenance-20261213-arabicmask": "ecd112a5dda581baabbebe099e671ffc7341e716480c68126bf5e184c113b65e",
    "recognition-task-provenance-20261213-existing": "eb15e150f962d7b6326dabd5cfa2c6d83a668325916d287e048a86ede9260946",
}
PLAN = {
    "925ns": ("x6gb8", "xlsx_header"),
    "baim7": ("s9n2d", "docx_structure"),
    "c3d49": ("s9n2d", "docx_structure"),
    "cz8vx": ("s9n2d", "docx_structure"),
    "yptmq": ("s9n2d", "docx_structure"),
    "a5u4f": ("6n4ua", "documentation"),
    "qsp8r": ("6n4ua", "csv_header"),
}
W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
FIELD = re.compile(r"[A-Za-z_][A-Za-z0-9_. ()/+-]{0,119}")
HINT = re.compile(r"(?i)(?:^|[^a-z])(?:id|subj(?:ect)?|ppt|participant|reader|trial|"
                  r"block|session|condition|target|targ|response|resp|correct|accuracy|acc|"
                  r"stimulus|stimuli|stim|item|letter|position|pos|language|lang|context|"
                  r"key|choice|answer|mask|onset|duration|rt|type|string|word|order|"
                  r"stream|font|display|group|y)(?:$|[^a-z])")
DOC_HINT = re.compile(r"response|target|correct|accuracy|participant|stimulus|mask|"
                      r"trial|column|subject|position|duration|letter|key", re.I)

def require(ok, reason):
    if not ok:
        raise ValueError(reason)

def pinned(key):
    raw = (ROOT / REL / key / "source.json").read_bytes()
    require(hashlib.sha256(raw).hexdigest() == PINS[key], "prior digest")
    j = json.loads(raw)
    require(j.get("protected_outcomes_read") is False and
            (j.get("participant_outcomes_interpreted") is False or
             j.get("human_outcome_values_interpreted") is False), "prior exposure")
    return j

def manifest():
    a, b = [pinned(key) for key in PINS]
    require(a["status"] == "ARABIC_MASKING_SOURCE_SCHEMA_ONLY"
            and b["status"] == "EXISTING_INDEXED_SOURCE_PROVENANCE_ONLY", "prior status")
    require(a["rsvp"]["complete"] and a["wse"]["inventory"]["complete"], "source completeness")
    require(all(not a[k]["citation_ledger_matches"] for k in ("rsvp", "wse", "masking")),
            "prior citation exposure")
    mask = next(n["inventory"] for n in b["nodes"] if n["id"] == "6n4ua")
    files = a["rsvp"]["files"] + a["wse"]["inventory"]["files"] + mask["files"]
    out = {f["public_file_id"]: f for f in files if f["public_file_id"] in PLAN}
    require(out.keys() == PLAN.keys(), "exact selected files")
    for ident, f in out.items():
        require(f["node"] == PLAN[ident][0] and 0 < f["size"] <= 500_000
                and re.fullmatch(r"[0-9a-f]{64}", f["sha256"] or ""), "source pin")
    require(sum(f["size"] for f in out.values()) < 1_200_000, "total bound")
    return out

def schema_name(s):
    if not FIELD.fullmatch(s):
        return None
    separated = re.sub(r"(?<=[a-z])(?=[A-Z])", "_", s)
    # Retain schema vocabulary only; never export arbitrary first-row strings.
    return s if HINT.search(separated) else None

def bounded_zip(raw):
    z = zipfile.ZipFile(io.BytesIO(raw))
    files = z.infolist()
    require(len(files) <= 512 and sum(v.file_size for v in files) <= 100_000_000,
            "container bound")
    require(len({v.filename for v in files}) == len(files), "duplicate member")
    return z

def xlsx_structure(raw, *, literal_header=False):
    with bounded_zip(raw) as z:
        book = ET.fromstring(z.read("xl/workbook.xml"))
        rels = ET.fromstring(z.read("xl/_rels/workbook.xml.rels"))
        links = {e.get("Id"): e.get("Target") for e in rels.iter(P+"Relationship")
                 if e.get("Type", "").endswith("/worksheet") and e.get("TargetMode") != "External"}
        sheets, wanted = [], set()
        for index, sh in enumerate(book.iter(M+"sheet"), 1):
            name = links[sh.get(R+"id")]
            name = name.lstrip("/") if name.startswith("/") else posixpath.normpath("xl/"+name)
            require(re.fullmatch(r"xl/worksheets/sheet[0-9]+\.xml", name), "worksheet path")
            dim = None
            with z.open(name) as f:
                for _, e in ET.iterparse(f, events=("start",)):
                    if e.tag == M+"dimension":
                        dim = e.get("ref")
                        require(re.fullmatch(r"[A-Z]{1,3}[0-9]{1,7}(?::[A-Z]{1,3}[0-9]{1,7})?", dim or ""),
                                "dimension grammar")
                        break
                    if e.tag == M+"sheetData":
                        break
            row = first_row(z, name)
            cells = []
            if row is not None:
                for c in row.iter(M+"c"):
                    v, t = c.findtext(M+"v"), c.get("t")
                    if t == "s" and v is not None:
                        n = int(v)
                        require(0 <= n <= 2_000_000, "shared index")
                        wanted.add(n)
                        cells.append(("shared", n))
                    elif t == "inlineStr":
                        cells.append(("inline", text_of(c)))
                    elif t == "str" and v is not None:
                        cells.append(("inline", v))
                    else:
                        cells.append(("redacted", None))
            require(len(cells) <= 1000, "header width")
            sheets.append({"sheet_index": index, "dimension": dim, "cells": cells})
        found = {}
        if wanted:
            with z.open("xl/sharedStrings.xml") as f:
                n = 0
                for _, e in ET.iterparse(f, events=("end",)):
                    if e.tag == M+"si":
                        if n in wanted:
                            found[n] = text_of(e)
                            if wanted.issubset(found):
                                break
                        n += 1
                        e.clear()
            require(wanted == found.keys(), "shared header parity")
        for sh in sheets:
            cells = sh.pop("cells")
            values = [found.get(v, "") if k == "shared" else (v or "")
                      for k, v in cells]
            labels = [schema_name(v) for v in values]
            if literal_header:
                require(all(len(v) <= 120 and all(c.isprintable() for c in v)
                            for v in values), "literal header grammar")
                sh["literal_header"] = [v or None for v in values]
            confirmed = sum(v is not None for v in labels) >= 2
            sh.update(first_row_cells=len(cells),
                      recognized_header=labels if confirmed else None,
                      recognized_fields=sum(v is not None for v in labels),
                      header_confirmed=confirmed)
        return {"sheets": sheets, "embedded_images": sum(
                    n.startswith("xl/media/") for n in z.namelist()),
                "outcome_rows_interpreted": 0}

def docx_structure(raw):
    with bounded_zip(raw) as z:
        require("word/document.xml" in z.namelist(), "Word container")
        doc = ET.fromstring(z.read("word/document.xml"))
        tables = []
        for tbl in doc.iter(W+"tbl"):
            rows = tbl.findall(W+"tr")
            header = []
            if rows:
                for cell in rows[0].findall(W+"tc"):
                    header.append(schema_name("".join(t.text or "" for t in cell.iter(W+"t"))))
            tables.append({"rows": len(rows), "first_row_cells": len(header),
                           "recognized_header": header if sum(x is not None for x in header) >= 2 else None})
        return {"table_count": len(tables), "tables": tables,
                "embedded_object_count": sum(n.startswith("word/embeddings/") for n in z.namelist()),
                "embedded_image_count": sum(n.startswith("word/media/") for n in z.namelist()),
                "body_prose_inspected": False, "outcome_rows_interpreted": 0}

def text_encoding(raw):
    if raw.startswith((codecs.BOM_UTF16_LE, codecs.BOM_UTF16_BE)):
        return "utf-16"
    if raw.startswith(codecs.BOM_UTF8):
        return "utf-8-sig"
    probe = raw[:512]
    if probe[1::2].count(0) > len(probe) / 4:
        return "utf-16-le"
    if probe[::2].count(0) > len(probe) / 4:
        return "utf-16-be"
    return "utf-8"

def csv_header(raw):
    enc = text_encoding(raw)
    # Decode only to locate the first logical line. No later field values are indexed.
    line = raw.decode(enc).splitlines()[0]
    require(0 < len(line) <= 65536, "first line bound")
    candidates = []
    for sep in (",", "\t", ";", "|"):
        try:
            values = next(csv.reader([line], delimiter=sep, strict=True))
        except csv.Error:
            continue
        if 2 <= len(values) <= 1000:
            labels = [schema_name(v.strip()) for v in values]
            candidates.append((sum(v is not None for v in labels), len(labels), sep, labels))
    if not candidates:
        return {"encoding": enc, "header_confirmed": False, "outcome_rows_interpreted": 0}
    n, width, sep, labels = max(candidates, key=lambda v: (v[0], v[1]))
    return {"encoding": enc, "column_count": width, "delimiter": repr(sep),
            "recognized_header": labels if n >= 2 else None,
            "header_confirmed": n >= 2, "outcome_rows_interpreted": 0}

def documentation(raw):
    require(len(raw) <= 1000, "codebook bound")
    text = raw.decode(text_encoding(raw))
    # Exact known README only; retain documented field definitions, not examples/rows.
    definitions = [line.strip() for line in text.splitlines()
                   if DOC_HINT.search(line) and 2 <= len(line.split()) <= 50
                   and re.fullmatch(r"[A-Za-z0-9_ \t.,:;()'/\[\]=+\-]+", line)]
    return {"field_documentation": definitions, "physical_lines": len(text.splitlines()),
            "outcome_rows_interpreted": 0}

PROJECTIONS = {"xlsx_header": xlsx_structure, "docx_structure": docx_structure,
               "documentation": documentation, "csv_header": csv_header}

def main(dest):
    files = manifest()
    ledgers = [(ROOT / n).read_bytes() for n in LEDGERS]
    text = [x.decode("utf-8").casefold() for x in ledgers]
    require(not ledger_matches(["s9n2d", "x6gb8", "6n4ua", "10.1037/xlm0000540",
                                "10.3389/fpsyg.2022.915666"], text), "source exposure match")
    result = {"status": "EXACT_RETAINED_RESPONSE_SCHEMA_ONLY", "prior_sha256": PINS,
              "ledger_sha256": {n: hashlib.sha256(x).hexdigest() for n, x in zip(LEDGERS, ledgers)},
              "files": [], "errors": [], "human_outcomes_interpreted": False,
              "protected_outcomes_read": False, "independent_qualified": False}
    with tempfile.TemporaryDirectory() as d:
        root = Path(d)
        for ident, (node, mode) in PLAN.items():
            m = files[ident]
            try:
                raw = download("https://osf.io/download/"+ident+"/", root / ident, m["size"])
                require(len(raw) == m["size"] and hashlib.sha256(raw).hexdigest() == m["sha256"],
                        "source byte parity")
                result["files"].append({"id": ident, "node": node, "mode": mode,
                                        "size": len(raw), "sha256": m["sha256"],
                                        **PROJECTIONS[mode](raw)})
            except (OSError, ValueError, KeyError, TypeError, IndexError, ET.ParseError,
                    zipfile.BadZipFile, subprocess.CalledProcessError) as exc:
                result["errors"].append({"id": ident, "exception": type(exc).__name__})
                if isinstance(exc, subprocess.CalledProcessError):
                    result["download_stop"] = "provider_or_transfer_failure"
                    break
    Path(dest).write_text(json.dumps(result, indent=2, allow_nan=False)+"\n")

if __name__ == "__main__":
    main(sys.argv[1])
