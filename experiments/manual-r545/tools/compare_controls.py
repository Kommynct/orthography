"""Compare preserved vectors with strong controls without constructing a font."""
from __future__ import annotations

import argparse
import csv
import ctypes as C
import hashlib
import json
import math
import statistics
import sys
from pathlib import Path

import numpy as np
from fontTools.pens.boundsPen import BoundsPen, ControlBoundsPen
from matplotlib.transforms import Affine2D
from PIL import Image, ImageDraw

from svg_inventory import ROOT, SVGInventory, SPECIMEN, label
from vector_fixture import BASE, FULL, FontInventory, as_image, render_placed, render_text, sha

PROSE = ("the purpose of a digital alphabet is to make the patterns of language easy to recognize "
         "during sustained reading people should be able to follow an argument and notice small "
         "errors without having to inspect each separate letter names and unfamiliar sequences "
         "must remain clear when context gives little help")
TEXTS = {"lower": SPECIMEN[0], "upper": SPECIMEN[1], "digits": SPECIMEN[2],
         "balanced36": BASE, "prose": PROSE}
PHASE = (.375, .25)


class FontState(FontInventory):
    def __init__(self, name, filename, location=None):
        super().__init__(name, filename)
        self.location = location or {}
        if not location:
            return
        axes = self.font["fvar"].axes
        if set(location) != {a.axisTag for a in axes} or "MVAR" in self.font:
            raise ValueError("Variable font requires complete axes and fixed vertical metrics")
        for axis in axes:
            if not axis.minValue <= location[axis.axisTag] <= axis.maxValue:
                raise ValueError("Variation coordinate outside declared range")
        self.gs = self.font.getGlyphSet(location=location)
        self._glyph_paths = {}
        self.paths, self.bounds, self.control_bounds, self.advances = {}, {}, {}, {}
        coords = (C.c_float * len(axes))(*(location[a.axisTag] for a in axes))
        set_coords = self.hb.lib.hb_font_set_var_coords_design
        set_coords.restype = None
        set_coords.argtypes = [C.c_void_p, C.POINTER(C.c_float), C.c_uint]
        set_coords(self.hb.font, coords, len(axes))
        for c in FULL + " ":
            glyph_name = self.cmap[ord(c)]
            glyph = self.gs[glyph_name]
            self.paths[c] = self.get_paths(glyph_name)
            self.advances[c] = float(glyph.width)
            pen = BoundsPen(self.gs)
            glyph.draw(pen)
            if pen.bounds:
                self.bounds[c] = tuple(float(v) for v in pen.bounds)
                control = ControlBoundsPen(self.gs)
                glyph.draw(control)
                self.control_bounds[c] = tuple(float(v) for v in control.bounds)
        self.median26 = statistics.median(self.bounds[c][3]-self.bounds[c][1] for c in BASE[:26])
        self.median36 = statistics.median(self.bounds[c][3]-self.bounds[c][1] for c in BASE)
        self.advance_rounding_max_units = max(abs(self.hb.shape(c)[1]-self.advances[c]) for c in FULL)
        if self.advance_rounding_max_units > 1:
            raise ValueError("Variation shaping advances disagree with outline instance")


def roster(svg):
    rows = []
    for source, path in (("current", svg), ("R545", ROOT/"baseline/R545.svg")):
        for mode in ("equal", "natural"):
            inv = SVGInventory(path, mode)
            rows.append((source+"_"+mode, inv, inv.name+" "+mode))
    for key, name, file in [
        ("nimbus", "Nimbus Sans Narrow", "NimbusSansNarrow-Regular.otf"),
        ("roboto", "Roboto Condensed", "RobotoCondensed.ttf"),
        ("liberation_sans", "Liberation Sans", "LiberationSans-Regular.ttf"),
        ("liberation_serif", "Liberation Serif", "LiberationSerif-Regular.ttf")]:
        rows.append((key, FontState(name, ROOT/"inputs/fonts"/file), name))
    for optical_size in (8,12,20):
        name = f"Source Serif 4, opsz {optical_size}"
        inv = FontState(name, ROOT/"inputs/fonts/SourceSerif4.ttf", {"wght":400,"opsz":optical_size})
        rows.append((f"source_serif_{optical_size}", inv, name))
    for key, name, file in [
        ("dejavu_mono", "DejaVu Sans Mono", "DejaVuSansMono.ttf"),
        ("elian", "Elian Bitmap Serif", "Elian_Bitmap_Serif.ttf")]:
        rows.append((key, FontState(name, ROOT/"inputs/fonts"/file), name))
    if rows[0][1].sha256 != rows[1][1].sha256:
        raise ValueError("Current SVG changed during roster loading")
    return rows


