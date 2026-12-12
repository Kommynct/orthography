"""Outcome-blind contour learning source linkage; never interpret selected responses."""
import csv
import hashlib
import json
import re
import sys
import tempfile
from collections import Counter, defaultdict
from pathlib import Path, PurePosixPath

from recognition_sources import get, file_meta, next_page
from recognition_source_followup import download

ROOT = Path(__file__).parent
PRIOR = ROOT / "results/contour-learning-source/contour-learning-source-20261212-01/source.json"
PRIOR_BLOB = "2456996aaa06bcd15648bab9219e2ef512827e0c"
STIM_NODE = "x649j"
DATA_NODE = "2zcvn"
TABLES = ("wdsaq", "5eqv2")
DOC = "5wrje"
FIELDS = ("subject", "condition", "trial_type", "trial", "block", "corr_resp",
          "fileinfo", "schedule", "studied", "cat_structure", "temporal_pattern")
HEADER = ("subject", "condition", "trial_type", "trial", "block", "resp", "corr_resp",
          "hit", "RT", "fileinfo", "schedule", "cat_diff", "studied", "cat_diff_rec",
          "studied_rec", "rt_correct", "cat_structure", "temporal_pattern")


def require(ok, message):
    if not ok:
        raise ValueError(message)


def pinned_prior():
    raw = PRIOR.read_bytes()
    blob = hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()
    require(blob == PRIOR_BLOB, "source blob drift")
    j = json.loads(raw)
    require(j["status"] == "SOURCE_SCHEMA_ONLY" and not j["human_outcome_values_read"], "source status")
    source = j["sources"]["carvalho_goldstone_original"]
    manifest = {x["public_file_id"]: x for x in source["files"] if x["public_file_id"]}
    for i in TABLES:
        require(manifest[i]["node"] == DATA_NODE, "table node")
        require(any(s["id"] == i and tuple(s.get("header", ())) == HEADER
                    and s["sha256"] == manifest[i]["sha256"] for s in source["schemas"]), "table schema")
    require(manifest[DOC]["node"] == STIM_NODE and "readme" in manifest[DOC]["role_hints"], "documentation provenance")
    return manifest


def asset_inventory(fetch=get):
    queue = [(f"https://api.osf.io/v2/nodes/{STIM_NODE}/files/osfstorage/?page[size]=100", ())]
    seen = set()
    assets = []
    counts = Counter()
    while queue:
        url, parent = queue.pop(0)
        require(url not in seen and len(seen) < 64, "inventory traversal bound/loop")
        seen.add(url)
        page = fetch(url)
        for v in page["data"]:
            a = v["attributes"]
            name = a["name"]
            require(0 < len(name) <= 240 and name not in (".", "..") and "/" not in name and "\\" not in name, "asset path component")
            if a["kind"] == "folder":
                href = v["relationships"]["files"]["links"]["related"]
                queue.append((href["href"] if isinstance(href, dict) else href, parent + (name,)))
            elif a["kind"] == "file":
                m = file_meta(v, STIM_NODE, [])
                counts[m["extension"]] += 1
                if m["extension"] == ".gif":
                    require(re.fullmatch(r"[a-z0-9]{5,24}", m["public_file_id"] or "") and
                            re.fullmatch(r"[0-9a-f]{64}", m["sha256"] or "") and
                            isinstance(m["size"], int) and 0 < m["size"] <= 1_000_000, "asset manifest")
                    assets.append(dict(m, path="/".join(parent + (name,))))
                    require(len(assets) <= 600, "asset count bound")
        nxt = next_page(page)
        if nxt:
            queue.append((nxt, parent))
    require(len({a["path"] for a in assets}) == len(assets) and
            len({a["public_file_id"] for a in assets}) == len(assets), "duplicate asset path/id")
    return sorted(assets, key=lambda a: a["path"]), dict(counts), len(seen)


def match_asset(token, by_name):
    # Exact basename only. Never append an extension, case-fold, or guess a category.
    if "\\" in token:
        token = token.replace("\\", "/")
    name = PurePosixPath(token).name
    match = by_name.get(name, ())
    return match[0] if len(match) == 1 else None


