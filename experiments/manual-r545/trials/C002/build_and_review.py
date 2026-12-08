"""One-parameter capitalization trial; SVG is the sole candidate geometry."""
from __future__ import annotations

import copy
import hashlib
import json
import math
import random
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

import numpy as np
from matplotlib.transforms import Affine2D
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "tools"))
from svg_inventory import SVGInventory, SPECIMEN, chart, tag, write_svg
from vector_fixture import BASE, FULL, FontInventory, as_image, label_font_path, rectangle, render_text, sha
from PIL import ImageFont

PARENT = ROOT / "accepted/R550.svg"
EXPECTED = "c6e6e2e6ddecb9ab64bb234f07aa49cc804e65e01a6f1f545275db4febabb831"
CANDIDATE = OUT / "C002_overline80.svg"
PHASES = [(0, 0), (.375, .25), (.5, .5), (.75, .75)]
CONDITIONS = [(18, (.375, .25), 0), (24, (.375, .25), 0)] + [(14, p, 0) for p in PHASES] + [(14, (.375, .25), .65)]
FONTS = {s: ImageFont.truetype(label_font_path(), s) for s in (11, 13, 17, 22)}
IDENTIFIERS = ["aB7dE F2gH3i jkL9 mNoP6qR", "IO0l iI1l Aa. aA, a'A", "a-A a_A (aA) [Aa]"]
PAIRS = [" ".join(c + c.upper() for c in BASE[:26][i:i+9]) for i in range(0, 26, 9)]
REPEATS = [" ".join(c*3 for c in BASE[:26].upper()[i:i+7]) for i in range(0, 26, 7)]
letters = list(FULL)
random.Random(550002).shuffle(letters)
ALL62 = ["".join(letters[i:i+21]) for i in range(0, 62, 21)]


class Fixture(SVGInventory):
    def __init__(self, source, mode, punctuation):
        super().__init__(source, mode)
        factor = 600 / punctuation.median26
        for c in ".,'-_()[]":
            name = punctuation.cmap[ord(c)]
            self.paths[c] = [p.transformed(Affine2D().scale(factor)) for p in punctuation.get_paths(name)]
            self.advances[c] = punctuation.font["hmtx"][name][0] * factor
            self.origins[c] = 0


def digit_fixture(inv, thickness):
    out = copy.copy(inv)
    out.paths = dict(inv.paths)
    out.bounds = dict(inv.bounds)
    out.bars = {}
    for c in "0123456789":
        b = inv.bounds[c]
        bar = dict(x=b[0]+7.32631578947368, y=b[3]+75, width=b[2]-b[0]-14.65263157894736, height=thickness)
        out.bars[c] = bar
        out.paths[c] = inv.paths[c] + [rectangle(**bar)]
        out.bounds[c] = (b[0], b[1], b[2], bar["y"]+thickness)
    return out


def native(inv, text, body, phase=(.375, .25), sigma=0, width=566):
    return render_text(inv, text, body_px=body, phase=phase, sigma=sigma,
                       width=width, height=math.ceil(body*1.75+11),
                       baseline=body*1.55+4+phase[1], origin=6+phase[0])


def marker_measure(marked, plain, symbol, body, phase, sigma):
    upper, _ = native(marked, symbol, body, phase, sigma, width=40)
    lower, _ = native(plain, symbol.lower(), body, phase, sigma, width=40)
    added = np.maximum(upper-lower, 0)
    return {"coverage_px2": float(added.sum()), "peak_coverage": float(added.max()),
            "coverage_sha256": hashlib.sha256(added.tobytes()).hexdigest(),
            "boundary_ink": bool(np.any(upper[0]) or np.any(upper[-1]) or np.any(upper[:, 0]) or np.any(upper[:, -1]))}


def envelope(inv, characters):
    lo = min(inv.bounds[c][1] for c in characters)
    hi = max(inv.bounds[c][3] for c in characters)
    return {"y_min_units": lo, "y_max_units": hi, "height_units": hi-lo}


def text_geometry(inv, text):
    placed, advance = inv.shape(text)
    boxes = []
    for paths, x, y in placed:
        for path in paths:
            b = path.get_extents()
            boxes.append((b.xmin+x, b.ymin+y, b.xmax+x, b.ymax+y))
    result = [min(b[0] for b in boxes), min(b[1] for b in boxes), max(b[2] for b in boxes), max(b[3] for b in boxes)]
    return {"advance_units": advance, "ink_bounds_units": result, "ink_height_units": result[3]-result[1]}


