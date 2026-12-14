"""Marzouki design-only projection and stimulus-list inspection; no selected responses."""
import hashlib
import io
import json
import posixpath
import re
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict
from pathlib import Path

from marzouki_source import PLAN, manifest as previous_manifest, workbook
from retained_response_schema import ROOT, REL, M, R, P, bounded_zip, require, text_of
from new_recognition_schema import download

PREVIOUS = "recognition-task-provenance-20261213-marzouki"
DIGEST = "449214c014dc50edbac02df72c0b5031a5558fff87206adee823df4b0fe51273"
PDF_VERSION = "7.3.1"
PDF_COMMIT = "bacdedfed0816feefba26955263afafe5dd94755"
HEADER = ["count", "subject_nr", "CR", "condition", "file", "language", "mask",
          "position", "response(key)", "accuracy", "response_time", "target", "token"]
DESIGN = {"B": "subject_nr", "D": "condition", "F": "language",
          "G": "mask", "H": "position", "L": "target"}
STRATUM = ("language", "condition", "mask", "position")

def manifest():
    previous_manifest()
    raw = (ROOT / REL / PREVIOUS / "source.json").read_bytes()
    require(hashlib.sha256(raw).hexdigest() == DIGEST, "prior digest")
    j = json.loads(raw)
    require(j["status"] == "MARZOUKI_SOURCE_ONLY_UNQUALIFIED" and not j["errors"]
            and j["human_outcomes_interpreted"] is False
            and j["protected_outcomes_read"] is False, "prior status")
    w, p = j["files"]
    require(w["id"] == "925ns" and w["sheets"][0]["literal_header"] == HEADER
            and p["id"] == "8pt3w" and p["status"] == "PDF_TOOLS_UNAVAILABLE", "prior schema")
    require({f["id"]: (f["size"], f["sha256"]) for f in j["files"]} == PLAN, "source pins")
    return PLAN

def design_cell(cell):
    require(cell.find(M+"f") is None, "design formula")
    typ = cell.get("t", "n")
    if typ == "inlineStr":
        return ("literal", text_of(cell))
    value = cell.findtext(M+"v")
    if value is None:
        return ("literal", "")
    if typ == "s":
        n = int(value)
        require(0 <= n <= 2_000_000, "design shared-string index")
        return ("shared", n)
    require(typ in {"n", "str", "b"}, "design cell type")
    return ("literal", value)

def worksheet_name(z):
    b = ET.fromstring(z.read("xl/workbook.xml"))
    sheets = list(b.iter(M+"sheet"))
    require(len(sheets) == 1, "one sheet")
    links = ET.fromstring(z.read("xl/_rels/workbook.xml.rels"))
    names = [e.get("Target") for e in links.iter(P+"Relationship")
             if e.get("Id") == sheets[0].get(R+"id")
             and e.get("Type", "").endswith("/worksheet")
             and e.get("TargetMode") != "External"]
    require(len(names) == 1 and names[0], "worksheet relationship")
    name = names[0]
    name = name.lstrip("/") if name.startswith("/") else posixpath.normpath("xl/"+name)
    require(re.fullmatch(r"xl/worksheets/sheet[0-9]+\.xml", name), "worksheet path")
    return name

