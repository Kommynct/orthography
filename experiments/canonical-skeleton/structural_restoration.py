"""Phase212 structural feasibility: exact exported ink, skeletons and transforms.

Development guard interface, not a human observer. All old gates remain separate.
No new glyph generation in this module; archived shapes are negative controls only.
"""
from itertools import combinations
import json
from pathlib import Path
import sys

import numpy as np
from scipy import ndimage as ndi

import constructive_information as c
import vector_topology_constructor as v
import visible_skeleton as old
import visible_chain_constructor as chain
import skeleton_geometry as sk
import affine_region_exchange as affine

HERE=Path(__file__).resolve().parent
SIZES=tuple(c.CFG["skeleton_observer_sizes_px"])
LIMIT=c.CFG["collision_threshold"]
EXACT_CONTROL_TOL=2e-6  # Phase210B exact polygon registration numerical tolerance.
STRUCT=np.ones((3,3),bool)


def radial_coordinates(points,advance):
    """Physical cell coordinates; never center-normalize away peripheral ink."""
    return (np.asarray(points,float)-[12.,12.])/[advance/2-2.,9.2]


def center_rows(points,weights,advance):
    p=radial_coordinates(points,advance)
    w=np.asarray(weights,float)
    if len(p)==0 or w.sum()<=0:
        raise ValueError("empty physical mass")
    r=np.linalg.norm(p,axis=1)
    return {"centroid_squared":float(np.sum(np.average(p,weights=w,axis=0)**2)),
            "radial_second_moment":float(np.average(r*r,weights=w)),
            "peripheral_excess":float(np.average(np.maximum(r-.55,0.)**2,weights=w))}


def center_gradient(basis,coeff):
    """Differentiable physical center weighting for continuous field proposals.

    Minimize Phase204-style radial excess, not centroid alone. Separate from
    the exact exported ink/axis rows, which must be reevaluated after any step.
    """
    a=np.asarray(coeff,float)
    radial=np.linalg.norm(basis.xy/[basis.advance/2-2.,9.2],axis=-1)
    cost=np.maximum(radial-.55,0.)**2
    value=[];gradient=[]
    for q in a:
        ink,J=basis.ink(q)
        mass=float(ink.sum())
        if mass<=0:
            raise ValueError("empty field needs collective activation")
        m=float(np.sum(cost*ink)/mass)
        value.append(m)
        gradient.append(np.einsum("hw,hwd->d",cost-m,J)/mass)
    return np.asarray(value),np.stack(gradient)


def body_rows(ink,advance):
    n=len(ink)
    y,x=np.indices(ink.shape,dtype=float)
    points=np.stack((x+.5,y+.5),axis=-1)*24/n
    rows={"ink_center":center_rows(points.reshape(-1,2),ink.ravel(),advance),
          "physical_area":float(ink.sum()*(24/n)**2),"views":{}}
    for size in SIZES:
        blur=c.CFG["simplification_blurs"][SIZES.index(size)]
        z=ndi.gaussian_filter(ink,n*blur/size)
        solid=z>c.CFG["threshold"]
        # Count and dominant mass at the actual viewing scale, and test
        # cohesion after mild physical erosion. Retained mass stays separate.
        for erosion in (0.,.35):
            mask=solid if not erosion else ndi.distance_transform_edt(solid)>n*erosion/size
            lab,k=ndi.label(mask,STRUCT)
            counts=np.bincount(lab.ravel())[1:]
            rows["views"][f"{size}/{erosion}"]={"components":int(k),
                "dominant_share":float(counts.max()/counts.sum()) if len(counts) else 0.,
                "retained_fraction":float(mask.sum()/max(1,solid.sum()))}
    solid=ink>.5
    _,k=ndi.label(solid,STRUCT)
    yy,xx=np.where(solid)
    rows["native_components"]=int(k)
    rows["span"]=float(max(np.ptp(xx),np.ptp(yy))*24/n) if len(xx)>1 else 0.
    return rows


