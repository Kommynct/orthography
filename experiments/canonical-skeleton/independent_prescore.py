"""Prospective, source-disjoint human-confusion diagnostic.

Two intentionally separate operations: geometry-only prediction from original
raster bytes, then later evaluation against actual offered and chosen counts.
This can NEVER authorize observer qualification or glyph synthesis.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import re
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image

import geometry_observer as geom

HERE = Path(__file__).resolve().parent
PROTOCOL_PATH = HERE / "INDEPENDENT_PRESCORE_V1.json"
SCHEMA = 1
LABEL = re.compile(r"[a-zA-Z0-9][a-zA-Z0-9_-]{0,63}\Z")
HASH = re.compile(r"[0-9a-f]{64}\Z")
SMALL = 1.e-12


def canonical(value: dict) -> bytes:
    return (json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True) +
            "\n").encode("ascii")


def sha(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def protocol() -> dict:
    data = json.loads(PROTOCOL_PATH.read_text())
    if (data.get("schema") != SCHEMA or
            data.get("source_models", {}).get("sha256") !=
            sha((HERE / "geometry_observer.py").read_bytes())):
        raise ValueError("geometry observer no longer matches prescore protocol freeze")
    return data


def verify_manifest(root: Path, doc: dict, policy: dict) -> tuple[dict[str, np.ndarray], list[str]]:
    """Must read only declared original PNGs. No path to responses is accepted."""
    required = {"schema", "source_id", "family_id", "acquisition_url", "license",
                "original_pixels_certified", "source_independence_attested",
                "background", "viewing_geometry", "stimuli"}
    if set(doc) != required or doc["schema"] != 1:
        raise ValueError("source manifest may contain only non-outcome source metadata")
    if not all(isinstance(doc[k], str) and LABEL.fullmatch(doc[k])
               for k in ("source_id", "family_id")):
        raise ValueError("invalid source identity")
    if doc["family_id"] in policy["exposed_families"]:
        raise ValueError("already exposed source family cannot serve as independent evidence")
    if doc["original_pixels_certified"] is not True or doc["source_independence_attested"] is not True:
        raise ValueError("original source pixels and independent lineage are mandatory")
    if (not isinstance(doc["acquisition_url"], str) or
            not doc["acquisition_url"].startswith("https://") or
            len(doc["acquisition_url"]) > 2048 or
            not isinstance(doc["license"], str) or not doc["license"]):
        raise ValueError("public provenance and license mandatory")
    if not isinstance(doc["viewing_geometry"], dict) or set(doc["viewing_geometry"]) != {
            "glyph_height_arcmin", "viewing_distance_cm"}:
        raise ValueError("source viewing geometry must be documented")
    for number in doc["viewing_geometry"].values():
        if type(number) not in (int, float) or not math.isfinite(number) or number <= 0:
            raise ValueError("invalid source viewing geometry")
    if not isinstance(doc["background"], int) or doc["background"] not in (0, 255):
        raise ValueError("8-bit black or white background required, otherwise abstain")
    items = doc["stimuli"]
    if not isinstance(items, list) or not 3 <= len(items) <= 128:
        raise ValueError("full offered inventory needs 3-128 identities")
    masks, labels, size = {}, [], None
    for item in items:
        if not isinstance(item, dict) or set(item) != {"id", "file", "sha256"}:
            raise ValueError("invalid stimulus manifest row")
        label, filename, expected = item["id"], item["file"], item["sha256"]
        if not isinstance(label, str) or not LABEL.fullmatch(label) or label in masks:
            raise ValueError("duplicate or invalid glyph identity")
        if (not isinstance(filename, str) or
                not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,100}\.png", filename)):
            raise ValueError("original images must be flat canonical PNG filenames")
        if not isinstance(expected, str) or not HASH.fullmatch(expected):
            raise ValueError("missing or invalid original source byte hash")
        path = root / filename
        if not path.resolve().is_relative_to(root.resolve()) or not path.is_file():
            raise ValueError("stimulus missing or outside manifest directory")
        raw = path.read_bytes()
        if len(raw) > 1_000_000 or sha(raw) != expected:
            raise ValueError("original PNG bytes missing or differ from pinned hash")
        with Image.open(path) as pic:
            if pic.format != "PNG" or pic.mode != "L" or not 16 <= min(pic.size) <= max(pic.size) <= 1024:
                raise ValueError("needs exact source 8-bit grayscale registered PNG")
            arr = np.asarray(pic, dtype=np.float32)/255.
        if size is None:
            size = arr.shape
        elif arr.shape != size:
            raise ValueError("all source images need identical native registered canvas")
        if doc["background"] == 255:
            arr = 1. - arr
        if not np.any(arr > 0):
            raise ValueError("blank identity")
        masks[label] = arr
        labels.append(label)
    if len({x.tobytes() for x in masks.values()}) != len(masks):
        raise ValueError("two identities have identical input rasters")
    return masks, labels


def build_prescore(root: Path, manifest_path: Path) -> dict:
    config = protocol()
    root = root.resolve()
    if manifest_path.resolve().parent != root:
        raise ValueError("source manifest must be in same pinned PNG directory")
    raw = manifest_path.read_bytes()
    source = json.loads(raw)
    masks, labels = verify_manifest(root, source, config)
    distance = geom.optical_distances(masks, labels=labels)
    params = config["calibration"]
    p = geom.choice_probabilities(
        distance, beta=params["beta"], lapse=params["lapse"],
        bias_weight=params["bias_weight"])
    omitted = params["omission_rate"]
    result = {
        "schema": SCHEMA,
        "status": "PRE-SCORE_DIAGNOSTIC_ONLY_NOT_QUALIFIED",
        "source_id": source["source_id"], "family_id": source["family_id"],
        "source_manifest_sha256": sha(raw),
        "source_images_sha256": {item["id"]: item["sha256"] for item in source["stimuli"]},
        "observer_sha256": config["source_models"]["sha256"],
        "prescore_scorer_sha256": sha(Path(__file__).read_bytes()),
        "protocol_sha256": sha(PROTOCOL_PATH.read_bytes()),
        "calibration": {k: params[k] for k in ("beta","lapse","bias_weight","omission_rate")},
        "offered_ids": labels,
        "conditional_choice_probs": [[float(v) for v in row] for row in p],
        "absolute_wrong_prediction_per_presentation": [
            float((1.-omitted)*(1.-p[i,i])) for i in range(len(labels))],
        "source_raster_shape": list(next(iter(masks.values())).shape),
        "warnings": [
            "One Collins family only; transfer calibration is not independently validated.",
            "Calibration beta and lapse were on fit-grid boundaries.",
            "Physical viewing scale of source images may not match training.",
            "Global response bias omitted; new-family decision preferences unknown.",
            "Any strong ranking does not establish fluent English reading superiority.",
        ],
    }
    result["prescore_payload_sha256"] = sha(canonical(result))
    return result


def verify_prescore(bundle: dict) -> None:
    original = dict(bundle)
    signature = original.pop("prescore_payload_sha256", None)
    if signature != sha(canonical(original)):
        raise ValueError("prescore document changed after hashing")
    model = protocol()
    if (original.get("schema") != 1 or
            original.get("status") != "PRE-SCORE_DIAGNOSTIC_ONLY_NOT_QUALIFIED" or
            original.get("observer_sha256") != model["source_models"]["sha256"] or
            original.get("prescore_scorer_sha256") != sha(Path(__file__).read_bytes()) or
            original.get("protocol_sha256") != sha(PROTOCOL_PATH.read_bytes())):
        raise ValueError("prescore does not match still-frozen observer/protocol")
    ids = original["offered_ids"]
    p = np.asarray(original["conditional_choice_probs"], dtype=float)
    if not (3 <= len(ids) <= 128 and len(ids) == len(set(ids))
            and p.shape == (len(ids),len(ids)) and np.all(np.isfinite(p))
            and np.all(p>=0) and np.allclose(p.sum(axis=1), 1, atol=1e-10)):
        raise ValueError("invalid fixed probability packet")


def validate_outcomes(data: dict, ids: list[str]) -> tuple[np.ndarray, np.ndarray, list[str], np.ndarray, np.ndarray]:
    """Require explicit reader/target opportunities and *all* choice cells."""
    if (not isinstance(data, dict) or set(data) != {
            "schema", "family_id", "source_id", "reader_group", "opportunities", "choices"} or
            data["schema"] != 1 or data["reader_group"] != "never_used_in_development"):
        raise ValueError("outcome provenance or independent readers not attested")
    allowed = set(ids)
    opportunities = {}
    for row in data["opportunities"]:
        if set(row) != {"reader", "target", "presentations"}:
            raise ValueError("incomplete target opportunity record")
        reader, target, n = row["reader"], row["target"], row["presentations"]
        if (not isinstance(reader,str) or not LABEL.fullmatch(reader) or
                target not in allowed or type(n) is not int or n < 1):
            raise ValueError("invalid reader, target, or number of presentations")
        key = (reader,target)
        if key in opportunities:
            raise ValueError("duplicated presentation opportunity")
        opportunities[key] = n
    if not opportunities:
        raise ValueError("no human opportunities")
    readers = sorted({r for r,t in opportunities})
    if len(readers) < 2:
        raise ValueError("reader-level uncertainty requires at least two disjoint people")
    cells = {}
    for row in data["choices"]:
        if set(row) != {"reader","target","chosen","count"}:
            raise ValueError("incomplete chosen-rival record")
        r,t,c,n = row["reader"],row["target"],row["chosen"],row["count"]
        if ((r,t) not in opportunities or c not in allowed or
                type(n) is not int or n < 0 or (r,t,c) in cells):
            raise ValueError("invalid or duplicate chosen-rival cell")
        cells[(r,t,c)] = n
    if len(cells) != len(opportunities)*len(ids):
        raise ValueError("all offered choices need explicit cells, including zero-count ones")
    observations = np.zeros((len(ids),len(ids)),dtype=np.int64)
    trials = np.zeros(len(ids),dtype=np.int64)
    reader_observed = np.zeros((len(readers),len(ids),len(ids)), dtype=np.int64)
    reader_present = np.zeros((len(readers),len(ids)),dtype=np.int64)
    reader_index = {name:i for i,name in enumerate(readers)}
    identity_index = {name:i for i,name in enumerate(ids)}
    for (r,t),opportunities_n in opportunities.items():
        row_sum = sum(cells[(r,t,c)] for c in ids)
        if row_sum > opportunities_n:
            raise ValueError("selected choices exceed presentations; do not invent omissions")
        i, ri = identity_index[t], reader_index[r]
        trials[i] += opportunities_n
        reader_present[ri,i] += opportunities_n
        for j,c in enumerate(ids):
            observations[i,j] += cells[(r,t,c)]
            reader_observed[ri,i,j] += cells[(r,t,c)]
    return observations, trials, readers, reader_observed, reader_present


def evaluate_prescore(bundle: dict, results: dict) -> dict:
    verify_prescore(bundle)
    if (results.get("source_id") != bundle["source_id"] or
            results.get("family_id") != bundle["family_id"]):
        raise ValueError("independent results do not match prescored source")
    ids = bundle["offered_ids"]
    observed, trials, readers, reader_obs, reader_opportunities = validate_outcomes(results, ids)
    n = len(ids)
    p = np.asarray(bundle["conditional_choice_probs"])
    selected = int(observed.sum())
    wrong = int(selected - np.trace(observed))
    omissions = int(trials.sum() - selected)
    expected = p*trials[:,None]*(1.-bundle["calibration"]["omission_rate"])
    actual_risk = (observed.sum(axis=1)-np.diag(observed))/np.maximum(trials,1)
    exp_risk = (1-np.diag(p))*(1.-bundle["calibration"]["omission_rate"])
    p_wrong = p / np.maximum(1-np.diag(p)[:,None], SMALL)
    np.fill_diagonal(p_wrong, 1.)
    mask = 1-np.eye(n)
    actual_pairs = [(i,j) for i in range(n) for j in range(n) if i != j]
    observed_pairs = sorted(actual_pairs,key=lambda ij:(-observed[ij],ids[ij[0]],ids[ij[1]]))
    predicted_pairs = sorted(actual_pairs,key=lambda ij:(-expected[ij],ids[ij[0]],ids[ij[1]]))
    positive_pairs = sum(1 for ij in actual_pairs if observed[ij] > 0)
    k = min(10,len(actual_pairs))
    top_valid = positive_pairs >= k and wrong >= 2*k
    # Geometry-only wrong-identity scores cannot be declared passing from sparse outcomes.
    top_recall = (len(set(observed_pairs[:k]) & set(predicted_pairs[:k]))/k
                  if top_valid else None)
    pair_sign = []
    abs_asymmetry = []
    for i in range(n):
        for j in range(i+1,n):
            if not trials[i] or not trials[j]:
                continue
            actual = observed[i,j]/trials[i] - observed[j,i]/trials[j]
            predicted = expected[i,j]/trials[i] - expected[j,i]/trials[j]
            abs_asymmetry.append(abs(actual-predicted))
            if actual:
                pair_sign.append(np.sign(actual) == np.sign(predicted))
    largest_pair = observed_pairs[0] if wrong else None
    reader_presentations = reader_opportunities.sum(axis=1)
    reader_selected = reader_obs.sum(axis=(1,2))
    reader_correct = np.trace(reader_obs,axis1=1,axis2=2).sum(axis=1)
    reader_wrong = reader_selected - reader_correct
    reader_fractions = reader_wrong/reader_presentations
    # Reader bootstrap resamples whole people, never individual trials as if
    # participants were interchangeable IID images. All outcomes remain exposed.
    random = np.random.default_rng(20241211)
    boot_nll = []
    boot_wrong_mae = []
    logp = np.log(np.maximum(p,SMALL))
    for _ in range(600):
        indices = random.integers(0,len(readers),size=len(readers))
        sample_obs = reader_obs[indices].sum(axis=0)
        sample_present = reader_opportunities[indices].sum(axis=0)
        sample_selected = int(sample_obs.sum())
        if sample_selected:
            boot_nll.append(float(-np.sum(sample_obs*logp)/sample_selected))
        sample_wrong = sample_obs.sum(axis=1)-np.diag(sample_obs)
        sample_risk = sample_wrong/np.maximum(sample_present,1)
        valid = sample_present > 0
        if np.any(valid):
            boot_wrong_mae.append(float(np.mean(abs(sample_risk[valid]-exp_risk[valid]))))
    def interval(values):
        return ([float(x) for x in np.quantile(values,[0.025,0.975])]
                if values else None)
    return {
        "schema": 1,
        "status": "UNQUALIFIED_DIAGNOSTIC_ONLY; no automatic acceptance",
        "source_id": bundle["source_id"], "family_id": bundle["family_id"],
        "prescore_sha256": bundle["prescore_payload_sha256"],
        "n_readers": len(readers), "offered_n": n,
        "reader_wrong_fraction_sd": float(np.std(reader_fractions,ddof=1)),
        "reader_wrong_fraction_range": [
            float(reader_fractions.min()),float(reader_fractions.max())],
        "reader_wrong_fraction_values_unlabeled": [
            float(x) for x in reader_fractions],
        "reader_bootstrap_95pct_full_nll": interval(boot_nll),
        "reader_bootstrap_95pct_absolute_wrong_mae": interval(boot_wrong_mae),
        "presentations": int(trials.sum()), "recorded_choices": selected,
        "wrong_choices": wrong, "inferred_omissions": omissions,
        "full_choice_nll": (-float(np.sum(observed*np.log(np.maximum(p,SMALL))))/selected
                            if selected else None),
        "conditional_wrong_nll": (-float(np.sum(observed*mask*np.log(np.maximum(p_wrong,SMALL))))/wrong
                                  if wrong else None),
        "absolute_wrong_mae_by_target": float(np.mean(np.abs(actual_risk-exp_risk))),
        "directed_top10_recall": top_recall,
        "top10_sufficient_events": top_valid,
        "directed_top10_observed_count_coverage": (
            float(sum(observed[ij] for ij in predicted_pairs[:k]) /
                  max(1,sum(observed[ij] for ij in observed_pairs[:k])))
            if top_valid else None),
        "asymmetry_sign_fraction": float(np.mean(pair_sign)) if pair_sign else None,
        "asymmetry_mean_absolute_rate": (
            float(np.mean(abs_asymmetry)) if abs_asymmetry else None),
        "worst_actual_pair": ({
            "target":ids[largest_pair[0]],"chosen":ids[largest_pair[1]],
            "actual_count":int(observed[largest_pair]),
            "predicted_count":float(expected[largest_pair])}
            if largest_pair else None),
        "warning": ("Exposed evaluation after prescore freeze is not proof of unexposed "
                    "future-family accuracy; acceptance-v1 requires more independent witnesses."),
    }


def require_committed_prescore(bundle_path: Path, commit: str) -> None:
    """Score only a byte-identical prescore committed strictly before this commit."""
    if not isinstance(commit, str) or re.fullmatch(r"[0-9a-f]{40}", commit) is None:
        raise ValueError("score needs a pinned prior full commit SHA")
    root = HERE.parent.parent
    rel = bundle_path.resolve()
    if not rel.is_relative_to(root.resolve()):
        raise ValueError("prescore packet must be an existing repository file")
    relative = rel.relative_to(root.resolve()).as_posix()
    # Signed source must exist in an earlier git state, not just be written
    # next to the outcomes during the same evaluation job.
    try:
        previous = subprocess.run(
            ["git", "merge-base", "--is-ancestor", commit, "HEAD^"],
            cwd=root, stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False)
        if previous.returncode != 0:
            raise ValueError("prescore commit is not an earlier ancestor")
        older = subprocess.check_output(["git", "show", f"{commit}:{relative}"],
                                        cwd=root, stderr=subprocess.PIPE)
    except (OSError, subprocess.CalledProcessError) as exc:
        raise ValueError("cannot verify historical prescore blob") from exc
    if older != bundle_path.read_bytes():
        raise ValueError("current prescore differs from byte-identical previous commit")


def main(argv: list[str] | None = None) -> int:
    p=argparse.ArgumentParser()
    p.add_argument("operation",choices=("prescore","score"))
    p.add_argument("--manifest",type=Path)
    p.add_argument("--bundle",type=Path)
    p.add_argument("--outcomes",type=Path)
    p.add_argument("--prescore-commit",type=str)
    p.add_argument("--output",type=Path,required=True)
    args=p.parse_args(argv)
    try:
        if args.operation == "prescore":
            if args.manifest is None or args.bundle is not None or args.outcomes is not None or args.prescore_commit is not None:
                raise ValueError("prescore takes ONLY a source manifest and original PNGs")
            output = build_prescore(args.manifest.parent,args.manifest)
        else:
            if args.manifest is not None or args.bundle is None or args.outcomes is None or args.prescore_commit is None:
                raise ValueError("score requires prescore commit SHA, frozen packet and separate outcomes")
            require_committed_prescore(args.bundle,args.prescore_commit)
            output = evaluate_prescore(
                json.loads(args.bundle.read_text()),json.loads(args.outcomes.read_text()))
        if args.output.exists():
            raise ValueError("refuse overwriting any frozen prescore or evaluation packet")
        args.output.write_bytes(canonical(output))
        return 0
    except (ValueError, KeyError, OSError, TypeError, json.JSONDecodeError) as exc:
        print(f"independent-prescore: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
