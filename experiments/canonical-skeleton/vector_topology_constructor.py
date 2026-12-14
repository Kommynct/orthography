"""Phase207: explicit filled vector regions and bounded topology transactions."""
import hashlib
import io
import json
import math
import os
from pathlib import Path
import sys

import cairosvg
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi
import shapely as S
from shapely import affinity
from shapely.geometry import Point, Polygon
import constructive_information as c
import configural_constructor as x
import engine
import skeleton_geometry as sk
import visible_skeleton as old

ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT/"phase112"),str(ROOT/"phase114")]
from signed_region import Native, polygonal, rings_of
import curve_regions as curves

SEED=2026121408
STEPS=4
ARMS=("add","repaired_add","repaired_signed")
TOL=.04
FINE_TOL=.01

def sweep(points,radii,tol=TOL):
    """Bound center/radius deviation from piecewise linear interpolation."""
    p,r=np.asarray(points,float),np.asarray(radii,float)
    if p.shape!=(4,2) or r.shape!=(4,) or min(r)<=0:
        raise ValueError("invalid sweep")
    pending=[(p,r)]
    pieces=[]
    q=max(4,math.ceil(math.pi/(4*math.acos(1-min(.99,tol/(2*max(r)))))))
    while pending:
        a,b=pending.pop()
        line=np.asarray(c.line(a[0],a[-1]))
        lr=np.linspace(b[0],b[-1],4)
        error=float(np.max(np.linalg.norm(a-line,axis=1)+abs(b-lr)))
        if error>tol/2:
            l,h=x.split_cubic(a,.5)
            u,v=x.split_cubic(b,.5)
            pending.extend(((h,v),(l,u)))
            continue
        disks=[Point(*z).buffer(float(radius),quad_segs=q) for z,radius in ((a[0],b[0]),(a[-1],b[-1]))]
        pieces.append(S.union_all(disks).convex_hull)
    return polygonal(S.union_all(pieces))

def vectorize(shape,tol=TOL):
    if shape.edits:
        raise ValueError("sampled Phase205 edits are not exact vector state")
    parts=[sweep(np.asarray(p)+12,r,tol) for p,r in shape.sweeps]
    return polygonal(S.union_all(parts)) if parts else Polygon()

def path(g):
    def ring(r):
        p=np.asarray(r.coords)
        return "M "+" L ".join(" ".join(format(float(v),".17g") for v in point) for point in p[:-1])+" Z"
    return " ".join(ring(r) for p in S.get_parts(S.orient_polygons(g)) if not p.is_empty for r in (p.exterior,*p.interiors))

def svg(data):
    return '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24"><path fill="black" fill-rule="nonzero" d="'+data+'"/></svg>'

def raster(data,n):
    png=cairosvg.svg2png(bytestring=svg(data).encode(),output_width=n,output_height=n)
    return np.asarray(Image.open(io.BytesIO(png)).convert("RGBA"),float)[:,:,3]/255

def exact_area(g,n):
    scale=24/n
    y,z=np.indices((n,n))
    boxes=S.box(z.ravel()*scale,y.ravel()*scale,(z.ravel()+1)*scale,(y.ravel()+1)*scale)
    return (S.area(S.intersection(boxes,g))/scale**2).reshape(n,n)

def export(g):
    """Adaptive line/cubic fit from explicit geometry, with exact polygon fallback."""
    base=path(g)
    try:
        fitted,attempts=curves.safe_fit(g,.09,.004)
        fine=curves.region(fitted,.001)
        diff=float(g.symmetric_difference(fine).area)
        candidate=curves.path_data(fitted)
    except (ValueError,S.errors.GEOSException) as exc:
        fitted,attempts,fine,diff,candidate=[],[{"unavailable":str(exc)}],g,None,base
    rows={}
    reasons=[]
    if diff is None or not fine.is_valid or curves.topology(g)!=curves.topology(fine):
        reasons.append("fit_invalid_or_topology")
    elif diff>max(.05,.002*g.area):
        reasons.append("fit_geometry")
    for n in (12,18,24,48):
        a=raster(base,n)
        b=raster(candidate,n)
        rows[str(n)]={"fit_mean_abs":float(np.mean(abs(a-b))),
                      "fit_max_abs":float(np.max(abs(a-b))),
                      "polygon_vs_exact_area_mae":float(np.mean(abs(a-exact_area(g,n))))}
        if rows[str(n)]["fit_mean_abs"]>.002 or rows[str(n)]["fit_max_abs"]>.12:
            reasons.append("fit_native_"+str(n))
    # Conservative export parity: an accepted fit retains the exact same
    # minimized masks that the constructor scored, not merely topology.
    if not reasons:
        oldst=engine.observer_skeleton_stages(raster(base,112),c.CFG)
        try:
            newst=engine.observer_skeleton_stages(raster(candidate,112),c.CFG)
            if any(not np.array_equal(a[1],b[1]) for a,b in zip(oldst,newst)):
                reasons.append("fit_minimized_changed")
        except (engine.InvalidGeometry,ValueError):
            reasons.append("fit_extraction")
    use=not reasons
    data=candidate if use else base
    actual=fine if use else g
    for n in (12,18,24,48):
        rows[str(n)]["selected_vs_exact_area_mae"]=float(np.mean(abs(raster(data,n)-exact_area(actual,n))))
    return data,{"used_curve_fit":use,"fit_attempts":attempts,"fit_symmetric_difference":diff,
                 "fallback_reasons":reasons,"selected_topology":list(curves.topology(actual)),
                 "polygon_vertices":sum(len(r) for part in rings_of(g) for r in part),
                 "fitted_segments":sum(len(r) for part in fitted for r in part),
                 "native":rows}