def add_summaries(results, probes):
    results["synthetic_digit_geometry"] = {
        str(h): {"bars": inv.bars, "digit10_envelope": envelope(inv, "0123456789"),
                 "marker_area_by_label": {c:r["width"]*r["height"] for c,r in inv.bars.items()}}
        for h,inv in probes["natural"].items()}
    summaries = {}
    for kind, states in (("letter_markers", ("R545", "R550", "C002")), ("synthetic_digit_markers", ("100", "80"))):
        groups = {}
        for row in results[kind]:
            if row["body"] == 14 and row["sigma"] == 0:
                groups.setdefault((row["layout"],row["label"]),[]).append(row)
        summaries[kind] = [{"layout":mode,"label":c,
            **{state:{"coverage_min_px2":min(r[state]["coverage_px2"] for r in rows),
                      "coverage_max_px2":max(r[state]["coverage_px2"] for r in rows),
                      "peak_min":min(r[state]["peak_coverage"] for r in rows),
                      "peak_max":max(r[state]["peak_coverage"] for r in rows)} for state in states}}
            for (mode,c),rows in groups.items()]
    results["four_phase_ranges_14px_clear"] = summaries


def make_page(filename, title, sections, invs, probes):
    width = 1320
    total = 82 + sum(28 + len(rows)*math.ceil(body*1.75+11) for _, body, _, _, rows in sections)
    canvas = Image.new("L", (width, total+20), 255)
    draw = ImageDraw.Draw(canvas)
    draw.text((15, 8), title, font=FONTS[22], fill=0)
    draw.text((15, 36), "Actual vector coverage. Same scale, origin and baseline per comparison. Rows: R545 / R550 / C002 as labeled.", font=FONTS[13], fill=0)
    draw.text((15, 58), "Equal400 control", font=FONTS[17], fill=0)
    draw.text((675, 58), "Declared natural layout", font=FONTS[17], fill=0)
    y = 82
    receipts = []
    for heading, body, phase, sigma, rows in sections:
        draw.text((15, y+4), heading, font=FONTS[13], fill=0)
        y += 28
        rowheight = math.ceil(body*1.75+11)
        for state, text in rows:
            for col, mode in enumerate(("equal", "natural")):
                inv = probes[mode][int(state[-3:])] if state.startswith("D") else invs[mode][state]
                label = {"R545":"R545", "R550":"100", "C002":"80", "D100":"D100", "D080":"D80"}[state]
                draw.text((15+660*col, y+13), label, font=FONTS[11], fill=0)
                coverage, meta = native(inv, text, body, phase, sigma)
                canvas.paste(as_image(coverage), (64+660*col, y))
                edge = bool(np.any(coverage[0]) or np.any(coverage[-1]) or np.any(coverage[:, 0]) or np.any(coverage[:, -1]))
                receipts.append({"state": state, "layout": mode, "text": text, "body": body, "phase":phase, "sigma":sigma, "boundary_ink":edge})
            y += rowheight
    canvas.save(OUT / filename, optimize=True, compress_level=9)
    return {"file": filename, "bytes": (OUT / filename).stat().st_size, "rows":receipts}


