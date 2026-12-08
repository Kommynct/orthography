"""Single editable SVG source, fixed-scale vector rendering and declared layouts."""
from __future__ import annotations

import argparse
import copy
import hashlib
import json
import statistics
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from matplotlib.transforms import Affine2D

from vector_fixture import (BASE, FULL, Candidate, FontInventory, as_image,
                            rectangle, render_placed, render_text, sha,
                            svg_bounds, svg_outline, label_font_path)

ROOT = Path(__file__).resolve().parents[1]
NS = "http://www.w3.org/2000/svg"
ET.register_namespace("", NS)
SPECIMEN = ["quick nymph bugs vex fjord waltz", "QUICK NYMPH BUGS VEX FJORD WALTZ", "0123456789"]


def tag(name):
    return "{" + NS + "}" + name


def write_svg(tree, path):
    ET.indent(tree, space="  ")
    tree.write(path, encoding="utf-8", xml_declaration=True)


def convert_baseline():
    original = Candidate(ROOT / "baseline")
    root = ET.Element(tag("svg"), {"viewBox": "0 0 1200 700", "data-revision": "R545",
                                  "data-reference-body": "600", "data-line-pitch": "1120",
                                  "data-space-equal": "400", "data-space-natural": "400"})
    ET.SubElement(root, tag("title")).text = "R545 neutral inventory, editable filled paths"
    ET.SubElement(root, tag("desc")).text = "36 base definitions. Case bodies reference bases. Natural layout is provisional. See baseline notices."
    ET.SubElement(root, tag("metadata"), {"id": "provenance"}).text = json.dumps({
        "baseline_sha256": original.sha256, "case_svg_sha256": original.svg_sha256,
        "license": "SIL OFL 1.1; baseline/active retains copyright and source notices",
        "authoritative_geometry": "defs g[data-label] path; no editable JSON counterpart",
        "coordinates": "x right, y up; 1000 nominal units; fixed reference body 600",
        "natural_layout": "explicit x origin and width + 26-unit side bearings; no kerning; not final metrics"})
    defs = ET.SubElement(root, tag("defs"))
    for index, c in enumerate(BASE):
        b = original.bounds[c]
        attrs = {"id": f"B{index+1:02d}", "data-label": c,
                 "data-storage-key": original.mapping[c], "data-equal-advance": "400",
                 "data-natural-origin-x": repr(26 - b[0]),
                 "data-natural-advance": repr(b[2] - b[0] + 52)}
        group = ET.SubElement(defs, tag("g"), attrs)
        ET.SubElement(group, tag("path"), {"d": original.data["glyphs"][original.mapping[c]]["path"],
                                         "fill": "#000000", "fill-rule": "nonzero"})
        if c.isalpha():
            upper = ET.SubElement(defs, tag("g"), {"id": "C" + f"{index+1:02d}", "data-upper-label": c.upper()})
            ET.SubElement(upper, tag("use"), {"href": "#" + attrs["id"]})
            ET.SubElement(upper, tag("rect"), {k: repr(v) for k, v in original.bars[c.upper()].items()})
    for index, c in enumerate(FULL):
        row, col = divmod(index, 12)
        x, y = 24 + col * 98, 90 + row * 105
        ET.SubElement(root, tag("text"), {"x": str(x), "y": str(y - 65), "font-family": "sans-serif", "font-size": "14"}).text = c
        ident = ("B" + f"{BASE.index(c)+1:02d}") if c in BASE else ("C" + f"{BASE.index(c.lower())+1:02d}")
        ET.SubElement(root, tag("use"), {"href": "#" + ident, "transform": f"translate({x},{y}) scale(0.075,-0.075)"})
    tree = ET.ElementTree(root)
    write_svg(tree, ROOT / "baseline/R545.svg")
    write_svg(tree, ROOT / "active/inventory.svg")


