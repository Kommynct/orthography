"""Reproduce the isolated g control-point edit and its fixed-scale evidence."""
from __future__ import annotations

import hashlib
import json
import random
import re
import sys
from pathlib import Path

import numpy as np
from fontTools.pens.areaPen import AreaPen
from fontTools.pens.recordingPen import RecordingPen
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.svgLib.path import parse_path
from matplotlib.path import Path as MPath
from PIL import Image, ImageDraw
from scipy.ndimage import binary_fill_holes, label as components

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
from svg_inventory import (BASE, SVGInventory, as_image, chart, label,
                           paste_line, render_text, svg_bounds, tag, write_svg)

OUT = ROOT / "trials/T003"
TRIAL = ROOT / "trials/T003_g_counter.svg"
BASELINE = ROOT / "baseline/R545.svg"
PHASES = [(0, 0), (.375, .25), (.5, .5), (.75, .75)]


def moved(point):
    x, y = point
    u = min(1.0, max(0.0, (x - 150) / 100))
    return x + 36 * u * u * (3 - 2 * u), y


def build():
    old = SVGInventory(BASELINE)
    group = old.groups["g"]
    path = group.find(tag("path"))
    recording, output = RecordingPen(), SVGPathPen(None, ntos=lambda x: format(x, ".12g"))
    parse_path(path.attrib["d"], recording)
    for operation, points in recording.value:
        getattr(output, operation)(*(moved(p) for p in points))
    path.set("d", output.getCommands())
    bounds = svg_bounds(path.attrib["d"])
    group.set("data-natural-origin-x", str(26 - bounds[0]))
    group.set("data-natural-advance", str(bounds[2] - bounds[0] + 52))
    old.root.set("data-revision", "T003 g counter width trial")
    old.root.find(tag("title")).text = "T003 isolated g width experiment; unaccepted candidate"
    write_svg(old.tree, TRIAL)


def contour_areas(d):
    values = []
    for contour in re.split(r"(?=M)", d):
        if not contour.strip():
            continue
        pen = AreaPen()
        parse_path(contour, pen)
        values.append(pen.value)
    return {"signed_contour_areas": values, "filled_area": abs(sum(values)),
            "counter_area": min(abs(v) for v in values)}


def segments(path):
    current = first = None
    for values, code in path.iter_segments(curves=True, simplify=False):
        points = np.asarray(values).reshape(-1, 2)
        if code == MPath.MOVETO:
            current = first = points[0]
        elif code == MPath.CLOSEPOLY:
            if not np.array_equal(current, first):
                yield np.asarray([current, first])
            current = first
        else:
            yield np.vstack([current, points])
            current = points[-1]


def powers(points):
    if len(points) == 2:
        return np.asarray([points[1] - points[0], points[0]])
    if len(points) == 3:
        return np.asarray([points[0] - 2 * points[1] + points[2],
                           2 * (points[1] - points[0]), points[0]])
    return np.asarray([-points[0] + 3 * points[1] - 3 * points[2] + points[3],
                       3 * (points[0] - 2 * points[1] + points[2]),
                       3 * (points[1] - points[0]), points[0]])


def cross_sections(inv):
    rows = []
    for y in (60, 90, 120, 180, 240, 300, 360, 420, 450):
        cuts = []
        for curve in segments(inv.paths["g"][0]):
            coeff = powers(curve)
            vertical = coeff[:, 1].copy()
            vertical[-1] -= y
            for root in np.roots(vertical):
                if abs(root.imag) < 1e-9 and 0 <= root.real < 1:
                    cuts.append(float(np.polyval(coeff[:, 0], root.real)))
        cuts = sorted(cuts)
        row = {"y": y, "x_intersections": cuts}
        if len(cuts) == 4:
            row.update(left_wall=cuts[1]-cuts[0], counter=cuts[2]-cuts[1], right_wall=cuts[3]-cuts[2])
        rows.append(row)
    return rows