def main():
    if sha(PARENT) != EXPECTED:
        sys.exit("C002 parent hash differs")
    tree = ET.parse(PARENT)
    root = tree.getroot()
    rects = root.findall("./"+tag("defs")+"/"+tag("g")+"/"+tag("rect"))
    if len(rects) != 26 or any(float(r.attrib["height"]) != 100 for r in rects):
        sys.exit("C002 requires 26 parent rectangles of height100")
    for r in rects:
        r.set("height", "80.0")
    root.set("data-revision", "C002 trial h80")
    root.find(tag("title")).text = "C002 trial: R550 bases, 80-unit case overlines"
    write_svg(tree, CANDIDATE)
    noto = ROOT / "inputs/fonts/NotoSans-Regular.ttf"
    if not noto.exists():
        noto = ROOT / "case/inputs/fonts/NotoSans-Regular.ttf"
    if sha(noto) != "89c3c497f618fdaa0b2d1e98fef93582f28c71debd2c4a8cdf41f190ced2909d":
        sys.exit("C002 punctuation input hash differs")
    punctuation = FontInventory("Noto fixture", noto)
    invs, probes = {}, {}
    for mode in ("equal", "natural"):
        invs[mode] = {name:Fixture(path, mode, punctuation) for name,path in (("R545",ROOT/"baseline/R545.svg"),("R550",PARENT),("C002",CANDIDATE))}
        probes[mode] = {h:digit_fixture(invs[mode]["R550"],h) for h in (100,80)}
    parent, trial = invs["natural"]["R550"], invs["natural"]["C002"]
    invariants = {"base_paths_identical":parent.path_hashes==trial.path_hashes,
                  "mapping_identical":parent.mapping==trial.mapping,
                  "advances_identical":parent.advances==trial.advances,
                  "origins_identical":parent.origins==trial.origins,
                  "pitch_identical":parent.pitch==trial.pitch,
                  "bar_xy_width_identical":all(all(parent.bars[c][k]==trial.bars[c][k] for k in ("x","y","width")) for c in parent.bars)}
    if not all(invariants.values()):
        sys.exit("C002 invariant failed")
    results = {"protocol_sha256":sha(OUT/"PROTOCOL.md"), "parent_sha256":sha(PARENT), "candidate_sha256":sha(CANDIDATE),
               "R545_sha256":sha(ROOT/"baseline/R545.svg"), "invariants":invariants,
               "reference_body_units":600, "conditions":CONDITIONS, "letter_markers":[], "synthetic_digit_markers":[], "geometry":{},
               "synthetic_digit_definition":"Geometry only: unchanged R550 digit bases plus xMin+7.32631578947368, width=inkWidth-14.65263157894736, y=yMax+75, height100/80. No digit case semantics or SVG additions."}
    for state, inv in invs["natural"].items():
        results["geometry"][state] = {"base36":envelope(inv,BASE), "full62":envelope(inv,FULL),
          "mean_marker_area_units2":float(np.mean([r["width"]*r["height"] for r in inv.bars.values()])), "marker_area_by_upper":{c:r["width"]*r["height"] for c,r in inv.bars.items()},
          "nominal_pitch_units":inv.pitch, "required_specimen":{text:text_geometry(inv,text) for text in SPECIMEN}}
        specs = [text_geometry(inv,t)["ink_bounds_units"] for t in SPECIMEN]
        low = min(b[1]-i*inv.pitch for i,b in enumerate(specs))
        high = max(b[3]-i*inv.pitch for i,b in enumerate(specs))
        results["geometry"][state]["required_three_line_block"] = {"nominal_height_units":3*inv.pitch, "ink_bounds_y_units":[low,high], "ink_height_units":high-low}
    for mode in ("equal", "natural"):
        for body, phase, sigma in CONDITIONS:
            for c in BASE[:26].upper():
                record = {"label":c,"layout":mode,"body":body,"phase":phase,"sigma":sigma}
                for state,inv in invs[mode].items():
                    record[state] = marker_measure(inv,inv,c,body,phase,sigma)
                results["letter_markers"].append(record)
            for c in "0123456789":
                record = {"label":c,"layout":mode,"body":body,"phase":phase,"sigma":sigma}
                for h in (100,80):
                    record[str(h)] = marker_measure(probes[mode][h],invs[mode]["R550"],c,body,phase,sigma)
                results["synthetic_digit_markers"].append(record)
    sections=[]
    for body in (18,24):
        rows=[]
        for text in PAIRS:
            rows.extend((state,text) for state in ("R545","R550","C002"))
        for text in ALL62 + (REPEATS if body==18 else ["III TTT GGG UUU XXX ZZZ"]) + SPECIMEN + IDENTIFIERS:
            rows.extend((state,text) for state in ("R550","C002"))
        rows.extend((state,"0123456789") for state in ("D100","D080"))
        sections.append((f"{body}px: all26 lower/upper pairs; all62 mixed; repeats; required specimen; identifiers; D100/D80 synthetic digit marks",body,(.375,.25),0,rows))
    primary_sections = sections
    sections=[]
    for phase in PHASES:
        rows=[(state,text) for text in PAIRS for state in ("R550","C002")]
        rows.extend((state,"0123456789") for state in ("D100","D080"))
        sections.append((f"14px phase{phase}; all26 lower/upper pairs; separate synthetic digit probes",14,phase,0,rows))
    stress=[(state,text) for text in ["IIII TTTT GGGG aB7dE iI1l",IDENTIFIERS[1],IDENTIFIERS[2]] for state in ("R550","C002")]
    sections.append(("Secondary only:14px phase(.375,.25), sigma.65; reduced signal is a cost",14,(.375,.25),.65,stress))
    receipts=[make_page("primary.png","C002 | 18px +14px phases0/.375 | thickness100 versus80",[primary_sections[0]]+sections[:2],invs,probes),
              make_page("phases.png","C002 | 24px +14px phases.5/.75 +stress | thickness100 versus80",[primary_sections[1]]+sections[2:],invs,probes)]
    results["render_receipts"] = receipts
    results["boundary_ink_rows"] = sum(r["boundary_ink"] for p in receipts for r in p["rows"])
    results["sequences"] = {"pairs":PAIRS,"all62":ALL62,"repeats":REPEATS,"identifiers":IDENTIFIERS,"required":SPECIMEN}
    add_summaries(results, probes)
    (OUT/"metrics.json").write_text(json.dumps(results,indent=2)+"\n")
    chart(CANDIDATE,OUT/"complete_candidate_alphabet.png")
    if sha(PARENT)!=EXPECTED:
        sys.exit("C002 parent changed during render")
    print(json.dumps({"candidate_sha256":sha(CANDIDATE),"invariants":invariants,"boundary_ink_rows":results["boundary_ink_rows"],"figures":[{"file":p["file"],"bytes":p["bytes"]} for p in receipts]}))


if __name__ == "__main__":
    main()
