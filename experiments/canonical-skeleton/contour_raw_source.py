"""Find original contour trial records and author schema without interpreting responses."""
import csv
import hashlib
import json
import re
import sys
import tempfile
from collections import Counter, defaultdict
from pathlib import Path, PurePosixPath

from contour_learning_design import HEADER, require
from recognition_sources import get, file_meta, next_page
from recognition_source_followup import download, metadata_zip

ROOT = Path(__file__).parent
PRIOR = ROOT / "results/contour-learning-source/contour-learning-source-20261212-01/source.json"
PRIOR_BLOB = "2456996aaa06bcd15648bab9219e2ef512827e0c"
NODES = ("t8wzy", "2zcvn", "5nr7k")
SOURCE_TYPES = {".r", ".py", ".m", ".js", ".psyexp", ".sps", ".sas", ".rmd"}
HEADER_TERMS = set(HEADER) | {
    "participant", "participant_id", "subject_id", "subj", "id", "trial_number", "trial_num",
    "trialtype", "block_number", "trial_index", "response", "resp", "respkey", "key", "choice",
    "correct_response", "correctresponse", "correct", "accuracy", "acc", "target",
    "target_category", "category", "category_label", "stimulus", "stimulus_id", "stim", "item",
    "file", "filename", "image", "image_name", "stimulus_file", "stimfile", "stimulus_name",
    "stimulus_filename", "stimulus_type", "item_id", "file_info", "rt", "reaction_time",
    "phase", "session", "order", "group", "schedule", "structure", "similarity",
    "study", "test", "studied", "old", "new", "oldnew", "condition", "feedback", "correct_label",
    "cat", "cat1", "cat2", "cat3", "previous", "previous_stimulus", "prev_file",
    "prev_cat", "previous_category", "category_set", "label", "labels", "trialid",
    "trialno", "blockno", "response_time", "time", "response_key", "correct_key", "is_correct",
    "responsecategory", "response_category", "trial_type", "category_structure",
    "catstructure", "temporalpattern", "catdiff", "studiedrec", "catdiffrec",
    "f1","f2","f3","f4","f5","f6","f7","f8"
}
HEADER_TERMS = {x.lower() for x in HEADER_TERMS}


def prior_manifest():
    raw = PRIOR.read_bytes()
    actual = hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()
    require(actual == PRIOR_BLOB, "prior manifest blob")
    j = json.loads(raw)
    require(j["status"] == "SOURCE_SCHEMA_ONLY" and not j["human_outcome_values_read"]
            and not j["protected_outcomes_read"], "prior status")
    result = {}
    for source in ("carvalho_goldstone_original", "carvalho_goldstone_reanalysis"):
        for m in j["sources"][source]["files"]:
            if m["node"] in NODES and m["public_file_id"]:
                ident = m["public_file_id"]
                if ident in result:
                    require(result[ident]["sha256"] == m["sha256"], "prior duplicate mismatch")
                result[ident] = m
    return result


def inventory(node, fetch=get):
    require(node in NODES, "unauthorized source node")
    queue = [(f"https://api.osf.io/v2/nodes/{node}/files/osfstorage/?page[size]=100", ())]
    seen = set()
    files = []
    while queue:
        url, parent = queue.pop(0)
        require(url not in seen and len(seen) < 48, "inventory bound")
        seen.add(url)
        page = fetch(url)
        for v in page["data"]:
            a = v["attributes"]
            name = a["name"]
            require(0 < len(name) <= 240 and name not in (".", "..") and
                    "/" not in name and "\\" not in name, "path component")
            if a["kind"] == "folder":
                href = v["relationships"]["files"]["links"]["related"]
                queue.append((href["href"] if isinstance(href, dict) else href, parent + (name,)))
            elif a["kind"] == "file":
                m = file_meta(v, node, [])
                ext = PurePosixPath(name).suffix.lower()
                # Do not publish individual filenames, which may contain participant IDs.
                if not re.fullmatch(r"\.[a-z0-9_-]{1,16}", ext):
                    ext = "other"
                roles = set(m["role_hints"])
                for token in parent:
                    for role in ("trial", "raw", "data", "analysis", "script", "code", "readme", "materials", "stimuli"):
                        if role in token.lower():
                            roles.add(role)
                files.append(dict(m, actual_extension=ext, role_hints=sorted(roles)))
                require(len(files) <= 600, "file count bound")
        nxt = next_page(page)
        if nxt:
            queue.append((nxt, parent))
    require(len({m["public_file_id"] for m in files}) == len(files), "duplicate source file ID")
    return files, len(seen)