def metrics(before, after):
    rows = []
    natural_before, natural_after = SVGInventory(BASELINE, "natural"), SVGInventory(TRIAL, "natural")
    for body, sigma in [(18, 0), (24, 0), (14, 0), (14, .65), (10, 0)]:
        for phase in PHASES:
            for name, inv in [("R545", before), ("T003", after)]:
                coverage, info = render_text(inv, "g", body, phase=phase, sigma=sigma, width=60)
                topology = []
                for threshold in (.25, .5, .75):
                    foreground = coverage >= threshold
                    filled = binary_fill_holes(foreground)
                    holes = filled & ~foreground
                    topology.append({"threshold": threshold,
                                     "holes": int(components(holes)[1]),
                                     "hole_pixel_count": int(holes.sum()),
                                     "foreground_components": int(components(foreground, np.ones((3,3)))[1])})
                rows.append({"revision": name, "body": body, "phase": phase, "sigma": sigma,
                             "coverage_sha256": hashlib.sha256(coverage.tobytes()).hexdigest(),
                             "coverage_mass": float(coverage.sum()), "topology": topology})
    changed = [c for c in BASE if before.path_hashes[c] != after.path_hashes[c]]
    if changed != ["g"] or before.mapping != after.mapping or before.bars != after.bars:
        raise ValueError("Trial changed something outside the preregistered g path/layout")
    result = {"source_svg_sha256": before.sha256, "trial_svg_sha256": after.sha256,
              "changed_base_labels": changed, "mapping_equal": True, "case_rectangles_equal": True,
              "before_bounds": before.bounds["g"], "after_bounds": after.bounds["g"],
              "before_area": contour_areas(before.groups["g"].find(tag("path")).attrib["d"]),
              "after_area": contour_areas(after.groups["g"].find(tag("path")).attrib["d"]),
              "before_cross_sections": cross_sections(before), "after_cross_sections": cross_sections(after),
              "before_natural_advance": natural_before.advances["g"],
              "after_natural_advance": natural_after.advances["g"],
              "balanced36_mean_natural_advance_before": float(np.mean([natural_before.advances[c] for c in BASE])),
              "balanced36_mean_natural_advance_after": float(np.mean([natural_after.advances[c] for c in BASE])),
              "equal_advance_retained": 400, "right_overhang_equal": after.bounds["g"][2]-400,
              "next_g_clearance_equal": 400+after.bounds["g"][0]-after.bounds["g"][2],
              "next_g_clearance_natural": 52, "fixed_reference_body": 600,
              "areas": "Exact polynomial Bezier area formula in fontTools AreaPen, float arithmetic",
              "cross_sections": "Polynomial roots at declared y; coordinates are geometry, not visibility thresholds",
              "native_conditions": rows}
    (OUT / "measurements.json").write_text(json.dumps(result, indent=2) + "\n")
    return result


def comparison():
    canvas = Image.new("RGB", (1280, 1240), "white")
    draw = ImageDraw.Draw(canvas)
    label(draw, (24, 15), "T003 | g natural-width trial | R545 above, candidate below", 23)
    label(draw, (24, 50), "+36 right-side units. Fixed 600-unit body scale. Case bar unchanged. Unaccepted candidate.", 16)
    for col, mode in enumerate(("equal", "natural")):
        x = 24 + col * 630
        label(draw, (x, 86), mode + " | advances 400 / natural candidate 436", 17)
        old, new = SVGInventory(BASELINE, mode), SVGInventory(TRIAL, mode)
        for r, body in enumerate((24, 18)):
            y = 180 + r * 180
            label(draw, (x, y-65), f"Clear {body}px | gggg bkgwx 3g5g8g GgGg", 15)
            paste_line(canvas, old, "gggg bkgwx 3g5g8g GgGg", x, y+5, body=body)
            paste_line(canvas, new, "gggg bkgwx 3g5g8g GgGg", x, y+65, body=body)
        label(draw, (x, 495), "14px | four native raster phases | before / after", 16)
        for r, phase in enumerate(PHASES):
            y = 550 + r * 75
            label(draw, (x, y-25), str(phase), 13)
            paste_line(canvas, old, "gggg gbg gkg gwg gxg g3g g5g g8g", x+100, y, body=14, phase=phase)
            paste_line(canvas, new, "gggg gbg gkg gwg gxg g3g g5g g8g", x+100, y+28, body=14, phase=phase)
        label(draw, (x, 855), "Secondary: 14px sigma .65 | unchanged contrast", 16)
        paste_line(canvas, old, "gggg bkgwx 3g5g8g GgGg", x, 910, body=14, sigma=.65)
        paste_line(canvas, new, "gggg bkgwx 3g5g8g GgGg", x, 950, body=14, sigma=.65)
    label(draw, (24, 1008), "14px native g, enlarged nearest-neighbor 6x | phase(.375,.25) | clear, then sigma.65", 17)
    for i, inv in enumerate((SVGInventory(BASELINE), SVGInventory(TRIAL))):
        for j, sigma in enumerate((0, .65)):
            cov, _ = render_text(inv, "g", 14, phase=(.375,.25), sigma=sigma, width=30, height=36, baseline=22, origin=4)
            tile = as_image(cov).resize((180,216), Image.Resampling.NEAREST)
            canvas.paste(tile, (30+i*200+j*440, 1038))
    canvas.save(OUT / "comparison.png")


