"""Fixed renderer-nuisance stress test for exposed Collins (2024) development.

No outcome-driven nuisance selection, new stimuli qualification, or model admission.
This tests the *reconstruction model*, not human response to altered stimulus displays.
"""
from __future__ import annotations

import json
import math
from dataclasses import dataclass, replace
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

import collins_observer as c
import engine


@dataclass(frozen=True)
class Setting:
    name: str
    stroke_cm: float = c.SCHEMATIC_STROKE_CM
    offset_cm: float = 0.0
    magnification: float = 1.0
    contrast: float = 1.0
    polarity: str = "dark"


BASE = Setting("baseline")
# Fixed before running the analysis. No ranks or human counts select settings.
CONDITIONS = (
    BASE,
    *(replace(BASE, name=f"stroke_{v:g}", stroke_cm=v) for v in (0.3, 0.45, 0.9, 1.2)),
    *(replace(BASE, name=f"offset_{v:+g}", offset_cm=v) for v in (-0.35, 0.35)),
    *(replace(BASE, name=f"scale_{v:g}", magnification=v) for v in (0.8, 1.2)),
    *(replace(BASE, name=f"contrast_{v:g}", contrast=v) for v in (0.35, 0.65)),
    replace(BASE, name="light_polarity", polarity="light"),
    Setting("joint_low", stroke_cm=0.3, offset_cm=0.35,
            magnification=0.8, contrast=0.35, polarity="dark"),
    Setting("joint_high", stroke_cm=1.2, offset_cm=-0.35,
            magnification=1.2, contrast=0.65, polarity="light"),
)
# Subset is predeclared, not selected by high-scoring nuisance outcomes.
SKELETON_CONDITIONS = ("baseline", "stroke_0.45", "stroke_0.9",
                       "offset_+0.35", "scale_0.8")


def masks_for(setting: Setting) -> dict[str, np.ndarray]:
    if not 0 < setting.contrast <= 1 or setting.polarity not in ("dark", "light"):
        raise ValueError("invalid normalized contrast or polarity")
    masks = {}
    for identity in c.IDS:
        foreground = c.image_mask(
            identity, stroke_cm=setting.stroke_cm,
            line_shift_cm=setting.offset_cm, magnification=setting.magnification)
        # Luminance relative to a 50% gray background; subtract background,
        # undo contrast amplitude, then ignore sign. Without photon noise or a
        # contrast sensitivity law, this is algebraically insensitive to these
        # two nuisance variables. Never interpret that as human robustness.
        signed = -1 if setting.polarity == "dark" else 1
        luminance = 0.5 + (0.4 * setting.contrast * signed) * foreground.astype(float)
        visible = np.abs(luminance - 0.5) / (0.4 * setting.contrast)
        masks[identity] = np.clip(visible, 0, 1).astype(np.float32)
    return masks


def training_folds(counts: np.ndarray, distance: np.ndarray,
                   with_bias: bool) -> tuple[list[dict], np.ndarray]:
    nread, n, _ = counts.shape
    total = counts.sum(axis=0)
    fits = []
    omission = []
    for r in range(nread):
        train = total - counts[r]
        prior = c.off_target_prior(train)
        missing = (nread-1)*n*c.TRIALS_PER_TARGET - int(train.sum())
        omission.append((missing+0.5)/((nread-1)*n*c.TRIALS_PER_TARGET+1))
        winner = None
        for beta in c.GRID_BETA:
            for lapse in c.GRID_LAPSE:
                for bias in (c.GRID_BIAS if with_bias else (0.0,)):
                    p = c.probabilities(distance, beta, lapse, bias, prior)
                    value = -float(np.sum(train * np.log(p)))
                    if winner is None or value < winner[0]-1.e-9:
                        winner = (value, beta, lapse, bias)
        fits.append({
            "beta": winner[1], "lapse": winner[2], "bias": winner[3],
            "prior": prior,
        })
    return fits, np.asarray(omission)


def locked_predictions(distance: np.ndarray, fits: list[dict]) -> np.ndarray:
    return np.stack([
        c.probabilities(distance, f["beta"], f["lapse"], f["bias"], f["prior"])
        for f in fits
    ])


def compact_score(counts: np.ndarray, probs: np.ndarray,
                  omission: np.ndarray) -> dict:
    m = c.scores(counts, probs, omission)
    t = m["tail"]
    return {
        "full_nll": round(m["full_response_nll"], 6),
        "wrong_nll": round(m["wrong_choice_conditional_nll"], 6),
        "directed_top10_recall": round(t["top10_directed_recall"], 4),
        "directed_top10_coverage": round(t["top10_observed_count_coverage"], 5),
        "asymmetry_sign_agreement": round(t["asymmetry_sign_agreement"], 5),
        "absolute_wrong_mae": round(m["absolute_wrong_mae_reader_target"], 6),
        "predicted_wrong_fraction": round(m["mean_expected_wrong_fraction"], 6),
        "reader_absolute_mae_max": round(max(abs(
            row["expected_wrong_fraction"]-row["wrong_fraction"])
            for row in m["reader_diagnostics"]), 6),
        "high_asymmetry": t["largest_actual_asymmetry"],
    }