def classify_header(raw):
    # Only return explicit known schema tokens. Never export or interpret a data row.
    try:
        line = raw.decode("utf-8-sig").rstrip("\r\n")
    except UnicodeDecodeError:
        return {"format": "non_utf8_or_binary"}
    if not line:
        return {"format": "blank_first_line"}
    for delimiter in ("\t", ",", ";", "|", " "):
        try:
            fields = next(csv.reader([line], delimiter=delimiter, strict=True))
        except csv.Error:
            continue
        fields = [x.strip() for x in fields]
        if (2 <= len(fields) <= 100 and len(fields) == len(set(fields)) and
                all(x.lower() in HEADER_TERMS for x in fields)):
            return {"format": "recognized_header", "delimiter": repr(delimiter),
                    "header": fields, "matches_exp2_header": tuple(fields) == HEADER}
    return {"format": "unrecognized_first_line", "delimiter_counts": {
        "tab": line.count("\t"), "comma": line.count(","), "semicolon": line.count(";"),
        "pipe": line.count("|"), "space": line.count(" ")}}


def inspect_file(m, root):
    p = download(m, root)
    ext = m["actual_extension"]
    result = {"id": m["public_file_id"], "node": m["node"], "extension": ext,
              "sha256": m["sha256"], "bytes": m["size"]}
    if ext in SOURCE_TYPES:
        # Static author code only; return boolean field/reference signals, not executable snippets.
        raw = p.read_bytes()
        try:
            source = raw.decode("utf-8-sig")
        except UnicodeDecodeError:
            return dict(result, format="unrecognized_code_encoding")
        result["format"] = "author_code_static"
        result["schema_signals"] = {k: bool(re.search(pat, source, re.I)) for k,pat in {
            "fileinfo": r"\bfileinfo\b", "a04": r"\ba04(?:\.gif)?\b",
            "stimulus_file": r"\b(?:stimulus|stim|image|file)_(?:file|name|id)\b",
            "read_table": r"\b(?:read\.table|read\.csv|read_csv|read_delim|textscan|loadtxt)\b",
            "response": r"\b(?:resp|response|choice|keypress)\b",
            "target": r"\b(?:corr_resp|correct_response|target|correct_key)\b",
            "gif": r"\.gif\b",
        }.items()}
    elif ext == ".zip":
        result.update(format="archive_inventory", **metadata_zip(p))
    else:
        with p.open("rb") as f:
            header = f.readline(8193)
        result.update(classify_header(header) if len(header) <= 8192 else {"format": "first_line_over_bound"})
    return result


def audit():
    prior = prior_manifest()
    result = {"status": "SOURCE_RAW_FORMAT_ONLY", "prior_blob": PRIOR_BLOB,
              "human_outcome_values_read": False, "protected_outcomes_read": False,
              "independent_qualified": False, "nodes": {}, "samples": []}
    with tempfile.TemporaryDirectory() as t:
        root = Path(t)
        all_files = []
        for node in NODES:
            files, pages = inventory(node)
            previous = {i:m for i,m in prior.items() if m["node"] == node}
            actual = {m["public_file_id"]:m for m in files}
            require(all(i in actual and actual[i]["size"] == m["size"] and
                        actual[i]["sha256"] == m["sha256"] for i,m in previous.items()), "prior source mismatch")
            if node == "t8wzy":
                require(set(actual) == set(previous), "complete Exp1 inventory drift")
            result["nodes"][node] = {
                "complete": True, "pages": pages, "files": files,
                "extension_counts": dict(Counter(m["actual_extension"] for m in files)),
                "previous_manifest_matches": len(previous)}
            all_files.extend(files)
        # Prior manifest-pinned files only. New file metadata is recorded, not downloaded.
        # Include explicit original trial-format candidates, not aggregate CSVs.
        groups = defaultdict(list)
        for m in all_files:
            ident = m["public_file_id"]
            if ident not in prior or not isinstance(m["size"], int) or not 0 < m["size"] <= 500_000:
                continue
            if not re.fullmatch(r"[0-9a-f]{64}", m["sha256"] or ""):
                continue
            ext = m["actual_extension"]
            if ext in SOURCE_TYPES or ext == ".zip" or (
                    m["node"] == "t8wzy" and m["extension"] == "other" and
                    "trial" in m["role_hints"]):
                groups[m["node"], ext].append(m)
        candidates = []
        for key, group in sorted(groups.items()):
            candidates.extend(sorted(group, key=lambda m: (m["size"], m["public_file_id"]))[:3])
        require(len(candidates) <= 24, "sample count bound")
        for m in candidates:
            try:
                result["samples"].append(inspect_file(m, root))
            except Exception as exc:
                result["samples"].append({"id": m["public_file_id"], "node": m["node"],
                                          "exception": type(exc).__name__})
        result["new_file_ids_unopened"] = sorted(m["public_file_id"] for m in all_files
                                                  if m["public_file_id"] not in prior)
    return result


if __name__ == "__main__":
    dest = Path(sys.argv[1])
    try:
        result = audit()
    except Exception as exc:
        result = {"status": "FAILED_RAW_FORMAT_AUDIT", "exception": type(exc).__name__,
                  "human_outcome_values_read": False, "protected_outcomes_read": False,
                  "independent_qualified": False}
    dest.write_text(json.dumps(result, indent=2, allow_nan=False) + "\n")
