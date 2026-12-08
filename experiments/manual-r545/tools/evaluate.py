"""Condition-separated geometry and native-raster evidence; no recognition model."""
from __future__ import annotations

import argparse
import csv
import gzip
import io
import hashlib
import itertools
import json
import random
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import label as components

from svg_inventory import BASE, ROOT, SPECIMEN, SVGInventory, chart, label, paste_line
from vector_fixture import as_image, render_text

CONDITIONS = [
    ("clear24", 24, (0, 0), 0), ("clear18", 18, (0, 0), 0),
    ("clear14p0", 14, (0, 0), 0), ("clear14p375", 14, (.375, .25), 0),
    ("clear14p5", 14, (.5, .5), 0), ("clear14p75", 14, (.75, .75), 0),
    ("blur14", 14, (.375, .25), .65), ("stress10", 10, (.375, .25), .65)]


def debruijn(k, n=2):
    a, out = [0] * (k*n), []
    def visit(t, p):
        if t > n:
            if n % p == 0: out.extend(a[1:p+1])
        else:
            a[t] = a[t-p]
            visit(t+1, p)
            for j in range(a[t-p]+1, k):
                a[t] = j
                visit(t+1, t)
    visit(1, 1)
    return "".join(BASE[i] for i in out) + BASE[out[0]]


def sequences():
    db = debruijn(36)
    if len(set(zip(db, db[1:]))) != 1296:
        raise ValueError("Balanced pair schedule failed")
    rng = random.Random(545)
    mixed = []
    for _ in range(8):
        chars = list(BASE)
        rng.shuffle(chars)
        mixed.extend(chars)
    chunks, index = [], 0
    for length in itertools.cycle((3, 5, 7, 11)):
        if index >= len(mixed): break
        chunks.append("".join(mixed[index:index+length]))
        index += length
    return db, chunks


def probe(inv, c, body, phase, sigma):
    return render_text(inv, c, body, phase=phase, sigma=sigma, width=64, height=112,
                       origin=16+phase[0], baseline=80+phase[1])[0]


def measured(inv):
    b = inv.bounds
    return {"revision": inv.name, "svg_sha256": inv.sha256, "mode": inv.mode,
            "reference_body_units": inv.median36,
            "actual_median_base_height": float(np.median([b[c][3]-b[c][1] for c in BASE])),
            "balanced_mean_advance": float(np.mean([inv.advances[c] for c in BASE])),
            "balanced_mean_ink_width": float(np.mean([b[c][2]-b[c][0] for c in BASE])),
            "base_vertical_extent": [min(b[c][1] for c in BASE), max(b[c][3] for c in BASE)],
            "full_vertical_extent": [min(x[1] for x in b.values()), max(x[3] for x in b.values())],
            "declared_line_pitch": inv.pitch,
            "per_glyph": {c: {"bounds": b[c], "natural_origin_x": inv.origins[c],
                                "advance": inv.advances[c]} for c in BASE},
            "required_specimen_advances": {s: inv.shape(s)[1] for s in SPECIMEN}}


def compare(before_path, after_path, changed, out):
    out.mkdir(parents=True, exist_ok=True)
    frozen_path = ROOT / "baseline/R545.svg"
    versions = [("R545", frozen_path), ("parent", before_path), ("trial", after_path)]
    geometry, native, distances = [], [], []
    for mode in ("equal", "natural"):
        for role, path in versions:
            inv = SVGInventory(path, mode)
            geometry.append({"role": role, **measured(inv)})
            for condition, body, phase, sigma in CONDITIONS:
                rasters = {c: probe(inv, c, body, phase, sigma) for c in BASE}
                for c in changed:
                    a = rasters[c]
                    topology = []
                    for threshold in (.25, .5, .75):
                        foreground = a >= threshold
                        _, count = components(foreground, structure=np.ones((3,3), dtype=int))
                        topology.append({"coverage_threshold": threshold, "foreground_components8": int(count)})
                    native.append({"role": role, "mode": mode, "condition": condition, "label": c,
                                   "coverage_area_px2": float(a.sum()), "threshold_diagnostics": topology,
                                   "raster_sha256": hashlib.sha256(a.tobytes()).hexdigest()})
                for a, b in itertools.combinations(BASE, 2):
                    diff = rasters[a] - rasters[b]
                    distances.append({"role": role, "mode": mode, "condition": condition,
                                      "a": a, "b": b, "absolute_coverage_difference_px2": float(np.abs(diff).sum()),
                                      "squared_coverage_difference_px2": float((diff*diff).sum()),
                                      "exact_duplicate": bool(np.array_equal(rasters[a], rasters[b]))})
    (out / "measurements.json").write_text(json.dumps({"geometry": geometry, "native": native,
        "interpretation": "Geometry and unvalidated raw diagnostics. No probabilities or readability score."}, indent=2)+"\n")
    with gzip.GzipFile(filename=str(out / "all_pairs.csv.gz"), mode="wb", mtime=0) as gz, io.TextIOWrapper(gz) as f:
        writer = csv.DictWriter(f, fieldnames=list(distances[0]))
        writer.writeheader(); writer.writerows(distances)
    db, chunks = sequences()
    (out / "sequences.json").write_text(json.dumps({"ordered_pair_sequence": db, "mixed_chunks": chunks}, indent=2)+"\n")
    with (out / "changed_target_triplets.tsv").open("w") as f:
        f.write("target\tsequence\n")
        for c in changed:
            for a, b in itertools.product(BASE, repeat=2):
                for sequence in (c+a+b, a+c+b, a+b+c): f.write(c+"\t"+sequence+"\n")
    for target in changed:
        rivals(before_path, after_path, target, out / ("rivals_"+target+".png"))
        sampling(before_path, after_path, target, out / ("sampling_"+target+".png"))
    context(before_path, after_path, changed, out / "contexts.png")
    balanced(before_path, after_path, db, chunks, out / "balanced_sequences.png")
    chart(after_path, out / "complete_alphabet.png")
    summary = {"changed": changed, "svg_before_sha256": SVGInventory(before_path).sha256,
               "svg_after_sha256": SVGInventory(after_path).sha256, "pair_rows": len(distances),
               "duplicates": [d for d in distances if d["exact_duplicate"]],
               "generation_not_visual_review": "Triplet file enumerates coverage; only opened image pages count as reviewed."}
    (out / "receipt.json").write_text(json.dumps(summary, indent=2)+"\n")
    print(json.dumps(summary))


