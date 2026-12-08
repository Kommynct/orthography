from __future__ import annotations

import argparse
import copy
import hashlib
import importlib.metadata
import json
import math
from pathlib import Path
import statistics
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from matplotlib.path import Path as MPath
from matplotlib.transforms import Affine2D
from svgpathtools import parse_path


MODES = ("frozen_overline", "common_overline", "short_overline", "dot", "attached_overline", "vertical_scale")
ALL_MODES = MODES + ("width_following",)
SEQUENCES = (
    "aAaA hHqQ iIlL mM0 sS8",
    "AAAA MMMM SSSS iIiI lLlL",
    "aB7dE F2gH3i jkL9 mNoP6qR",
    "nN7nN7 hHqQhHqQ sS8sS8",
    "IO0l iI1l Aa. aA, a'A a-A a_A (aA) [Aa]",
    "QUICK NYMPH BUGS VEX FJORD WALTZ",
)
SPECIMEN = ("quick nymph bugs vex fjord waltz", "QUICK NYMPH BUGS VEX FJORD WALTZ", "0123456789")


def union_bounds(paths):
    boxes = [p.get_extents() for p in paths]
    return (min(b.xmin for b in boxes), min(b.ymin for b in boxes), max(b.xmax for b in boxes), max(b.ymax for b in boxes))


def highest_boundary(d):
    points = [seg.point(float(t)) for seg in parse_path(d) for t in np.linspace(0, 1, 257)]
    ymax = max(p.imag for p in points)
    candidates = [p for p in points if abs(p.imag - ymax) < 1e-6]
    return min(candidates, key=lambda p: p.real)


