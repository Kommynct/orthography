"""C003: fixed vertical translation of existing editable case bars."""
from __future__ import annotations

import copy
import hashlib
import importlib.util
import json
import math
import statistics
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

sys.dont_write_bytecode = True
import numpy as np
from matplotlib.transforms import Affine2D
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "tools"))
from svg_inventory import SVGInventory, chart, tag, write_svg
from vector_fixture import BASE, FULL, as_image, rectangle, render_placed, render_text, sha
from compare_controls import FontState, exact_text_bounds

spec = importlib.util.spec_from_file_location("c002_fixtures", ROOT / "trials/C002/build_and_review.py")
C2 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(C2)

PARENT = ROOT / "accepted/R554.svg"
EXPECTED = "8fdb642b68a144b7236bda4312001ffd3aa9e757e439be9d521be6ff17a6bc17"
CANDIDATE = OUT / "C003_lowered_overline.svg"
FOCUS = ["aGa bGb iGi tGt 8G8 GgG", "aHa bHb hAh hBh hGh",
         "aOa aQa oAo qAq oGo qGq", "eAe rBr lGl zGz pGp",
         "aIa aTa aZa iAi tBt zGz"]
PHASES = C2.PHASES
CONDITIONS = C2.CONDITIONS
RECEIPTS = []
PAGES = []


def record(coverage, **metadata):
    edge = bool(np.any(coverage[[0, -1], :]) or np.any(coverage[:, [0, -1]]))
    RECEIPTS.append({**metadata, "boundary_ink": edge,
                     "coverage_sha256": hashlib.sha256(coverage.tobytes()).hexdigest()})
    if edge:
        raise ValueError("Boundary ink in " + str(metadata))


def save(image, filename):
    path = OUT / filename
    image.save(path, optimize=True, compress_level=9)
    PAGES.append({"file": filename, "size": list(image.size), "bytes": path.stat().st_size, "sha256": sha(path)})


def digit_fixture(inv, gap):
    result = copy.copy(inv)
    result.paths, result.bounds, result.bars = dict(inv.paths), dict(inv.bounds), {}
    for c in "0123456789":
        b = inv.bounds[c]
        bar = dict(x=b[0] + 7.32631578947368, y=b[3] + gap,
                   width=b[2] - b[0] - 14.65263157894736, height=100.0)
        result.bars[c] = bar
        result.paths[c] = inv.paths[c] + [rectangle(**bar)]
        result.bounds[c] = (b[0], b[1], b[2], bar["y"] + 100)
    return result


def page(filename, title, sections, invs, probes):
    total = 90 + sum(28 + len(rows) * math.ceil(body * 1.75 + 11)
                     for _, body, _, _, rows in sections)
    canvas = Image.new("L", (1320, total + 16), 255)
    draw = ImageDraw.Draw(canvas)
    draw.text((15, 8), title, font=C2.FONTS[22], fill=0)
    draw.text((15, 37), "Native vector coverage. ~75/~55 = inherited gap before/after. Both bars retain height100 and exact width.", font=C2.FONTS[13], fill=0)
    draw.text((15, 62), "Equal400 control", font=C2.FONTS[17], fill=0)
    draw.text((675, 62), "Declared natural layout", font=C2.FONTS[17], fill=0)
    y = 90
    labels = {"R545": "R545", "R554": "~75", "C003": "~55", "D75": "D75", "D55": "D55"}
    for heading, body, phase, sigma, rows in sections:
        draw.text((15, y + 3), heading, font=C2.FONTS[13], fill=0)
        y += 28
        row_height = math.ceil(body * 1.75 + 11)
        for state, text in rows:
            for col, mode in enumerate(("equal", "natural")):
                inv = probes[mode][int(state[1:])] if state.startswith("D") else invs[mode][state]
                coverage, _ = C2.native(inv, text, body, phase, sigma)
                draw.text((15 + 660 * col, y + 13), labels[state], font=C2.FONTS[11], fill=0)
                canvas.paste(as_image(coverage), (64 + 660 * col, y))
                record(coverage, figure=filename, state=state, mode=mode, text=text,
                       body=body, phase=phase, sigma=sigma)
            y += row_height
    save(canvas, filename)