def reachability(native):
    # Test geometry access, not a glyph family assignment or a synthesis seed.
    shapes=c.reachability()
    result={}
    for label in ("variable_radius","junction","closed","disconnected"):
        a,b=vectorize(shapes[label]),vectorize(shapes[label],FINE_TOL)
        result[label]={"geometry":a,"fine_topology":curves.topology(b),
                       "symmetric_difference":float(a.symmetric_difference(b).area),
                       "hausdorff":float(a.hausdorff_distance(b))}
    ring=result["closed"]["geometry"]
    points,tri=native.meshes[1]
    # Phase112 signed finite-region machinery can act anywhere, including interior.
    def region(center,radius):
        return native.region(points,tri,radius-np.linalg.norm(points-center,axis=1),0.)
    filled=polygonal(ring.union(region(np.array([12,12]),5.5)))
    cut=polygonal(filled.difference(region(np.array([12,12]),2.5)))
    line_shape=result["variable_radius"]["geometry"]
    sever=polygonal(line_shape.difference(sweep(c.line([8,16],[16,8]),[1.1]*4)))
    for label,g in (("filled",filled),("cut",cut),("severed",sever)):
        result[label]={"geometry":g}
    return result

def boundary_samples(g,rng,n=24):
    edges=[]
    for part in rings_of(g):
        for ring in part:
            edges.extend(zip(ring,np.roll(ring,-1,axis=0)))
    a,b=np.asarray(edges).transpose(1,0,2)
    length=np.linalg.norm(b-a,axis=1)
    if not length.sum():
        raise ValueError("empty boundary")
    k=rng.choice(len(a),n,p=length/length.sum())
    t=rng.random(n)[:,None]
    return a[k]*(1-t)+b[k]*t

def distances(g,p):
    return np.asarray([g.distance(Point(*v)) for v in p])

def patch(own,rival,advance,rng,kind,native):
    sites=boundary_samples(own,rng)
    allowed=rng.uniform([12-advance/2+1.8,3.5],[12+advance/2-1.8,20.5],(32,2))
    own_d,other_d=distances(own,allowed),distances(rival,allowed)
    center_weight=np.exp(-np.sum(((allowed-12)/[advance/2,10])**2,axis=1))
    gain=np.minimum(own_d,other_d)*center_weight
    if kind=="field":
        # General signed continuous proposal from an unstructured integration
        # mesh; potential extends beyond the existing medial-axis topology.
        points,tri=native.meshes[1]
        k=int(np.argmax(gain))
        target=allowed[k]
        common=sites[int(np.argmin(distances(rival,sites)))]
        values=np.exp(-np.sum((points-target)**2,axis=1)/9)-np.exp(-np.sum((points-common)**2,axis=1)/9)
        add=native.region(points,tri,values,.30)
        cut=native.region(points,tri,-values,.30)
        return add,cut
    if kind=="bridge":
        # Close/rearrange the gap between two arbitrary boundary sites.
        a,b=np.meshgrid(np.arange(len(sites)),np.arange(len(sites)),indexing="ij")
        p,q=sites[a.ravel()],sites[b.ravel()]
        length=np.linalg.norm(p-q,axis=1)
        mid=(p+q)/2
        good=(length>=4)&(length<=14)
        merit=distances(own,mid)*np.exp(-np.sum(((mid-12)/[advance/2,10])**2,axis=1))
        if good.any():
            k=int(np.argmax(np.where(good,merit,-1)))
            start,end=p[k],q[k]
        else:
            start,end=sites[0],allowed[int(np.argmax(gain))]
    elif kind=="cut":
        start=sites[int(np.argmin(distances(rival,sites)))]
        center=np.array([own.centroid.x,own.centroid.y])
        end=center+(center-start)*.8
    else:
        end=allowed[int(np.argmax(gain))]
        start=sites[int(np.argmin(np.linalg.norm(sites-end,axis=1)))]
    controls=np.asarray(c.line(start,end))
    delta=end-start
    perp=np.array([-delta[1],delta[0]])/max(np.linalg.norm(delta),1e-8)
    controls[1:3]+=rng.uniform(-2,2)*perp
    region=sweep(controls,[1.10]*4)
    return (Polygon(),region) if kind=="cut" else (region,Polygon())