def exact_text_bounds(inv, text):
    cache = getattr(inv,"_comparison_path_boxes",None)
    if cache is None:
        cache = inv._comparison_path_boxes = {}
    placements, advance = inv.shape(text)
    boxes = []
    for paths, x, y in placements:
        for path in paths:
            if id(path) not in cache:
                cache[id(path)] = path.get_extents().extents
            box = cache[id(path)]
            if np.isfinite(box).all():
                boxes.append((box[0]+x,box[1]+y,box[2]+x,box[3]+y))
    return advance, [min(b[0] for b in boxes),min(b[1] for b in boxes),
                     max(b[2] for b in boxes),max(b[3] for b in boxes)]


def wrap(inv, scale, text, viewport=500):
    lines, current = [], ""
    for word in text.split(" "):
        joined = current+" "+word if current else word
        if current and inv.shape(joined)[1]*scale > viewport:
            lines.append(current)
            current = word
        else:
            current = joined
    if current:
        lines.append(current)
    return lines


def measure(key, inv, name, normalization, body):
    scale = body/getattr(inv, normalization)
    characters = []
    for c in BASE:
        b = inv.bounds[c]
        origin = getattr(inv,"origins",{}).get(c,0)
        characters.append({"label":c,"advance_px":inv.advances[c]*scale,
                           "ink_bounds_px":[(b[0]+origin)*scale,b[1]*scale,(b[2]+origin)*scale,b[3]*scale],
                           "ink_width_px":(b[2]-b[0])*scale,"ink_height_px":(b[3]-b[1])*scale})
    result = {"key":key,"name":name,"normalization":normalization,"body_px":body,
              "source_sha256":inv.sha256,"scale_px_per_unit":scale,
              "reference_height_units":getattr(inv,normalization),
              "nominal_pitch_px":inv.pitch*scale,"space_advance_px":inv.advances[" "]*scale,
              "base36_envelope_height_px":(max(inv.bounds[c][3] for c in BASE)-min(inv.bounds[c][1] for c in BASE))*scale,
              "full62_envelope_height_px":(max(inv.bounds[c][3] for c in FULL)-min(inv.bounds[c][1] for c in FULL))*scale,
              "characters":characters}
    for metric in ("advance_px","ink_width_px","ink_height_px"):
        vals = [r[metric] for r in characters]
        result["mean_base36_"+metric] = statistics.mean(vals)
        result["min_base36_"+metric] = min(vals)
        result["max_base36_"+metric] = max(vals)
    result["texts"] = {}
    for text_id, text in TEXTS.items():
        advance, bounds = exact_text_bounds(inv,text)
        result["texts"][text_id] = {"advance_px":advance*scale,
                                   "ink_bounds_px":[v*scale for v in bounds],
                                   "ink_width_px":(bounds[2]-bounds[0])*scale,
                                   "ink_height_px":(bounds[3]-bounds[1])*scale}
    lines = wrap(inv,scale,PROSE)
    line_metrics, boxes = [], []
    for index, text in enumerate(lines):
        advance, bounds = exact_text_bounds(inv,text)
        shifted = [bounds[0]*scale, (bounds[1]-index*inv.pitch)*scale,
                   bounds[2]*scale, (bounds[3]-index*inv.pitch)*scale]
        boxes.append(shifted)
        line_metrics.append({"text":text,"advance_px":advance*scale,"ink_bounds_px":shifted})
    block_bounds = [min(b[0] for b in boxes),min(b[1] for b in boxes),max(b[2] for b in boxes),max(b[3] for b in boxes)]
    result["prose_layout"] = {"viewport_px":500,"line_count":len(lines),"lines":line_metrics,
                             "maximum_advance_px":max(r["advance_px"] for r in line_metrics),
                             "nominal_block_height_px":len(lines)*inv.pitch*scale,
                             "ink_bounds_px":block_bounds,"ink_height_px":block_bounds[3]-block_bounds[1],
                             "space_count":PROSE.count(" "),
                             "space_contribution_px":PROSE.count(" ")*inv.advances[" "]*scale}
    return result


