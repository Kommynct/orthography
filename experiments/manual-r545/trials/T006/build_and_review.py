"""T006: one angular-return trial, with native-scale evidence."""
from __future__ import annotations

import copy
import hashlib
import json
import math
import statistics
import sys
from pathlib import Path

sys.dont_write_bytecode = True
import numpy as np
from fontTools.pens.areaPen import AreaPen
from fontTools.svgLib.path import parse_path
from matplotlib.path import Path as MPath
from matplotlib.transforms import Affine2D
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "tools"))
from svg_inventory import BASE, SPECIMEN, SVGInventory, chart, label, tag, write_svg
from vector_fixture import as_image, render_text, sha
from evaluate import CONDITIONS, measured, probe, sampling, sequences

PARENT = ROOT / "accepted/R550.svg"
FROZEN = ROOT / "baseline/R545.svg"
TRIAL = OUT / "T006_x_angular_return.svg"
EXPECTED = "c6e6e2e6ddecb9ab64bb234f07aa49cc804e65e01a6f1f545275db4febabb831"
PHASES = [(0,0),(.375,.25),(.5,.5),(.75,.75)]
FOCUS = ["wxwx xwxw www xxx wwx xxw", "xkx kxk xgx gxg xux uxu",
         "xvx vxv xpx pxp xnx nxn", "x7x 7x7 xjx jxj 9x9 x9x",
         "xxxx xxxxxxxx wwwwwwww", "aXaX xXxX WwXx XWXX"]
RECEIPTS = []


def vertex(points):
    a,b,c = np.asarray(points, dtype=float)
    t = (a[1]-b[1])/(a[1]-2*b[1]+c[1])
    return ((1-t)**2*a+2*(1-t)*t*b+t*t*c).tolist(), float(t)


def build():
    if sha(PARENT) != EXPECTED:
        sys.exit("T006 parent hash differs")
    inv = SVGInventory(PARENT)
    path = inv.groups["x"].find(tag("path"))
    d = path.attrib["d"]
    changes=[]
    for name, points, old in [
        ("inner",[(257.05515,131.8538),(284.52883,77.8605),(307.42357,118.3555)],"Q284.52883 77.8605 307.42357 118.3555"),
        ("outer",[(344.05515,32.8661),(285.44462,-38),(238.73936,58.7379)],"Q285.44462 -38 238.73936 58.7379")]:
        v,t = vertex(points)
        new = "L"+" ".join(format(n,".12g") for n in v)+"L"+" ".join(format(n,".12g") for n in points[-1])
        if d.count(old) != 1:
            sys.exit("T006 expected quadratic not unique")
        d=d.replace(old,new)
        changes.append({"name":name,"original_points":points,"extremum_t":t,"new_vertex":v,"replaced":old,"replacement":new})
    path.set("d",d)
    inv.root.set("data-revision","T006 trial angular x")
    inv.root.find(tag("title")).text="T006 unaccepted trial: angular x lower return"
    write_svg(inv.tree,TRIAL)
    return changes


def geometry_area(inv):
    pen=AreaPen()
    parse_path(inv.groups["x"].find(tag("path")).attrib["d"],pen)
    return abs(pen.value)


def horizontal_sections(inv):
    curves=[]
    current=first=None
    for vals,code in inv.paths["x"][0].iter_segments(curves=True,simplify=False):
        points=np.asarray(vals).reshape(-1,2)
        if code==MPath.MOVETO:
            current=first=points[0]
        elif code==MPath.CLOSEPOLY:
            if not np.array_equal(current,first):curves.append(np.asarray([current,first]))
            current=first
        else:
            curves.append(np.vstack([current,points]));current=points[-1]
    rows=[]
    for y in (10,20,40,60,80,100,120,160,200,240):
        cuts=[]
        for p in curves:
            if len(p)==2:co=np.asarray([p[1]-p[0],p[0]])
            elif len(p)==3:co=np.asarray([p[0]-2*p[1]+p[2],2*(p[1]-p[0]),p[0]])
            else:raise ValueError("Unexpected T006 curve degree")
            cy=co[:,1].copy();cy[-1]-=y
            for r in np.roots(cy):
                if abs(r.imag)<1e-9 and 0<=r.real<1:cuts.append(float(np.polyval(co[:,0],r.real)))
        cuts.sort()
        rows.append({"y":y,"x_intersections":cuts,"filled_horizontal_intervals":[[cuts[i],cuts[i+1]] for i in range(0,len(cuts)-1,2)]})
    return rows


