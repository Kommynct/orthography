"""Exact source-role and stimulus-position design audit; no human response values."""
import collections
import csv
import hashlib
import io
import json
import re
import sys
import tempfile
from html.parser import HTMLParser
from pathlib import Path

from familiar_family_design import ROOT, prior, require, versioned_manifest, zip_schema
from familiar_family_provenance import WIENS_ID, WIENS_DOI, figshare_metadata, failure
from learned_identity_schema import csv_schema
from new_recognition_schema import download

DESIGN = ROOT / "results/recognition-task-provenance/recognition-task-provenance-20261213-design/source.json"
DESIGN_BLOB = "b87669d5631f10e17ba547f11fe2480252252423"
TABLE_IDS = {"v94zf", "fsdcp"}
SMALL_ID = 61809187
EEG = re.compile(r"\b(?:eeg|eeg recordings?|electroencephalogra\w*|brainvision|bids|neural data)\b", re.I)
LOG = re.compile(r"\b(?:log[\s_-]*files?|behavio[u]?ral[\s_-]*(?:data|logs?|responses?|records?))\b", re.I)
CODE = re.compile(r"\b(?:psychopy|experiment[\s_-]*(?:code|scripts?|programs?)|task[\s_-]*(?:code|scripts?))\b", re.I)
LETTERS = frozenset("BDFHLMPRST")


def pinned_design():
    raw = DESIGN.read_bytes()
    require(hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest() == DESIGN_BLOB, "design blob")
    j = json.loads(raw)
    require(j["status"] == "FAMILIAR_DESIGN_AND_SCHEMA_ONLY" and not j["errors"]
            and not j["human_outcome_values_read"] and not j["protected_outcomes_read"], "design source scope")
    evidence, files = prior()
    old = {r["id"]: r for r in files if r["id"] in TABLE_IDS}
    exact = {r["id"]: r for r in j["tables"] if r["id"] in TABLE_IDS}
    require(set(old) == set(exact) == TABLE_IDS, "exact table set")
    return evidence, j["wiens"], [(old[k], exact[k]) for k in sorted(old)]


def pos(value):
    s = value.strip()
    if re.fullmatch(r"-?[0-9]{1,3}(?:\.0+)?", s):
        return int(float(s))
    return None


def symbol(value):
    s = value.strip().upper()
    return s if len(s) == 1 and "A" <= s <= "Z" else None


def text(value):
    s = value.strip().upper()
    return s if s and len(s) <= 100 and s.isascii() and s.isalpha() else None


def indexed(values, number, base):
    i = number - base if number is not None else -1
    return values[i] if 0 <= i < len(values) else None


def tally(counter, key, available, matches):
    x = counter.setdefault(key, {"available": 0, "matches": 0})
    if available:
        x["available"] += 1
        x["matches"] += int(matches)


def table_rows(raw, m, exact):
    require(len(raw) == m["size"] and hashlib.sha256(raw).hexdigest() == m["sha256"], "file pin")
    h, _ = csv_schema(raw)
    require(all(h[k] == m["header"][k] for k in ("header_sha256", "physical_record_count", "columns", "delimiter")), "header pin")
    delimiter = "\t" if m["id"] == "v94zf" else ","
    reader = csv.reader(io.StringIO(raw.decode("utf-8-sig"), newline=""), delimiter=delimiter, strict=True)
    headers = next(reader)
    require(headers == exact["headers"], "literal header pin")
    return headers, reader


def burt(rows, headers):
    # Response, Acc, Cor Answer, Date and RT are never indexed.
    allowed = ("PID", "Trial No.", "Target", "Target position", "L1", "L2", "L3", "L4", "L5")
    ix = {k: headers.index(k) for k in allowed}
    counts, checks = collections.Counter(), {}
    positions, targets = collections.Counter(), collections.Counter()
    readers, keys = set(), set()
    qualified = collections.Counter()
    for row in rows:
        require(len(row) == len(headers), "row width")
        counts["rows"] += 1
        target = symbol(row[ix["Target"]])
        p = pos(row[ix["Target position"]])
        letters = [symbol(row[ix["L" + str(i)]]) for i in range(1, 6)]
        positions[str(p) if p is not None else "unclassified"] += 1
        targets[target if target in LETTERS else "unclassified"] += 1
        pid = row[ix["PID"]].strip()
        trial = pos(row[ix["Trial No."]])
        if pid:
            readers.add(pid)
        if pid and trial is not None:
            keys.add((pid, trial))
        complete = bool(pid and trial is not None and target in LETTERS and all(s in LETTERS for s in letters))
        counts["complete_design_rows"] += int(complete)
        for base in (0, 1):
            selected = indexed(letters, p, base)
            ok = complete and selected is not None
            tally(checks, "position_base_" + str(base), ok, selected == target)
            if ok and selected == target:
                qualified[str(base)] += 1
        if not complete:
            counts["unclassified_design_rows"] += 1
    return {"counts": dict(counts), "position_counts": dict(positions), "target_counts": dict(targets),
            "distinct_reader_codes": len(readers), "distinct_reader_trial_keys": len(keys),
            "position_binding_hypotheses": checks, "matching_complete_rows": dict(qualified),
            "interpretation": "Design parity only; no response-key meaning or task exclusions inferred."}


