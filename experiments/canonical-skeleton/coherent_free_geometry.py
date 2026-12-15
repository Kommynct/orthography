"""Phase227: measured correspondence of independently generated axes and ink.

All reconciliation is an explicit geometry-changing proposal, not a hidden
post-hoc axis certificate. Independent filled/cut regions remain available.
"""
from itertools import product
import math

import numpy as np
from scipy.spatial import cKDTree
import shapely as S
from shapely.geometry import GeometryCollection, LineString, Point, Polygon, MultiPolygon

import autonomous_free_geometry as q

a=q.a
v=q.v
sr=q.sr
FIT_TOL=.18
EROSION=.35*24/min(sr.SIZES)
OPS=("reconcile_raw","reconcile_minimized","coupled_deform","sweep_only")

def sampled(chains,isolated):
    mids=[];weights=[];objects=[]
    for p in chains:
        p=np.asarray(p,float)
        if len(p)<2:continue
        ds=np.linalg.norm(np.diff(p,axis=0),axis=1)
        mids.extend((p[:-1]+p[1:])*.5);weights.extend(ds)
        objects.append(LineString(p))
    for point in isolated:
        mids.append(point);weights.append(24/q.c.CFG["analysis_px"])
        objects.append(Point(point))
    if not mids or sum(weights)<=0:raise ValueError("empty physical skeleton")
    return np.asarray(mids),np.asarray(weights),GeometryCollection(objects)

def actual_samples(ink,size,mask):
    chains,points=sr.sk._chains(mask)
    physical=a.vc.inverse_frame(ink,size)
    degrees=[len(sr.sk._neighbors(p,points)) for p in sorted(points)]
    isolated=[physical(p) for p in sorted(points) if not sr.sk._neighbors(p,points)]
    sample=sampled([physical(ch) for ch in chains],isolated)
    return sample,{"junction_pixels":sum(k>=3 for k in degrees),
                   "terminal_pixels":sum(k==1 for k in degrees),
                   "isolated_pixels":sum(k==0 for k in degrees),
                   "topology":list(sr.sk.topology(mask))}

def directed(one,two):
    p,w,_=one
    d=S.distance(S.points(p),two[2])
    return {"rms":float(np.sqrt(np.average(d*d,weights=w))),"max":float(d.max())}

def bilateral(one,two):
    return {"a_to_b":directed(one,two),"b_to_a":directed(two,one)}

def worst_rms(row):
    return max(z["rms"] for z in row.values())

def coherence(s,d):
    z=d["region"]
    # Measure fragility at the existing mild erosion physical scale. These
    # operations never edit or remove components of the actual candidate.
    opened=z.buffer(-EROSION).buffer(EROSION)
    closed=z.buffer(EROSION).buffer(-EROSION)
    result={"morphology":{"opening_loss_fraction":float(z.difference(opened).area/z.area),
                          "closing_fill_fraction":float(closed.difference(z).area/z.area),
                          "radius":EROSION},
            "actual_views":{},"raw_minimized":{},"axis":None}
    generated=None
    if s.graph.edges:
        lines=[v.curves.flatten(p,v.FINE_TOL) for p,r in a.curves(s.graph)]
        generated=sampled(lines,[])
        sweep=a.region(s.graph,v.FINE_TOL,allow_disconnected=True)
        unsupported=sum(line.difference(z).length for line in generated[2].geoms)
        total=sum(line.length for line in generated[2].geoms)
        result["axis"]={"unsupported_length_fraction":float(unsupported/total),
                        "missing_sweep_ink_fraction":float(z.difference(sweep).area/z.area),
                        "extra_sweep_ink_fraction":float(sweep.difference(z).area/sweep.area),
                        "sweep_discrepancy":q.sr.affine.distance(z,sweep),
                        "sweep_topology":list(v.curves.topology(sweep)),
                        "region_topology":list(v.curves.topology(z)),
                        "correspondence":{}}
    for size,(raw,mini) in zip(sr.SIZES,d["stages"]):
        x,xx=actual_samples(d["ink"],size,raw)
        y,yy=actual_samples(d["ink"],size,mini)
        result["actual_views"][f"{size}/raw"]=xx
        result["actual_views"][f"{size}/minimized"]=yy
        result["raw_minimized"][str(size)]=bilateral(x,y)
        if generated is not None:
            result["axis"]["correspondence"][f"{size}/raw"]=bilateral(generated,x)
            result["axis"]["correspondence"][f"{size}/minimized"]=bilateral(generated,y)
    return result

def reconcile(s,d,kind):
    # Use ONLY the current freshly constructed body's own extracted axis.
    # Fit every chain, including cycles and detached chains; do not silently
    # delete isolated samples or compensate the new sweep with the old ink.
    index=0 if kind=="raw" else 1
    mask=d["stages"][-1][index]
    chains,points=sr.sk._chains(mask)
    if any(not sr.sk._neighbors(p,points) for p in points):
        raise ValueError("isolated extracted sample; sweep refit unavailable")
    physical=a.vc.inverse_frame(d["ink"],sr.SIZES[-1])
    out=q.f.State(precision=s.precision);lookup={}
    boundary=d["region"].boundary
    radii=[]
    for ch in chains:
        for section in q.ic.sections(physical(ch)):
            for _,controls in v.curves.fit_arc(section,FIT_TOL):
                p=np.asarray(controls,float).copy()
                keys=[tuple(np.round(p[k],8)) for k in (0,-1)]
                if keys[0]==keys[1]:raise ValueError("degenerate fitted arc")
                ends=[lookup.get(k) for k in keys]
                rr=[]
                for j,idx in enumerate((0,-1)):
                    radius=float(boundary.distance(Point(p[idx])))
                    radii.append(radius)
                    if ends[j] is not None:
                        p[idx]=out.graph.nodes[ends[j],:2]
                        rr.append(out.graph.nodes[ends[j],2])
                    else:rr.append(float(np.clip(radius,.85,1.50)))
                out,ids=out.insert(p,rr,tuple(ends))
                lookup.update(zip(keys,ids))
    if not out.graph.edges:raise ValueError("no reconstructed generating paths")
    return q.center(out),{"source_view":f"{sr.SIZES[-1]}/{kind}",
                          "unclipped_distance_radius_range":[min(radii),max(radii)],
                          "fitted_edges":len(out.graph.edges),
                          "retained_old_signed_patches":False}