def transaction(g,add,cut,allow_cut):
    v=g.union(add)
    if allow_cut:
        v=v.difference(cut)
    return polygonal(v)

def repair(g,advance):
    if g.is_empty:
        return g
    x0,y0,x1,y1=g.bounds
    # Only feasibility restoration: common isotropic scale, translation.
    # No distinctiveness is credited for either.
    f=min(1.,(advance-1.5)/max(x1-x0,1e-9),20./max(y1-y0,1e-9),math.sqrt(74.5/max(g.area,1e-9)))
    g=affinity.scale(g,xfact=f,yfact=f,origin="centroid")
    x0,y0,x1,y1=g.bounds
    lo,hi=12-advance/2+.75,12+advance/2-.75
    dx=float(np.clip(12-g.centroid.x,lo-x0,hi-x1))
    dy=float(np.clip(12-g.centroid.y,2-y0,22-y1))
    return polygonal(affinity.translate(g,xoff=dx,yoff=dy))

def describe(g,advance,initial):
    if g.is_empty or not g.is_valid:
        return None,"empty_or_invalid"
    a=raster(path(g),112)
    q=c.quality(a)
    x0,y0,x1,y1=g.bounds
    if x0<12-advance/2+.65 or x1>12+advance/2-.65 or y0<1.5 or y1>22.5:
        return None,"extent"
    if q["area"]<.75*initial["area"] or q["span"]<.82*initial["span"]:
        return None,"body_loss"
    if q["area"]>75 or q["center"]>=2.4:
        return None,"mass_or_center"
    traces=[]
    try:
        stages=engine.observer_skeleton_stages(a,c.CFG,traces)
    except (engine.InvalidGeometry,ValueError):
        return None,"extraction"
    result=[]
    coverage=[]
    for (raw,mini),trace in zip(stages,traces):
        pts=np.argwhere(mini)[:,::-1]
        if len(pts)<2:
            return None,"degenerate_minimized"
        z=old.point_vectors(pts,x.FINE)
        ref=old.point_vectors(pts,x.IDENTITY)[0]
        result.append((ref,z,(z*z)@x.WINDOWS))
        # Distinguish unmodeled source material from modeled traces; no score
        # obtained by silently assigning zero cost to loops or short paths.
        chains,points=sk._chains(raw)
        steps=[s for ch in trace.get("chains",[]) for s in ch.get("steps",[])]
        coverage.append({"raw_chains":len(chains),"raw_points":len(points),
                         "trace_chains":len(trace.get("chains",[])),
                         "primitives":len(steps),"rejected":sum(not s["accepted"] for s in steps),
                         "accepted_cost":sum(s["cost"] for s in steps if s["accepted"]),
                         "fallback":trace.get("fallback"),
                         "minimized_topology":list(sk.topology(mini))})
    return {"ink":a,"geometry":q,"stages":stages,"vectors":result,"mdl":coverage},None

def rank(rr,desc):
    # Keep distributed contrast primary; cohesion is a secondary tie-break,
    # not a topology quota or a substitute for any legacy collision gate.
    return (*x.key(rr),-sum(max(0,d["geometry"]["components"]-1) for d in desc))

def pack(rr,ds,gs):
    return {"rows":rr,"geometry":[d["geometry"] for d in ds],
            "vector_topology":[list(curves.topology(g)) for g in gs],
            "mdl":[d["mdl"] for d in ds]}

