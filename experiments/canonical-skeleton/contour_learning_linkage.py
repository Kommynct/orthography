"""Verify original contour bytes and strict design-only stimulus/category linkage."""
import csv
import hashlib
import itertools
import json
import re
import struct
import sys
import tempfile
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from contour_learning_design import HEADER, FIELDS, TABLES, pinned_prior, require
from recognition_source_followup import download

ROOT = Path(__file__).parent
PRIOR = ROOT / "results/contour-learning-design/contour-learning-design-20261212-01/source.json"
PRIOR_BLOB = "6a4eb2b59bd9ce10ba55cb014fc8c3fe14341997"
STRUCTURES = {"high_similarity": "HighSimilarity", "low_similarity": "LowSimilarity"}
TABLE_STRUCTURE = dict(zip(TABLES, STRUCTURES))
CATEGORIES = "abcdef"
EXPECTED_ROWS = dict(zip(TABLES, (29568, 33600)))


def load_design():
    raw = PRIOR.read_bytes()
    actual = hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()
    require(actual == PRIOR_BLOB, "design provenance")
    j = json.loads(raw)
    require(j["status"] == "SOURCE_DESIGN_ONLY" and j["inventory_complete"] and
            not j["human_outcome_values_read"] and not j["protected_outcomes_read"], "design status")
    assets = j["assets"]
    expected = {f"{folder}/{c}/{c}{n:02d}.gif"
                for folder in STRUCTURES.values() for c in CATEGORIES for n in range(1, 17)}
    require(len(assets) == 192 and {a["path"] for a in assets} == expected, "complete asset inventory")
    return j


def verify_asset(m, root):
    p = download(m, root)
    with p.open("rb") as f:
        header = f.read(13)
    require(len(header) == 13 and header[:6] in (b"GIF87a", b"GIF89a"), "GIF header")
    width, height = struct.unpack_from("<HH", header, 6)
    require(0 < width <= 4096 and 0 < height <= 4096, "GIF dimensions")
    return {"path": m["path"], "public_file_id": m["public_file_id"],
            "sha256": m["sha256"], "bytes": m["size"], "width": width, "height": height}


def exact_asset(structure, filename, assets):
    folder = STRUCTURES.get(structure)
    m = re.fullmatch(r"([a-f])(?:0[1-9]|1[0-6])\.gif", filename)
    if folder is None or m is None:
        return None
    return assets.get(f"{folder}/{m.group(1)}/{filename}")


def integer(v):
    require(re.fullmatch(r"[0-9]+(?:\.0+)?", v), "noninteger design token")
    return int(v.split(".")[0])


def diagnostic_mapping(rows):
    """Find all maximum-agreement label bijections, never use them to repair data."""
    labels = sorted({r["correct"] for r in rows})
    if len(labels) != 3 or "" in labels:
        return None, 0
    count = Counter((r["correct"], r["category"]) for r in rows)
    best, maps = -1, []
    for cats in itertools.permutations(CATEGORIES, 3):
        score = sum(count[label, cat] for label, cat in zip(labels, cats))
        if score > best:
            best, maps = score, [dict(zip(labels, cats))]
        elif score == best:
            maps.append(dict(zip(labels, cats)))
    return (maps[0] if len(maps) == 1 else None), best