def tile(inv,text,body,phase=(.375,.25),sigma=0,width=None):
    advance=inv.shape(text)[1]*body/600
    cov,meta=render_text(inv,text,body_px=body,phase=phase,sigma=sigma,
        width=width or math.ceil(advance+20),height=math.ceil(body*1.75+11),
        origin=6+phase[0],baseline=body*1.55+4+phase[1])
    edge=bool(np.any(cov[0]) or np.any(cov[-1]) or np.any(cov[:,0]) or np.any(cov[:,-1]))
    RECEIPTS.append({"revision":inv.name,"mode":inv.mode,"text":text,"body":body,"phase":phase,"sigma":sigma,"boundary_ink":edge})
    return as_image(cov)


def panel(filename,title,rows,invs):
    pane=max(660,math.ceil(max(invs[mode][state].shape(text)[1]*body/600+102
        for state,text,body,phase,sigma in rows for mode in ("equal","natural"))))
    conditions=[(body,phase,sigma) for _,_,body,phase,sigma in rows]
    groups=sum(i==0 or c!=conditions[i-1] for i,c in enumerate(conditions))
    height=90+24*groups+sum(math.ceil(body*1.75+11) for _,_,body,_,_ in rows)
    im=Image.new("RGB",(pane*2,height),"white");d=ImageDraw.Draw(im)
    label(d,(14,12),title,21)
    label(d,(14,42),"R545 / R550 / T006 as labeled. Declared scales and baselines retained; no fitting.",13)
    label(d,(14,65),"Equal400",16);label(d,(pane+14,65),"Natural",16)
    y=88;last=None
    for state,text,body,phase,sigma in rows:
        if (body,phase,sigma)!=last:
            label(d,(14,y),f"{body}px | phase{phase} | sigma{sigma}",13)
            y+=24;last=(body,phase,sigma)
        for col,mode in enumerate(("equal","natural")):
            label(d,(14+col*pane,y+12),state,12)
            im.paste(tile(invs[mode][state],text,body,phase,sigma,width=pane-92).convert("RGB"),(72+col*pane,y))
        y+=math.ceil(body*1.75+11)
    im.convert("L").save(OUT/filename,optimize=True)


def rivals(invs,mode,body):
    rh=math.ceil(body*1.75+11)
    cellh=30+3*rh
    im=Image.new("RGB",(1290,80+6*cellh),"white");d=ImageDraw.Draw(im)
    label(d,(16,12),f"T006 x versus all36 | {mode} | {body}px | R545, R550, trial",21)
    label(d,(16,44),"Native coverage; common reference600; each cell contains x-rival-x-rival.",14)
    for j,c in enumerate(BASE):
        row,col=divmod(j,6);x=10+214*col;y=76+row*cellh
        label(d,(x,y),f"x / {c}",15)
        for k,state in enumerate(("R545","R550","T006")):
            label(d,(x,y+30+k*rh),state,11)
            im.paste(tile(invs[mode][state],"x"+c+"x"+c,body,width=156).convert("RGB"),(x+52,y+22+k*rh))
    im.convert("L").save(OUT/f"rivals_{mode}_{body}.png",optimize=True)


def orientations(invs):
    frozen=invs["equal"]["R545"]
    center=(200,statistics.median(frozen.bounds[c][1] for c in BASE)+300)
    tx=Affine2D().rotate_deg_around(*center,180)
    im=Image.new("RGB",(1300,570),"white");d=ImageDraw.Draw(im)
    label(d,(16,12),"T006 orientation probes | common frozen reference center, no fitted registration",22)
    label(d,(16,43),f"180-degree rotation around {center}; equal400; original pair / rotated w beside x / rotated x beside w",14)
    for j,(body,state) in enumerate((b,s) for b in (18,24) for s in ("R545","R550","T006")):
        y=77+j*79;label(d,(16,y+15),f"{state} {body}px",14)
        for col,target in enumerate((None,"w","x")):
            inv=copy.copy(invs["equal"][state]);inv.paths=dict(inv.paths)
            if target:inv.paths[target]=[p.transformed(tx) for p in inv.paths[target]]
            text="wx wx" if target!="x" else "xw xw"
            im.paste(tile(inv,text,body,width=280).convert("RGB"),(210+350*col,y))
    im.convert("L").save(OUT/"orientation.png",optimize=True)
    return center