def specimen_figure(roster_, records, normalization, body, output):
    selected = {r["key"]:r for r in records if r["normalization"]==normalization and r["body_px"]==body}
    top = max(max(inv.bounds[c][3] for c in FULL)*body/getattr(inv,normalization) for _,inv,_ in roster_)
    bottom = min(min(inv.bounds[c][1] for c in FULL)*body/getattr(inv,normalization) for _,inv,_ in roster_)
    line_height = math.ceil(top-bottom+14)
    ascent = math.ceil(top+5)
    panel_width = max(700,math.ceil(max(max(v["advance_px"],v["ink_width_px"]) for r in selected.values() for k,v in r["texts"].items() if k!="prose")+48))
    panel_height = 36+line_height*4+53
    canvas = Image.new("RGB",(panel_width*2+30,panel_height*math.ceil(len(roster_)/2)+90),"white")
    draw = ImageDraw.Draw(canvas)
    label(draw,(20,12),f"Strong controls | {normalization} | {body}px reference body | native vector coverage",23)
    label(draw,(20,44),"Four rows: required lowercase, uppercase, digits; then each of 36 base identities once. No performance matching.",15)
    checks = []
    for index,(key,inv,name) in enumerate(roster_):
        row,col = divmod(index,2)
        x,y = 20+col*panel_width,85+row*panel_height
        label(draw,(x,y),name,19)
        for i,text_id in enumerate(("lower","upper","digits","balanced36")):
            text = TEXTS[text_id]
            cov,info = render_text(inv,text,body,normalization,phase=PHASE,width=panel_width-30,
                                  height=line_height,origin=8+PHASE[0],baseline=ascent+PHASE[1])
            edge = bool(np.any(cov[[0,-1],:]) or np.any(cov[:,[0,-1]]))
            checks.append({"figure":output.name,"key":key,"text":text_id,"edge_ink":edge,
                           "coverage_sha256":hashlib.sha256(cov.tobytes()).hexdigest()})
            if edge:
                raise ValueError("Specimen touches image boundary: "+key+" "+text_id)
            canvas.paste(as_image(cov).convert("RGB"),(x,y+29+i*line_height))
        r = selected[key]
        label(draw,(x,y+34+4*line_height),f"Mean36 advance {r['mean_base36_advance_px']:.3f}px | space {r['space_advance_px']:.3f}px | pitch {r['nominal_pitch_px']:.3f}px",14)
    canvas.save(output)
    return checks


def prose_figure(roster_,records,normalization,body,output):
    selected = {r["key"]:r for r in records if r["normalization"]==normalization and r["body_px"]==body}
    panel_width = 600
    row_heights = [math.ceil(max(selected[key]["prose_layout"]["nominal_block_height_px"]
                                 for key,_,_ in roster_[i:i+2])+105) for i in range(0,len(roster_),2)]
    canvas = Image.new("RGB",(panel_width*2+30,sum(row_heights)+90),"white")
    draw = ImageDraw.Draw(canvas)
    label(draw,(20,12),f"Conditional English layout | {normalization} | {body}px body | 500px wrapping",22)
    label(draw,(20,43),"Original 307-character paragraph. Provisional mapping. Source nominal pitch is measured, not optimized.",15)
    checks = []
    for index,(key,inv,name) in enumerate(roster_):
        row,col = divmod(index,2)
        x,y = 20+col*panel_width,85+sum(row_heights[:row])
        r = selected[key]
        layout = r["prose_layout"]
        label(draw,(x,y),name,18)
        label(draw,(x,y+25),f"{layout['line_count']} lines | pitch {r['nominal_pitch_px']:.2f}px | nominal {layout['nominal_block_height_px']:.2f}px",14)
        scale = r["scale_px_per_unit"]
        top = max(inv.bounds[c][3] for c in BASE)*scale
        bottom = min(inv.bounds[c][1] for c in BASE)*scale
        first_baseline = math.ceil(top+6)
        block_height = math.ceil(first_baseline+(layout["line_count"]-1)*r["nominal_pitch_px"]-bottom+8)
        placements = []
        for i,line in enumerate(layout["lines"]):
            baseline = first_baseline+PHASE[1]+i*r["nominal_pitch_px"]
            for paths,glyph_x,glyph_y in inv.shape(line["text"])[0]:
                transform = Affine2D().scale(scale).translate(8+PHASE[0]+glyph_x*scale,
                                                               block_height-baseline+glyph_y*scale)
                placements.append((paths,transform))
        cov = render_placed(placements,530,block_height)
        edge = bool(np.any(cov[[0,-1],:]) or np.any(cov[:,[0,-1]]))
        if edge:
            raise ValueError("Paragraph block touches image boundary: "+key)
        checks.append({"figure":output.name,"key":key,"paragraph_lines":layout["line_count"],"edge_ink":edge,
                       "baseline_offsets_px":[i*r["nominal_pitch_px"] for i in range(layout["line_count"])],
                       "coverage_sha256":hashlib.sha256(cov.tobytes()).hexdigest()})
        canvas.paste(as_image(cov).convert("RGB"),(x,y+53))
    canvas.save(output)
    return checks


