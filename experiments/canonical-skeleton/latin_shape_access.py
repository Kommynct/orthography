"""Latin shape-access controls, not Latin seeds or a synthesis experiment.

Reconstruct actual pinned font outlines from empty free geometry using an
independently sampled signed field plus a generated-axis replay witness.
Separate representational access, target-conditioned reachability,
physical admissibility, and autonomous construction competence.
"""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

from fontTools.pens.basePen import BasePen
from fontTools.ttLib import TTFont
import numpy as np
from PIL import Image, ImageDraw
import shapely as S
from shapely.geometry import LineString, Polygon

import free_geometry_state as free
import implicit_curve_constructor as ic
import joint_axis_restoration as a
import structural_restoration as sr
import constructive_information as c
import vector_topology_constructor as v

ROOT=Path(__file__).resolve().parents[2]
LABELS="ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789"
FAMILIES=("DejaVu Sans Mono","Liberation Mono","Noto Sans Mono")
SPACINGS=(.25,.125)
SPAN=14.
RADIUS=1.1

class Outline(BasePen):
    def __init__(self,glyphset):
        super().__init__(glyphset)
        self.rings=[];self.current=None;self.start=None;self.last=None
    def _moveTo(self,p):
        if self.current is not None:raise ValueError("unclosed contour")
        self.current=[];self.start=self.last=np.asarray(p,float)
    def _lineTo(self,p):
        p=np.asarray(p,float)
        if not np.array_equal(self.last,p):
            self.current.append(v.curves.line_controls(self.last,p))
        self.last=p
    def _qCurveToOne(self,q,p):
        q,p=np.asarray(q,float),np.asarray(p,float)
        self.current.append(np.stack((self.last,(self.last+2*q)/3,(p+2*q)/3,p)))
        self.last=p
    def _curveToOne(self,q,r,p):
        q,r,p=map(lambda z:np.asarray(z,float),(q,r,p))
        self.current.append(np.stack((self.last,q,r,p)));self.last=p
    def _closePath(self):
        self._lineTo(self.start)
        if self.current:self.rings.append(self.current)
        self.current=None
    def _endPath(self):
        raise ValueError("open font outline")

def winding(ring,point):
    p=np.asarray(ring);q=np.roll(p,-1,axis=0)
    x,y=point
    cross=(q[:,0]-p[:,0])*(y-p[:,1])-(x-p[:,0])*(q[:,1]-p[:,1])
    return int(np.sum((p[:,1]<=y)&(q[:,1]>y)&(cross>0))-
               np.sum((p[:,1]>y)&(q[:,1]<=y)&(cross<0)))

def reference(glyphset,name):
    pen=Outline(glyphset);glyphset[name].draw(pen)
    if pen.current is not None or not pen.rings:raise ValueError("empty/unclosed font outline")
    # Same global similarity placement for every shape, no anisotropic
    # distortion and no optimization of width, mass or identity.
    controls=np.concatenate([p for ring in pen.rings for p in ring])
    scale=SPAN/float(np.ptp(controls,axis=0).max())
    center=(controls.min(0)+controls.max(0))/2
    rings=[]
    for ring in pen.rings:
        p=np.concatenate([v.curves.flatten((z-center)*[scale,-scale]+12.,.004)[:-1]
                          for z in ring])
        if len(p)>=3:rings.append(p)
    lines=[LineString(np.vstack((p,p[0]))) for p in rings]
    faces=S.get_parts(S.polygonize(S.get_parts(S.union_all(lines))))
    parts=[]
    for face in faces:
        point=np.asarray(face.representative_point().coords[0])
        if sum(winding(r,point) for r in rings)!=0:parts.append(face)
    g=v.polygonal(S.union_all(parts))
    if g.is_empty or not g.is_valid:raise ValueError("invalid normalized font region")
    return g

def graph_components(g):
    groups=[]
    unseen=set(range(len(g.nodes)))
    while unseen:
        seen={min(unseen)}
        while True:
            new=seen|{j for i,j in g.edges if i in seen}|{i for i,j in g.edges if j in seen}
            if new==seen:break
            seen=new
        groups.append(sorted(seen));unseen-=seen
    return groups

