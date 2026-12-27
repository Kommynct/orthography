"""D11. Exact polynomial rounding as a matched diagnostic only."""
from functools import partial
from pathlib import Path
import sys
from unittest.mock import patch

import numpy as np
from PIL import Image, ImageDraw

from collision_evidence import CASES, trace
import description_models as dm
import fork_repair as edge
import hinge_repair as hinge
import structural_survival as sv
from response_audit import ROOT, check, read, save

BASE = ROOT/"response-audit-20261227-06"
D8 = ROOT/"response-audit-20261227-04"
D5 = ROOT/"response-audit-20261220-06"
INTRO = [
    "# D11. Exact final rounding on the D10 programs", "",
    "[Protocol](../../../EXACT_REDRAW.md) · [Binding D10 views](../response-audit-20261227-06/GALLERY.md) · "
    "[Paired decision](paired.json) · [Indices](index.json) · [Scores](measurement.json)", "",
    "Only the exact redraw arm appears below. Its transaction is hypothetical. D10 remains "
    "binding. Start and end retain the moving hinge, projecting loop, two linked loops and "
    "plain loop. Distinguish filled ink, generated axes, raw and minimized triplets in "
    "14, 18, 24 px order. All 33 placements follow in index order. Blue maps to orange. "
    "Pair overlays show peak visible matches and turnover panels keep the same row.", "",
    "![Matched loss controls](rounding.png)", ""]


def cases():
    return {name:edge.restore(edge.t.wire(read(BASE/(name+".json")))) for name in edge.NAMES}


def losses(out):
    # Use every D5 traced case, every D8 arc loss once, and both D10 losses.
    controls = [(D5,*x) for x in CASES]
    controls += [(D8,"start",2,p,size) for p,size in ((11,24),(17,18),(29,18))]
    controls += [(BASE,"start",0,p,14) for p in (19,31)]
    chart = Image.new("RGB",(880,38+132*len(controls)),"white")
    draw = ImageDraw.Draw(chart)
    for x,label in zip((12,340,474,608,742),("Archived control","Raw","Original","Exact","Difference")):
        draw.text((x,9),label,font_size=16,fill="#173955")
    evidence = []
    for h,(src,name,i,p,size) in enumerate(controls):
        with np.load(src/f"{name}-audit-pixels.npz",allow_pickle=False) as f:
            ink = f["ink"][i,p]
            raw,mini = f[f"masks_{size}"][i,p].astype(bool)
        history = trace(ink,size,raw,mini)
        data = []
        def record(kind,coord,t):
            legacy = dm._evaluate(kind,coord,t)
            before = np.rint(legacy).astype(int)
            after = dm.exact_pixels(kind,coord,t)
            data.append(dict(kind=kind,controls=coord,count=len(t),
                changed=[[int(r),int(c),float(t[r]).hex(),float(legacy[r,c]).hex(),
                          int(before[r,c]),int(after[r,c])] for r,c in np.argwhere(before!=after)]))
            return after
        cfg = dict(sv.CFG,skeleton_observer_sizes_px=[size],
                   simplification_blurs=[sv.CFG["simplification_blurs"][sv.SIZES.index(size)]])
        logs = []
        with patch.object(dm,"rasterize",partial(dm.rasterize,rounder=record)):
            (r,m), = sv.d.v.engine.observer_skeleton_stages(ink,cfg,model_traces=logs)
        check(np.array_equal(r,raw),"raw mismatch")
        evidence.append(dict(case=[src.name,name,i,p,size],legacy=history,details=data,
                             exact_trace=logs[0],exact=sv.incidence(m),changed_pixels=int((m!=mini).sum())))
        y = 38+132*h
        label = "D10" if src==BASE else "D8" if src==D8 else "D5"
        old,new = sv.incidence(mini),sv.incidence(m)
        draw.multiline_text((12,y+26),
            f"{label} {name}, slot {i}, placement {p}, {size} px\n"
            f"Tips {old[3]} to {new[3]}\nJunction pixels {old[4]} to {new[4]}",
            font_size=15,spacing=7,fill="#173955")
        diff = np.full((64,64,3),255,np.uint8)
        diff[m&mini] = [29,39,49]
        diff[mini&~m] = [180,58,15]
        diff[m&~mini] = [0,111,180]
        for x,img in zip((340,474,608,742),(np.uint8(~raw)*255,np.uint8(~mini)*255,np.uint8(~m)*255,diff)):
            chart.paste(Image.fromarray(img).resize((128,128),Image.Resampling.NEAREST),(x,y))
    save(out/"rounding.json",evidence)
    chart.save(out/"rounding.png")


def measure(out):
    losses(out)
    work = dict(primitives=0,samples=0,changed_coordinates=0)
    def record(kind,c,t):
        result = dm.exact_pixels(kind,c,t)
        work["primitives"] += 1
        work["samples"] += len(t)
        work["changed_coordinates"] += int(np.count_nonzero(np.rint(dm._evaluate(kind,c,t))!=result))
        return result
    with patch.object(dm,"rasterize",partial(dm.rasterize,rounder=record)):
        edge.measure(out,produce=cases,inspect=hinge.guards,intro=INTRO)
    save(out/"redraw-work.json",work)


if __name__=="__main__":
    check(__debug__ and len(sys.argv)==3 and sys.argv[2] in ("measure","decide"),"D11 audit mode")
    out = Path(sys.argv[1])
    if sys.argv[2]=="measure":
        measure(out)
    else:
        edge.decide(out,forward=hinge.spread,inverse=hinge.flatten,goal=hinge.endpoint)
        item = read(out/"summary.json")
        item["scope"] = "EXACT_REDRAW_COUNTERFACTUAL_ONLY"
        save(out/"summary.json",item)