def design_rows(raw):
    require(workbook(raw)["sheets"][0]["literal_header"] == HEADER, "literal header parity")
    rows, wanted, row_indices, validations = [], set(), set(), []
    with bounded_zip(raw) as z:
        name = worksheet_name(z)
        with z.open(name) as f:
            for _, row in ET.iterparse(f, events=("end",)):
                if row.tag == M+"dataValidation":
                    # Never evaluate formulas or follow referenced cell ranges.
                    validations.append({"type": row.get("type"), "range": row.get("sqref")})
                    require(len(validations) <= 100, "validation metadata bound")
                if row.tag != M+"row":
                    continue
                idx = int(row.get("r"))
                require(1 <= idx <= 5761 and idx not in row_indices, "row index")
                row_indices.add(idx)
                if idx > 1:
                    selected = {}
                    for cell in row.findall(M+"c"):
                        ref = re.fullmatch(r"([A-Z]{1,3})([0-9]+)", cell.get("r", ""))
                        require(ref and int(ref[2]) == idx, "cell reference")
                        col = ref[1]
                        if col not in DESIGN:
                            continue  # No type, formula, value or shared index read for any other column.
                        field = DESIGN[col]
                        require(field not in selected, "duplicate design cell")
                        selected[field] = design_cell(cell)
                        if selected[field][0] == "shared":
                            wanted.add(selected[field][1])
                    rows.append(selected)
                row.clear()
        found = {}
        if wanted:
            with z.open("xl/sharedStrings.xml") as f:
                for n, (_, element) in enumerate((v for v in ET.iterparse(f, events=("end",))
                                                   if v[1].tag == M+"si")):
                    if n in wanted:
                        found[n] = text_of(element)
                        if found.keys() == wanted:
                            break
                    element.clear()
            require(found.keys() == wanted, "design shared-string parity")
    output = []
    for row in rows:
        values = {k: (found[v] if kind == "shared" else v) for k, (kind, v) in row.items()}
        require(all(len(v) <= 120 and all(c.isprintable() for c in v)
                    for v in values.values()), "design value bound")
        output.append(values)
    require(1 in row_indices, "header row")
    return output, len(row_indices)-1, validations

def summarize_design(rows, physical, validations):
    reader_counts, missing, strata, targets = Counter(), Counter(), Counter(), defaultdict(Counter)
    complete = 0
    for row in rows:
        for field in DESIGN.values():
            if not row.get(field):
                missing[field] += 1
        if row.get("subject_nr"):
            reader_counts[row["subject_nr"]] += 1
        if all(row.get(field) for field in DESIGN.values()):
            complete += 1
            strata[tuple(row[k] for k in STRATUM)] += 1
            targets[row["language"]][row["target"]] += 1
    require(len(reader_counts) <= 200 and len(strata) <= 200 and len(targets) <= 10
            and all(len(x) <= 200 for x in targets.values()), "design cardinality bound")
    return {
        "physical_data_rows": physical, "complete_design_rows": complete,
        "nominal_rows": 5760, "missing_design_fields": dict(sorted(missing.items())),
        "distinct_source_reader_keys": len(reader_counts),
        "rows_per_reader_histogram": dict(sorted(Counter(reader_counts.values()).items())),
        "condition_opportunities": [{**dict(zip(STRATUM, k)), "rows": n}
                                    for k,n in sorted(strata.items())],
        "target_field_codes_by_language": {
            lang: [{"codepoints": ["U+%04X" % ord(c) for c in value], "opportunities": n}
                   for value,n in sorted(counts.items())]
            for lang,counts in sorted(targets.items())},
        "data_validation_metadata_only": validations,
        "design_columns": list(DESIGN.values()),
        "unread_columns": [v for v in HEADER if v not in DESIGN.values()],
        "raw_reader_keys_exported": False, "valid_response_trials_certified": False,
        "outcome_rows_interpreted": 0,
        "warning": "Target field codes are expected-target design values, not certified chosen-letter encoding or offered response set."
    }

def pdf_parser():
    import pypdf
    require(pypdf.__version__ == PDF_VERSION, "PDF parser version")
    checkout = ROOT / ".source-pypdf"
    require(Path(pypdf.__file__).resolve().is_relative_to(checkout.resolve()), "PDF parser source path")
    sha = subprocess.check_output(["git", "-C", str(checkout), "rev-parse", "HEAD"],
                                  text=True, timeout=5).strip()
    require(sha == PDF_COMMIT, "PDF parser commit")
    return pypdf

def resolved(obj):
    return obj.get_object() if obj is not None else None

