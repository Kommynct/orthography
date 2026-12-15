"""Phase223: isolate numerical signed reconstruction and legacy curve guards.

Reference controls only. Fixed grid is a numerical overlay policy, not an
ink/component size threshold. No topology deletion, seed, or admission.
"""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
from collections import Counter

from fontTools.ttLib import TTFont
import numpy as np
from scipy.integrate import quad
import shapely as S
from shapely.geometry import Polygon

import free_geometry_state as f
import latin_shape_access as l
import joint_axis_restoration as a
import structural_restoration as sr
import constructive_information as c
import vector_topology_constructor as v

GRID=1e-9
CHECK_GRID=1e-10
SPACING=.125
REFINED=.0625
OLD=l.ROOT/"experiments/canonical-skeleton/results/latin-shape-access/latin-shape-access-20261215-01/summary.json"

def replay(state,patch,precision):
    # Same mathematical delta operations; all constructive overlays share
    # one precision model rather than independently rounded intersections.
    q=f.State(state.graph,state.added,state.cut,precision)
    base=q.region()
    plus=q._difference(patch,base)
    minus=q._difference(base,patch)
    return q.surgery(plus,minus).region()

def stages(g):
    return v.engine.observer_skeleton_stages(v.raster(v.path(g),c.CFG["analysis_px"]),c.CFG)

def describe_region(target,patch,g,target_stages):
    r=l.region_rows(target,g)
    r["patch_topology"]=list(v.curves.topology(patch))
    r["overlay_difference_area"]=float(patch.symmetric_difference(g).area)
    st=stages(g)
    r["skeletons"]=l.compare_stages(target_stages,st)
    r["same_target_topology"]=r["topology"]==list(v.curves.topology(target))
    r["same_patch_topology"]=r["topology"]==r["patch_topology"]
    r["skeleton_topology_changes"]=sum(z["target_topology"]!=z["replay_topology"] for z in r["skeletons"].values())
    return r,st

def path_lengths(g):
    # Numerical integration of physical arclength, independent of the number
    # of exact degree-two subdivisions. Cycles and disconnected paths retained.
    adj=[[] for _ in g.nodes]
    lengths=[]
    for e,((i,j),(p,_)) in enumerate(zip(g.edges,a.curves(g))):
        adj[i].append((e,j));adj[j].append((e,i))
        d=3*np.diff(p,axis=0)
        def speed(t):
            return float(np.linalg.norm((1-t)**2*d[0]+2*t*(1-t)*d[1]+t*t*d[2]))
        lengths.append(quad(speed,0.,1.,epsabs=1e-9,epsrel=1e-9,limit=100)[0])
    seen=set();out=[]
    def walk(e,j):
        length=0.
        while e not in seen:
            seen.add(e);length+=lengths[e]
            if len(adj[j])!=2:break
            e,j=next((k,w) for k,w in adj[j] if k!=e)
        return length
    for i,row in enumerate(adj):
        if len(row)!=2:
            for e,j in row:
                if e not in seen:out.append(walk(e,j))
    for e,(_,j) in enumerate(g.edges):
        if e not in seen:out.append(walk(e,j))
    return sorted(out)

def legacy_parts(g,area):
    q=a.axis_quality(g)
    q["coverage"]=float(area/max(q["ideal_area"],1e-9))
    flags=[]
    for name,failed in (("shortest_cubic",q["shortest_edge"]<1.5),
                        ("relative_parameter_speed",q["minimum_relative_speed"]<.12),
                        ("sample_turn",q["max_sample_turn"]>.60),
                        ("coverage",q["coverage"]<.70)):
        if failed:flags.append(name)
    return {"metrics":q,"flags":flags}

def regularity(state,region):
    g=state.graph
    if not g.edges:return None
    split=state
    for e in range(len(g.edges)):split,_=split.split(e,.5)
    h=split.graph
    lengths=path_lengths(g);other=path_lengths(h)
    if len(lengths)!=len(other):raise ValueError("subdivision changed structural paths")
    return {"legacy_signed":legacy_parts(g,region.area),
            "legacy_sweep":legacy_parts(g,state.region().area),
            "legacy_subdivided_same_area":legacy_parts(h,region.area),
            "coherent_path_lengths":lengths,
            "subdivided_coherent_lengths":other,
            "max_path_length_change":max(abs(x-y) for x,y in zip(lengths,other)),
            "coherent_length_below_legacy_edge_limit":min(lengths)<1.5,
            "subdivided_sweep_discrepancy":float(state.region().symmetric_difference(split.region()).area)}