def solve(initial,advance,arm,native,seed):
    rng=np.random.default_rng(seed)
    gs=tuple(vectorize(s) for s in initial)
    baseline=[c.quality(raster(path(g),112)) for g in gs]
    ds=[describe(g,advance,q)[0] for g,q in zip(gs,baseline)]
    if any(d is None for d in ds):
        raise ValueError("initial vector control unavailable")
    rr=x.rows(ds)
    trace=[pack(rr,ds,gs)]
    rejected={}
    accepted=[]
    for step in range(STEPS):
        i,j=min(rr,key=lambda r:min(r["attenuated"]))["pair"]
        best=(rank(rr,ds),gs,ds,rr,None)
        for a,b in (("extend","extend"),("bridge","extend"),("cut","bridge"),("field","field")):
            new=list(gs)
            for k,l,kind in ((i,j,a),(j,i,b)):
                if arm!="repaired_signed" and kind=="cut":
                    kind="extend"
                add,cut=patch(gs[k],gs[l],advance,rng,kind,native)
                new[k]=transaction(gs[k],add,cut,arm=="repaired_signed")
                if arm!="add":
                    new[k]=repair(new[k],advance)
            ds2=list(ds)
            failure=None
            for k in (i,j):
                ds2[k],why=describe(new[k],advance,baseline[k])
                if why:
                    failure=why
                    break
            if failure:
                rejected[failure]=rejected.get(failure,0)+1
                continue
            r=x.rows(ds2)
            k=rank(r,ds2)
            if k>best[0]:
                best=(k,tuple(new),ds2,r,[a,b])
        _,gs,ds,rr,op=best
        accepted.append(op)
        trace.append(pack(rr,ds,gs))
    exports=[]
    for g in gs:
        p,e=export(g)
        exports.append({"path":p,"report":e,"exact_polygon":path(g)})
    comparisons=[]
    for i in range(len(gs)):
        for j in range(i+1,len(gs)):
            comparisons.append({"pair":[i,j],"legacy":c.compare_masks(raster(exports[i]["path"],112),
                                                                         raster(exports[j]["path"],112))})
    return exports,{"evaluations":STEPS*4,"rejected":rejected,"accepted_operators":accepted,
                    "trace":trace,"exports":exports,"final_comparison":comparisons}

def charts(groups,out):
    ink=Image.new("L",(220+3*120,34+len(groups)*120),255)
    mini=Image.new("L",(220+3*3*70,34+len(groups)*78),255)
    di,dm=ImageDraw.Draw(ink),ImageDraw.Draw(mini)
    di.text((8,8),"Phase207 exact vector controls",fill=0)
    dm.text((8,8),"Extracted minimized axes: 14 / 18 / 24 px",fill=0)
    for row,(name,paths) in enumerate(groups):
        y=34+row*120
        yy=34+row*78
        di.text((8,y),name,fill=0)
        dm.text((8,yy),name,fill=0)
        for i,p in enumerate(paths):
            a=raster(p,112)
            ink.paste(Image.fromarray(np.uint8(np.rint((1-a)*255))),(220+i*120,y))
            try:
                stages=engine.observer_skeleton_stages(a,c.CFG)
            except (engine.InvalidGeometry,ValueError):
                dm.text((220+i*210,yy),"unavailable",fill=0)
                continue
            for j,(_,m) in enumerate(stages):
                mini.paste(Image.fromarray(np.uint8(255-255*m)),(220+i*210+j*70,yy))
    ink.save(out/"controls.png")
    mini.save(out/"minimized-controls.png")

def main(out):
    out=Path(out)
    out.mkdir(parents=True,exist_ok=True)
    native=Native(24,24)
    result={"status":"VECTOR_TOPOLOGY_CONTROLS_UNQUALIFIED","source_commit":os.environ.get("GITHUB_SHA"),
            "seed":SEED,"formal_synthesis_authorized":False,"full_alphabet_generated":False,
            "historical_seed_used":False,"protected_outcomes_read":False,"legacy_threshold":c.LIMIT,
            "reachability":{},"interventions":{}}
    groups=[]
    for label,v in reachability(native).items():
        g=v.pop("geometry")
        data=path(g)
        result["reachability"][label]={**v,"topology":list(curves.topology(g)),
                                        "area":float(g.area),"path":data}
        groups.append((label,[data]))
    for k,initial in enumerate(c.control_set()):
        groups.append((f"{k}/initial",[path(vectorize(s)) for s in initial]))
        for advance in (18,22):
            for arm in ARMS:
                name=f"{k}/{advance}/{arm}"
                exports,r=solve(initial,advance,arm,native,SEED+k)
                result["interventions"][name]=r
                groups.append((name,[e["path"] for e in exports]))
                print("Completed "+name,flush=True)
                (out/"partial.json").write_text(json.dumps(result,allow_nan=False)+"\n")
    charts(groups,out)
    (out/"partial.json").unlink()
    result["files"]={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(out.glob("*.png"))}
    (out/"summary.json").write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")

if __name__=="__main__":
    main(sys.argv[1])
