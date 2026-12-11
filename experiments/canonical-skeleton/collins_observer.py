"""Exposed Collins (2024) 9-way human-choice development benchmark.

No generation, independent qualification, reader-held evidence claim, or exact
stimulus-image reconstruction. All model feature distances are label-blind.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import os
import platform
import random
import re
import subprocess
import sys
from pathlib import Path
from xml.sax.saxutils import escape

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi

import engine
import geometry_observer

HERE = Path(__file__).resolve().parent
DATA = HERE / "evidence/development/collins_2024_confusions.csv"
REQUEST = HERE / "collins-run-request.json"
REQUEST_REL = "experiments/canonical-skeleton/collins-run-request.json"
RUNS = HERE / "results/collins"
BRANCH = "experiment/canonical-skeleton-local-v1"
IDS = tuple(f"O{o}S{s}" for s in (1, 2, 3) for o in (1, 2, 3))
READERS = (1, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12)
ANGLES = (35.0, 45.0, 55.0)
RADII = (2.4, 2.8, 3.2)
LINE_CM = 5.7
SCHEMATIC_STROKE_CM = 0.6  # Display artwork unavailable; deliberate thick diagnostic only.
TRIALS_PER_TARGET = 160
GRID_BETA = (0.0, 0.3, 0.6, 1.2, 2.4, 4.8, 9.6)
GRID_LAPSE = (0.0, 0.03, 0.10, 0.25, 0.40)
GRID_BIAS = (0.0, 0.5, 1.0)
SMALL = 1.e-12


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def git(*args: str) -> str:
    return subprocess.check_output(["git", *args], text=True, stderr=subprocess.PIPE).strip()


def request_info() -> dict:
    value = json.loads(REQUEST.read_text(encoding="utf-8"))
    if value == {"schema": 1, "state": "idle"}:
        return value
    if (not isinstance(value, dict) or set(value) !=
            {"schema", "state", "id", "source_commit"} or
            type(value["schema"]) is not int or value["schema"] != 1 or
            value["state"] != "requested" or
            not isinstance(value["id"], str) or
            re.fullmatch(r"collins-[a-z0-9_-]{1,40}", value["id"]) is None or
            not isinstance(value["source_commit"], str) or
            re.fullmatch(r"[0-9a-f]{40}", value["source_commit"]) is None):
        raise ValueError("invalid or unbounded Collins request")
    return value


def check_request(branch: str) -> dict:
    info = request_info()
    if branch != BRANCH or info["state"] != "requested":
        raise ValueError("wrong branch or idle request")
    if git("rev-parse", "HEAD^") != info["source_commit"]:
        raise ValueError("request parent must exactly match recorded source commit")
    if git("diff-tree", "--no-commit-id", "--name-only", "-r", "HEAD").splitlines() != [REQUEST_REL]:
        raise ValueError("sole commit change must be Collins request")
    if (RUNS / info["id"]).exists():
        raise ValueError("Collins evidence run ID already published")
    return info


def load_counts(path: Path = DATA) -> tuple[np.ndarray, dict]:
    counts = np.zeros((len(READERS), len(IDS), len(IDS)), dtype=np.int64)
    seen = set()
    lookup = {name: i for i, name in enumerate(IDS)}
    index = {name: i for i, name in enumerate(READERS)}
    with path.open(newline="", encoding="utf-8") as stream:
        reader = csv.DictReader(stream)
        if reader.fieldnames != ["observer_id", "pdf_page", "target", "response", "count"]:
            raise ValueError("Collins CSV columns altered")
        for row in reader:
            if None in row or any(value is None for value in row.values()):
                raise ValueError("malformed Collins CSV row")
            if (not row["observer_id"].isdecimal() or
                    not row["pdf_page"].isdecimal() or
                    not row["count"].isdecimal() or
                    row["target"] not in lookup or row["response"] not in lookup):
                raise ValueError("invalid Collins count/identity")
            user, page, count = int(row["observer_id"]), int(row["pdf_page"]), int(row["count"])
            if user not in index or page != 110 + index[user] or count > TRIALS_PER_TARGET:
                raise ValueError("observer, page or count outside published design")
            key = (user, row["target"], row["response"])
            if key in seen:
                raise ValueError("duplicate target-choice cell")
            seen.add(key)
            counts[index[user], lookup[row["target"]], lookup[row["response"]]] = count
    if len(seen) != len(READERS) * len(IDS) ** 2:
        raise ValueError("missing target-choice cell")
    trials = len(READERS) * len(IDS) * TRIALS_PER_TARGET
    selected = int(counts.sum())
    correct = int(np.trace(counts, axis1=1, axis2=2).sum())
    if (np.any(counts.sum(axis=2) > TRIALS_PER_TARGET) or
            (trials, selected, correct, selected - correct, trials - selected) !=
            (15840, 15679, 6947, 8732, 161)):
        raise ValueError("Collins Appendix A integrity totals changed")
    return counts, {
        "readers": list(READERS), "identities": list(IDS),
        "cells": len(seen), "presentations": trials, "recorded_responses": selected,
        "correct": correct, "wrong_selections": selected-correct,
        "omissions": trials-selected,
        "accuracy_given_response": correct / selected,
        "wrong_per_presentation": (selected-correct) / trials,
        "omission_rate": (trials-selected) / trials,
        "source_pdf_pages": list(range(110, 121)),
    }


def physical_spec(label: str) -> tuple[float, float]:
    if label not in IDS:
        raise ValueError("unrecognized stimulus")
    return ANGLES[int(label[1])-1], RADII[int(label[3])-1]


def image_mask(label: str, side: int = 128, supersample: int = 4, *,
               stroke_cm: float = SCHEMATIC_STROKE_CM,
               line_shift_cm: float = 0.0,
               magnification: float = 1.0) -> np.ndarray:
    """Hypothetical circle and line; reconstruction nuisances are not sourced pixels."""
    if not (0 < stroke_cm <= 1.5 and -1 <= line_shift_cm <= 1
            and 0.5 <= magnification <= 1.5):
        raise ValueError("invalid reconstruction geometry")
    angle, radius = physical_spec(label)
    unit = side * supersample * magnification / 10.5
    center = side * supersample * 0.5
    rad = math.radians(angle)
    dx, dy = math.cos(rad) * LINE_CM * unit / 2, math.sin(rad) * LINE_CM * unit / 2
    # Signed perpendicular displacement of the full line, not symbol-specific.
    shift_x = math.sin(rad) * line_shift_cm * unit
    shift_y = math.cos(rad) * line_shift_cm * unit
    r = radius * unit
    width = max(1, round(stroke_cm * unit))
    bitmap = Image.new("L", (side * supersample, side * supersample), 0)
    draw = ImageDraw.Draw(bitmap)
    draw.ellipse((center-r, center-r, center+r, center+r),
                 outline=255, width=width)
    draw.line((center-dx+shift_x, center+dy+shift_y,
               center+dx+shift_x, center-dy+shift_y),
              fill=255, width=width)
    return np.asarray(bitmap.resize((side, side), Image.Resampling.LANCZOS),
                      dtype=np.float32) / 255.0


def write_figure(directory: Path) -> None:
    """Nine labels with true specified angle/radius ratios; schematic, not exact screenshots."""
    cell = 242
    svg = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 726 726" '
           'width="726" height="726">',
           '<rect width="726" height="726" fill="#f7f7f7"/>']
    image = Image.new("RGB", (cell*3, cell*3), "#f7f7f7")
    draw = ImageDraw.Draw(image)
    for idx, label in enumerate(IDS):
        angle, radius = physical_spec(label)
        col, row = idx % 3, idx // 3
        x, y = col*cell, row*cell
        cx, cy, scale = x+121.0, y+128.0, 27.0
        stroke = SCHEMATIC_STROKE_CM * scale
        r = radius * scale
        theta = math.radians(angle)
        dx = LINE_CM * scale * math.cos(theta)/2
        dy = LINE_CM * scale * math.sin(theta)/2
        svg.extend([
            f'<rect x="{x+5}" y="{y+5}" width="232" height="232" rx="9" fill="#808080"/>',
            f'<circle cx="{cx:.3f}" cy="{cy:.3f}" r="{r:.3f}" '
            f'fill="none" stroke="#101010" stroke-width="{stroke:.2f}"/>',
            f'<line x1="{cx-dx:.3f}" y1="{cy+dy:.3f}" '
            f'x2="{cx+dx:.3f}" y2="{cy-dy:.3f}" stroke="#101010" stroke-width="{stroke:.2f}"/>',
            f'<rect x="{x+14}" y="{y+14}" width="213" height="36" fill="#e7e7e7"/>',
            f'<text x="{x+21}" y="{y+39}" font-family="sans-serif" font-size="18" '
            f'fill="#111">{escape(label)}  {angle:g}° / {radius:g}cm</text>',
        ])
        draw.rounded_rectangle((x+5, y+5, x+237, y+237), radius=9, fill="#808080")
        draw.ellipse((cx-r, cy-r, cx+r, cy+r), outline="#101010", width=round(stroke))
        draw.line((cx-dx, cy+dy, cx+dx, cy-dy), fill="#101010", width=round(stroke))
        draw.rectangle((x+14, y+14, x+227, y+50), fill="#e7e7e7")
        draw.text((x+21,y+24), f"{label}  {angle:g}deg / {radius:g}cm",
                  fill="#111111")
    svg.append("</svg>")
    (directory / "approximate_stimuli.svg").write_text("\n".join(svg) + "\n")
    image.save(directory / "approximate_stimuli.png", optimize=True)


def scaled_distances(raw: np.ndarray) -> np.ndarray:
    raw = np.asarray(raw, dtype=np.float64)
    if not np.all(np.isfinite(raw)) or raw.shape != (len(IDS), len(IDS)):
        raise ValueError("bad feature-distance matrix")
    raw = np.maximum(0.0, 0.5 * (raw + raw.T))
    np.fill_diagonal(raw, 0.0)
    off = raw[np.triu_indices(len(IDS), 1)]
    median = float(np.median(off))
    if median < 1.e-9:
        raise ValueError("feature model collapsed identity geometry")
    return raw / median


def optical_distance(masks: dict[str, np.ndarray]) -> np.ndarray:
    """Collins choice order adapter to the label-independent optical candidate."""
    return geometry_observer.optical_distances(masks, labels=IDS)


def anchored_skeleton_similarity(a: dict, b: dict) -> float:
    """Same current canonical centerlines, translation only; no D4 or scaling."""
    best = 0.0
    for x, y in zip(a["shifted"], b["original"]):
        best = max(best, float(np.max(x.T @ y)))
    for x, y in zip(b["shifted"], a["original"]):
        best = max(best, float(np.max(x.T @ y)))
    for x, y in zip(a["raw_shifted"], b["raw_shifted"]):
        # Original is column 4 for a radius-1 3x3 translation grid; use
        # best cross-view registration rather than identity-dependent shortcuts.
        best = max(best, float(np.max(x.T @ y)))
    return min(1.0, best)


def geometry_models() -> tuple[dict[str, np.ndarray], dict]:
    cfg = json.loads((HERE / "config.json").read_text(encoding="utf-8"))
    masks = {name: image_mask(name) for name in IDS}
    if len({mask.tobytes() for mask in masks.values()}) != len(IDS):
        raise ValueError("schematic identities rasterized identically")
    n = len(IDS)
    dist = {"identity_bias": np.ones((n,n), dtype=np.float64)}
    np.fill_diagonal(dist["identity_bias"], 0.0)
    parameter = np.zeros((n,n), dtype=np.float64)
    for i, a in enumerate(IDS):
        angle_a, radius_a = physical_spec(a)
        for j, b in enumerate(IDS):
            angle_b, radius_b = physical_spec(b)
            parameter[i,j] = ((angle_a-angle_b)/10.0)**2 + ((radius_a-radius_b)/0.4)**2
    dist["parameter_geometry"] = scaled_distances(parameter)
    dist["anchored_optical"] = optical_distance(masks)
    described = {name: engine.describe(mask, cfg) for name, mask in masks.items()}
    canonical_pose = np.zeros((n,n))
    canonical_invariant = np.zeros((n,n))
    for i, a in enumerate(IDS):
        for j in range(i+1, n):
            b = IDS[j]
            canonical_pose[i,j] = canonical_pose[j,i] = 1.0 - anchored_skeleton_similarity(
                described[a], described[b])
            canonical_invariant[i,j] = canonical_invariant[j,i] = 1.0 - engine.similarity(
                described[a], described[b], cfg)
    dist["canonical_pose"] = scaled_distances(canonical_pose)
    dist["canonical_invariant"] = scaled_distances(canonical_invariant)
    distances = {name: scaled_distances(d) for name,d in dist.items()}
    return distances, {
        "masks": "centered hypothetical circles plus diametric strokes, antialiased 128px; unverified visible-stroke width 0.6cm selected for observer compatibility, not fitted to human outcomes",
        "native_pose": "same-coordinate Gaussian-filtered normalized pixel cosine",
        "canonical_invariant": "unaltered engine.describe and engine.similarity; D4, scale and translation invariance",
        "canonical_pose": "same extracted canonical centerlines; translation, no D4/scale; unchanged observer configuration",
        "parameter_geometry": "squared relative step in orientation (10deg) and radius (0.4cm); generating-parameter baseline, not a transferable image observer",
        "distance_normalization": "median of 36 off-diagonal geometric distances; no human labels used",
        "unverified": ["actual deployed raster", "line anchor convention", "source stroke width (schematic 0.6cm, unverified)",
                       "polarity and contrast", "anti-aliasing", "pixel angular size"],
    }


def off_target_prior(train: np.ndarray) -> np.ndarray:
    """Estimate global response popularity from wrong choices only, with smoothing."""
    choice = train.sum(axis=0).astype(float) - np.diag(train)
    value = choice + 12.0
    return value / float(value.sum())


def probabilities(distance: np.ndarray, beta: float, lapse: float,
                  bias: float, prior: np.ndarray) -> np.ndarray:
    """Retain Collins calibration while sharing the general geometric likelihood."""
    return geometry_observer.choice_probabilities(
        distance, beta, lapse, response_prior=prior, bias_weight=bias)


def fit_fold(train: np.ndarray, distance: np.ndarray) -> tuple[np.ndarray, dict]:
    prior = off_target_prior(train)
    best_score = math.inf
    best = None
    for beta in GRID_BETA:
        for lapse in GRID_LAPSE:
            for bias in GRID_BIAS:
                p = probabilities(distance, beta, lapse, bias, prior)
                score = -float(np.sum(train * np.log(p)))
                if score < best_score - 1.e-9:
                    best_score = score
                    best = (p, beta, lapse, bias)
    assert best is not None
    p, beta, lapse, bias = best
    return p, {"beta":beta,"lapse":lapse,"bias_weight":bias,
               "response_prior": [round(x,6) for x in prior]}


def reader_predictions(counts: np.ndarray, distance: np.ndarray | None,
                       baseline: str = "") -> tuple[np.ndarray, np.ndarray, list[dict]]:
    nread,n,_ = counts.shape
    estimates = np.zeros((nread,n,n), dtype=float)
    omission_rates = np.zeros(nread)
    fits = []
    all_counts = counts.sum(axis=0)
    for reader in range(nread):
        train = all_counts - counts[reader]
        ntrain = (nread-1)*n*TRIALS_PER_TARGET
        missing = ntrain - int(train.sum())
        # Jeffreys-smoothed global omission propensity; never assigns missing rivals.
        omission_rates[reader] = (missing+0.5)/(ntrain+1.0)
        if baseline == "uniform":
            p = np.full((n,n), 1/n)
            fit = {"model":"fixed_uniform"}
        elif baseline == "response_prior":
            prior = off_target_prior(train)
            p = np.broadcast_to(prior[None,:],(n,n)).copy()
            fit = {"model":"wrong-choice response prior only",
                   "response_prior": [round(x,6) for x in prior]}
        else:
            assert distance is not None
            p, fit = fit_fold(train, distance)
        estimates[reader] = p
        fits.append(fit)
    return estimates, omission_rates, fits


def conditional_wrong_nll(counts: np.ndarray, predictions: np.ndarray) -> float:
    n = counts.shape[1]
    matrix = np.ones((n,n), dtype=float) - np.eye(n)
    wrong_total = int(np.sum(counts * matrix[None,:,:]))
    conditional = predictions / np.maximum(
        1.0-np.diagonal(predictions,axis1=1,axis2=2)[:,:,None],SMALL)
    return -float(np.sum(counts * matrix[None,:,:] *
                         np.log(np.maximum(conditional,SMALL)))) / wrong_total


def rankings(observed: np.ndarray, predicted: np.ndarray, k: int = 10) -> dict:
    n = len(IDS)
    offered = [(i,j) for i in range(n) for j in range(n) if i!=j]
    order_obs = sorted(offered, key=lambda ij: (-observed[ij], IDS[ij[0]], IDS[ij[1]]))
    order_pred = sorted(offered, key=lambda ij: (-predicted[ij], IDS[ij[0]], IDS[ij[1]]))
    top_obs, top_pred = set(order_obs[:k]), set(order_pred[:k])
    coverage = sum(observed[p] for p in top_pred) / max(1.0,sum(observed[p] for p in top_obs))
    def entries(order: list[tuple[int,int]]) -> list[dict]:
        return [{"target":IDS[i],"wrong_choice":IDS[j],
                 "actual":int(observed[i,j]),"expected":round(float(predicted[i,j]),2)}
                for i,j in order[:k]]
    signs = []
    discrepancies = []
    paired = []
    for i in range(n):
        for j in range(i+1,n):
            difference = observed[i,j] - observed[j,i]
            forecast = predicted[i,j] - predicted[j,i]
            discrepancies.append(abs(float(difference-forecast))/(TRIALS_PER_TARGET*len(READERS)))
            if difference != 0:
                signs.append(np.sign(difference) == np.sign(forecast))
            paired.append((abs(float(difference)),i,j))
    _,a,b = max(paired)
    return {
        "top10_directed_recall": len(top_obs & top_pred)/k,
        "top10_observed_count_coverage": float(coverage),
        "top10_actual": entries(order_obs), "top10_predicted": entries(order_pred),
        "asymmetry_sign_agreement": float(np.mean(signs)),
        "asymmetry_mean_absolute_fraction": float(np.mean(discrepancies)),
        "largest_actual_asymmetry": {
            "a": IDS[a], "b": IDS[b],
            "actual_forward": int(observed[a,b]), "actual_reverse":int(observed[b,a]),
            "expected_forward":round(float(predicted[a,b]),2),
            "expected_reverse":round(float(predicted[b,a]),2),
        },
    }


def scores(counts: np.ndarray, prediction: np.ndarray,
           missing_prob: np.ndarray) -> dict:
    nreader,n,_ = counts.shape
    present = TRIALS_PER_TARGET
    selected = int(counts.sum())
    correct = np.diagonal(counts,axis1=1,axis2=2)
    actual_wrong = (counts.sum(axis=2)-correct)/present
    predicted_wrong = (1-missing_prob[:,None]) * (
        1-np.diagonal(prediction,axis1=1,axis2=2))
    loss = -counts * np.log(np.maximum(prediction,SMALL))
    full_nll = float(loss.sum()/selected)
    wrong_nll = conditional_wrong_nll(counts,prediction)
    brier = float((counts.sum(axis=2)*np.sum(prediction**2,axis=2)
                   -2*np.sum(counts*prediction,axis=2) + counts.sum(axis=2)).sum()/selected)
    predicted_absolute_counts = np.sum(
        prediction * (present*(1-missing_prob))[:,None,None],axis=0)
    observed_counts = counts.sum(axis=0)
    tail = rankings(observed_counts,predicted_absolute_counts)
    one_reader = []
    for i, reader in enumerate(READERS):
        own_selection = int(counts[i].sum())
        wrong = int((counts[i].sum(axis=1)-np.diag(counts[i])).sum())
        one_reader.append({
            "reader":reader, "presentations":n*present,
            "responses":own_selection, "omissions":n*present-own_selection,
            "wrong":wrong,"wrong_fraction":wrong/(n*present),
            "expected_wrong_fraction":float(predicted_wrong[i].mean()),
            "full_nll":float(loss[i].sum()/own_selection),
            "fit_omission_probability":float(missing_prob[i]),
        })
    return {
        "full_response_nll":full_nll,
        "wrong_choice_conditional_nll":wrong_nll,
        "response_brier":brier,
        "absolute_wrong_mae_reader_target":float(np.mean(np.abs(predicted_wrong-actual_wrong))),
        "absolute_wrong_mae_target_pooled":float(np.mean(np.abs(
            predicted_wrong.mean(axis=0)-actual_wrong.mean(axis=0)))),
        "absolute_wrong_max_residual_reader_target":float(np.max(np.abs(
            predicted_wrong-actual_wrong))),
        "mean_expected_wrong_fraction":float(predicted_wrong.mean()),
        "actual_wrong_fraction":float(actual_wrong.mean()),
        "reader_wrong_sd":float(np.std(actual_wrong.mean(axis=1),ddof=1)),
        "reader_wrong_range":[float(actual_wrong.mean(axis=1).min()),
                              float(actual_wrong.mean(axis=1).max())],
        "omission_probability_mean":float(missing_prob.mean()),
        "reader_diagnostics":one_reader,
        "tail":tail,
    }


def reader_bootstrap_nll_difference(counts: np.ndarray, alternative: np.ndarray,
                                    reference: np.ndarray) -> tuple[float, float]:
    # Only reader-level uncertainty on an EXPOSED single family, not qualification.
    individual_alt = -np.sum(counts*np.log(np.maximum(alternative,SMALL)),axis=(1,2))
    individual_ref = -np.sum(counts*np.log(np.maximum(reference,SMALL)),axis=(1,2))
    denominators = counts.sum(axis=(1,2))
    rng = random.Random(20241211)
    replicate = []
    for _ in range(1200):
        indices = [rng.randrange(len(READERS)) for _ in READERS]
        replicate.append(float(np.sum((individual_alt-individual_ref)[indices])/
                               np.sum(denominators[indices])))
    return (float(np.quantile(replicate,.025)),float(np.quantile(replicate,.975)))


def run_benchmark(counts: np.ndarray) -> tuple[dict,dict[str,np.ndarray],dict]:
    distances, methods = geometry_models()
    models = {
        "uniform": (None,"uniform"),
        "response_prior": (None,"response_prior"),
        "identity_bias": (distances["identity_bias"],""),
        "parameter_geometry": (distances["parameter_geometry"],""),
        "canonical_invariant": (distances["canonical_invariant"],""),
        "canonical_pose": (distances["canonical_pose"],""),
        "anchored_optical": (distances["anchored_optical"],""),
    }
    all_predictions = {}
    details = {}
    for name,(matrix,baseline) in models.items():
        p, omit, fits = reader_predictions(counts,matrix,baseline)
        details[name] = {**scores(counts,p,omit), "fold_fits":fits}
        all_predictions[name] = p
    for name in details:
        if name != "identity_bias":
            details[name]["nll_delta_vs_identity_95pct_reader_bootstrap"] = list(
                reader_bootstrap_nll_difference(
                    counts,all_predictions[name],all_predictions["identity_bias"]))
    # All exposures in a single shape family; nothing in this report is independent.
    summary = {
        "qualification":"EXPOSED DEVELOPMENT ONLY; independent family/reader proof absent",
        "human_validated_observer":False,
        "n_models":len(models), "folds":len(READERS),
        "fold_policy":"leave one reader out; same nine shapes in training and evaluation",
        "calibration":"fit beta,lapse,global off-target response prior weight only on other readers",
        "missingness":"independent train-only global omission propensity; no invented response",
        "model_methods":methods,
        "distance_matrices":{name:[[round(float(v),7) for v in row] for row in matrix]
                             for name,matrix in distances.items()},
        "models":details,
    }
    return summary, all_predictions, methods


def write_predictions(path: Path, counts: np.ndarray,
                      models: dict[str,np.ndarray]) -> None:
    with path.open("w",newline="",encoding="utf-8") as stream:
        fields = ["reader","target","response","observed_count"] + [
            name+"_prob" for name in models]
        writer = csv.writer(stream)
        writer.writerow(fields)
        for reader,reader_id in enumerate(READERS):
            for i,target in enumerate(IDS):
                for j,response in enumerate(IDS):
                    writer.writerow([reader_id,target,response,int(counts[reader,i,j])]
                                    +[format(float(models[name][reader,i,j]),".12g")
                                      for name in models])


def markdown_report(data: dict, report: dict) -> str:
    scored = report["models"]
    ordered = sorted(scored,key=lambda name:scored[name]["full_response_nll"])
    lines = [
        "# Collins 2024: directed human-confusion development",
        "",
        "**NONQUALIFYING.** Exposed 9-stimulus, one-family dataset; no original deployed pixels.",
        "Reader-held-out only; rankings and calibrated probabilities cannot validate another glyph family.",
        "",
        "## Verified source",
        "",
        f"{data['cells']} cells, {data['presentations']} presentations, "
        f"{data['recorded_responses']} choices: {data['correct']} correct, "
        f"{data['wrong_selections']} wrong selections, {data['omissions']} omissions.",
        "Missing entries were not assigned guessed responses. "
        "Absolute wrong choice risk is measured per presentation, not per recorded choice.",
        "",
        "## Approximate stimuli",
        "",
        "See [nine-image SVG](approximate_stimuli.svg) and [PNG](approximate_stimuli.png).",
        "O1/O2/O3 = 35/45/55 degrees; S1/S2/S3 = 2.4/2.8/3.2 cm radius; "
        "5.7-cm centered line. Line placement, physical-pixel scale, width, polarity "
        "and original raster are unverified. Do not claim source image parity.",
        "",
        "## Leave-one-reader-out predictions (development only)",
        "",
        "| Model | Full 9-choice NLL (lower) | Wrong-choice NLL | Absolute wrong MAE | Directed top-10 recall | Asymmetry sign |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    for name in ordered:
        m=scored[name]; t=m["tail"]
        lines.append(f"| {name} | {m['full_response_nll']:.4f} | "
                     f"{m['wrong_choice_conditional_nll']:.4f} | "
                     f"{m['absolute_wrong_mae_reader_target']:.4f} | "
                     f"{t['top10_directed_recall']:.2f} | "
                     f"{t['asymmetry_sign_agreement']:.2f} |")
    lines += [
        "",
        "Null baselines: uniform; target-independent off-target response popularity; "
        "identity-vs-rival plus response bias. Parameter geometry uses the generating parameters "
        "and is not a deployable arbitrary-glyph observer.",
        "",
        "All probability fits use only 10 training readers per fold. "
        "Features use reconstructed geometry; the true choice counts never construct geometry.",
        "Absolute risk includes train-only omission estimates; model does not label omissions.",
        "",
        "## Directed failures (largest observed errors)",
        "",
        "| Target | Chosen rival | Actual of 1760 | Invariant expected | Pose expected | Optical expected |",
        "|---|---|---:|---:|---:|---:|",
    ]
    top=scored["anchored_optical"]["tail"]["top10_actual"]
    comparison = {}
    for name in ("canonical_invariant","canonical_pose","anchored_optical"):
        actual=scored[name]["tail"]["top10_actual"]
        comparison[name]={(x["target"],x["wrong_choice"]):x for x in actual}
    for item in top:
        pair=(item["target"],item["wrong_choice"])
        lines.append(f"| {pair[0]} | {pair[1]} | {item['actual']} | "
                     f"{comparison['canonical_invariant'][pair]['expected']:.1f} | "
                     f"{comparison['canonical_pose'][pair]['expected']:.1f} | "
                     f"{comparison['anchored_optical'][pair]['expected']:.1f} |")
    lines += [
        "",
        "## What remains unverified",
        "",
        "1. Reconstructed schematic is not original deployed stimulus pixels; viewing conditions and "
        "stroke geometry uncertain (0.6cm illustrative width). Differences are hypotheses, not physical-ground-truth parity.",
        "2. Single nine-shape circle/line family; all eleven reader folds share identities and display. "
        "No source-family transfer, trained unfamiliar alphabet, text speed or crowding inference.",
        "3. Aggregate confusion matrices omit trial order, exposure effects, RT, and actual omitted-choice identity. "
        "Reader random effects and target-conditional omission behavior are not identifiable robustly.",
        "4. No tuning against independent reserves or accepted glyphs; no Phase186 gate change.",
        "",
        "## Next decisive experiment",
        "",
        "Freeze observer and source/disjoint evaluation protocol before collecting an "
        "independent unfamiliar-letter family with exact displayed pixels, complete "
        "target-to-chosen responses and readers not used in fitting. Public direct downloads "
        "remain unverified; do not treat Collins reader splits as that qualification.",
        "",
    ]
    return "\n".join(lines)


def write_outputs(out: Path, request: dict) -> dict:
    counts, summary = load_counts()
    report, predictions, _ = run_benchmark(counts)
    out.mkdir(parents=True,exist_ok=False)
    write_figure(out)
    write_predictions(out / "predictions.csv",counts,predictions)
    import collins_sensitivity
    collins_sensitivity.write_outputs(out, counts, report)
    (out/"report.json").write_text(json.dumps({
        "schema":1,"source_counts":summary, **report,
    },indent=2,sort_keys=True)+"\n")
    (out/"REPORT.md").write_text(markdown_report(summary,report))
    files=[p for p in sorted(out.iterdir()) if p.is_file()]
    if len(files)>9 or sum(p.stat().st_size for p in files)>2500000:
        raise ValueError("Collins development archive exceeded bounded 9-file/2.5MB limit")
    manifest={
        "schema":1,"request":request,
        "run_commit":git("rev-parse","HEAD"),
        "source_commit":request["source_commit"],
        "python":platform.python_version(),
        "runtime":{"numpy":np.__version__,
                   "pillow":__import__("PIL").__version__,
                   "scipy":__import__("scipy").__version__},
        "source_sha256":sha256(DATA),
        "config_sha256":sha256(HERE/"config.json"),
        "script_sha256":sha256(Path(__file__)),
        "geometry_observer_sha256":sha256(HERE/"geometry_observer.py"),
        "sensitivity_script_sha256":sha256(HERE/"collins_sensitivity.py"),
        "test_sha256":sha256(HERE/"test_collins_observer.py"),
        "sensitivity_test_sha256":sha256(HERE/"test_collins_sensitivity.py"),
        "geometry_test_sha256":sha256(HERE/"test_geometry_observer.py"),
        "prescore_protocol_sha256":sha256(HERE/"INDEPENDENT_PRESCORE_V1.json"),
        "prescore_script_sha256":sha256(HERE/"independent_prescore.py"),
        "prescore_test_sha256":sha256(HERE/"test_independent_prescore.py"),
        "human_validation":"exposed development only; not a qualified observer",
        "source_display_pixels_available":False,
        "outputs_sha256":{p.name:sha256(p) for p in files},
    }
    (out/"manifest.json").write_text(json.dumps(manifest,indent=2,sort_keys=True)+"\n")
    return report


def main(argv: list[str] | None = None) -> int:
    parser=argparse.ArgumentParser()
    parser.add_argument("--check-commit",action="store_true")
    parser.add_argument("--branch",default="")
    parser.add_argument("--out",type=Path)
    args=parser.parse_args(argv)
    try:
        info=request_info()
        if args.check_commit:
            check_request(args.branch)
            print(json.dumps({"request":info["id"],"validated":True}))
            return 0
        if args.out is None or info["state"]!="requested":
            raise ValueError("explicit run request and output required")
        if args.out.resolve() != (RUNS/info["id"]).resolve():
            raise ValueError("out path must equal canonical run request directory")
        if args.out.exists():
            raise ValueError("run already exists")
        report=write_outputs(args.out, info)
        best=min(report["models"],key=lambda n:report["models"][n]["full_response_nll"])
        print(json.dumps({"development_only":True,"best_full_nll":best,
                          "full_nll":report["models"][best]["full_response_nll"],
                          "results":str(args.out)}))
        return 0
    except (ValueError,RuntimeError,KeyError,OSError,subprocess.CalledProcessError) as e:
        print(f"collins-observer: {e}",file=sys.stderr)
        return 2


if __name__=="__main__":
    sys.exit(main())