def rivals(before, after, target, output):
    old, new = SVGInventory(before), SVGInventory(after)
    im = Image.new("RGB", (1480, 1280), "white"); d=ImageDraw.Draw(im)
    label(d,(20,15),f"{target} vs all 36 | rows: parent24, trial24, trial14 | fixed scale, equal advances",22)
    for j, c in enumerate(BASE):
        row,col=divmod(j,6); x,y=20+243*col,65+196*row
        label(d,(x,y),f"{target} / {c}",16)
        paste_line(im,old,target+c+target+c,x,y+74,body=24)
        paste_line(im,new,target+c+target+c,x,y+123,body=24)
        paste_line(im,new,target+c+target+c,x,y+166,body=14)
    im.save(output)


def sampling(before, after, target, output):
    im=Image.new("RGB",(1280,800),"white");d=ImageDraw.Draw(im)
    label(d,(20,15),f"{target} native coverage | nearest-neighbor enlargement, no extra rendering resolution",22)
    for col,(name,body,phase,sigma) in enumerate(CONDITIONS):
        x=15+157*col; label(d,(x,55),name,14)
        for row,path in enumerate((before,after)):
            inv=SVGInventory(path)
            cov=probe(inv,target,body,phase,sigma)
            # One declared crop for all identities and both versions, never recentered.
            crop=as_image(cov[42:86,12:40]); tile=crop.resize((140,220),Image.Resampling.NEAREST)
            im.paste(tile.convert("RGB"),(x,105+285*row))
            label(d,(x,80+285*row),"parent" if row==0 else "trial",14)
    label(d,(20,690),"14 px inverse polarity (coverage inversion only, no ocular model)",18)
    for j,path in enumerate((before,after)):
        inv=SVGInventory(path);cov,_=render_text(inv,target*12,14,phase=(.375,.25))
        im.paste(Image.fromarray(np.rint(cov*255).astype(np.uint8)).convert("RGB"),(20+j*430,725))
    im.save(output)


def context(before, after, changed, output):
    lines = ["m0m0 0505 n7n7 hqhq s8s8 hoho wxwx", "ilil zizi l0l0 4545 pqpq meme",
             "gggg 3333 5555 8888 ssssssss", "aAaA hHqQ iIlL mM0 sS8 WWW xxx"]
    lines += [c*3+" "+c*5+" "+"".join(c+x for x in BASE[:12]) for c in changed]
    lines += SPECIMEN
    im=Image.new("RGB",(1440,160+len(lines)*120),"white");d=ImageDraw.Draw(im)
    label(d,(20,15),"Context review | parent above trial | physical scale and baseline fixed",24)
    for col,mode in enumerate(("equal","natural")):
        x=20+col*710; label(d,(x,55),mode+" layout, 18 px reference body",18)
        old,new=SVGInventory(before,mode),SVGInventory(after,mode)
        for row,text in enumerate(lines):
            y=92+row*120;label(d,(x,y),text,13)
            paste_line(im,old,text,x,y+53,body=18)
            paste_line(im,new,text,x,y+95,body=18)
    im.save(output)


def balanced(before, after, db, chunks, output):
    lines=[db[i:i+55] for i in range(0,len(db)-1,54)]
    lines += [" ".join(chunks[i:i+6]) for i in range(0,len(chunks),6)]
    im=Image.new("RGB",(1600,130+len(lines)*92),"white");d=ImageDraw.Draw(im)
    label(d,(20,15),"All 1,296 ordered pairs plus balanced variable-length runs | parent above trial",23)
    for col,mode in enumerate(("equal","natural")):
        x=20+col*790;label(d,(x,55),mode+" | native 18 px | one-character overlap across pair lines",16)
        old,new=SVGInventory(before,mode),SVGInventory(after,mode)
        for row,text in enumerate(lines):
            y=110+row*92
            paste_line(im,old,text,x,y,body=18)
            paste_line(im,new,text,x,y+42,body=18)
    im.save(output)


def main():
    p=argparse.ArgumentParser();p.add_argument("before",type=Path);p.add_argument("after",type=Path)
    p.add_argument("--changed",required=True);p.add_argument("--output",type=Path,required=True)
    a=p.parse_args();compare(a.before,a.after,a.changed,a.output)


if __name__=="__main__":
    try: main()
    except Exception as error:
        print("evaluate: "+str(error).replace("\n"," "),file=sys.stderr);raise SystemExit(2)