class CaseInventory:
    def __init__(self, baseline, mode, spacing, vf, punctuation):
        self.name = mode
        self.mode, self.spacing = mode, spacing
        self.paths = dict(baseline.paths)
        self.bounds = dict(baseline.bounds)
        self.advances = dict(baseline.advances)
        self.median26 = baseline.median26
        self.median36 = baseline.median36
        self.pitch, self.upm = baseline.pitch, baseline.upm
        self.markers = {}
        self.shifts = {}
        for c in vf.BASE:
            b = baseline.bounds[c]
            if spacing == "natural" and hasattr(baseline, "groups"):
                self.shifts[c] = float(baseline.groups[c].attrib["data-natural-origin-x"])
                self.advances[c] = float(baseline.groups[c].attrib["data-natural-advance"])
            else:
                self.shifts[c] = 26 - b[0] if spacing == "natural" else 0
                self.advances[c] = b[2] - b[0] + 52 if spacing == "natural" else baseline.advances[c]
            if not c.isalpha():
                continue
            upper = c.upper()
            xcenter = (b[0] + b[2]) / 2
            bar = dict(baseline.bars[upper])
            markers = []
            paths = baseline.paths[c]
            if mode == "frozen_overline":
                markers = [vf.rectangle(**bar)]
            elif mode == "width_following":
                bar["x"] = b[0] + 7.32631578947368
                bar["width"] = b[2] - b[0] - 14.65263157894736
                if bar["width"] <= 0:
                    raise ValueError("base too narrow for declared overline inset")
                markers = [vf.rectangle(**bar)]
            elif mode == "common_overline":
                bar["y"] = 788
                markers = [vf.rectangle(**bar)]
            elif mode == "short_overline":
                markers = [vf.rectangle(xcenter - 80, b[3] + 75, 160, 80)]
            elif mode == "dot":
                markers = [MPath.unit_circle().transformed(Affine2D().scale(55).translate(xcenter, b[3] + 130))]
            elif mode == "attached_overline":
                if hasattr(baseline, "groups"):
                    d = baseline.groups[c].find("{http://www.w3.org/2000/svg}path").attrib["d"]
                else:
                    d = baseline.data["glyphs"][baseline.mapping[c]]["path"]
                anchor = highest_boundary(d)
                markers = [vf.rectangle(**bar), vf.rectangle(anchor.real - 30, anchor.imag - 30, 60, bar["y"] - anchor.imag + 30)]
            elif mode == "vertical_scale":
                paths = [p.transformed(Affine2D().scale(1, 1.15)) for p in paths]
            else:
                raise ValueError("unknown mechanism")
            self.paths[upper] = paths + markers
            self.bounds[upper] = union_bounds(self.paths[upper])
            self.advances[upper] = self.advances[c]
            self.shifts[upper] = self.shifts[c]
            self.markers[upper] = markers
        self.shifts[" "] = 0
        for c in ".,'-_()[]":
            name = punctuation.cmap[ord(c)]
            ratio = 600 / punctuation.median26
            self.paths[c] = [p.transformed(Affine2D().scale(ratio)) for p in punctuation.get_paths(name)]
            self.bounds[c] = union_bounds(self.paths[c])
            self.advances[c] = punctuation.font["hmtx"][name][0] * ratio
            self.shifts[c] = 0

    def shape(self, text):
        placed, x = [], 0
        for c in text:
            placed.append((self.paths[c], x + self.shifts[c], 0))
            x += self.advances[c]
        return placed, x


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--bundle", type=Path)
    ap.add_argument("--root", type=Path)
    ap.add_argument("--svg", type=Path)
    ap.add_argument("--modes", nargs="+", choices=ALL_MODES, default=MODES)
    ap.add_argument("--output", type=Path, default=Path(__file__).resolve().parent)
    args = ap.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    if args.bundle and (args.root or args.svg):
        raise ValueError("choose archive bundle or root/SVG input")
    root = args.root
    if root is None and args.bundle is None:
        root = next((p for p in Path(__file__).resolve().parents if (p / "tools/svg_inventory.py").exists()), None)
    if root is None and args.bundle is None:
        raise ValueError("provide --root for manual experiment or --bundle for original archive")
    if root is not None:
        sys.path.insert(0, str(root / "tools"))
    else:
        sys.path.insert(0, str(args.bundle / "audit_work/validation_code"))
    import vector_fixture as vf
    if root is not None:
        from svg_inventory import SVGInventory
        baseline = SVGInventory(args.svg or root / "baseline/R545.svg")
        fdir = root / "inputs/fonts"
    else:
        baseline = vf.Candidate(args.bundle / "input/orthography_R545_validation")
        fdir = args.bundle / "audit_work/inputs/fonts"
    punctuation_file = fdir / "NotoSans-Regular.ttf"
    if not punctuation_file.exists():
        punctuation_file = Path(__file__).resolve().parent / "inputs/fonts/NotoSans-Regular.ttf"
    if vf.sha(punctuation_file) != "89c3c497f618fdaa0b2d1e98fef93582f28c71debd2c4a8cdf41f190ced2909d":
        raise ValueError("Noto Sans punctuation digest differs")
    punct = vf.FontInventory("Noto Sans", punctuation_file)
    label_path = str(fdir / "DejaVuSans.ttf")
    labels = {s: ImageFont.truetype(label_path, s) for s in (12, 14, 16, 18, 22, 26)}
    records = {"baseline_sha256": baseline.sha256, "source_revision": baseline.name, "source_kind": "SVG" if root else "archive JSON", "base_median_height_units": baseline.median36, "modes": {}, "sequence_text": list(SEQUENCES), "natural_rule": "declared SVG origins/advances where supplied; archive fallback26-xMin,width+52; same shift for base and case", "punctuation": "Noto Sans source outlines at600/median26; native relative advances; no production composition", "runtime": {n: importlib.metadata.version(n) for n in ("numpy", "matplotlib", "Pillow", "fonttools", "svgpathtools", "scipy")}}

    def row_image(inv, text, size=18, sigma=0, phase=(.375, .25)):
        cov, meta = vf.render_text(inv, text, body_px=size, normalization="median26", phase=phase, sigma=sigma, height=math.ceil(size * 2.1 + 12), baseline=size * 1.6 + 5, origin=6 + phase[0])
        return vf.as_image(cov).convert("RGB"), meta

    for mode in args.modes:
        records["modes"][mode] = {"layouts": {}, "glyphs": {}}
        invs = {spacing: CaseInventory(baseline, mode, spacing, vf, punct) for spacing in ("equal400", "natural")}
        for c in "abcdefghijklmnopqrstuvwxyz":
            upper = c.upper()
            inv = invs["equal400"]
            b, u = inv.bounds[c], inv.bounds[upper]
            marker_bounds = [list(p.get_extents().extents) for p in inv.markers[upper]]
            natural_advance = invs["natural"].advances[c]
            natural_shift = invs["natural"].shifts[c]
            row = {"base_bounds": b, "uppercase_bounds": u, "added_top_units": u[3]-b[3], "added_bottom_units": b[1]-u[1], "case_advance_units": inv.advances[upper], "base_body_unchanged": mode != "vertical_scale", "marker_bounds": marker_bounds, "natural_cell_left_overhang_units": max(0,-u[0]-natural_shift), "natural_cell_right_overhang_units": max(0,u[2]+natural_shift-natural_advance), "repeat_marker_horizontal_gap_natural_units": natural_advance-max(t[2] for t in marker_bounds)+min(t[0] for t in marker_bounds) if marker_bounds else None, "raster": []}
            for size in ((14,18,24) if "width_following" in args.modes else (14,18)):
                for phase in (((0,0),(.375,.25),(.5,.5),(.75,.75)) if "width_following" in args.modes else ((0,0),(.375,.25))):
                    lc, _ = vf.render_text(inv,c,body_px=size,normalization="median26",phase=phase,width=32,height=60,origin=6+phase[0],baseline=40+phase[1])
                    uc, _ = vf.render_text(inv,upper,body_px=size,normalization="median26",phase=phase,width=32,height=60,origin=6+phase[0],baseline=40+phase[1])
                    delta = uc-lc
                    row["raster"].append({"body_px":size,"phase":phase,"net_added_coverage_px":float(delta.sum()),"changed_pixels":int(np.count_nonzero(delta)),"uppercase_ink_bbox_px":vf.ink_bbox(uc)})
            records["modes"][mode]["glyphs"][c]=row
        page = Image.new("RGB", (1400, 1610), "white")
        d = ImageDraw.Draw(page)
        d.text((22,16),f"{baseline.name} generic capitalization | {mode}",font=labels[26],fill="black")
        d.text((22,52),"Selected base shapes and mapping held fixed. Case-only experiment. No trained case accuracy measured.",font=labels[16],fill="black")
        for i,c in enumerate(vf.BASE):
            x=24+(i%12)*114; y=90+(i//12)*98
            d.text((x+28,y),c,font=labels[14],fill="black")
            txt=c+c.upper() if c.isalpha() else c
            im,_=row_image(invs['equal400'],txt,24)
            page.paste(im,(x,y+18))
        y=395
        for spacing in ("equal400", "natural"):
            inv=invs[spacing]
            d.text((22,y),f"{spacing} | required specimen | 18 px frozen median body",font=labels[18],fill="black"); y+=26
            records["modes"][mode]["layouts"][spacing]={"sequences": []}
            for txt in SPECIMEN:
                im,meta=row_image(inv,txt,18); page.paste(im,(22,y)); y+=im.height
                records["modes"][mode]["layouts"][spacing]["sequences"].append({"text":txt,**meta})
        for size,sigma in ((18,0),(14,0),(14,.65)):
            d.text((22,y),f"Case and punctuation interactions | natural | {size}px | sigma{sigma}",font=labels[18],fill="black");y+=28
            for txt in SEQUENCES[:5]:
                im,meta=row_image(invs['natural'],txt,size,sigma);page.paste(im,(22,y));y+=im.height
                if y>1565:break
            if y>1565:break
        d.text((22,1585),"Source: selected SVG or frozen archive paths. Native raster may be scaled by viewer. Punctuation: Noto Sans fallback.",font=labels[14],fill="black")
        page.save(args.output/f"{mode}_inventory.png")
    compare=Image.new("RGB",(1536,400+len(args.modes)*270),"white");d=ImageDraw.Draw(compare)
    d.text((24,18),f"Generic capitalization | identical {baseline.name} bases, scale and spacing",font=labels[26],fill="black")
    d.text((24,54),"Natural layout, 18px median base. Mark ownership, base identity and footprint remain separate outcomes.",font=labels[16],fill="black")
    y=90
    for mode in args.modes:
        inv=CaseInventory(baseline,mode,"natural",vf,punct)
        d.text((24,y),mode,font=labels[22],fill="black");y+=31
        for txt in (SEQUENCES[0],SEQUENCES[1],SEQUENCES[4],SEQUENCES[5]):
            im,_=row_image(inv,txt,18);compare.paste(im,(24,y));y+=im.height
        y+=13
    d.text((24,y),"Conventional case | same median26 body, native layout",font=labels[22],fill="black");y+=34
    for name,file in (("Roboto Condensed","RobotoCondensed.ttf"),("Noto Sans","NotoSans-Regular.ttf"),("Source Serif4 default axes","SourceSerif4.ttf")):
        inv=vf.FontInventory(name,punctuation_file if file=="NotoSans-Regular.ttf" else fdir/file)
        d.text((24,y),name,font=labels[16],fill="black");y+=25
        im,_=row_image(inv,SEQUENCES[4],18);compare.paste(im,(24,y));y+=im.height
        axes={a.axisTag:a.defaultValue for a in inv.font['fvar'].axes} if 'fvar' in inv.font else {}
        records.setdefault('comparators',{})[name]={"sha256":inv.sha256,"median26":inv.median26,"axes":axes}
    compare=compare.crop((0,0,1536,y+30));compare.save(args.output/"case_comparison.png")
    if "width_following" in args.modes:
        focus = ["IIII iIiI uUuU xXxX zZzZ", "aB7dE F2gH3i jkL9 mNoP6qR", SEQUENCES[4], SPECIMEN[1]]
        focus += [" ".join(c*4 for c in "ABCDEFGHIJKLMNOPQRSTUVWXYZ"[i:i+6]) for i in range(0,26,6)]
        width_page=Image.new("RGB",(1600,130+len(focus)*115),"white");wd=ImageDraw.Draw(width_page)
        wd.text((20,15),f"{baseline.name} | frozen full bar above width-following full bar",font=labels[26],fill="black")
        wd.text((20,52),"Same base geometry, marker y/height, declared spacing. Native18px; no case performance inferred.",font=labels[16],fill="black")
        for col,spacing in enumerate(("equal400","natural")):
            x=20+col*790;wd.text((x,82),spacing,font=labels[18],fill="black")
            for row,txt in enumerate(focus):
                ypos=113+row*115;wd.text((x,ypos),txt,font=labels[12],fill="black")
                for rank,mode in enumerate(("frozen_overline","width_following")):
                    inv=CaseInventory(baseline,mode,spacing,vf,punct)
                    im,_=row_image(inv,txt,18);width_page.paste(im,(x,ypos+18+rank*42))
        width_page.save(args.output/"width_following_repeats.png")
        phase_rows=[(24,(.375,.25),0),(18,(.375,.25),0)]+[(14,p,0) for p in ((0,0),(.375,.25),(.5,.5),(.75,.75))]+[(14,(.375,.25),.65)]
        phase_page=Image.new("RGB",(1600,100+len(phase_rows)*130),"white");pd=ImageDraw.Draw(phase_page)
        pd.text((20,15),f"{baseline.name} | same phase, frozen bar above width-following bar",font=labels[26],fill="black")
        for col,spacing in enumerate(("equal400","natural")):
            x=20+col*790;pd.text((x,55),spacing,font=labels[18],fill="black")
            for row,(size,phase,sigma) in enumerate(phase_rows):
                ypos=86+row*130;pd.text((x,ypos),f"body{size}px phase{phase} sigma{sigma}",font=labels[14],fill="black")
                for rank,mode in enumerate(("frozen_overline","width_following")):
                    inv=CaseInventory(baseline,mode,spacing,vf,punct)
                    im,_=row_image(inv,focus[0],size,sigma,phase);phase_page.paste(im,(x,ypos+23+rank*47))
        phase_page.save(args.output/"width_following_phases.png")
    protocol_name="WIDTH_FOLLOWING_PROTOCOL.md" if "width_following" in args.modes else "PROTOCOL.md"
    records["protocol_sha256"]=hashlib.sha256((Path(__file__).resolve().parent/protocol_name).read_bytes()).hexdigest()
    (args.output/"results.json").write_text(json.dumps(records,indent=2)+"\n")
    print(json.dumps({"output":str(args.output),"modes":len(args.modes),"baseline_unchanged":vf.sha(baseline.input_path)==baseline.sha256}))


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print("case exploration: "+str(exc),file=sys.stderr)
        raise SystemExit(2)