def replay_axes(ink,stages):
    size=sr.SIZES[-1];mask=stages[-1][0]
    physical=sr.chain.inverse_frame(ink,size)
    chains,points=sr.sk._chains(mask)
    isolated=[p for p in sorted(points) if not sr.sk._neighbors(p,points)]
    state=free.State();lookup={}
    for chain in chains:
        for section in ic.sections(physical(chain)):
            for _,p in v.curves.fit_arc(section,.18):
                keys=[tuple(np.round(p[k],8)) for k in (0,-1)]
                if keys[0]==keys[1]:continue
                ends=tuple(lookup.get(z) for z in keys)
                state,ids=state.insert(p,[RADIUS,RADIUS],ends)
                lookup.update(zip(keys,ids))
    return state,len(isolated)

def signed_field(native,mesh,target):
    points,tri=mesh
    inside=S.contains_xy(target,points)
    distance=S.distance(S.points(points),target.boundary)
    values=np.where(inside,distance,-distance)
    return native.region(points,tri,values,0.)

def region_rows(target,g):
    return {"topology":list(v.curves.topology(g)),
            "relative_symmetric_difference":float(target.symmetric_difference(g).area/target.area),
            "hausdorff":float(target.hausdorff_distance(g)) if not g.is_empty else None}

def compare_stages(target,reconstructed):
    rows={}
    for size,tt,rr in zip(sr.SIZES,target,reconstructed):
        for kind,t,r in zip(("raw","minimized"),tt,rr):
            t=np.asarray(t,bool);r=np.asarray(r,bool)
            rows[f"{size}/{kind}"]={
                "target_topology":list(sr.sk.topology(t)),
                "replay_topology":list(sr.sk.topology(r)),
                "pixel_iou":float(np.count_nonzero(t&r)/max(1,np.count_nonzero(t|r)))}
    return rows

def audit_one(target,native,meshes):
    ink=v.raster(v.path(target),c.CFG["analysis_px"])
    body=sr.body_rows(ink,a.ADV)
    record={"target_topology":list(v.curves.topology(target)),
            "target_body":body,
            "connected_body_excluded":bool(v.curves.topology(target)[0]!=1 or
                body["native_components"]!=1 or any(z["components"]!=1 for k,z in body["views"].items() if k.endswith("/0.0")))}
    target_stages=None;state=free.State()
    try:
        target_stages=v.engine.observer_skeleton_stages(ink,c.CFG)
        state,isolated=replay_axes(ink,target_stages)
        record["axis_replay"]={"nodes":len(state.graph.nodes),"edges":len(state.graph.edges),
            "components":len(graph_components(state.graph)),"isolated_extracted_samples":isolated,
            "nonempty":bool(state.graph.edges)}
    except (ValueError,v.engine.InvalidGeometry,S.errors.GEOSException) as exc:
        record["axis_replay"]={"error":str(exc)}
    base=state.region();record["axis_only"]=region_rows(target,base)
    meshes_out={};fine=None;fine_stages=None
    for spacing,mesh in zip(SPACINGS,meshes):
        patch=signed_field(native,mesh,target)
        # From the actual replayed axes, restore missing ink and remove
        # surplus ink through the same independent signed operations.
        final=state.surgery(patch.difference(base),base.difference(patch))
        g=final.region()
        if g.symmetric_difference(patch).area>1e-8:
            raise ValueError("signed surgery failed exact region algebra")
        z=region_rows(target,g)
        z["signed_added_area"]=float(final.added.area)
        z["signed_cut_area"]=float(final.cut.area)
        z["same_region_topology"]=z["topology"]==record["target_topology"]
        try:
            stages=v.engine.observer_skeleton_stages(v.raster(v.path(g),c.CFG["analysis_px"]),c.CFG)
            z["skeletons"]=compare_stages(target_stages,stages) if target_stages is not None else None
            if state.graph.edges:
                d=a.describe(state.graph,allow_disconnected=True,region_override=g)
                z["unchanged_physical_guards"]=[k for _,k in a.geometry_failures([d],
                    {**a_limits(),"generated_peripheral":[a_limits()["generated_peripheral"][0]]})]
            else:z["unchanged_physical_guards"]=None
        except (ValueError,v.engine.InvalidGeometry,S.errors.GEOSException) as exc:
            stages=None;z["extraction_error"]=str(exc)
        meshes_out[str(spacing)]=z
        fine=g;fine_stages=stages
    record["signed_replay"]=meshes_out
    return record,(target,state.graph,fine,target_stages,fine_stages)

def a_limits():
    import structural_support_constructor as support
    return support.LIMITS

def glyph_image(g,size=96):
    if g.is_empty:return Image.new("L",(size,size),255)
    return Image.fromarray(np.uint8(np.rint((1-v.raster(v.path(g),size))*255)))