def anchored_skeleton_distance(masks: dict[str, np.ndarray]) -> np.ndarray:
    cfg = json.loads((c.HERE / "config.json").read_text())
    descriptors = {name: engine.describe(masks[name], cfg) for name in c.IDS}
    result = np.zeros((len(c.IDS), len(c.IDS)))
    for i, a in enumerate(c.IDS):
        for j in range(i+1, len(c.IDS)):
            b = c.IDS[j]
            result[i,j] = result[j,i] = (
                1.0 - c.anchored_skeleton_similarity(descriptors[a], descriptors[b]))
    return c.scaled_distances(result)


def _settings_json(s: Setting) -> dict:
    return {
        "name": s.name, "stroke_cm": s.stroke_cm, "offset_cm": s.offset_cm,
        "magnification": s.magnification, "contrast": s.contrast,
        "polarity": s.polarity,
    }


def test_all(counts: np.ndarray, previous: dict) -> dict:
    base_masks = masks_for(BASE)
    for label in c.IDS:
        np.testing.assert_allclose(base_masks[label], c.image_mask(label), atol=2e-7,
                                   rtol=0)
    base_optical = c.optical_distance(base_masks)
    old_distance = np.asarray(previous["distance_matrices"]["anchored_optical"])
    if not np.allclose(base_optical, old_distance, atol=6e-7, rtol=0):
        raise ValueError("sensitivity reference no longer reproduces baseline feature distances")
    fit_bias, miss = training_folds(counts, base_optical, with_bias=True)
    fit_unbiased, other_miss = training_folds(counts, base_optical, with_bias=False)
    np.testing.assert_allclose(miss, other_miss, atol=0, rtol=0)
    old_score = previous["models"]["anchored_optical"]["full_response_nll"]
    reference = compact_score(counts, locked_predictions(base_optical, fit_bias), miss)
    if abs(reference["full_nll"] - old_score) > 1e-5:
        raise ValueError("locked baseline cannot reproduce original leave-reader-out score")
    records = []
    features = {}
    for setting in CONDITIONS:
        masks = masks_for(setting)
        dist = c.optical_distance(masks)
        features[setting.name] = dist
        biased = compact_score(counts, locked_predictions(dist, fit_bias), miss)
        unbiased = compact_score(counts, locked_predictions(dist, fit_unbiased), miss)
        records.append({
            **_settings_json(setting),
            "geometry_plus_global_choice_bias": biased,
            "geometry_without_choice_bias": unbiased,
            "max_geometry_distance_change": round(float(np.max(abs(
                dist-base_optical))), 7),
        })
    skeleton_base = anchored_skeleton_distance(base_masks)
    pose_fits, pose_miss = training_folds(counts, skeleton_base, with_bias=True)
    skeleton = []
    for name in SKELETON_CONDITIONS:
        setting = next(s for s in CONDITIONS if s.name == name)
        try:
            distance = (skeleton_base if name == "baseline" else
                        anchored_skeleton_distance(masks_for(setting)))
            skeleton.append({
                "setting": name, "status": "valid",
                **compact_score(counts, locked_predictions(distance, pose_fits), pose_miss),
            })
        except (engine.InvalidGeometry, ValueError, FloatingPointError) as exc:
            skeleton.append({
                "setting": name, "status": "failed_visibility_or_geometry",
                "reason": str(exc),
            })
    with_bias = [r["geometry_plus_global_choice_bias"] for r in records]
    without = [r["geometry_without_choice_bias"] for r in records]
    return {
        "status": "exposed development; NOT source-family validation",
        "reference_pinned": True,
        "fixed_grid_prior_to_run": [_settings_json(s) for s in CONDITIONS],
        "n_conditions": len(CONDITIONS),
        "calibration": ("optical beta/lapse/global choice prior fitted on other ten "
                        "Collins readers at schematic baseline once; never refitted "
                        "per rendering. No-bias version separately fitted at baseline."),
        "skeleton_calibration": ("baseline pose-sensitive skeleton separately fitted "
                                 "on other ten readers; no nuisance-specific refits"),
        "optical": records,
        "skeleton": skeleton,
        "ranges_with_bias": {
            key: [round(min(r[key] for r in with_bias), 6),
                  round(max(r[key] for r in with_bias), 6)]
            for key in ("full_nll", "wrong_nll", "directed_top10_recall", "absolute_wrong_mae")
        },
        "ranges_without_bias": {
            key: [round(min(r[key] for r in without), 6),
                  round(max(r[key] for r in without), 6)]
            for key in ("full_nll", "wrong_nll", "directed_top10_recall", "absolute_wrong_mae")
        },
        "observed_human_wrong": int(counts.sum()-np.trace(counts.sum(axis=0))),
        "provenance": {
            "geometry": "hypothetical 128px antialiased circles plus displaced diametric lines",
            "width_origin": "illustrative, original thickness not measured",
            "offset": "perpendicular to line; not verified from original stimuli",
            "magnification": "common source physical scale on same 128px canvas",
            "contrast_polarity": ("algebraically recovered foreground from modeled "
                                  "luminance, no optical noise or human contrast threshold; "
                                  "insensitivity NOT perceptual evidence"),
            "split": "reader-held-out but all nine identities exposed",
            "selection": "no nuisance parameter chosen based on human outcomes",
        },
        "limitations": [
            "No exact displayed original raster; contrast polarity and orientation convention unknown.",
            "All predictions share one source stimulus family and published confusion table.",
            "Cannot infer human performance at altered display contrast or size.",
            "No independent unfamiliar-glyph observer qualification or alphabet synthesis permission.",
        ],
    }


