"""Phase224: boundary-conforming reference controls and optical isolation."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
from collections import Counter

from fontTools.ttLib import TTFont
import numpy as np
from scipy import ndimage as ndi
import shapely as S
from shapely import affinity
from shapely.geometry import LineString

import boundary_conforming as b
import geometry_access_audit as q
import latin_shape_access as l
import constructive_information as c
import vector_topology_constructor as v

SPACING=2.
PRECISION=q.GRID
CHECK_SPACING=1.
OLD=l.ROOT/"experiments/canonical-skeleton/results/geometry-access-audit/geometry-access-audit-20261215-01/summary.json"

def partition(target,spacing=SPACING,precision=PRECISION):
    # Target-conditioned explicit boundary access, not a copied polygon
    # assignment, synthesis seed, or scalar-only reconstruction.
    lines=[LineString(r.coords) for p in S.get_parts(target) for r in (p.exterior,*p.interiors)]
    return b.reconstruct(lines,lambda pts:S.contains_xy(target,pts),spacing=spacing,precision=precision)

def visibility(ink):
    cfg=c.CFG;rows={}
    for size,blur in zip(cfg["skeleton_observer_sizes_px"],cfg["simplification_blurs"]):
        visible=ndi.gaussian_filter(ink,cfg["analysis_px"]*blur/size)
        solid=visible>cfg["threshold"]
        normalized=v.engine.center_shape(visible.astype(np.float32),cfg["canonical_canvas"],cfg["canonical_canvas"]-16)
        occupied=normalized>cfg["threshold"]
        rows[str(size)]={"source_solid_topology":list(v.engine._glyph_topology(solid)),
                         "normalized_solid_topology":list(v.engine._glyph_topology(occupied)),
                         "min_threshold_margin":float(np.min(abs(normalized-cfg["threshold"])))}
    return rows

def optical_diagnostic(target,g):
    # Same physical shifts, no observer changes. Report native Cairo
    # rendering vs exact pixel integration and unchanged observer stages.
    n=c.CFG["analysis_px"];rows={}
    for dx,dy in ((0.,0.),(.05,0.),(-.05,0.),(0.,.05),(0.,-.05)):
        t=affinity.translate(target,xoff=dx,yoff=dy)
        r=affinity.translate(g,xoff=dx,yoff=dy)
        a=v.raster(v.path(t),n);z=v.raster(v.path(r),n)
        x=v.exact_area(t,n);y=v.exact_area(r,n)
        row={"cairo_max_diff":float(np.max(abs(a-z))),"cairo_mean_diff":float(np.mean(abs(a-z))),
             "exact_area_max_diff":float(np.max(abs(x-y))),"exact_area_mean_diff":float(np.mean(abs(x-y)))}
        for name,tt,rr in (("cairo",a,z),("exact_area_diagnostic",x,y)):
            ts=v.engine.observer_skeleton_stages(tt,c.CFG)
            rs=v.engine.observer_skeleton_stages(rr,c.CFG)
            row[name]={"target_visibility":visibility(tt),"replay_visibility":visibility(rr),
                       "skeletons":l.compare_stages(ts,rs)}
        rows[f"{dx}/{dy}"]=row
    return rows

def control(target,previous):
    ts=q.stages(target)
    ink=v.raster(v.path(target),c.CFG["analysis_px"])
    state,isolated=l.replay_axes(ink,ts)
    row={"target_topology":list(v.curves.topology(target)),"isolated_axis_samples":isolated,"stages":{}}
    main=None;main_st=None
    for name,spacing,grid in (("boundary",SPACING,PRECISION),("independent_partition",CHECK_SPACING,q.CHECK_GRID)):
        patch=partition(target,spacing,grid)
        result=q.replay(state,patch,grid)
        r,st=q.describe_region(target,patch,result,ts)
        r["direct_boundary"]=l.region_rows(target,patch)
        r["target_cairo_max_diff"]=float(np.max(abs(ink-v.raster(v.path(result),c.CFG["analysis_px"]))))
        row["stages"][name]=r
        if name=="boundary":main,main_st=result,st
    # Include the historically fragile optical witness and any new mismatch.
    if previous["stages"]["direct_mesh"]["skeleton_topology_changes"] or any(
            z["skeleton_topology_changes"] for z in row["stages"].values()):
        row["optical_diagnostic"]=optical_diagnostic(target,main)
    return row,(target,state.graph,main,ts,main_st)

def main(out):
    out=Path(out);out.mkdir(parents=True,exist_ok=True)
    old=json.loads(OLD.read_text());pins=json.loads((l.ROOT/"environment.json").read_text())["fonts"]
    result={"status":"BOUNDARY_CONFORMING_ACCESS_CONTROLS_ONLY","source_commit":os.environ.get("GITHUB_SHA"),
            "alphabet_generated":False,"formal_synthesis_authorized":False,"protected_outcomes_read":False,
            "historical_seed_used":False,"reference_used_for_synthesis":False,"autonomous_search_tested":False,
            "partitions":[[SPACING,PRECISION],[CHECK_SPACING,q.CHECK_GRID]],"fonts":{}}
    counts=Counter()
    for family in l.FAMILIES:
        filename=Path(subprocess.check_output(["fc-match","-f","%{file}",family],text=True))
        digest=hashlib.sha256(filename.read_bytes()).hexdigest()
        if digest!=pins[family]["sha256"]:raise ValueError("font hash mismatch "+family)
        records={};items=[]
        with TTFont(filename) as font:
            cmap=font.getBestCmap();glyphset=font.getGlyphSet()
            for label in l.LABELS:
                try:
                    target=l.reference(glyphset,cmap[ord(label)])
                    row,item=control(target,old["fonts"][family]["controls"][label])
                    records[label]=row;items.append((label,item))
                    for name,z in row["stages"].items():
                        counts[name+"/tested"]+=1
                        counts[name+"/target_topology_failure"]+=not z["same_target_topology"]
                        counts[name+"/patch_topology_failure"]+=not z["same_patch_topology"]
                        counts[name+"/skeleton_topology_changes"]+=z["skeleton_topology_changes"]
                except (ValueError,v.engine.InvalidGeometry,S.errors.GEOSException) as exc:
                    records[label]={"error":str(exc)};counts["errors"]+=1
                print(family,label,flush=True)
        l.gallery(family,items,out)
        result["fonts"][family]={"sha256":digest,"controls":records}
        result["counts"]=dict(counts)
        (out/"summary.json").write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")
    result["limits"]=[
        "Uses explicit contour crossings and a sign oracle, not vertex-only field samples. Target-conditioned access, not autonomous discovery.",
        "No component pruning, hole filling, optical threshold changes or formal guard relaxation.",
        "Two fixed partitions and common numerical precision models; no per-glyph best-result selection.",
        "Exact-area rendering and physical phase probes are diagnostics only; unchanged Cairo observer remains the historical gate.",
        "Cubic boundary operation supports independently generated contours without reference geometry. Autonomous joint search remains untested."
    ]
    (out/"summary.json").write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")

if __name__=="__main__":
    main(sys.argv[1])