def pdf_inventory(raw, reader_class):
    require(raw.startswith(b"%PDF-"), "PDF signature")
    reader = reader_class(io.BytesIO(raw), strict=True)
    require(not reader.is_encrypted and 0 < len(reader.pages) <= 100, "PDF scope")
    fonts, pages, flags = set(), [], set()
    hints = ("stimuli", "words", "pseudowords", "nonwords", "arabic", "english",
             "keyboard", "layout", "font", "mask", "response", "target", "token",
             "key", "display", "opensesame")
    def inspect(resources, depth=0):
        require(depth <= 8, "PDF nested resources")
        res = resolved(resources)
        if res is None:
            return 0
        font_map = resolved(res.get("/Font"))
        if font_map is not None:
            require(len(font_map) <= 500, "PDF font bound")
            for indirect in font_map.values():
                f = resolved(indirect)
                base = str(f.get("/BaseFont", ""))
                kind = str(f.get("/Subtype", ""))
                require(len(base) <= 200 and len(kind) <= 100, "PDF font label")
                fonts.add((base, kind))
        xobjects = resolved(res.get("/XObject"))
        if xobjects is None:
            return 0
        require(len(xobjects) <= 1000, "PDF XObject bound")
        count = 0
        for indirect in xobjects.values():
            obj = resolved(indirect)
            typ = obj.get("/Subtype")
            if typ == "/Image":
                count += 1
            elif typ == "/Form":
                count += inspect(obj.get("/Resources"), depth+1)
            require(count <= 1000, "PDF image bound")
        return count
    total_chars = 0
    for page in reader.pages:
        images = inspect(page.get("/Resources"))
        txt = page.extract_text()
        total_chars += len(txt)
        require(total_chars <= 2_000_000, "PDF text bound")
        flags.update(h for h in hints if re.search(r"\b"+h+r"\b", txt, re.I))
        pages.append({"width_points": float(page.mediabox.width),
                      "height_points": float(page.mediabox.height),
                      "image_xobject_references": images,
                      "text_characters": len(txt),
                      "arabic_block_characters": sum("\u0600" <= c <= "\u06ff" for c in txt)})
    return {"status": "STIMULUS_LIST_DOCUMENT_STRUCTURE_ONLY", "pdf_header": reader.pdf_header,
            "page_count": len(pages), "pages": pages,
            "font_resources": [{"base_font": n, "subtype": t} for n,t in sorted(fonts)],
            "document_keyword_flags": {h: h in flags for h in hints},
            "raw_text_exported": False, "inline_images_and_annotations_not_inventoried": True,
            "deployed_rasters_certified": False,
            "warning": "Document resources are not evidence of the font, shaping, spacing or pixels used in the experiment."}

def main(dest):
    manifest()
    parser = pdf_parser()  # Verify runtime before any transfer.
    result = {"status": "MARZOUKI_DESIGN_AND_STIMULUS_LIST_ONLY",
              "prior_sha256": DIGEST, "pdf_parser": {"version": PDF_VERSION, "commit": PDF_COMMIT},
              "files": [], "errors": [], "human_outcomes_interpreted": False,
              "protected_outcomes_read": False, "response_mapping_certified": False,
              "deployed_geometry_certified": False, "independent_qualified": False}
    with tempfile.TemporaryDirectory() as d:
        for ident in ("8pt3w", "925ns"):
            size, sha = PLAN[ident]
            try:
                path = Path(d)/ident
                raw = download("https://osf.io/download/"+ident+"/", path, size)
                require(len(raw)==size and hashlib.sha256(raw).hexdigest()==sha, "source byte parity")
                report = (pdf_inventory(raw, parser.PdfReader) if ident == "8pt3w"
                          else summarize_design(*design_rows(raw)))
                result["files"].append({"id": ident, "size": size, "sha256": sha, **report})
            except (OSError, ValueError, KeyError, TypeError, IndexError, ET.ParseError,
                    subprocess.SubprocessError, parser.errors.PyPdfError) as exc:
                result["errors"].append({"id": ident, "exception": type(exc).__name__})
                result["status"] = "MARZOUKI_DESIGN_AND_STIMULUS_LIST_PARTIAL"
                break
    Path(dest).write_text(json.dumps(result, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")

if __name__ == "__main__":
    main(sys.argv[1])