def write_figure(directory: Path) -> None:
    labels = ("O1S2", "O2S2", "O3S2")
    names = ("stroke_0.3", "baseline", "stroke_1.2",
             "offset_-0.35", "offset_+0.35", "scale_0.8",
             "scale_1.2", "contrast_0.35", "light_polarity")
    width, height = 3*192, 3*205
    image = Image.new("RGB", (width, height), "#eee")
    draw = ImageDraw.Draw(image)
    mapping = {s.name:s for s in CONDITIONS}
    for idx, name in enumerate(names):
        setting = mapping[name]
        identity = labels[idx % 3]
        mask = masks_for(setting)[identity]
        light = 128 if setting.polarity == "dark" else 150
        amp = round(115*setting.contrast)
        ink_rgb = max(0, light-amp) if setting.polarity == "dark" else min(255, light+amp)
        gray = np.clip(light + (ink_rgb-light)*mask, 0,255).astype(np.uint8)
        sample = Image.fromarray(gray, "L").convert("RGB")
        image.paste(sample.resize((164,164),Image.Resampling.NEAREST),
                    (idx%3*192+14, idx//3*205+24))
        draw.text((idx%3*192+8, idx//3*205+6), name, fill="black")
        draw.text((idx%3*192+8, idx//3*205+190), identity, fill="black")
    image.save(directory/"sensitivity_figure.png",optimize=True)


def markdown(data: dict) -> str:
    lines = [
        "# Collins observer: fixed-renderer sensitivity (development only)",
        "",
        "**NO QUALIFICATION.** Original deployed pixels unavailable. These are arbitrary",
        "schematic-source perturbations, NOT a test of human visual robustness.",
        "Baseline calibration learned from the other ten exposed readers, then",
        "held fixed across all 14 rendering variants. No favorable-render selection.",
        "",
        "| Source rendering | Optical full NLL ↓ | Optical top-10 ↑ | Wrong-risk MAE ↓ | No-bias full NLL ↓ |",
        "|---|---:|---:|---:|---:|",
    ]
    for row in data["optical"]:
        b, n = row["geometry_plus_global_choice_bias"], row["geometry_without_choice_bias"]
        lines.append(f'| {row["name"]} | {b["full_nll"]:.4f} | '
                     f'{b["directed_top10_recall"]:.2f} | {b["absolute_wrong_mae"]:.4f} | '
                     f'{n["full_nll"]:.4f} |')
    lines += [
        "",
        "## Pose-sensitive skeleton (frozen baseline fit)",
        "",
        "| Rendering | Status | NLL | Top-10 recall |",
        "|---|---|---:|---:|",
    ]
    for item in data["skeleton"]:
        lines.append(f'| {item["setting"]} | {item["status"]} | '
                     f'{item.get("full_nll", float("nan")):.4f} | '
                     f'{item.get("directed_top10_recall", float("nan")):.2f} |')
    lines += [
        "",
        "## Interpretation",
        "",
        "- Stroke thickness, anchoring, and physical scale are hypotheses, not exact source rendering.",
        "- Contrast/polarity are removed by exact foreground normalization; unchanged scores",
        "  under these controls prove only an algebraic property, NOT human contrast tolerance.",
        "- No-bias column removes learned global rival popularity, using a separately",
        "  fitted baseline precision/lapse. Directional effects may still arise from",
        "  row normalization of symmetric distances.",
        "- Reader-held-out comparison shares the nine presented stimuli; never source-family independent.",
        "- Original engine similarity, acceptance protocol, reserves and glyph inventory untouched.",
        "",
        "See [full metrics and fixed grid](sensitivity.json), [source reconstruction examples](sensitivity_figure.png),",
        "the original [nine-symbol illustration](approximate_stimuli.png), and manifest hashes.",
        "",
    ]
    return "\n".join(lines)


def write_outputs(directory: Path, counts: np.ndarray, previous: dict) -> dict:
    result = test_all(counts, previous)
    (directory/"sensitivity.json").write_text(
        json.dumps(result, sort_keys=True, indent=2)+"\n")
    (directory/"SENSITIVITY.md").write_text(markdown(result))
    write_figure(directory)
    return result
