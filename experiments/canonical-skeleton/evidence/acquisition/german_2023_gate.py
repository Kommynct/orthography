"""Outcome-sealed, German 2023 source-only admission audit.

Never executes upstream scripts, imports NumPy, or opens any raw_data/ entry.
This is a conservative source gate, not a new observer or human prescore.
"""
from __future__ import annotations

import ast
from collections import Counter
import hashlib
import json
from pathlib import Path
import re
import struct

ROOT = Path(__file__).resolve().parents[4]
PREFIX = "runtime_learning_code/"
PNG_DIR = PREFIX + "images/devanagari/"
SOURCES = frozenset({
    PREFIX + "README.txt",
    PREFIX + "subset_lists.py",
    PREFIX + "models_and_functions.py",
})
PNG_NAME = re.compile(r"runtime_learning_code/images/devanagari/[1-4]-[0-9]+[.]png\Z")
RAW_FILES = (
    "raw_deva_stims.npy", "raw_deva_choices.npy",
    "deva_answers.npy", "raw_deva_rtimes.npy",
)


def digest(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def source_read(archive, name: str) -> bytes:
    """Allow only named methodology text or exact original PNGs; reject all outcomes."""
    if name not in SOURCES and not PNG_NAME.fullmatch(name):
        raise ValueError("outcome or non-source archive member access denied")
    meta = archive.getinfo(name)
    if meta.file_size > (50000 if name in SOURCES else 10000):
        raise ValueError("oversized source member")
    return archive.read(name)


def candidate_source_ready(*, independent_family, deployed_pixels, viewing_geometry,
                           frozen_exemplar_adapter, committed_prediction) -> bool:
    """All five prerequisites need verified True, never a guess or a string."""
    return all(x is True for x in (
        independent_family, deployed_pixels, viewing_geometry,
        frozen_exemplar_adapter, committed_prediction,
    ))


def source_only_audit(archive, repo_root: Path = ROOT) -> dict:
    root = Path(repo_root)
    manifest = json.loads((root / "experiments/canonical-skeleton/evidence/acquisition/"
                           "GERMAN_2023_VERIFIED_SOURCE_ONLY.json").read_text())
    protocol = json.loads((root / "ci/protocols/acceptance-v1.json").read_text())
    frozen = json.loads((root / "experiments/canonical-skeleton/"
                         "INDEPENDENT_PRESCORE_V1.json").read_text())
    ledger = (root / "history/DATA.md").read_text()
    original_geom = (root / "experiments/canonical-skeleton/geometry_observer.py").read_bytes()
    assert ("independent held-out positive and negative witnesses with source-disjoint families"
            in protocol["gates"]["observer"]["requires"])
    assert "de4n7" in ledger and "Devanagari" in ledger
    assert digest(original_geom) == frozen["source_models"]["sha256"]
    assert manifest["outcome_blindness"]["human_response_values_read"] is False
    assert manifest["outcome_blindness"]["raw_numpy_payload_read"] is False

    entries = archive.namelist()  # ZIP directory only; no raw-data payloads.
    for name in RAW_FILES:
        assert PREFIX + "raw_data/" + name in entries
    pngs = sorted(name for name in entries if name.startswith(PNG_DIR) and name.endswith(".png"))
    assert len(pngs) == len(set(pngs)) == 320
    per_class = Counter()
    canonical = hashlib.sha256()
    for name in pngs:
        assert PNG_NAME.fullmatch(name)
        raw = source_read(archive, name)
        assert raw[:8] == bytes.fromhex("89504e470d0a1a0a") and raw[12:16] == b"IHDR"
        assert struct.unpack(">IIBB", raw[16:26]) == (105, 105, 8, 0)
        per_class[Path(name).stem.split("-", 1)[0]] += 1
        canonical.update((name + "\t" + digest(raw) + "\n").encode("ascii"))
    assert dict(per_class) == {"1": 80, "2": 80, "3": 80, "4": 80}
    source_manifest_hash = canonical.hexdigest()
    assert source_manifest_hash == manifest["source"]["experiment2_canonical_manifest_sha256"]

    readme = source_read(archive, PREFIX + "README.txt")
    assert digest(readme) == manifest["source"]["source_readme_sha256"]
    readme_text = readme.decode("utf-8", errors="strict")
    assert "sized up for presentation" in readme_text

    source_list = source_read(archive, PREFIX + "subset_lists.py")
    nodes = ast.parse(source_list.decode("utf-8", errors="strict"))
    lists = [
        ast.literal_eval(node.value)
        for node in nodes.body if isinstance(node, ast.Assign)
        and any(isinstance(target, ast.Name) and target.id == "all_deva_names"
                for target in node.targets)
    ]
    assert len(lists) == 1 and isinstance(lists[0], list)
    assert len(lists[0]) == 320 and len(set(lists[0])) == 320
    assert set(lists[0]) == {Path(name).stem for name in pngs}

    model_code = source_read(archive, PREFIX + "models_and_functions.py")
    model_text = model_code.decode("utf-8", errors="strict")
    assert "ans = stim[0]" in model_text and "answers = ['1','2','3','4']" in model_text
    frontends = sorted(name for name in entries
                       if Path(name).suffix.lower() in {".html", ".htm", ".js", ".css"})

    status = {
        "schema": 1,
        "source": "German et al. 2023 experiment 2; source only",
        "archive_sha256": manifest["source"]["archive_sha256"],
        "source_png_manifest_sha256": source_manifest_hash,
        "original_source_pngs": 320,
        "original_png_canvas": "105x105 grayscale 8-bit",
        "class_by_unambiguous_original_filename": dict(sorted(per_class.items())),
        "source_list_coverage": "all 320 filenames match source-only subset list",
        "source_code_sha256": {
            "README.txt": digest(readme),
            "subset_lists.py": digest(source_list),
            "models_and_functions.py": digest(model_code),
        },
        "included_browser_frontend_files": frontends,
        "source_collection": "distinct handwritten UCI PNGs versus exposed de4n7 SVG typefaces",
        "script_family": "UNRESOLVED: Devanagari already exposed by Phase124 de4n7",
        "participant_independence": "separate published cohorts; identities cannot be cross-checked",
        "offered_categories": ["1", "2", "3", "4"],
        "per_reader_training_group": "not verified from unopened participant schedule",
        "per_reader_test_group": "not verified from unopened participant schedule",
        "actual_deployed_pixels": "UNVERIFIED: experiment enlargement/rendering not pinned",
        "physical_viewing_geometry": "UNVERIFIED: distance/visual angle/display scale",
        "masks_and_native_render_pipeline": "UNVERIFIED: temporal masks do not establish exact pixels",
        "observer_v1_compatibility": "FAIL: 320 variable exemplars, four trained categories",
        "frozen_exemplar_aware_adapter": "ABSENT: no independently justified aggregation",
        "human_outcomes": "SEALED: no response-array payloads read",
        "prescore": "NOT_GENERATED",
        "admission": "ABSTAIN_NONQUALIFYING_UNDER_FROZEN_GATE",
    }
    assert not candidate_source_ready(
        independent_family=False, deployed_pixels=None, viewing_geometry=None,
        frozen_exemplar_adapter=False, committed_prediction=False)
    status["report_sha256"] = digest(
        (json.dumps(status, sort_keys=True, separators=(",", ":"), ensure_ascii=True)
         + "\n").encode("ascii"))
    return status