def report(records, roster_, output, source_sha):
    lines = ["# Current geometry versus strong controls","",f"Input current SVG SHA256 `{source_sha}`. All conditions retained in metrics.json and metrics.csv.","",
             "## Balanced inventory, 14 px reference body","",
             "Each base identity contributes equally. Advances are individual unkerned advances; ink widths are true outline extents. Both body normalizations retained. Values are geometry, not reading quality.","",
             "| Inventory | Mean advance, median26 | Mean advance, median36 | Mean ink width, median26 | Mean ink width, median36 |",
             "|---|---:|---:|---:|---:|"]
    def row(key,norm):
        return next(r for r in records if r["key"]==key and r["normalization"]==norm and r["body_px"]==14)
    for key,inv,name in roster_:
        a,b = row(key,"median26"),row(key,"median36")
        lines.append(f"| {name} | {a['mean_base36_advance_px']:.3f} | {b['mean_base36_advance_px']:.3f} | {a['mean_base36_ink_width_px']:.3f} | {b['mean_base36_ink_width_px']:.3f} |")
    lines.extend(["","## Provisional English paragraph, 14 px reference body","",
                  "307 characters, 49 spaces; ordinary spelling and current shape mapping preserved. HarfBuzz supplies control shaping, including default kerning/ligatures. Candidate has explicit layout only. All dimensions in px.","",
                  "| Inventory | Advance median26 | Advance median36 | Lines500 median26/36 | Pitch median26/36 | Nominal height median26/36 |",
                  "|---|---:|---:|---:|---:|---:|"])
    for key,inv,name in roster_:
        a,b = row(key,"median26"),row(key,"median36")
        lines.append(f"| {name} | {a['texts']['prose']['advance_px']:.2f} | {b['texts']['prose']['advance_px']:.2f} | {a['prose_layout']['line_count']}/{b['prose_layout']['line_count']} | {a['nominal_pitch_px']:.2f}/{b['nominal_pitch_px']:.2f} | {a['prose_layout']['nominal_block_height_px']:.2f}/{b['prose_layout']['nominal_block_height_px']:.2f} |")
    lines.extend(["","## Measured strengths and deficits","",
                  "The following percentages compare current natural layout with each control. Negative means narrower; positive means wider. These two tasks differ: balanced36 ignores provisional English frequency; paragraph width depends on current mapping and spaces.","",
                  "| Control | Balanced mean difference median26/36 | Paragraph difference median26/36 |",
                  "|---|---:|---:|"])
    for key,inv,name in roster_[4:]:
        result = []
        for norm in ("median26","median36"):
            current,control = row("current_natural",norm),row(key,norm)
            result.append((100*(current["mean_base36_advance_px"]/control["mean_base36_advance_px"]-1),
                           100*(current["texts"]["prose"]["advance_px"]/control["texts"]["prose"]["advance_px"]-1)))
        lines.append(f"| {name} | {result[0][0]:+.2f}% / {result[1][0]:+.2f}% | {result[0][1]:+.2f}% / {result[1][1]:+.2f}% |")
    lines.extend(["","## Scope and reproduction","",
                  "No equal-performance comparison, trained confusion estimate or reading-speed claim follows. Median26 versus median36 can reverse ordering because their denominators differ, especially for capitals/digits/descenders. Both remain reported. 18 px results and all per-character bounds are retained in metrics.json; figures show 14/18 px, both normalizations, lower/upper/digits plus balanced 36.","",
                  "Wrapped figures use each source's exact nominal pitch. Each complete paragraph is rendered together with fractional baseline offsets preserved, without independent line snapping or pasted row backgrounds. Exact vector ink extents and nominal blocks are separate. No optical line-pitch optimization occurred.","",
                  "Source Serif 4 uses original variable outlines at wght 400, opsz 8/12/20 and matching HarfBuzz design coordinates. No font file is generated. Single-character shaping/outline advance disagreement is checked within 1 font unit (HarfBuzz integer advance rounding). Source hashes and axis states appear in inputs.json. This source has no MVAR table; hhea pitch remains fixed across these states.","",
                  "Dotsies: baseline/Dotsies_2012_specimen.png and baseline/validation_R545_validation_report.md retain the prior letter-only reference. Archived native 307-character advance 1613.38 px at 14 px median26; no fresh binary rendering or digits supplied. Its 485-unit median-letter extent differs from 809-unit full grid. Do not combine this native archive number with present same-vector pipeline as if identically sampled.","",
                  "Reproduce: `python tools/compare_controls.py --svg active/inventory.svg`. Inputs remain read-only. `render_receipts.json` records every row and zero image-boundary ink; visual review is separately recorded in REVIEW.md. `PROTOCOL.md` defines comparisons before metrics. No independent reserves or new response data used.","",
                  "Verified API references: https://fonttools.readthedocs.io/en/latest/ttLib/ttFont.html#getglyphset and https://harfbuzz.github.io/harfbuzz-hb-font.html#hb-font-set-var-coords-design. Existing local source implementations inspected. No new dependencies installed.",""])
    (output/"REPORT.md").write_text("\n".join(lines))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--svg",type=Path,default=ROOT/"active/inventory.svg")
    parser.add_argument("--output",type=Path,default=ROOT/"evidence/comparators")
    args = parser.parse_args()
    args.output.mkdir(parents=True,exist_ok=True)
    roster_ = roster(args.svg.resolve())
    records = [measure(key,inv,name,norm,body) for norm in ("median26","median36")
               for body in (14,18) for key,inv,name in roster_]
    sources = [{"key":key,"name":name,"path":str(inv.input_path.relative_to(ROOT)),"sha256":inv.sha256,
                "location":getattr(inv,"location",{}),"median26":inv.median26,"median36":inv.median36,
                "advance_rounding_max_units":getattr(inv,"advance_rounding_max_units",None)} for key,inv,name in roster_]
    (args.output/"inputs.json").write_text(json.dumps({"script_sha256":sha(__file__),"inputs":sources,
        "prose":PROSE,"prose_sha256":hashlib.sha256(PROSE.encode()).hexdigest(),"text_length":len(PROSE),
        "specimen":SPECIMEN,"phase":PHASE},indent=2)+"\n")
    (args.output/"metrics.json").write_text(json.dumps(records,indent=2)+"\n")
    scalar_keys = [k for k,v in records[0].items() if isinstance(v,(str,int,float))]
    with (args.output/"metrics.csv").open("w",newline="") as handle:
        writer = csv.DictWriter(handle,fieldnames=scalar_keys)
        writer.writeheader()
        writer.writerows({k:r[k] for k in scalar_keys} for r in records)
    checks = []
    for norm in ("median26","median36"):
        for body in (14,18):
            checks.extend(specimen_figure(roster_,records,norm,body,args.output/f"specimens_{norm}_{body}.png"))
            checks.extend(prose_figure(roster_,records,norm,body,args.output/f"prose_{norm}_{body}.png"))
    (args.output/"render_receipts.json").write_text(json.dumps({"rows":checks,"edge_ink_rows":sum(r["edge_ink"] for r in checks)},indent=2)+"\n")
    report(records,roster_,args.output,roster_[0][1].sha256)
    print(json.dumps({"current":roster_[0][2],"sha256":roster_[0][1].sha256,"inventories":len(roster_),"metric_rows":len(records),"rendered_rows":len(checks)}))


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        print("compare-controls: "+str(error).replace("\n"," "),file=sys.stderr)
        raise SystemExit(2)