def summarize(path, assets):
    by_name = defaultdict(list)
    for i, a in enumerate(assets):
        by_name[PurePosixPath(a["path"]).name].append(i)
    records = []
    labels = defaultdict(set)
    groups = defaultdict(list)
    readers = {}
    tokens = Counter()
    counts = Counter()
    conditions = Counter()
    distinct_labels = defaultdict(set)
    with path.open(encoding="utf-8-sig", newline="") as f:
        r = csv.reader(f, strict=True)
        header = next(r)
        require(tuple(header) == HEADER, "table header drift")
        ix = [header.index(k) for k in FIELDS]
        for n, row in enumerate(r):
            require(len(row) == len(header), "table row width")
            # Only design fields; resp, hit, RT, rt_correct never indexed.
            subject, condition, phase, trial, block, correct, stimulus, schedule, studied, structure, temporal = (
                row[i] for i in ix)
            counts["rows"] += 1
            if subject not in readers:
                readers[subject] = len(readers)
            rid = readers[subject]
            key = (rid, condition, schedule, structure, phase)
            if not subject:
                counts["blank_subject"] += 1
            if not correct:
                counts["blank_target_label"] += 1
            asset = match_asset(stimulus, by_name)
            counts["exact_unique_basename_rows" if asset is not None else "unresolved_asset_rows"] += 1
            if re.fullmatch(r"[A-Za-z0-9_./\\ :+-]{1,100}", stimulus):
                tokens[stimulus] += 1
            else:
                counts["non_schema_stimulus_token_rows"] += 1
            # Label consistency is a necessary check, not proof of choice coding.
            if asset is not None and correct:
                labels[(rid, condition, schedule, structure, asset)].add(correct)
            distinct_labels[(rid, condition, schedule, structure)].add(correct)
            def integer(v):
                return int(v.split(".")[0]) if re.fullmatch(r"[0-9]+(?:\.0+)?", v) else None
            t, k = integer(trial), integer(block)
            counts["unparsed_trial_rows"] += int(t is None)
            counts["unparsed_block_rows"] += int(k is None)
            groups[key].append((k, t))
            for name, value in (("phase", phase), ("condition", condition), ("schedule", schedule),
                                ("structure", structure), ("studied", studied), ("temporal", temporal)):
                if re.fullmatch(r"[A-Za-z0-9_. /+-]{1,60}", value):
                    conditions[(name, value)] += 1
            records.append((n, rid, asset if asset is not None else -1, k, t))
    require(len(tokens) <= 600 and len(readers) <= 3000, "design bound")
    require(len(conditions) <= 200, "condition token bound")
    groupsizes = Counter(len(v) for v in groups.values())
    target_counts = Counter(len(v) for v in distinct_labels.values())
    counts["subject_asset_target_inconsistent"] = sum(len(v) != 1 for v in labels.values())
    counts["duplicate_block_trial_groups"] = sum(len(v) != len(set(v)) for v in groups.values())
    counts["subject_condition_schedule_groups"] = len(distinct_labels)
    # Output no reader identifiers, responses, or correctness values.
    return {
        "counts": dict(counts), "reader_tokens": len(readers),
        "reader_phase_group_size_histogram": dict(groupsizes),
        "target_label_cardinality_histogram": dict(target_counts),
        "condition_counts": [{"field": k, "value": v, "rows": c} for (k, v), c in sorted(conditions.items())],
        "unique_stimulus_references": [{"reference": k, "rows": v, "asset_index": match_asset(k, by_name)}
                                      for k, v in sorted(tokens.items())],
        "choice_code_certified": False, "offer_set_certified": False,
        "asset_bytes_verified": False,
    }


def audit(dest):
    manifest = pinned_prior()
    assets, counts, pages = asset_inventory()
    previous = {i: m for i, m in manifest.items() if m["node"] == STIM_NODE and m["extension"] == ".gif"}
    actual = {a["public_file_id"]: a for a in assets}
    require(all(i in actual and actual[i]["sha256"] == m["sha256"] and actual[i]["size"] == m["size"]
                for i, m in previous.items()), "previous asset manifest mismatch")
    result = {"status": "SOURCE_DESIGN_ONLY", "human_outcome_values_read": False,
              "protected_outcomes_read": False, "independent_qualified": False,
              "prior_blob": PRIOR_BLOB, "asset_node": STIM_NODE,
              "inventory_complete": True, "asset_count": len(assets), "inventory_pages": pages,
              "inventory_extensions": counts, "assets": assets, "tables": {}}
    with tempfile.TemporaryDirectory() as t:
        root = Path(t)
        p = download(manifest[DOC], root)
        # Explicitly pinned author README, not a participant table.
        doc = p.read_text(encoding="utf-8-sig")
        require(len(doc) <= 4000 and "\0" not in doc, "documentation bound")
        # Only design description lines; no aggregate accuracy, response values or personal contacts.
        result["documentation"] = {"id": DOC, "sha256": manifest[DOC]["sha256"],
            "design_lines": [line[:350] for line in doc.splitlines()
                 if re.search(r"categor|stim|file|feature|label|similar|trial", line, re.I)
                 and not re.search(r"@|accuracy|performance|correctness|percent|mean|p\s*[=<]", line, re.I)][:50]}
        for ident in TABLES:
            p = download(manifest[ident], root)
            result["tables"][ident] = {"sha256": manifest[ident]["sha256"], **summarize(p, assets)}
    return result


if __name__ == "__main__":
    dest = Path(sys.argv[1])
    try:
        result = audit(dest)
    except Exception as exc:
        result = {"status": "FAILED_SOURCE_DESIGN", "exception": type(exc).__name__,
                  "human_outcome_values_read": False, "protected_outcomes_read": False,
                  "independent_qualified": False}
    dest.write_text(json.dumps(result, indent=2, allow_nan=False) + "\n")