def scaltritti(rows, headers):
    allowed = ("Subject", "Trial", "Running", "Sublist", "W1", "W2", "W3", "WS1", "WS2", "WS3",
               "Target_Word", "Tgt_Word_Pos", "Tgt_Letter_Pos", "Tgt_Letter")
    ix = {k: headers.index(k) for k in allowed}
    counts, checks = collections.Counter(), {}
    letters, word_positions, letter_positions = collections.Counter(), collections.Counter(), collections.Counter()
    readers, keys = set(), set()
    conditions = {}
    for row in rows:
        require(len(row) == len(headers), "row width")
        counts["rows"] += 1
        target = symbol(row[ix["Tgt_Letter"]])
        target_word = text(row[ix["Target_Word"]])
        wp, lp = pos(row[ix["Tgt_Word_Pos"]]), pos(row[ix["Tgt_Letter_Pos"]])
        w = [text(row[ix["W" + str(i)]]) for i in range(1, 4)]
        ws = [text(row[ix["WS" + str(i)]]) for i in range(1, 4)]
        letters[target or "unclassified"] += 1
        word_positions[str(wp) if wp is not None else "unclassified"] += 1
        letter_positions[str(lp) if lp is not None else "unclassified"] += 1
        pid, trial = row[ix["Subject"]].strip(), row[ix["Trial"]].strip()
        if pid:
            readers.add(pid)
        if pid and trial:
            keys.add((pid, trial, target_word))
        # Hash task condition codes; no raw participant or trial values exported.
        condition = hashlib.sha256(json.dumps([row[ix["Running"]], row[ix["Sublist"]]],
                                               ensure_ascii=False).encode()).hexdigest()
        c = conditions.setdefault(condition, {"rows": 0, "binding": {}})
        require(len(conditions) <= 512, "condition bound")
        c["rows"] += 1
        for family, words in (("W", w), ("WS", ws)):
            for wb in (0, 1):
                word = indexed(words, wp, wb)
                tally(checks, family + "_word_base_" + str(wb), word is not None and target_word is not None, word == target_word)
                for lb in (0, 1):
                    selected = indexed(word or "", lp, lb)
                    ok = selected is not None and target is not None
                    key = family + "_word_base_" + str(wb) + "_letter_base_" + str(lb)
                    tally(checks, key, ok, selected == target)
                    tally(c["binding"], key, ok, selected == target)
        for lb in (0, 1):
            selected = indexed(target_word or "", lp, lb)
            tally(checks, "target_word_letter_base_" + str(lb), selected is not None and target is not None, selected == target)
        counts["classifiable_letter"] += int(target is not None)
        counts["classifiable_target_word"] += int(target_word is not None)
    return {"counts": dict(counts), "target_letter_counts": dict(letters),
            "word_position_counts": dict(word_positions), "letter_position_counts": dict(letter_positions),
            "distinct_reader_codes": len(readers), "distinct_reader_trial_target_keys": len(keys),
            "binding_hypotheses": checks, "condition_binding": conditions,
            "interpretation": "Compare all literal design hypotheses, do not select presented context or assign condition meanings without source methods."}


