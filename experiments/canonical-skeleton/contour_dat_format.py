"""Inspect the full original Experiment 1 DAT corpus for exact stimulus references, not outcomes."""
import hashlib
import json
import re
import sys
import tempfile
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path, PurePosixPath

from contour_learning_design import require
from contour_learning_linkage import load_design
from recognition_source_followup import download

ROOT = Path(__file__).parent
PRIOR = ROOT / "results/contour-raw-source/contour-raw-source-20261212-01/source.json"
PRIOR_BLOB = "89ea03f166b4922ae3c487ca82b5c1c9a4f5626c"


def manifest():
    raw = PRIOR.read_bytes()
    blob = hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()
    require(blob == PRIOR_BLOB, "source blob drift")
    j = json.loads(raw)
    require(j["status"] == "SOURCE_RAW_FORMAT_ONLY" and not j["human_outcome_values_read"]
            and not j["protected_outcomes_read"], "source status")
    node = j["nodes"]["t8wzy"]
    require(node["complete"] and node["previous_manifest_matches"] == 79, "complete Exp1 inventory")
    files = sorted((m for m in node["files"] if m["actual_extension"] == ".dat"),
                   key=lambda m: m["public_file_id"])
    require(len(files) == 77 and sum(m["size"] for m in files) == 1883014, "exact DAT corpus")
    require(all(m["node"] == "t8wzy" and re.fullmatch(r"[a-z0-9]{5,24}", m["public_file_id"])
                and re.fullmatch(r"[a-f0-9]{64}", m["sha256"])
                and 0 < m["size"] <= 30000 for m in files), "DAT manifest")
    return files


def token_kind(token, paths, names, stems):
    """Classify syntax only; do not decode numeric responses, labels, RT or correctness."""
    # Literal file path or basename, never guessed replacement/extension/case.
    if token in paths:
        return "exact_asset_relative_path"
    if token in names:
        return "exact_asset_basename"
    if token in stems:
        return "asset_stem_candidate_only"
    if re.fullmatch(r"[a-fA-F][0-9]{1,2}(?:\.[gG][iI][fF])?", token):
        return "nonexact_asset_like"
    if re.fullmatch(r"[+-]?[0-9]+", token):
        return "integer"
    if re.fullmatch(r"[+-]?(?:[0-9]+\.[0-9]*|\.[0-9]+)(?:[eE][+-]?[0-9]+)?", token):
        return "decimal"
    if re.fullmatch(r"[A-Za-z]+", token):
        return "alphabetic"
    return "other"


def scan(path, paths, names, stems):
    row_widths = Counter()
    signatures = Counter()
    kinds_by_column = Counter()
    asset_positions = Counter()
    candidate_names = Counter()
    blank_lines = 0
    # No numeric conversion, response comparison, or export of nonasset tokens.
    with path.open("rb") as f:
        for raw in f:
            require(len(raw) <= 8192, "line width")
            if not raw.strip():
                blank_lines += 1
                continue
            tokens = raw.decode("utf-8-sig").split()
            require(0 < len(tokens) <= 100, "column count")
            row_widths[len(tokens)] += 1
            kinds = []
            matches = 0
            for i, token in enumerate(tokens):
                kind = token_kind(token, paths, names, stems)
                kinds.append(kind)
                kinds_by_column[i, kind] += 1
                if kind in ("exact_asset_relative_path", "exact_asset_basename"):
                    matches += 1
                    asset_positions[i] += 1
                    # Whitelist exact original stimulus names; no arbitrary filenames.
                    candidate_names[token] += 1
            signatures[tuple(kinds)] += 1
            kinds_by_column[-1, f"exact_asset_tokens_per_row:{matches}"] += 1
    rows = sum(row_widths.values())
    require(rows <= 3000 and len(signatures) <= 200, "record bound")
    return {
        "rows": rows,
        "blank_lines": blank_lines,
        "row_widths": dict(row_widths),
        "syntax_signatures": [{"kinds": list(s), "rows": n} for s,n in sorted(signatures.items())],
        "column_syntax_counts": [{"zero_based_column": i, "kind": k, "rows": n}
                                 for (i,k),n in sorted(kinds_by_column.items())],
        "exact_asset_token_positions": dict(asset_positions),
        "exact_asset_tokens": [{"token": k, "rows": n} for k,n in sorted(candidate_names.items())],
        "matches_published_complete_row_count": rows == 672,
        "response_semantics_certified": False,
        "stimulus_column_semantics_certified": False,
        "exact_trial_image_linkage_certified": False
    }


def audit():
    files = manifest()
    assets = load_design()["assets"]
    paths = {m["path"] for m in assets}
    names = {PurePosixPath(p).name for p in paths}
    stems = {PurePosixPath(p).stem for p in paths}
    require(len(paths) == 192 and len(names) == len(stems) == 96, "exact stimulus inventory")
    result = {"status": "SOURCE_DAT_SYNTAX_ONLY", "prior_blob": PRIOR_BLOB,
              "human_outcome_values_read": False, "protected_outcomes_read": False,
              "independent_qualified": False, "response_values_interpreted": False,
              "source_semantics_certified": False, "files": []}
    with tempfile.TemporaryDirectory() as t:
        root = Path(t)
        def check(m):
            p = download(m, root)
            return {"public_file_id": m["public_file_id"], "sha256": m["sha256"], "bytes": m["size"],
                    **scan(p, paths, names, stems)}
        with ThreadPoolExecutor(max_workers=6) as pool:
            result["files"] = list(pool.map(check, files))
    rows = Counter(m["rows"] for m in result["files"])
    positions = Counter()
    for m in result["files"]:
        positions.update(m["exact_asset_token_positions"])
    result["summary"] = {
        "verified_files": len(files),
        "verified_bytes": sum(m["size"] for m in files),
        "total_nonblank_rows": sum(m["rows"] for m in result["files"]),
        "rows_per_file_histogram": dict(rows),
        "files_with_672_rows": rows[672],
        "files_with_any_exact_asset_tokens": sum(bool(m["exact_asset_tokens"]) for m in result["files"]),
        "exact_asset_token_positions": dict(positions),
        "distinct_files_not_certified_distinct_people": True,
        "published_retained_participants": 60,
        "published_retained_trials": 40320
    }
    return result


if __name__ == "__main__":
    dest = Path(sys.argv[1])
    try:
        result = audit()
    except Exception as exc:
        result = {"status": "FAILED_DAT_SYNTAX_AUDIT", "exception": type(exc).__name__,
                  "human_outcome_values_read": False, "protected_outcomes_read": False,
                  "independent_qualified": False}
    dest.write_text(json.dumps(result, indent=2, allow_nan=False) + "\n")