def ownership_matrices(invs):
    body, phase, row_height, cell_width = 18, (.375, .25), 43, 104
    for mode in ("equal", "natural"):
        for part in range(3):
            neighbors = BASE[part * 12:(part + 1) * 12]
            filename = f"ownership_18_{mode}_{part + 1}.png"
            canvas = Image.new("L", (76 + len(neighbors) * cell_width, 94 + 26 * (2 * row_height + 18)), 255)
            draw = ImageDraw.Draw(canvas)
            draw.text((12, 7), f"C003 ownership | {mode} | native18px phase(.375,.25) | neighbor group {part + 1}/3", font=C2.FONTS[17], fill=0)
            draw.text((12, 32), "Each cell: bUb UbU. U=row capital, b=column base. Upper row R554; lower row C003. No recognition score.", font=C2.FONTS[13], fill=0)
            for col, b in enumerate(neighbors):
                draw.text((76 + col * cell_width + 43, 61), b, font=C2.FONTS[13], fill=0)
            for row, upper in enumerate(BASE[:26].upper()):
                y = 88 + row * (2 * row_height + 18)
                draw.text((9, y + 12), upper + " ~75", font=C2.FONTS[11], fill=0)
                draw.text((9, y + row_height + 12), upper + " ~55", font=C2.FONTS[11], fill=0)
                for col, b in enumerate(neighbors):
                    text = f"{b}{upper}{b} {upper}{b}{upper}"
                    for offset, state in enumerate(("R554", "C003")):
                        coverage, _ = C2.native(invs[mode][state], text, body, phase, width=cell_width)
                        canvas.paste(as_image(coverage), (70 + col * cell_width, y + offset * row_height))
                        record(coverage, figure=filename, state=state, mode=mode, target=upper,
                               neighbor=b, body=body, phase=phase, sigma=0)
            save(canvas, filename)


def stacked_required(invs):
    body, phase, scale = 18, (.375, .25), .03
    top = max(C2.text_geometry(inv, C2.SPECIMEN[0])["ink_bounds_units"][3]
              for states in invs.values() for inv in states.values())
    first_baseline = math.ceil(top * scale) + 6 + phase[1]
    bottom = min(C2.text_geometry(inv, C2.SPECIMEN[-1])["ink_bounds_units"][1]
                 for states in invs.values() for inv in states.values())
    height = math.ceil(first_baseline + 2 * 1120 * scale - bottom * scale + 8)
    canvas = Image.new("L", (1320, 80 + 3 * (height + 40)), 255)
    draw = ImageDraw.Draw(canvas)
    draw.text((15, 8), "C003 required three-line block | native18px | actual1120-unit pitch retained", font=C2.FONTS[17], fill=0)
    draw.text((15, 36), "Equal400 left; natural right. Each complete block rendered together, without independent line snapping.", font=C2.FONTS[13], fill=0)
    for row, state in enumerate(("R545", "R554", "C003")):
        y = 75 + row * (height + 40)
        for col, mode in enumerate(("equal", "natural")):
            inv = invs[mode][state]
            draw.text((15 + 660 * col, y), state, font=C2.FONTS[13], fill=0)
            placements = []
            for i, text in enumerate(C2.SPECIMEN):
                for paths, gx, gy in inv.shape(text)[0]:
                    transform = Affine2D().scale(scale).translate(6 + phase[0] + gx * scale,
                        height - first_baseline - i * inv.pitch * scale + gy * scale)
                    placements.append((paths, transform))
            coverage = render_placed(placements, 566, height)
            canvas.paste(as_image(coverage), (64 + 660 * col, y + 23))
            record(coverage, figure="stacked_required.png", state=state, mode=mode,
                   body=body, phase=phase, sigma=0)
    save(canvas, "stacked_required.png")


def sampled_case(invs):
    capitals = "HIOQGZ"
    clear = [condition for condition in CONDITIONS if condition[2] == 0]
    cell_w, row_h, zoom = 120, 172, 3
    canvas = Image.new("L", (145 + len(capitals) * cell_w, 70 + len(clear) * 2 * row_h), 255)
    draw = ImageDraw.Draw(canvas)
    draw.text((12, 8), "C003 native sampling | nearest-neighbor enlargement only", font=C2.FONTS[17], fill=0)
    draw.text((12, 32), "Natural layout; no extra raster resolution. R554 above C003 in each condition.", font=C2.FONTS[13], fill=0)
    for col, c in enumerate(capitals):
        draw.text((145 + col * cell_w + 17, 53), c, font=C2.FONTS[13], fill=0)
    for condition, (body, phase, sigma) in enumerate(clear):
        for offset, state in enumerate(("R554", "C003")):
            y = 70 + (condition * 2 + offset) * row_h
            draw.text((9, y + 8), f"{state}\n{body}px\nphase {phase}", font=C2.FONTS[11], fill=0)
            for col, c in enumerate(capitals):
                coverage, _ = C2.native(invs["natural"][state], c, body, phase, width=40)
                native = as_image(coverage)
                canvas.paste(native.resize((native.width * zoom, native.height * zoom), Image.Resampling.NEAREST),
                             (145 + col * cell_w, y))
                record(coverage, figure="case_sampling.png", state=state, mode="natural", text=c,
                       body=body, phase=phase, sigma=sigma)
    save(canvas, "case_sampling.png")