class Plain(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts = []
    def handle_data(self, data):
        self.parts.append(data)
    def handle_starttag(self, tag, attrs):
        if tag in {"p", "br", "li", "div"}:
            self.parts.append("\n")
    def handle_endtag(self, tag):
        if tag in {"p", "li", "div"}:
            self.parts.append("\n")


def role_evidence(name, description):
    # Only explicit role-named files or source description clauses containing
    # the exact filename. Never infer a data archive is behavioral from size.
    require(re.fullmatch(r"[A-Za-z0-9_. ()-]{1,180}\.zip", name, re.I) is not None, "publisher filename")
    parser = Plain()
    parser.feed(description)
    content = "".join(parser.parts)
    clauses = [s.strip() for s in re.split(r"[\r\n]+|(?<=[!?;])\s+|(?<=\.)\s+(?=[A-Z])", content)
               if name.casefold() in s.casefold()]
    name_role = bool((LOG.search(name) or CODE.search(name)) and not EEG.search(name))
    linked = []
    for s in clauses:
        if len(s) <= 800 and (LOG.search(s) or CODE.search(s)) and not EEG.search(s):
            linked.append(s)
    # Export role evidence as hashes and semantic flags, not arbitrary article text.
    return {"filename": name, "explicit_filename_role": name_role,
            "filename_linked_description_clauses": [{"sha256": hashlib.sha256(s.encode()).hexdigest(),
                 "log_role": bool(LOG.search(s)), "code_role": bool(CODE.search(s))} for s in linked],
            "role_certified": bool((name_role or linked) and not EEG.search(name)
                                   and not any(EEG.search(s) for s in clauses))}


def wiens(evidence, old, root, getter=figshare_metadata):
    j = getter("https://api.figshare.com/v2/articles/" + str(WIENS_ID))
    inventory = versioned_manifest(evidence, lambda _: j)
    require(len(inventory) == old["file_count"] == 3, "exact manifest cardinality")
    pins = {f["id"]: f for f in old["files"]}
    require(set(pins) == {f["id"] for f in inventory}, "exact archive IDs")
    for f in inventory:
        require(all(f[k] == pins[f["id"]][k] for k in ("size", "computed_md5", "supplied_md5", "extension")),
                "archive pin")
    source_files = {f["id"]: f for f in j["files"]}
    result = {"doi": WIENS_DOI + ".v1", "files": [], "large_archive_downloads": 0,
              "small_archive_downloaded": False, "schema_probe": None}
    for i in sorted(source_files):
        f = source_files[i]
        name = f.get("name", "")
        require(re.fullmatch(r"[A-Za-z0-9_. ()-]{1,180}\.zip", name, re.I) is not None, "publisher filename")
        result["files"].append({"id": i, "filename": name, "size": pins[i]["size"]})
    f = source_files[SMALL_ID]
    pin = pins[SMALL_ID]
    evidence_role = role_evidence(f["name"], str(j.get("description", "")) + "\n" + str(f.get("description", "")))
    result["small_archive_role"] = evidence_role
    if not evidence_role["role_certified"] or f.get("is_link_only"):
        result["schema_probe"] = {"status": "ROLE_UNRESOLVED_NO_DOWNLOAD"}
        return result
    p = root / str(SMALL_ID)
    result["schema_probe"] = {"status": "TRANSFER_ATTEMPTED", "id": SMALL_ID}
    try:
        raw = download("https://api.figshare.com/v2/file/download/" + str(SMALL_ID), p, pin["size"])
        result["small_archive_downloaded"] = True
        require(len(raw) == pin["size"] and hashlib.md5(raw).hexdigest() == pin["computed_md5"], "small file pin")
        result["schema_probe"].update({"status": "SCHEMA_ONLY", "sha256": hashlib.sha256(raw).hexdigest(),
                                       "schema": zip_schema(p)})
    except Exception as exc:
        result["schema_probe"].update(failure(exc))
    return result


def inspect():
    evidence, old, tables = pinned_design()
    result = {"status": "FAMILIAR_POSITION_AND_ROLE_ONLY", "prior_design_blob": DESIGN_BLOB,
              "tables": [], "errors": [], "human_outcome_values_read": False,
              "protected_outcomes_read": False, "independent_qualified": False}
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        for m, exact in tables:
            i = m["id"]
            try:
                raw = download("https://osf.io/download/" + i + "/", root / i, m["size"])
                headers, rows = table_rows(raw, m, exact)
                data = burt(rows, headers) if i == "fsdcp" else scaltritti(rows, headers)
                require(data["counts"]["rows"] == exact["row_count"], "row count pin")
                result["tables"].append({"id": i, "sha256": m["sha256"], "outcome_columns_indexed": 0, **data})
            except Exception as exc:
                result["errors"].append({"id": i, **failure(exc)})
        try:
            result["wiens"] = wiens(evidence, old, root)
        except Exception as exc:
            result["wiens"] = failure(exc)
    return result


if __name__ == "__main__":
    Path(sys.argv[1]).write_text(json.dumps(inspect(), ensure_ascii=False, indent=2, allow_nan=False) + "\n")
