"""Pinned Marzouki source-only audit; never inspect trial response values."""
import hashlib
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from retained_response_schema import ROOT, REL, pinned, require, xlsx_structure
from new_recognition_schema import download

RETAINED = "recognition-task-provenance-20261213-retained"
RETAINED_SHA = "79223f216a4e36cf07b50d18cf5bf9c6d596c6eb1130aa92c359a9ca19a18709"
PLAN = {"925ns": (399424, "12aef5f68c10336b0fd53052b01c6b1fb57db07ce2746368694b1c5ac3b90440"),
        "8pt3w": (889457, "87481e61707f3ec8dfa62f4dc5d013a2cc5a772dc3e77db85f1d5d8e5a2da715")}
EXPECTED = [None, "subject_nr", None, "condition", None, "language", "mask",
            "position", "response(key)", "accuracy", "response_time", "target", None]

def manifest():
    raw = (ROOT / REL / RETAINED / "source.json").read_bytes()
    require(hashlib.sha256(raw).hexdigest() == RETAINED_SHA, "retained archive digest")
    prev = json.loads(raw)
    require(prev["status"] == "EXACT_RETAINED_RESPONSE_SCHEMA_ONLY" and not prev["errors"]
            and prev["human_outcomes_interpreted"] is False
            and prev["protected_outcomes_read"] is False, "prior exposure")
    wb = next(f for f in prev["files"] if f["id"] == "925ns")
    require(wb["sheets"][0]["recognized_header"] == EXPECTED, "prior header parity")
    source = pinned("recognition-task-provenance-20261213-arabicmask")["wse"]
    require(source["inventory"]["complete"] and source["citation"]["id"] == "x6gb8"
            and source["citation"]["node_license"] is None, "source linkage")
    require({f["public_file_id"]: (f["size"], f["sha256"])
             for f in source["inventory"]["files"]} == PLAN, "source pins")
    return PLAN

def workbook(raw):
    out = xlsx_structure(raw, literal_header=True)
    require(len(out["sheets"]) == 1, "sheet count")
    sh = out["sheets"][0]
    require(sh["dimension"] == "A1:M5761" and sh["first_row_cells"] == 13
            and sh["recognized_header"] == EXPECTED, "exact prior header")
    return out

def run_tool(name, *args):
    return subprocess.run([name, *args], check=True, capture_output=True,
                          text=True, encoding="utf-8", errors="replace", timeout=30).stdout

def pdf_structure(path):
    require(path.read_bytes().startswith(b"%PDF-"), "PDF signature")
    names = ("pdfinfo", "pdffonts", "pdfimages", "pdftotext")
    missing = [n for n in names if shutil.which(n) is None]
    if missing:
        return {"status": "PDF_TOOLS_UNAVAILABLE", "missing": missing,
                "deployed_rasters_certified": False}
    versions = {}
    for name in names:
        r = subprocess.run([name, "-v"], capture_output=True, text=True, timeout=5, check=True)
        versions[name] = (r.stderr or r.stdout).splitlines()[0]
    info = run_tool("pdfinfo", str(path))
    props = {}
    for line in info.splitlines():
        key, sep, value = line.partition(":")
        if sep and key in {"Pages", "Page size", "PDF version", "Creator", "Producer", "Encrypted"}:
            props[key] = value.strip()
    require("Pages" in props and 0 < int(props["Pages"]) <= 100, "PDF page bound")
    fonts = run_tool("pdffonts", str(path)).splitlines()[2:]
    images = run_tool("pdfimages", "-list", str(path)).splitlines()[2:]
    require(len(fonts) <= 500 and len(images) <= 1000, "PDF inventory bound")
    txt = run_tool("pdftotext", "-layout", "-enc", "UTF-8", str(path), "-")
    require(len(txt) <= 2_000_000, "text extraction bound")
    return {"status": "PUBLICATION_LINKED_STIMULUS_LIST_STRUCTURE_ONLY",
            "tool_versions": versions, "pdf_properties": props,
            "pdf_font_inventory": fonts, "pdf_image_inventory": images,
            "arabic_codepoints_in_extracted_text": sum("\u0600" <= c <= "\u06ff" for c in txt),
            "text_characters": len(txt),
            "list_heading_flags": {word: bool(re.search(r"\b"+word+r"\b", txt, re.I))
                                   for word in ("stimuli", "words", "pseudowords", "nonwords", "arabic", "english")},
            "raw_text_exported": False, "deployed_rasters_certified": False,
            "warning": "PDF document fonts/images are not evidence of experimental rendering or keyboard configuration."}

def main(dest):
    manifest()
    ledgers = {n: (ROOT/n).read_bytes() for n in
               ("history/DATA.md", "history/DATA-ARCHIVE-20261213-PRESCORE.md")}
    require("English/Western Arabic numerals" in ledgers["history/DATA-ARCHIVE-20261213-PRESCORE.md"].decode(),
            "numeral/letter lineage distinction")
    require("MARZOUKI_SOURCE_ONLY_UNQUALIFIED" in ledgers["history/DATA.md"].decode(),
            "explicit source-only disposition")
    result = {"status": "MARZOUKI_SOURCE_ONLY_UNQUALIFIED", "prior_sha256": RETAINED_SHA,
              "ledger_sha256": {n: hashlib.sha256(b).hexdigest() for n,b in ledgers.items()},
              "files": [], "errors": [], "human_outcomes_interpreted": False,
              "protected_outcomes_read": False, "response_mapping_certified": False,
              "deployed_geometry_certified": False, "independent_qualified": False}
    with tempfile.TemporaryDirectory() as d:
        for ident, (size, sha) in PLAN.items():
            try:
                path = Path(d)/ident
                raw = download("https://osf.io/download/"+ident+"/", path, size)
                require(len(raw)==size and hashlib.sha256(raw).hexdigest()==sha, "source byte parity")
                evidence = workbook(raw) if ident == "925ns" else pdf_structure(path)
                result["files"].append({"id": ident, "size": size, "sha256": sha, **evidence})
            except (OSError, ValueError, KeyError, TypeError, IndexError, subprocess.SubprocessError) as exc:
                result["errors"].append({"id": ident, "exception": type(exc).__name__})
                result["status"] = "MARZOUKI_SOURCE_ONLY_PARTIAL"
                break
    Path(dest).write_text(json.dumps(result, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")

if __name__ == "__main__":
    main(sys.argv[1])