def audit(target,native,mesh,refined_mesh,old):
    ts=stages(target)
    ink=v.raster(v.path(target),c.CFG["analysis_px"])
    state,isolated=l.replay_axes(ink,ts)
    patch=l.signed_field(native,mesh,target)
    row={"target_topology":list(v.curves.topology(target)),"isolated_axis_samples":isolated,
         "legacy_phase222":old["signed_replay"]["0.125"],"stages":{}}
    regions={"direct_mesh":patch,"legacy_overlay":replay(state,patch,0.),
             "common_grid":replay(state,patch,GRID),"check_grid":replay(state,patch,CHECK_GRID)}
    chosen_st=None
    for name,g in regions.items():
        z,st=describe_region(target,patch,g,ts);row["stages"][name]=z
        if name=="common_grid":chosen_st=st
    row["grid_input_audit"]={str(grid):l.region_rows(patch,S.set_precision(patch,grid)) for grid in (GRID,CHECK_GRID)}
    row["regularity"]=regularity(state,regions["common_grid"])
    old_bad=not old["signed_replay"]["0.125"]["same_region_topology"] or any(
        x["target_topology"]!=x["replay_topology"] for x in old["signed_replay"]["0.125"]["skeletons"].values())
    direct_bad=not row["stages"]["direct_mesh"]["same_target_topology"] or row["stages"]["direct_mesh"]["skeleton_topology_changes"]>0
    if old_bad or direct_bad:
        fine=l.signed_field(native,refined_mesh,target)
        for name,g in (("refined_direct_mesh",fine),("refined_common_grid",replay(state,fine,GRID))):
            row["stages"][name],_=describe_region(target,fine,g,ts)
    return row,(target,state.graph,regions["common_grid"],ts,chosen_st)

def main(out):
    out=Path(out);out.mkdir(parents=True,exist_ok=True)
    previous=json.loads(OLD.read_text())
    pins=json.loads((l.ROOT/"environment.json").read_text())["fonts"]
    native=v.Native(24,24);mesh=native.mesh(SPACING);fine=native.mesh(REFINED)
    result={"status":"GEOMETRY_NUMERICAL_ISOLATION_ONLY","source_commit":os.environ.get("GITHUB_SHA"),
            "alphabet_generated":False,"formal_synthesis_authorized":False,
            "protected_outcomes_read":False,"historical_seed_used":False,
            "reference_used_for_synthesis":False,"autonomous_search_tested":False,
            "grids":[GRID,CHECK_GRID],"spacings":[SPACING,REFINED],"fonts":{}}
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
                    row,item=audit(target,native,mesh,fine,previous["fonts"][family]["controls"][label])
                    records[label]=row;items.append((label,item))
                    for name,q in row["stages"].items():
                        counts[name+"/tested"]+=1
                        counts[name+"/target_topology_failure"]+=not q["same_target_topology"]
                        counts[name+"/patch_topology_failure"]+=not q["same_patch_topology"]
                        counts[name+"/skeleton_topology_changes"]+=q["skeleton_topology_changes"]
                    if row["regularity"] is not None:
                        for name in ("legacy_signed","legacy_sweep","legacy_subdivided_same_area"):
                            for flag in row["regularity"][name]["flags"]:counts[name+"/"+flag]+=1
                        counts["coherent_path_below_1.5"]+=row["regularity"]["coherent_length_below_legacy_edge_limit"]
                except (ValueError,v.engine.InvalidGeometry,S.errors.GEOSException) as exc:
                    records[label]={"error":str(exc)};counts["errors"]+=1
                print(family,label,flush=True)
        l.gallery(family,items,out)
        result["fonts"][family]={"sha256":digest,"controls":records}
        result["counts"]=dict(counts)
        (out/"summary.json").write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")
    result["limits"]=[
        "The two fixed grids are orders of magnitude finer than sampling or optical resolution; every topology change of the input itself is logged.",
        "No tiny-component deletion or counter filling. A successful common-grid replay still requires direct mesh and optical validation.",
        "Coherent lengths are physical arclength integrals, not per-cubic lengths. Legacy speed/turn/coverage remain distinct diagnostics; no formal guard changed.",
        "Fixed-radius axes are reconstruction witnesses, not optimized physical axes. Coverage of signed region versus sweep is reported separately.",
        "Finer mesh only on preregistered Phase222 defects or detected direct-mesh defects; not an adaptive admission rule.",
        "No autonomous construction, joint selection, or reading qualification tested."
    ]
    (out/"summary.json").write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")

if __name__=="__main__":
    main(sys.argv[1])