def axis_rows(ink,mask,size,advance):
    """Map actual extracted graph back to the physical cell; arc-weight it."""
    physical=chain.inverse_frame(ink,size)
    chains,points=sk._chains(mask)
    samples=[];weights=[]
    for ch in chains:
        p=physical(ch)
        if len(p)<2:
            continue
        samples.extend((p[:-1]+p[1:])*.5)
        weights.extend(np.linalg.norm(np.diff(p,axis=0),axis=1))
    isolated=[p for p in sorted(points) if not sk._neighbors(p,points)]
    if isolated:
        samples.extend(physical(isolated))
        weights.extend([24/len(ink)]*len(isolated))
    if not samples:
        raise ValueError("vanishing extracted graph")
    return {**center_rows(samples,weights,advance),
            "chains":len(chains),"isolated":len(isolated),
            "arc_length":float(sum(weights)),
            "topology":list(sk.topology(mask))}


def skeleton_audit(inks,labels,advance):
    if len(inks)!=len(labels) or len(set(labels))!=len(labels) or len(labels)<2:
        raise ValueError("mismatched identities")
    expected=len(labels)*(len(labels)-1)//2
    stages=[];geometry={};missing=[]
    for label,ink in zip(labels,inks):
        geometry[label]=body_rows(ink,advance)
        try:
            ss=v.engine.observer_skeleton_stages(ink,c.CFG)
        except (v.engine.InvalidGeometry,ValueError) as exc:
            stages.append(None)
            missing.append({"id":label,"reason":str(exc)})
            continue
        stages.append(ss)
        geometry[label]["axes"]={}
        for size,(raw,mini) in zip(SIZES,ss):
            for kind,mask in (("raw",raw),("minimized",mini)):
                if mask.sum()<2:
                    missing.append({"id":label,"size":size,"kind":kind,"reason":"degenerate"})
                    continue
                geometry[label]["axes"][f"{size}/{kind}"]=axis_rows(ink,mask,size,advance)
    results={}
    for k,size in enumerate(SIZES):
        for mode,kind in enumerate(("raw","minimized")):
            ids=[i for i,s in enumerate(stages) if s is not None and s[k][mode].sum()>=2]
            matrix=np.full((len(labels),len(labels)),np.nan,np.float32)
            if len(ids)>1:
                refs=np.stack([old.point_descriptor(stages[i][k][mode],[(1.,1.,False,0)])[0] for i in ids])
                for j in ids:
                    _,z=old.point_descriptor(stages[j][k][mode],old.FINE)
                    matrix[ids,j]=(refs@z.T).max(1)
            sym=np.maximum(matrix,matrix.T)
            rows=[{"pair":[labels[i],labels[j]],"similarity":float(sym[i,j])}
                  for i,j in combinations(ids,2)]
            flags=[p for p in rows if p["similarity"]>LIMIT]
            results[f"{size}/{kind}"]={"expected":expected,"tested":len(rows),"flags":len(flags),
                "max":max((p["similarity"] for p in rows),default=None),
                "pairs":rows}
    # Fail closed on missing extraction/comparison. This is only the unchanged
    # fine visible-skeleton development check, not the full formal gate.
    passed=not missing and all(z["tested"]==expected and z["flags"]==0 for z in results.values())
    return {"fine_visible_skeleton_pass":passed,"missing":missing,"stages":results,
            "geometry":geometry,"threshold":LIMIT,"expected_pairs":expected}


def affine_audit(regions,labels):
    """Every pair in BOTH directions. No top-k shortcut for this guard."""
    rows=[]
    for i,j in combinations(range(len(labels)),2):
        result=affine.bidirectional(regions[i],regions[j],72)
        r=min(x["residual"] for x in result.values())
        rows.append({"pair":[labels[i],labels[j]],"residual":r,
                     "exact_control_tolerance_flag":r<=EXACT_CONTROL_TOL,"witnesses":result})
    return {"pairs":rows,"tested":len(rows),"expected":len(labels)*(len(labels)-1)//2,
            "exact_flags":sum(p["exact_control_tolerance_flag"] for p in rows),
            "limitation":"Bounded moment-whitened continuous search; exact-copy numerical tolerance only. Near similarity needs separate review."}