def transport(g,tree,delta):
    if g.is_empty:return g
    def ring(r):
        points=np.asarray(r.coords,float)[:-1]
        distances,indices=tree.query(points,k=min(4,len(delta)))
        if distances.ndim==1:distances=distances[:,None];indices=indices[:,None]
        weights=1./np.maximum(distances,1e-8)**2
        weights/=weights.sum(axis=1,keepdims=True)
        return points+np.sum(weights[:,:,None]*delta[indices],axis=1)
    parts=[Polygon(ring(p.exterior),[ring(r) for r in p.interiors]) for p in S.get_parts(g)]
    result=parts[0] if len(parts)==1 else MultiPolygon(parts)
    if not result.is_valid:raise ValueError("coupled boundary deformation invalid")
    return result

def coupled_deform(s,k,trees,step):
    if not s.graph.edges or (s.added.is_empty and s.cut.is_empty):return None
    h=q.deform(s,k,trees,False,step)
    before=a.dense(s.graph);after=a.dense(h.graph)
    tree=cKDTree(before);delta=after-before
    return q.center(q.f.State(h.graph,transport(s.added,tree,delta),
                             transport(s.cut,tree,delta),s.precision))

def edit(group,i,k,op,trees,step):
    s=group[i]["s"];d=group[i]["d"]
    if op.startswith("reconcile_"):
        return reconcile(s,d,op.split("_",1)[1])
    if op=="coupled_deform":
        return coupled_deform(s,k,trees,step),{"transported_signed_regions":True}
    if op=="sweep_only":
        if not s.graph.edges or (s.added.is_empty and s.cut.is_empty):return None,None
        return q.center(q.f.State(graph=s.graph,precision=s.precision)),{"explicit_signed_edit_removal":True}
    raise ValueError("unknown coherent operation")

def materialize(s,i,j,op):
    z=q.materialize(s,i,j,op)
    if z["d"] is None:return z
    try:
        z["record"]["coherence"]=coherence(s,z["d"])
    except (ValueError,S.errors.GEOSException) as exc:
        z["record"].update(decision="coherence_measurement_reject",error=str(exc))
        z["d"]=None
    return z

def rank(rows,records):
    phys=[r["physical"] for r in records]
    coh=[r["coherence"] for r in records]
    hard=[len(z["bad"]) for z in phys]
    vr=q.visible_rank(rows)
    ar=q.rank_values([z["similarity"] for z in rows if z["channel"]=="axis"])
    missing=sum(not z["generated_axis_present"] for z in phys)
    legacy=sum(len(z["legacy"] or []) for z in phys)
    axes=[z["axis"] for z in coh if z["axis"] is not None]
    # No reward for missing axes: explicit completeness precedes applicable
    # axis responses. Restore actual visible feasibility before preferences.
    # Each subsequent criterion is separate, never a weighted score.
    return (max(hard),sum(hard),vr[0],vr[1],missing,ar[0],ar[1],
            legacy,max(z["cohesion"][0] for z in phys),
            max(z["cohesion"][1] for z in phys),
            max((z["unsupported_length_fraction"] for z in axes),default=0.),
            max((z["sweep_discrepancy"] for z in axes),default=0.),
            max((worst_rms(w) for z in axes for w in z["correspondence"].values()),default=0.),
            max(worst_rms(w) for z in coh for w in z["raw_minimized"].values()),
            max(z["morphology"]["opening_loss_fraction"] for z in coh),
            max(z["morphology"]["closing_fill_fraction"] for z in coh),
            max(z["radial"] for z in phys),vr[2],ar[2],vr[3],ar[3])

def ranked_choices(options,table,baseline,base_rows):
    old=None if baseline is None else rank(base_rows,[z["record"] for z in baseline])
    ranked=[]
    for choice in product(*(range(len(z)) for z in options)):
        if baseline is not None and not any(choice):continue
        rr=q.group_rows(table,choice)
        records=[options[i][j]["record"] for i,j in enumerate(choice)]
        k=rank(rr,records)
        if old is not None:
            if k>=old:continue
            # Never trade away an already feasible full structural family.
            if old[2]==0 and k[2]>0:continue
            if old[4]==old[5]==0 and (k[4]>0 or k[5]>0):continue
            if old[7]==0 and old[4]==0 and (k[7]>0 or k[4]>0):continue
        ranked.append((k,choice))
    ranked.sort()
    return ranked

def group_summary(group,rows,w):
    z=q.group_summary(group,rows,w)
    z["phase225_rank"]=z["rank"]
    z["rank"]=rank(rows,[x["record"] for x in group])
    z["coherence"]=[x["record"]["coherence"] for x in group]
    return z