def analyze(path, structure, assets):
    groups = defaultdict(list)
    counters = Counter()
    file_counts = Counter()
    readers = set()
    with path.open(encoding="utf-8-sig", newline="") as f:
        reader = csv.reader(f, strict=True)
        require(tuple(next(reader)) == HEADER, "original header")
        ix = [HEADER.index(k) for k in FIELDS]
        for source_row, row in enumerate(reader):
            require(len(row) == len(HEADER), "CSV width")
            subject, condition, phase, trial, block, correct, filename, schedule, studied, recorded_structure, temporal = (
                row[i] for i in ix)
            # Never index resp, hit, RT, rt_correct or derived outcome fields.
            require(subject and correct and recorded_structure == structure and
                    temporal == "simultaneous" and phase in ("1", "3") and
                    schedule in ("blocked", "interleaved"), "unexpected design field")
            asset = exact_asset(recorded_structure, filename, assets)
            require(asset is not None, "unmatched source reference")
            category = filename[0]
            counters["rows"] += 1
            file_counts[phase, filename] += 1
            readers.add(subject)
            groups[subject, condition, schedule].append({
                "source_row": source_row, "phase": phase, "trial": integer(trial),
                "block": integer(block), "correct": correct, "filename": filename,
                "category": category, "studied": studied})
    mismatches = Counter()
    phase_group_sizes = Counter()
    coverage = Counter()
    for rows in groups.values():
        by_phase = {phase: [r for r in rows if r["phase"] == phase] for phase in ("1", "3")}
        mapping, best = diagnostic_mapping(rows)
        counters["unique_diagnostic_bijection_groups"] += int(mapping is not None)
        counters["zero_disagreement_bijection_groups"] += int(mapping is not None and best == len(rows))
        if mapping is not None:
            for r in rows:
                if mapping[r["correct"]] != r["category"]:
                    mismatches[r["phase"], r["filename"]] += 1
        for phase, p in by_phase.items():
            phase_group_sizes[phase, len(p)] += 1
            keys = [(r["block"], r["trial"]) for r in p]
            counters["duplicate_order_groups"] += int(len(keys) != len(set(keys)))
            coverage[phase, "unique_filename_count", len({r["filename"] for r in p})] += 1
            blocks = Counter(r["block"] for r in p)
            if phase == "1":
                counters["four_72_trial_study_groups"] += int(sorted(blocks.values()) == [72]*4)
            else:
                counters["48_trial_test_groups"] += int(len(p) == 48)
                counters["48_unique_test_images_groups"] += int(len({r["filename"] for r in p}) == 48)
            # Study/test old-new consistency is independent of responses.
        seen = {r["filename"] for r in by_phase["1"]}
        for r in by_phase["3"]:
            old = r["filename"] in seen
            flag = r["studied"]
            counters["test_studied_flag_unrecognized"] += int(flag not in ("0", "1"))
            if flag in ("0", "1"):
                counters["test_studied_flag_disagreements"] += int(old != (flag == "1"))
        if mapping is not None:
            expected = {f"{c}{i:02d}.gif" for c in mapping.values() for i in range(1, 17)}
            counters["complete_expected_test_image_set_groups"] += int(
                len(by_phase["3"]) == 48 and {r["filename"] for r in by_phase["3"]} == expected)
    counters["reader_tokens"] = len(readers)
    counters["condition_groups"] = len(groups)
    counters["exact_structure_filename_rows"] = sum(file_counts.values())
    counters["diagnostic_category_mismatch_rows"] = sum(mismatches.values())
    return {"counts": dict(counters),
            "phase_group_size_histogram": [{"phase": p, "size": n, "groups": c}
                                           for (p,n),c in sorted(phase_group_sizes.items())],
            "coverage_histogram": [{"phase": p,"check": k,"count": n,"groups": c}
                                    for (p,k,n),c in sorted(coverage.items())],
            "phase_filename_counts": [{"phase": p,"filename": f,"rows": c}
                                       for (p,f),c in sorted(file_counts.items())],
            "diagnostic_mismatch_counts": [{"phase": p,"filename": f,"rows": c}
                                            for (p,f),c in sorted(mismatches.items())],
            "diagnostic_mapping_used_for_repair": False,
            "selected_response_semantics_verified": False,
            "offer_set_certified": False}


def audit():
    prior = load_design()
    metadata = pinned_prior()
    assets = {m["path"]: m for m in prior["assets"]}
    result = {"status": "SOURCE_LINKAGE_DIAGNOSTIC_ONLY", "prior_blob": PRIOR_BLOB,
              "human_outcome_values_read": False, "protected_outcomes_read": False,
              "independent_qualified": False, "tables": {}}
    with tempfile.TemporaryDirectory() as t:
        root = Path(t)
        # Original pinned source tables; do not reinterpret ambiguous filenames.
        for ident in TABLES:
            m = metadata[ident]
            info = analyze(download(m, root), TABLE_STRUCTURE[ident], assets)
            require(info["counts"]["rows"] == EXPECTED_ROWS[ident], "row count drift")
            old = prior["tables"][ident]
            actual = Counter()
            for x in info["phase_filename_counts"]:
                actual[x["filename"]] += x["rows"]
            require(dict(actual) == {x["reference"]: x["rows"] for x in old["unique_stimulus_references"]},
                    "prior design projection drift")
            result["tables"][ident] = {"sha256": m["sha256"], **info}
        # Hash-check the bounded original public assets; no raw GIF redistribution.
        with ThreadPoolExecutor(max_workers=6) as pool:
            verified = list(pool.map(lambda m: verify_asset(m, root), prior["assets"]))
        require(len(verified) == 192, "asset count")
        result["assets"] = verified
        result["verified_asset_count"] = len(verified)
        result["asset_manifest_sha256"] = hashlib.sha256(
            json.dumps(verified, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    return result


if __name__ == "__main__":
    dest = Path(sys.argv[1])
    try:
        result = audit()
    except Exception as exc:
        result = {"status": "FAILED_SOURCE_LINKAGE", "exception": type(exc).__name__,
                  "human_outcome_values_read": False, "protected_outcomes_read": False,
                  "independent_qualified": False}
    dest.write_text(json.dumps(result, indent=2, allow_nan=False) + "\n")