def evaluate_paths(paths,labels,advance,*,affine_check=True):
    regions=[affine.parse_path(p) for p in paths]
    inks=[v.raster(p,c.CFG["analysis_px"]) for p in paths]
    report=skeleton_audit(inks,labels,advance)
    # Rejected fixtures need not pay for expensive all-pair affine witnesses.
    # Missing witnesses are explicitly not evaluated, never a pass.
    report["affine"]=affine_audit(regions,labels) if affine_check else None
    return report


def structural_gate(report):
    """Do not activate optical/recognition refinement on failed prerequisites."""
    a=report.get("affine")
    return bool(report["fine_visible_skeleton_pass"] and a is not None and
                a["tested"]==a["expected"]==report["expected_pairs"] and a["exact_flags"]==0)


def restoration_priority(report,family):
    """Separate lexicographic repair priorities; no pooled admission score.

    These can guide bounded constraint restoration from an infeasible joint
    state. Prefer structure throughout, not only in a post-hoc audit.
    """
    if family=="skeleton":
        rows=list(report["stages"].values())
        excess=[max(0.,p["similarity"]-LIMIT) for s in rows for p in s["pairs"]]
        return (len(report["missing"])+sum(s["expected"]-s["tested"] for s in rows),
                max(excess,default=0.),sum(x>0 for x in excess),sum(excess))
    g=list(report["geometry"].values())
    if family=="cohesion":
        views=[z for q in g for z in q["views"].values()]
        return (max(q["native_components"] for q in g),
                max(z["components"] for z in views),
                1-min(z["dominant_share"] for z in views),
                sum(max(0,q["native_components"]-1) for q in g))
    if family=="center":
        centers=[q["ink_center"] for q in g]+[z for q in g for z in q.get("axes",{}).values()]
        return (max(z["peripheral_excess"] for z in centers),
                max(z["centroid_squared"] for z in centers),
                float(np.mean([z["peripheral_excess"] for z in centers])))
    raise ValueError("unknown structural priority")


def reader_trial_allowed(base,trial):
    """Structural prerequisites are noncompensable by reader improvement.

    Geometry remains a preference, not a universal component-count threshold:
    require nonregression of separate cohort-level cohesion/center priorities
    after a constructive feasible state is established.
    """
    return (structural_gate(base) and structural_gate(trial) and
            all(restoration_priority(trial,f)<=restoration_priority(base,f)
                for f in ("cohesion","center")))


def main(out):
    out=Path(out);out.mkdir(parents=True,exist_ok=True)
    archive=HERE/"results/adaptive-reader-diagnostic/adaptive-reader-diagnostic-20261214-01"
    p=json.loads((archive/"paths.json").read_text())
    old_report=json.loads((archive/"summary.json").read_text())
    r=evaluate_paths(p["paths"],p["labels"],p["advance"],affine_check=False)
    for name,row in r["stages"].items():
        prior=old_report["legacy"]["stages"][name]
        if row["flags"]!=prior["flags"] or row["tested"]!=prior["tested_pairs"]:
            raise ValueError("legacy negative-control replay mismatch: "+name)
    result={"status":"STRUCTURAL_RESTORATION_CONTROLS_ONLY",
            "alphabet_generated":False,"protected_outcomes_read":False,
            "historical_seed_used":False,"formal_synthesis_authorized":False,
            "negative_fixture":r,"reader_gate":structural_gate(r),
            "priorities":{f:restoration_priority(r,f) for f in ("center","cohesion","skeleton")},
            "limitation":"Phase211 fixture read only; no affine re-audit because skeleton gate already fails. Constructor integration and numerical controls not proof of reading superiority."}
    (out/"summary.json").write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")


if __name__=="__main__":
    main(sys.argv[1])