class SVGInventory:
    def __init__(self, filename, mode="equal"):
        self.input_path = Path(filename)
        self.sha256 = sha(filename)
        self.tree = ET.parse(filename)
        self.root = self.tree.getroot()
        self.name = self.root.attrib["data-revision"]
        self.mode = mode
        self.upm = 1000
        self.pitch = float(self.root.attrib["data-line-pitch"])
        self.median26 = self.median36 = float(self.root.attrib["data-reference-body"])
        self.paths, self.bounds, self.control_bounds, self.advances = {}, {}, {}, {}
        self.path_hashes, self.mapping, self.bars, self.origins, self.groups = {}, {}, {}, {}, {}
        defs = self.root.find(tag("defs"))
        if defs is None or self.root.find(".//" + tag("style")) is not None:
            raise ValueError("Missing defs or unsupported CSS style")
        for g in defs.findall(tag("g")):
            if "data-label" not in g.attrib:
                continue
            c = g.attrib["data-label"]
            self.groups[c] = g
            if any(k != "id" and not k.startswith("data-") for k in g.attrib):
                raise ValueError("Unsupported base group rendering attribute")
            if len(g) != 1 or g[0].tag != tag("path"):
                raise ValueError("Each base requires one explicit filled path without hidden transforms")
            attrs = g[0].attrib
            if set(attrs) - {"d", "fill", "fill-rule"} or attrs.get("fill") != "#000000" or attrs.get("fill-rule") != "nonzero":
                raise ValueError("Unsupported path appearance; use explicit black nonzero filled outline")
            d = g.find(tag("path")).attrib["d"]
            self.mapping[c] = g.attrib["data-storage-key"]
            self.paths[c] = [svg_outline(d)]
            self.bounds[c] = svg_bounds(d)
            self.control_bounds[c] = svg_bounds(d, True)
            self.path_hashes[c] = hashlib.sha256(d.encode()).hexdigest()
            self.origins[c] = float(g.attrib["data-natural-origin-x"]) if mode == "natural" else 0
            self.advances[c] = float(g.attrib["data-natural-advance" if mode == "natural" else "data-equal-advance"])
        if set(self.paths) != set(BASE):
            raise ValueError("Expected all 36 unique neutral labels")
        for g in defs.findall(tag("g")):
            if "data-upper-label" not in g.attrib:
                continue
            c = g.attrib["data-upper-label"]
            lower = c.lower()
            if set(g.attrib) != {"id", "data-upper-label"} or [e.tag for e in g] != [tag("use"), tag("rect")]:
                raise ValueError("Unsupported uppercase definition")
            if set(g[0].attrib) != {"href"} or set(g[1].attrib) != {"x", "y", "width", "height"}:
                raise ValueError("Unsupported uppercase transform or appearance")
            expected = "#" + self.groups[lower].attrib["id"]
            if g.find(tag("use")).attrib["href"] != expected:
                raise ValueError("Uppercase body reference differs")
            bar = {k: float(v) for k, v in g.find(tag("rect")).attrib.items()}
            self.bars[c] = bar
            self.paths[c] = self.paths[lower] + [rectangle(**bar)]
            b = self.bounds[lower]
            self.bounds[c] = (min(b[0], bar["x"]), b[1], max(b[2], bar["x"]+bar["width"]), max(b[3], bar["y"]+bar["height"]))
            self.advances[c] = self.advances[lower]
            self.origins[c] = self.origins[lower]
        self.paths[" "] = []
        self.advances[" "] = float(self.root.attrib["data-space-" + mode])
        self.origins[" "] = 0

    def shape(self, text):
        x, placed = 0, []
        for c in text:
            if c not in self.paths:
                raise ValueError("Out-of-scope character " + repr(c))
            placed.append((self.paths[c], x + self.origins[c], 0))
            x += self.advances[c]
        return placed, x


def label(draw, xy, text, size=16, fill="#18212c"):
    draw.text(xy, text, font=ImageFont.truetype(label_font_path(), size), fill=fill)


def paste_line(canvas, inv, text, x, baseline, body=18, phase=(.375, .25), sigma=0):
    width = int(np.ceil(inv.shape(text)[1] * body / inv.median36 + 20))
    cov, info = render_text(inv, text, body, phase=phase, sigma=sigma, width=width,
                            height=int(body * 2.5 + 18), origin=phase[0]+3,
                            baseline=body * 1.8 + phase[1])
    tile = as_image(cov).convert("RGB")
    canvas.paste(tile, (int(x), int(baseline-info["baseline_from_top_px"])))
    return info