def latin_controls(invs):
    roster = [(state + " " + mode, invs[mode][state]) for state in ("R554", "C003") for mode in ("equal", "natural")]
    for name, file in (("Nimbus Sans Narrow", "NimbusSansNarrow-Regular.otf"),
                       ("Roboto Condensed", "RobotoCondensed.ttf"),
                       ("Liberation Sans", "LiberationSans-Regular.ttf"),
                       ("Liberation Serif", "LiberationSerif-Regular.ttf")):
        roster.append((name, FontState(name, ROOT / "inputs/fonts" / file)))
    for optical in (8, 12, 20):
        name = f"Source Serif 4 opsz {optical}"
        roster.append((name, FontState(name, ROOT / "inputs/fonts/SourceSerif4.ttf", {"wght": 400, "opsz": optical})))
    texts = C2.SPECIMEN + [C2.IDENTIFIERS[0], C2.IDENTIFIERS[1]]
    measured = []
    for norm in ("median26", "median36"):
        body, phase = 18, (.375, .25)
        top = max(max(inv.bounds[c][3] for c in FULL) * body / getattr(inv, norm) for _, inv in roster)
        bottom = min(min(inv.bounds[c][1] for c in FULL) * body / getattr(inv, norm) for _, inv in roster)
        row_h = math.ceil(top - bottom + 14)
        baseline = math.ceil(top) + 6 + phase[1]
        panel_w = max(640, math.ceil(max(max(exact_text_bounds(inv, text)[0], exact_text_bounds(inv, text)[1][2])
                     * body / getattr(inv, norm) for _, inv in roster for text in texts)) + 35)
        panel_h = 54 + row_h * len(texts)
        canvas = Image.new("L", (2 * panel_w + 30, 75 + panel_h * math.ceil(len(roster) / 2)), 255)
        draw = ImageDraw.Draw(canvas)
        draw.text((15, 9), f"C003 case controls | 18px {norm} | actual outlines and native advances", font=C2.FONTS[17], fill=0)
        draw.text((15, 35), "Required lower/upper/digits, mixed identifier, punctuation. Same vector coverage; no equal-performance claim.", font=C2.FONTS[13], fill=0)
        filename = f"latin_controls_{norm}.png"
        for index, (name, inv) in enumerate(roster):
            r, col = divmod(index, 2)
            x, y = 15 + col * panel_w, 70 + r * panel_h
            draw.text((x, y), name, font=C2.FONTS[17], fill=0)
            records = []
            for i, text in enumerate(texts):
                coverage, _ = render_text(inv, text, body_px=body, normalization=norm, phase=phase,
                                         width=panel_w - 20, height=row_h, baseline=baseline, origin=6 + phase[0])
                canvas.paste(as_image(coverage), (x, y + 28 + i * row_h))
                record(coverage, figure=filename, state=name, mode="declared", text=text,
                       body=body, phase=phase, sigma=0, normalization=norm)
                advance, bounds = exact_text_bounds(inv, text)
                scale = body / getattr(inv, norm)
                records.append({"text": text, "advance_px": advance * scale, "ink_bounds_px": [v * scale for v in bounds]})
            measured.append({"state": name, "normalization": norm, "body": body, "source_sha256": inv.sha256,
                             "location": getattr(inv, "location", {}), "texts": records,
                             "full62_envelope_px": (max(inv.bounds[c][3] for c in FULL) - min(inv.bounds[c][1] for c in FULL)) * body / getattr(inv, norm)})
        save(canvas, filename)
    return measured


