"""Auckland optotypes: exposed, nonqualifying SOURCE-ONLY observer probe.

Original authors' vector outlines are accessed read-only by immutable upstream
Git SHA and Git blob hashes. No source files or derived bitmaps are redistributed.
The published human matrix was already visible before this study and is NOT
scored, transcribed or used for calibration. It is not independent validation.
"""
from __future__ import annotations

import argparse
import hashlib
import io
import json
import math
import os
from pathlib import Path
import re
import subprocess
import sys
from urllib.parse import quote
from urllib.request import Request, urlopen

import cairosvg
import numpy as np
from PIL import Image

import geometry_observer as observer

HERE = Path(__file__).resolve().parent
SOURCE = HERE / "TAO_EXPOSED_SOURCE.json"
PROTOCOL = HERE / "INDEPENDENT_PRESCORE_V1.json"
REQUEST = HERE / "tao-run-request.json"
RUNS = HERE / "results/tao-exposed"
BRANCH = "experiment/canonical-skeleton-local-v1"
REQUEST_REL = "experiments/canonical-skeleton/tao-run-request.json"


def checksum(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def git_blob_sha(raw: bytes) -> str:
    return hashlib.sha1(f"blob {len(raw)}\x00".encode() + raw).hexdigest()


def verified_svg(raw: bytes, expected_git_blob_sha: str) -> bytes:
    if len(raw) > 20000 or git_blob_sha(raw) != expected_git_blob_sha:
        raise ValueError("source SVG Git blob hash mismatch")
    lowered = raw.lower()
    if any(tag in lowered for tag in (b"<!doctype", b"<!entity", b"<script",
                                      b"href=", b"url(", b"<foreignobject")):
        raise ValueError("unexpected external resource or active source markup")
    if b"<svg" not in raw or b"<path" not in raw:
        raise ValueError("SVG missing original vector path")
    return raw


def fetch_svg(dataset: dict, label: str) -> bytes:
    commit = dataset["upstream_commit"]
    root = dataset["source_root"]
    safe_path = quote(f"{root}{label}.svg", safe="/")
    url = (f"https://raw.githubusercontent.com/{dataset['upstream_repository']}/"
           f"{commit}/{safe_path}")
    with urlopen(Request(url, headers={"User-Agent":"orthography-exposed-dev"}), timeout=25) as response:
        if response.status != 200:
            raise ValueError("source request failed")
        raw = response.read(20001)
    return verified_svg(raw, dataset["svg_git_blob_sha1"][label])


def glyph_alpha(svg: bytes, side: int) -> np.ndarray:
    if not 16 <= side <= 512:
        raise ValueError("unbounded render")
    png = cairosvg.svg2png(bytestring=svg, output_width=side, output_height=side)
    rgba = Image.open(io.BytesIO(png)).convert("RGBA")
    array = np.asarray(rgba, dtype=np.uint8)
    # Author SVGs use black ink on transparent canvas; use coverage alpha.
    result = array[:,:,3].astype(np.float32)/255.
    if result.shape != (side,side) or not 0 < float(result.sum()) < side*side:
        raise ValueError("invalid source raster coverage")
    return result


def ranked_pairs(probs: np.ndarray, labels: tuple[str, ...], limit: int=10) -> list[dict]:
    n = len(labels)
    pairs = sorted(((i,j) for i in range(n) for j in range(n) if i!=j),
                   key=lambda ij: (-float(probs[ij]), labels[ij[0]],labels[ij[1]]))
    return [{"target":labels[i], "chosen":labels[j],
             "conditional_probability":round(float(probs[i,j]),8)}
            for i,j in pairs[:limit]]


def compute(dataset: dict, svg_bytes: dict[str, bytes], protocol: dict) -> dict:
    labels = tuple(sorted(dataset["svg_git_blob_sha1"]))
    sizes = dataset["fixed_render_sizes_px"]
    assert sizes == [64,128,256]
    params = protocol["calibration"]
    outputs = {}
    for side in sizes:
        masks = {label:glyph_alpha(svg_bytes[label],side) for label in labels}
        distances = observer.optical_distances(masks, labels=labels)
        probabilities = observer.choice_probabilities(
            distances, beta=params["beta"], lapse=params["lapse"],
            bias_weight=0)
        n = len(labels)
        off_target = probabilities.copy()
        np.fill_diagonal(off_target, 0.0)
        wrong_probability = 1.0-np.diag(probabilities)
        conditional_wrong = off_target / wrong_probability[:,None]
        # The lapse mixture has an exactly uniform component of lapse / n
        # in every response, and therefore nine uniform off-target cells.
        # This tests whether rankings carry perceptual signal or merely
        # order almost tied probabilities. It never fits to human answers.
        uniform_wrong = (n-1)*params["lapse"]/n
        uniform_fraction = uniform_wrong / wrong_probability
        normalized_entropy = -np.sum(
            np.where(conditional_wrong>0, conditional_wrong *
                     np.log(np.maximum(conditional_wrong, 1.e-12)), 0.0),
            axis=1) / math.log(n-1)
        outputs[str(side)] = {
            "wrong_choice_selectivity": {
                "max_conditional_wrong_share":round(float(conditional_wrong.max()),8),
                "min_conditional_wrong_share":round(float(
                    np.min(conditional_wrong[~np.eye(n,dtype=bool)])),8),
                "uniform_lapse_fraction_of_wrong_mass_range":[
                    round(float(uniform_fraction.min()),8),
                    round(float(uniform_fraction.max()),8)],
                "normalized_wrong_choice_entropy_range":[
                    round(float(normalized_entropy.min()),8),
                    round(float(normalized_entropy.max()),8)],
                "uniform_wrong_floor_per_choice":round(float(params["lapse"]/n),8),
            },
            "matrix_labels":list(labels),
            "distances":[[round(float(v),8) for v in row] for row in distances],
            "conditional_probabilities":[[round(float(v),8) for v in row] for row in probabilities],
            "predicted_directed_top10":ranked_pairs(probabilities, labels),
            "mean_diagonal_probability":round(float(np.trace(probabilities)/len(labels)),8),
            "min_diagonal_probability":round(float(np.diag(probabilities).min()),8),
        }
    base_set = {(r["target"],r["chosen"]) for r in outputs["128"]["predicted_directed_top10"]}
    comparisons = {side:len(base_set & {
        (r["target"],r["chosen"]) for r in outputs[side]["predicted_directed_top10"]})
        for side in ("64","256")}
    return {
        "schema":1,
        "status":"EXPOSED_GEOMETRY_ONLY_NONQUALIFYING",
        "source_id":dataset["id"],
        "upstream_commit":dataset["upstream_commit"],
        "upstream_repository":dataset["upstream_repository"],
        "source_license":dataset["license"],
        "source_vector_git_sha1":dataset["svg_git_blob_sha1"],
        "source_svg_sha256":{k:checksum(svg_bytes[k]) for k in labels},
        "source_manifest_sha256":checksum(SOURCE.read_bytes()),
        "observer_module_sha256":checksum((HERE/"geometry_observer.py").read_bytes()),
        "calibration_protocol_sha256":checksum(PROTOCOL.read_bytes()),
        "calibration_used":{"beta":params["beta"],"lapse":params["lapse"],
                            "prior":"uniform","bias_weight":0},
        "geometry_only_by_pixel_size":outputs,
        "top10_overlap_vs_128px":comparisons,
        "human_data":None,
        "claims_excluded":["original displayed pixels","directed human error evaluation",
                           "unseen source-family qualification","absolute calibrated risk",
                           "word/English reading superiority"],
        "notes":[
            "These original vectors are not exact deployed pixels or variable acuity presentation sizes.",
            "Physical sizes, spatial frequencies and contrast sensitivity differ from Collins.",
            "Outcomes were already published and seen; no prospective human validation claim.",
            "No source visual files or rendered image copies distributed in result archive.",
            "Published Figure 5 has pooled rounded choice proportions, not raw reader/opportunity counts.",
            "Different render resolutions are hypotheses, not human acuity evidence."
        ],
    }


def report(result: dict) -> str:
    rows = [
        "# Auckland pictogram source-only probe (EXPOSED; NONQUALIFYING; NOT HUMAN-QUALIFIED)",
        "",
        "Authoritative sources: [Hamm et al. (2018)](https://doi.org/10.1167/18.3.13) and",
        "[original 10 SVG outlines](https://github.com/dakinlab/OpenOptotypes/tree/"
        + result["upstream_commit"] + "/TheAucklandOptotypes_TAO/svg-stroke).",
        "Credit Dakin Lab; upstream materials CC BY-NC-SA 4.0. No glyph art redistributed.",
        "",
        "**Important:** original displayed pixels, per-trial viewing sizes, and raw human",
        "target-to-chosen counts are unavailable. The paper's pooled/rounded error matrix",
        "is already exposed, so this cannot lift the Phase186 or prospective observer gate.",
        "",
        "## Model-only top ten directed predictions at 128-pixel drawing scale",
        "",
        "| Predicted target | Predicted choice | Model probability (conditional on a response) |",
        "|---|---|---:|",
    ]
    for p in result["geometry_only_by_pixel_size"]["128"]["predicted_directed_top10"]:
        rows.append(f"| {p['target']} | {p['chosen']} | {p['conditional_probability']:.4f} |")
    rows.extend(["","## Rendering dependence","","Pixel scale | Top-ten overlap with 128 px",
                 "---|---:"])
    for scale,count in result["top10_overlap_vs_128px"].items():
        rows.append(f"{scale} px | {count}/10")
    select = result["geometry_only_by_pixel_size"]["128"]["wrong_choice_selectivity"]
    rows.extend([
        "",
        "## Diagnostic: are incorrect identities meaningfully differentiated?",
        "",
        f"Model largest rival fraction **conditional on an incorrect response**: "
        f"{100*select['max_conditional_wrong_share']:.2f}%.",
        f"Uniform lapse contributes **{100*select['uniform_lapse_fraction_of_wrong_mass_range'][0]:.2f}–"
        f"{100*select['uniform_lapse_fraction_of_wrong_mass_range'][1]:.2f}%** of predicted wrong-choice mass.",
        f"Wrong-rival normalized entropy across targets: "
        f"{select['normalized_wrong_choice_entropy_range'][0]:.6f}–"
        f"{select['normalized_wrong_choice_entropy_range'][1]:.6f} (1 = uniform).",
        "A nearly flat confusion ranking cannot validate a model's worst-pair mechanism.",
        "",
        "The paper's pooled Figure 5 shows at least one regular-format row with",
        "correct response ≈0.76 and a single wrong rival ≈0.12, so that rival",
        "takes ≈50% of *its* observed errors. This descriptive mismatch does not",
        "constitute exact-pixel, trial-level or prescored human evaluation:",
        "the row's glyph mapping and varying presentation sizes remain unverified.",
        "",
        "Optical blur uses fixed pixel sigma 0.85/1.8/3.2, not retinal angular size.",
        "The Collins beta/lapse are transferred without human validation and are",
        "both at the exposed development grid maxima. No absolute-risk inference.",
        "Source SHA256 and all model-only matrices in [results.json](results.json).",
        "",
    ])
    return "\n".join(rows)


def write_outputs(out: Path) -> None:
    dataset=json.loads(SOURCE.read_text())
    protocol=json.loads(PROTOCOL.read_text())
    if (dataset.get("status") !=
            "EXPOSED_POOLED_HUMAN_OUTCOMES_ALREADY_PUBLISHED_NONQUALIFYING" or
            len(dataset["svg_git_blob_sha1"]) != 10 or
            dataset["upstream_commit"] != "6ac435c63893ddb6706ec08dfdc1a6bf381a8d39" or
            protocol["source_models"]["sha256"] != checksum((HERE/"geometry_observer.py").read_bytes())):
        raise ValueError("unfrozen or wrongly labeled exposed source")
    svg = {k:fetch_svg(dataset,k) for k in sorted(dataset["svg_git_blob_sha1"])}
    result=compute(dataset,svg,protocol)
    out.mkdir(parents=True, exist_ok=False)
    (out/"results.json").write_text(json.dumps(result, indent=2, sort_keys=True)+"\n")
    (out/"REPORT.md").write_text(report(result))
    files=[p for p in out.iterdir() if p.is_file()]
    if len(files)!=2 or sum(p.stat().st_size for p in files)>250000:
        raise ValueError("unbounded or incomplete probe")
    manifest={
        "schema":1, "status":"EXPOSED_MODEL_ONLY_NO_HUMAN_QUALIFICATION",
        "run_commit":subprocess.check_output(["git","rev-parse","HEAD"],text=True).strip(),
        "source_manifest_sha256":checksum(SOURCE.read_bytes()),
        "script_sha256":checksum(Path(__file__).read_bytes()),
        "test_sha256":checksum((HERE/"test_tao_exposed_probe.py").read_bytes()),
        "outputs_sha256":{p.name:checksum(p.read_bytes()) for p in files},
    }
    (out/"manifest.json").write_text(json.dumps(manifest,indent=2,sort_keys=True)+"\n")


def main() -> int:
    parser=argparse.ArgumentParser()
    parser.add_argument("--out",type=Path,required=True)
    args=parser.parse_args()
    try:
        request=json.loads(REQUEST.read_text())
        if (set(request)!={"schema","state","id","source_commit"} or
            request["schema"] != 1 or request["state"] != "requested" or
            re.fullmatch(r"tao-[a-z0-9_-]{1,50}",request["id"]) is None or
            args.out.resolve() != (RUNS/request["id"]).resolve() or
            args.out.exists()):
            raise ValueError("missing bounded one-off source-pinned probe request")
        write_outputs(args.out)
        return 0
    except (ValueError,KeyError,OSError,subprocess.CalledProcessError, RuntimeError) as err:
        print(f"tao-probe: {err}",file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