def chart(filename, output):
    eq, natural = SVGInventory(filename), SVGInventory(filename, "natural")
    canvas = Image.new("RGB", (1280, 1080), "white")
    d = ImageDraw.Draw(canvas)
    label(d, (24, 16), f"{eq.name} | current manual geometry", 28)
    label(d, (24, 55), "Neutral labels. Mapping unchanged. Human reading advantage remains unmeasured.", 16)
    for idx, c in enumerate(BASE):
        row, col = divmod(idx, 12)
        x, y = 28 + 104 * col, 93 + 103 * row
        paste_line(canvas, eq, c, x+8, y+79, body=43)
        label(d, (x+20, y), c, 17)
    label(d, (24, 410), "Equal advance control | 18 px per frozen 600-unit body", 18)
    label(d, (665, 410), "Natural widths | same geometry and physical scale", 18)
    for row, text in enumerate(SPECIMEN):
        paste_line(canvas, eq, text, 24, 467+40*row)
        paste_line(canvas, natural, text, 665, 467+40*row)
    case_caption = "provisional width-following overline" if eq.root.attrib.get("data-case-policy") else "frozen overline control"
    label(d, (24, 586), "Case examples | " + case_caption, 18)
    paste_line(canvas, natural, "aAaA hHqQ iIlL mM0 sS8 WWW xxx", 24, 640, body=20)
    label(d, (24, 671), "Balanced neighbor probes | natural | 18 px", 18)
    probes = ["m0m0 0505 n7n7 hqhq s8s8 hoho wxwx", "ilil zizi l0l0 4545 pqpq meme ssssssss", "3g5g8g gggg 3333 5555 8888 1111"]
    for row, text in enumerate(probes):
        paste_line(canvas, natural, text, 24, 728+37*row, body=18)
    label(d, (665, 671), "Strong Latin controls | 18 px median base36", 18)
    for row, (name, file) in enumerate([("Nimbus Sans Narrow", "NimbusSansNarrow-Regular.otf"), ("Roboto Condensed", "RobotoCondensed.ttf"), ("Source Serif 4, opsz 20", "SourceSerif4.ttf")]):
        inv = FontInventory(name, ROOT / "inputs/fonts" / file)
        label(d, (665, 708+82*row), name, 15)
        paste_line(canvas, inv, SPECIMEN[0], 665, 758+82*row, body=18)
    label(d, (24, 860), "Native 14 px sampling | natural | clear then Gaussian sigma 0.65 px", 17)
    paste_line(canvas, natural, "ss8s hsos ssssssss 0m050 n7hqpq", 24, 913, body=14)
    paste_line(canvas, natural, "ss8s hsos ssssssss 0m050 n7hqpq", 24, 955, body=14, sigma=.65)
    label(d, (24, 1021), "PNG can be resized by chat. Pixel sizes describe saved raster, not calibrated viewing angle.", 15)
    label(d, (24, 1047), "Natural bearings: explicit 26-unit sides; space 400 units; no kerning. Provisional layout only.", 15)
    canvas.save(output)


def equivalence():
    old = Candidate(ROOT / "baseline")
    new = SVGInventory(ROOT / "baseline/R545.svg")
    rows = []
    for body in (10, 14, 18, 24, 48):
        for phase in ((0, 0), (.375, .25), (.5, .5), (.75, .75)):
            for text in list(FULL) + SPECIMEN + [BASE, "m0m0 ssssssss hHqQ iIlL"]:
                a, _ = render_text(old, text, body, phase=phase)
                b, _ = render_text(new, text, body, phase=phase)
                if not np.array_equal(a, b):
                    raise ValueError("SVG import raster mismatch " + repr((body, phase, text)))
                rows.append(hashlib.sha256(a.tobytes()).hexdigest())
    out = {"source_geometry_sha256": old.sha256, "source_case_svg_sha256": old.svg_sha256,
           "editable_svg_sha256": new.sha256, "base_paths_equal": old.path_hashes == new.path_hashes,
           "mapping_equal": old.mapping == new.mapping, "case_rectangles_equal": old.bars == new.bars,
           "true_bounds_equal": old.bounds == new.bounds, "native_rasters_exactly_equal": len(rows),
           "native_conditions": "5 sizes x 4 phases x (62 identities + 5 strings)",
           "raster_receipt_sha256": hashlib.sha256("".join(rows).encode()).hexdigest()}
    (ROOT / "records/baseline_equivalence.json").write_text(json.dumps(out, indent=2) + "\n")
    print(json.dumps(out))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("operation", choices=["convert", "verify", "chart"])
    parser.add_argument("--svg", type=Path, default=ROOT / "active/inventory.svg")
    parser.add_argument("--output", type=Path, default=ROOT / "figures/current_alphabet.png")
    a = parser.parse_args()
    if a.operation == "convert": convert_baseline()
    elif a.operation == "verify": equivalence()
    else: chart(a.svg, a.output)


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        print("svg-inventory: " + str(error).replace("\n", " "), file=sys.stderr)
        raise SystemExit(2)