def rival_sheets():
    for mode in ("equal", "natural"):
        for body in (18, 24):
            old, new = SVGInventory(BASELINE, mode), SVGInventory(TRIAL, mode)
            canvas = Image.new("RGB", (1280, 840), "white")
            draw = ImageDraw.Draw(canvas)
            label(draw, (24, 14), f"T003 | all 36 g-rival-g strings | {mode} | {body}px | R545 then trial", 23)
            for i, c in enumerate(BASE):
                row, col = divmod(i, 6)
                x, y = 24+col*210, 88+row*120
                label(draw, (x, y-20), "g"+c+"g", 15)
                paste_line(canvas, old, "g"+c+"g", x+45, y+25, body=body)
                paste_line(canvas, new, "g"+c+"g", x+45, y+69, body=body)
            canvas.save(OUT / f"rivals_{mode}_{body}.png")


def primary_phases():
    canvas = Image.new("RGB", (1280, 1210), "white")
    draw = ImageDraw.Draw(canvas)
    label(draw, (24, 15), "T003 | primary 18/24px phases | R545 then candidate", 23)
    for col, mode in enumerate(("equal", "natural")):
        x = 24 + col*630
        label(draw, (x, 58), mode + " | gggg gbg gwg GgGg", 17)
        old, new = SVGInventory(BASELINE, mode), SVGInventory(TRIAL, mode)
        for i, (body, phase) in enumerate((b,p) for b in (18,24) for p in PHASES):
            y = 110+i*132
            label(draw, (x, y), f"{body}px phase{phase}", 14)
            paste_line(canvas, old, "gggg gbg gwg GgGg", x, y+62, body=body, phase=phase)
            paste_line(canvas, new, "gggg gbg gwg GgGg", x, y+112, body=body, phase=phase)
    canvas.save(OUT / "primary_phases.png")


def variable_sequences():
    rng = random.Random(545)
    chars = []
    for _ in range(3):
        round_ = list(BASE)
        rng.shuffle(round_)
        chars.extend(round_)
    chunks, cursor = [], 0
    while cursor < len(chars):
        length = [3,5,7,11][len(chunks)%4]
        chunks.append("".join(chars[cursor:cursor+length]))
        cursor += length
    lines = [" ".join(chunks[i:i+4]) for i in range(0, len(chunks), 4)]
    canvas = Image.new("RGB", (1280, 1030), "white")
    draw = ImageDraw.Draw(canvas)
    label(draw, (24, 15), "T003 | balanced variable-length mixed sequences | 18px", 23)
    for j, mode in enumerate(("equal", "natural")):
        label(draw, (24+j*630, 58), mode+" | each line R545 then candidate", 17)
        for i, line in enumerate(lines):
            y = 130+i*150
            paste_line(canvas, SVGInventory(BASELINE,mode),line,24+j*630,y,body=18)
            paste_line(canvas, SVGInventory(TRIAL,mode),line,24+j*630,y+50,body=18)
    canvas.save(OUT / "variable_sequences.png")
    (OUT / "sequences.json").write_text(json.dumps({"seed":545,"each_base_count":3,"chunks":chunks,"rendered_lines":lines},indent=2)+"\n")


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    build()
    data = metrics(SVGInventory(BASELINE), SVGInventory(TRIAL))
    comparison()
    rival_sheets()
    primary_phases()
    variable_sequences()
    chart(TRIAL, OUT / "complete_alphabet.png")
    print(json.dumps({"candidate": str(TRIAL.relative_to(ROOT)), "sha256": data["trial_svg_sha256"],
                      "changed": data["changed_base_labels"], "conditions": len(data["native_conditions"])}))


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        print("T003: " + str(error).replace("\n", " "), file=sys.stderr)
        raise SystemExit(2)