def main():
    if sha(PARENT) != EXPECTED:
        raise ValueError("R554 source hash differs")
    tree = ET.parse(PARENT)
    root = tree.getroot()
    rects = root.findall("./" + tag("defs") + "/" + tag("g") + "/" + tag("rect"))
    if len(rects) != 26 or any(float(r.get("height")) != 100 for r in rects):
        raise ValueError("Expected26 case rectangles of height100")
    for rect in rects:
        rect.set("y", str(float(rect.get("y")) - 20))
    root.set("data-revision", "C003 lowered overline trial")
    root.find(tag("title")).text = "C003 trial: R554 bases, unchanged case bars lowered 20 units"
    write_svg(tree, CANDIDATE)
    noto = ROOT / "inputs/fonts/NotoSans-Regular.ttf"
    if not noto.exists():
        noto = ROOT / "case/inputs/fonts/NotoSans-Regular.ttf"
    if sha(noto) != "89c3c497f618fdaa0b2d1e98fef93582f28c71debd2c4a8cdf41f190ced2909d":
        raise ValueError("Noto punctuation source hash differs")
    punctuation = FontState("Noto punctuation fixture", noto)
    invs, probes = {}, {}
    for mode in ("equal", "natural"):
        invs[mode] = {state: C2.Fixture(path, mode, punctuation) for state, path in
                      (("R545", ROOT / "baseline/R545.svg"), ("R554", PARENT), ("C003", CANDIDATE))}
        probes[mode] = {75: digit_fixture(invs[mode]["R554"], 75), 55: digit_fixture(invs[mode]["C003"], 55)}
    parent, trial = invs["natural"]["R554"], invs["natural"]["C003"]
    original = ET.parse(PARENT).getroot()
    invariants = {"base_paths_identical": parent.path_hashes == trial.path_hashes,
                  "mapping_identical": parent.mapping == trial.mapping,
                  "advances_identical": parent.advances == trial.advances,
                  "origins_identical": parent.origins == trial.origins,
                  "pitch_identical": parent.pitch == trial.pitch,
                  "case_width_policy_retained": root.get("data-case-policy") == original.get("data-case-policy") == "width-following-overline-v1",
                  "case_references_identical": [u.attrib for u in original.iter(tag("use"))] == [u.attrib for u in root.iter(tag("use"))],
                  "bar_x_width_height_identical": all(all(parent.bars[c][k] == trial.bars[c][k] for k in ("x", "width", "height")) for c in parent.bars),
                  "all_bar_y_minus20": all(trial.bars[c]["y"] == parent.bars[c]["y"] - 20 for c in parent.bars)}
    if not all(invariants.values()):
        raise ValueError("Candidate invariant failed")
    results = {"protocol_sha256": sha(OUT / "PROTOCOL.md"), "source_sha256": sha(PARENT), "candidate_sha256": sha(CANDIDATE),
               "frozen_R545_sha256": sha(ROOT / "baseline/R545.svg"), "punctuation_sha256": sha(noto),
               "invariants": invariants, "conditions": CONDITIONS, "reference_body_units": 600,
               "letter_markers": [], "synthetic_digit_markers": [], "geometry": {}, "synthetic_digits": {}}
    unchanged = 0
    for mode in ("equal", "natural"):
        for body, phase, sigma in CONDITIONS:
            if sigma == 0:
                for c in BASE:
                    a = C2.native(invs[mode]["R554"], c, body, phase, width=40)[0]
                    b = C2.native(invs[mode]["C003"], c, body, phase, width=40)[0]
                    if not np.array_equal(a, b):
                        raise ValueError("Base raster changed: " + c)
                    unchanged += 1
            for c in BASE[:26].upper():
                results["letter_markers"].append({"label": c, "mode": mode, "body": body, "phase": phase, "sigma": sigma,
                    **{state: C2.marker_measure(inv, inv, c, body, phase, sigma) for state, inv in invs[mode].items()}})
            for c in "0123456789":
                results["synthetic_digit_markers"].append({"label": c, "mode": mode, "body": body, "phase": phase, "sigma": sigma,
                    **{str(gap): C2.marker_measure(inv, invs[mode]["R554"], c, body, phase, sigma) for gap, inv in probes[mode].items()}})
    results["unchanged_base_native_comparisons"] = unchanged
    for state, inv in invs["natural"].items():
        specs = {text: C2.text_geometry(inv, text) for text in C2.SPECIMEN}
        boxes = [row["ink_bounds_units"] for row in specs.values()]
        low = min(b[1] - i * inv.pitch for i, b in enumerate(boxes))
        high = max(b[3] - i * inv.pitch for i, b in enumerate(boxes))
        results["geometry"][state] = {"base36": C2.envelope(inv, BASE), "full62": C2.envelope(inv, FULL),
            "bars": inv.bars, "own_body_gaps_units": {c: r["y"] - inv.bounds[c.lower()][3] for c, r in inv.bars.items()},
            "marker_area_by_upper_units2": {c: r["width"] * r["height"] for c, r in inv.bars.items()},
            "mean_marker_area_units2": statistics.mean(r["width"] * r["height"] for r in inv.bars.values()),
            "mean_balanced_natural_advance_units": statistics.mean(inv.advances[c] for c in BASE),
            "nominal_pitch_units": inv.pitch, "required_specimen": specs,
            "required_three_line_block": {"nominal_height_units": 3 * inv.pitch, "ink_bounds_y_units": [low, high], "ink_height_units": high - low}}
    for gap, inv in probes["natural"].items():
        results["synthetic_digits"][str(gap)] = {"definition": "Geometry-only probe, no digit case semantics or SVG additions", "bars": inv.bars,
            "envelope": C2.envelope(inv, "0123456789"), "marker_area_by_digit_units2": {c: r["width"] * r["height"] for c, r in inv.bars.items()}}
    for body in (18, 24):
        rows = [(state, text) for text in C2.PAIRS for state in ("R545", "R554", "C003")]
        rows += [(state, text) for text in C2.ALL62 + C2.REPEATS + C2.IDENTIFIERS + FOCUS for state in ("R554", "C003")]
        rows += [(state, text) for text in C2.SPECIMEN for state in ("R545", "R554", "C003")]
        rows += [(state, "0123456789") for state in ("D75", "D55")]
        page(f"primary_{body}.png", f"C003 | {body}px | unchanged100-unit bars lowered20 units", [(f"{body}px phase(.375,.25), clear: pairs, all62, repeats, identifiers, ownership risks and required specimen", body, (.375, .25), 0, rows)], invs, probes)
    phase_sections = []
    for phase in PHASES:
        rows = [(state, text) for text in C2.PAIRS + [FOCUS[0], FOCUS[1], FOCUS[4]] + C2.IDENTIFIERS[1:] for state in ("R554", "C003")]
        rows += [(state, "0123456789") for state in ("D75", "D55")]
        phase_sections.append((f"14px clear phase{phase}; all26 pairs, ownership risks, punctuation and separate digit probes", 14, phase, 0, rows))
    stress = [(state, text) for text in [FOCUS[0], FOCUS[1], FOCUS[4]] + C2.IDENTIFIERS[1:] for state in ("R554", "C003")]
    page("phases_14_a.png", "C003 | native14px phases0/.375 | full case signal, reduced gap", phase_sections[:2], invs, probes)
    page("phases_14_b.png", "C003 | native14px phases.5/.75 and secondary blur", phase_sections[2:] + [("Secondary only:14px phase(.375,.25), sigma.65", 14, (.375, .25), .65, stress)], invs, probes)
    ownership_matrices(invs)
    stacked_required(invs)
    sampled_case(invs)
    results["latin_controls"] = latin_controls(invs)
    chart(CANDIDATE, OUT / "complete_candidate_alphabet.png")
    results["sequences"] = {"pairs": C2.PAIRS, "mixed_all62": C2.ALL62, "repeats": C2.REPEATS,
                             "identifiers": C2.IDENTIFIERS, "focus": FOCUS, "required": C2.SPECIMEN,
                             "ownership_matrix": {"uppercase_targets": BASE[:26].upper(), "neighbors": BASE, "template": "bUb UbU", "combinations": 936}}
    results["pages"], results["render_receipts"] = PAGES, RECEIPTS
    results["boundary_ink_frames"] = sum(r["boundary_ink"] for r in RECEIPTS)
    summary = {k: results[k] for k in ("source_sha256", "candidate_sha256", "protocol_sha256", "invariants", "unchanged_base_native_comparisons", "geometry", "synthetic_digits", "boundary_ink_frames")}
    summary["rendered_frames"] = len(RECEIPTS)
    for field, before, after in (("letter_markers", "R554", "C003"), ("synthetic_digit_markers", "75", "55")):
        clear = [r for r in results[field] if r["sigma"] == 0]
        changes = [100 * (r[after]["coverage_px2"] / r[before]["coverage_px2"] - 1) for r in clear]
        summary[field + "_clear_summary"] = {"coverage_change_percent_range": [min(changes), max(changes)],
            "parent_peak_range": [min(r[before]["peak_coverage"] for r in clear), max(r[before]["peak_coverage"] for r in clear)],
            "candidate_peak_range": [min(r[after]["peak_coverage"] for r in clear), max(r[after]["peak_coverage"] for r in clear)]}
    (OUT / "metrics.json").write_text(json.dumps(results, indent=2) + "\n")
    (OUT / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    if sha(PARENT) != EXPECTED:
        raise ValueError("Parent changed during rendering")
    for path in OUT.glob("*.png"):
        with Image.open(path) as image:
            image.verify()
    print(json.dumps({"candidate_sha256": sha(CANDIDATE), "invariants": invariants, "unchanged_base_native": unchanged,
                      "rendered_frames": len(RECEIPTS), "boundary_ink_frames": results["boundary_ink_frames"], "pages": len(PAGES) + 1}))


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        print("C003: " + str(error).replace("\n", " "), file=sys.stderr)
        raise SystemExit(2)