def gallery(family,items,out):
    # Each reference and actual replay shown side by side, no synthesized alphabet.
    cols=8;rows=(len(items)+cols-1)//cols
    tile=116
    image=Image.new("L",(cols*tile*2,32+rows*tile),255)
    axes=Image.new("L",(cols*tile,32+rows*tile),255)
    draw=ImageDraw.Draw(image);da=ImageDraw.Draw(axes)
    draw.text((8,8),family+" - target (left), free-state signed replay (right)",fill=0)
    da.text((8,8),family+" - replayed generating axes",fill=0)
    for i,(label,entry) in enumerate(items):
        g,graph,q,ts,rs=entry;x=(i%cols)*tile*2;y=32+(i//cols)*tile
        image.paste(glyph_image(g),(x+6,y))
        image.paste(glyph_image(q),(x+tile+6,y))
        draw.text((x+6,y+97),label,fill=0)
        xx=(i%cols)*tile;da.text((xx+6,y+97),label,fill=0)
        for p,_ in a.curves(graph):
            da.line([tuple(z) for z in v.curves.flatten(p,.02)*4+[xx+6,y]],fill=0,width=1)
    name=family.lower().replace(" ","-")
    image.save(out/f"{name}-reference-replay.png")
    axes.save(out/f"{name}-axes.png")
    for j,size in enumerate(sr.SIZES):
        for k,kind in enumerate(("raw","minimized")):
            image=Image.new("L",(cols*160,32+rows*92),255);draw=ImageDraw.Draw(image)
            draw.text((8,8),f"{family} - {size}px {kind}: target / replay",fill=0)
            for i,(label,(_,_,_,ts,rs)) in enumerate(items):
                x=i%cols*160;y=32+i//cols*92
                for n,st in enumerate((ts,rs)):
                    if st is not None:
                        mask=st[j][k]
                        image.paste(Image.fromarray(np.uint8(255-255*mask)),(x+n*78,y))
                draw.text((x+4,y+69),label,fill=0)
            image.save(out/f"{name}-{kind}-{size}.png")

def main(out):
    out=Path(out);out.mkdir(parents=True,exist_ok=True)
    expected=json.loads((ROOT/"environment.json").read_text())["fonts"]
    native=v.Native(24,24);meshes=[native.mesh(s) for s in SPACINGS]
    result={"status":"LATIN_SHAPE_ACCESS_CONTROLS_ONLY","source_commit":os.environ.get("GITHUB_SHA"),
            "alphabet_generated":False,"formal_synthesis_authorized":False,"protected_outcomes_read":False,
            "historical_seed_used":False,"reference_used_for_synthesis":False,
            "target_conditioned":True,"autonomous_search_tested":False,"labels":LABELS,
            "spacings":SPACINGS,"normalization_span":SPAN,"fonts":{}}
    for family in FAMILIES:
        filename=Path(subprocess.check_output(["fc-match","-f","%{file}",family],text=True))
        digest=hashlib.sha256(filename.read_bytes()).hexdigest()
        if digest!=expected[family]["sha256"]:raise ValueError("font hash mismatch "+family)
        records={};items=[]
        with TTFont(filename) as font:
            cmap=font.getBestCmap();glyphset=font.getGlyphSet()
            for label in LABELS:
                try:
                    target=reference(glyphset,cmap[ord(label)])
                    row,entry=audit_one(target,native,meshes)
                    records[label]=row;items.append((label,entry))
                except (ValueError,v.engine.InvalidGeometry,S.errors.GEOSException) as exc:
                    records[label]={"error":str(exc)}
                print(family,label,flush=True)
        gallery(family,items,out)
        result["fonts"][family]={"sha256":digest,"controls":records}
        (out/"summary.json").write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")
    result["limits"]=[
        "Actual reference outlines are target-conditioned geometric controls, not proposed identities or synthesis seeds.",
        "Free curve replay and sampled independent signed-region surgery measure access, not spontaneous generation.",
        "Finite meshes and optical extraction may erase details; report actual topology and discrepancy without inventing a human-performance threshold.",
        "Current connected-only constructor cannot reach disconnected targets; other failed fixed-pose guard witnesses do not establish global impossibility.",
        "No formal gate changes, recognition, letter mapping or width optimization."
    ]
    (out/"summary.json").write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")

if __name__=="__main__":
    main(sys.argv[1])