def main():
    changes=build()
    invs={mode:{state:SVGInventory(path,mode) for state,path in (("R545",FROZEN),("R550",PARENT),("T006",TRIAL))} for mode in ("equal","natural")}
    before,after=invs["natural"]["R550"],invs["natural"]["T006"]
    invariants={"only_x_base_path_changed":[c for c in BASE if before.path_hashes[c]!=after.path_hashes[c]]==["x"],
        "bounds_identical":before.bounds==after.bounds,"advances_identical":before.advances==after.advances,
        "origins_identical":before.origins==after.origins,"mapping_identical":before.mapping==after.mapping,
        "case_bars_identical":before.bars==after.bars,"pitch_identical":before.pitch==after.pitch}
    if not all(invariants.values()):sys.exit("T006 invariant failed")
    native=[];unchanged_checks=0
    for mode in ("equal","natural"):
        for condition,body,phase,sigma in CONDITIONS:
            raster={state:{c:probe(inv,c,body,phase,sigma) for c in BASE} for state,inv in invs[mode].items()}
            for c in BASE:
                if c!="x":
                    if not np.array_equal(raster["R550"][c],raster["T006"][c]):sys.exit("T006 unchanged native raster differs")
                    unchanged_checks+=1
            native.append({"mode":mode,"condition":condition,"body":body,"phase":phase,"sigma":sigma,
                **{s:{"coverage_px2":float(v["x"].sum()),"sha256":hashlib.sha256(v["x"].tobytes()).hexdigest()} for s,v in raster.items()}})
    for body in (18,24):
        for mode in ("equal","natural"):rivals(invs,mode,body)
        rows=[(state,text,body,(.375,.25),0) for text in FOCUS+SPECIMEN for state in ("R545","R550","T006")]
        panel(f"contexts_{body}.png",f"T006 directional contexts | {body}px clear",rows,invs)
    rows=[]
    for p in PHASES:
        rows.extend((state,text,14,p,0) for text in FOCUS[:4]+[FOCUS[4]] for state in ("R550","T006"))
    rows.extend((state,text,14,(.375,.25),.65) for text in FOCUS[:3] for state in ("R550","T006"))
    panel("phases_14.png","T006 | four14px phases in order0,.375,.5,.75; final rows sigma.65",rows,invs)
    _,chunks=sequences()
    lines=[" ".join(chunks[i:i+6]) for i in range(0,len(chunks),6)]
    rows=[(state,text,18,(.375,.25),0) for text in lines for state in ("R545","R550","T006")]
    panel("balanced_mixed.png","T006 balanced variable-length sequences | each identity equally frequent",rows,invs)
    center=orientations(invs)
    sampling(PARENT,TRIAL,"x",OUT/"sampling_x.png")
    chart(TRIAL,OUT/"complete_candidate_alphabet.png")
    result={"protocol_sha256":sha(OUT/"PROTOCOL.md"),"parent_sha256":sha(PARENT),"candidate_sha256":sha(TRIAL),
        "frozen_sha256":sha(FROZEN),"changes":changes,"invariants":invariants,"unchanged_base_native_comparisons":unchanged_checks,
        "geometry":[{"state":state,**measured(inv)} for mode in invs for state,inv in invs[mode].items()],
        "filled_x_area_units2":{s:geometry_area(inv) for s,inv in invs["natural"].items()},
        "horizontal_sections":{s:horizontal_sections(inv) for s,inv in invs["natural"].items()},
        "native":native,"orientation_center_units":center,"focus_strings":FOCUS,"balanced_chunks":chunks,
        "render_receipts":RECEIPTS,"boundary_ink_rows":sum(r["boundary_ink"] for r in RECEIPTS),
        "interpretation":"Geometry and native coverage only; no calibrated human confusion or reading model."}
    (OUT/"metrics.json").write_text(json.dumps(result,indent=2)+"\n")
    print(json.dumps({"candidate_sha256":sha(TRIAL),"invariants":invariants,"area":result["filled_x_area_units2"],"boundary_ink_rows":result["boundary_ink_rows"],"unchanged_native_checks":unchanged_checks}))


if __name__=="__main__":
    try:main()
    except Exception as e:
        print("T006: "+str(e).replace("\n"," "),file=sys.stderr)
        raise SystemExit(2)
