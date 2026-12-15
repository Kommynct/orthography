"""Phase245A2: capacity attribution and continuous-support controls.

No change to feasibility, no constructor, no new identities. All capacity
ablations are counterfactual readings of the immutable Phase245A1 matrices.
"""
import gzip
import json
import os
from fractions import Fraction
from itertools import combinations
from pathlib import Path
import sys
from time import perf_counter

import numpy as np

import structural_identity_foundation as f
import structural_identity_math as math_controls
import structural_identity_orbits as orbit
import structural_segment_support as support

ROOT=f.ROOT
A1=ROOT/"results/structural-identity-foundation/structural-identity-foundation-20261215-01"
EIGHT=f.archived.ARCHIVE/"summary.json"
THRESHOLD=.74
SIZES=(14,18,24)

def capacity(mask,keys,labels,eligible=None):
    if len(mask)!=len(keys):raise ValueError("pair coverage")
    adj=[0]*len(labels)
    for ok,(i,j,*_) in zip(mask,keys,strict=True):
        if ok:
            i,j=int(i),int(j)
            adj[i]|=1<<j
            adj[j]|=1<<i
    result=orbit.maximum_clique(adj,eligible)
    result["labels"]=[labels[i] for i in result["indices"]]
    domain=set(range(len(labels))) if eligible is None else {
        i for i in range(len(labels)) if eligible&(1<<i)}
    result["compatible_pairs"]=sum(bool(ok) and int(i) in domain and int(j) in domain
        for ok,(i,j,*_) in zip(mask,keys,strict=True))
    result["tested_pairs"]=len(domain)*(len(domain)-1)//2
    return result

def pair_masks(scores,channels):
    """Every ablation uses the same strict original >.74 conflict rule."""
    if scores.ndim!=4 or scores.shape[1:]!=(6,9,9):
        raise ValueError("wrong phase tensor shape")
    if list(channels)!=[f"{n}/{kind}" for n in SIZES for kind in ("raw","minimized")]:
        raise ValueError("wrong channel order")
    if not np.isfinite(scores).all():raise ValueError("nonfinite phase tensor")
    flags=scores.astype(float)>THRESHOLD
    nominal=flags[:,:,0,0]
    matched=np.diagonal(flags,axis1=2,axis2=3).any(axis=2)
    independent=flags.any(axis=(2,3))
    out={"all_nominal":~nominal.any(axis=1),
         "all_matched_phase":~matched.any(axis=1),
         "all_independent":~independent.any(axis=1),
         "raw_only":~independent[:,::2].any(axis=1),
         "minimized_only":~independent[:,1::2].any(axis=1)}
    for j,name in enumerate(channels):
        out["only_"+name]=~independent[:,j]
        out["omit_"+name]=~np.delete(independent,j,axis=1).any(axis=1)
    for j,n in enumerate(SIZES):
        out[f"size_{n}_only"]=~independent[:,2*j:2*j+2].any(axis=1)
    counts={"any_nominal":int(nominal.any(axis=1).sum()),
            "any_matched":int(matched.any(axis=1).sum()),
            "any_independent":int(independent.any(axis=1).sum()),
            "added_by_matched_phases":int((matched.any(axis=1)&~nominal.any(axis=1)).sum()),
            "added_by_independent_phases":int((independent.any(axis=1)&~matched.any(axis=1)).sum()),
            "per_channel":{name:{"nominal":int(nominal[:,j].sum()),
               "matched":int(matched[:,j].sum()),"independent":int(independent[:,j].sum()),
               "sole_independent_channel":int((independent[:,j]&(independent.sum(axis=1)==1)).sum())}
               for j,name in enumerate(channels)},
            "number_of_conflicting_channels":{str(k):int((independent.sum(axis=1)==k).sum())
               for k in range(7)}}
    return out,counts

def attribution():
    result={}
    for folder in ("historical","latin-targets"):
        root=A1/folder
        prior=json.loads((root/"summary.json").read_text())
        with np.load(root/"phase-pairs.npz",allow_pickle=False) as z:
            labels=z["labels"].tolist();keys=z["keys"];channels=z["channels"].tolist()
            masks,counts=pair_masks(z["scores"],channels)
            if labels!=prior["labels"] or len(keys)!=len(labels)*(len(labels)-1)//2:
                raise ValueError("archived coverage mismatch")
        if [tuple(map(int,k)) for k in keys]!=[(i,j,0,0) for i,j in combinations(range(len(labels)),2)]:
            raise ValueError("pair order changed")
        with gzip.open(root/"pair-details.json.gz","rt",encoding="utf-8") as stream:
            pairs=json.load(stream)
        axis=[]
        for (i,j,*_),row in zip(keys,pairs,strict=True):
            if row["pair"]!=[labels[i],labels[j]]:raise ValueError("pair label mismatch")
            scores=[r["similarity"] for r in row["nominal"] if r["channel"]=="axis"]
            axis.append(len(scores)==1 and scores[0]<=THRESHOLD)
        axis=np.asarray(axis,bool)
        eligible=sum(1<<i for i,label in enumerate(labels) if label in prior["local_eligible"])
        domains={"all":None}
        if folder=="historical":
            for prefix in ("P233/","P243/"):
                domains[prefix[:-1]]=sum(1<<i for i,label in enumerate(labels) if label.startswith(prefix))
        capacities={}
        for domain,bits in domains.items():
            capacities[domain]={name:capacity(mask,keys,labels,bits) for name,mask in masks.items()}
            if folder=="historical":
                qualified=eligible if bits is None else eligible&bits
                for name in ("all_nominal","all_matched_phase","all_independent"):
                    capacities[domain][name+"_with_axis_local"]=capacity(masks[name]&axis,keys,labels,qualified)
            for name,old in (("all_nominal","nominal_visible"),("all_independent","nine_phase_visible")):
                if capacities[domain][name]["size"]!=prior["capacities"][f"{domain}-{old}"]["size"]:
                    raise RuntimeError("A1 capacity not reproduced")
            if folder=="historical":
                if capacities[domain]["all_independent_with_axis_local"]["size"]!=prior["capacities"][f"{domain}-nine_phase_axis"]["size"]:
                    raise RuntimeError("A1 axis/local capacity not reproduced")
        result[folder]={"pair_count":len(keys),"channels":channels,"counts":counts,
                        "capacities":capacities,"scope":"archived graph ablations only; not feasibility or new gates"}
    return result

def graph_from_json(data):
    return orbit.graph([tuple(Fraction(x) for x in row) for row in data["points"]],
                       [tuple(edge) for edge in data["edges"]])

def mathematical():
    old=json.loads((A1/"mathematical-controls.json").read_text())
    rows=[]
    for kind in ("positive","negative"):
        for z in old[kind]:
            if kind=="positive":
                source=old["original_graphs"][z["shape"]]
            else:source=z["source"]
            left=graph_from_json(source);right=graph_from_json(z["target"])
            a=support.normalize(left);b=support.normalize(right)
            result=support.compare(a,b)
            if kind=="positive" and (not result["available"] or result["sampled"]>1e-6):
                raise RuntimeError("known affine copy did not align "+z["shape"])
            rows.append({"kind":kind,"shape":z["shape"],"transform":z.get("transform"),
                         "grid":z["grid"],"support":result})
    if len(rows)!=36:raise ValueError("mathematical control count")
    return rows

def load_group(path,source,count):
    old=json.loads(path.read_text())
    if old["source_commit"]!=source or len(old["final"]["states"])!=count:
        raise ValueError("wrong frozen group")
    rows=[]
    for i,(state,original) in enumerate(zip(old["final"]["states"],old["final"]["paths"],strict=True)):
        s=f.archived.restore(state)
        z=f.q.materialize(s,i,1,"fixed_diagnostic")
        if z["d"] is None:raise ValueError("control extraction failed")
        if f.archived.read_path(original).symmetric_difference(z["d"]["region"]).area>1e-6:
            raise ValueError("control region replay mismatch")
        rows.append(f.r.phase_descriptions(z,f.PHASES))
    grid=np.asarray(old["independent_phase_audit"]["scores"])
    if grid.shape!=(count*(count-1)//2,6,9,9):
        raise ValueError("unexpected archived audit shape")
    return rows,grid

def cached_support(mask,cache,orbit_cache):
    key=(mask.shape,np.packbits(mask).tobytes())
    if key not in cache:
        cache[key]=support.normalize(math_controls.mask_orbit(mask,orbit_cache).graph)
    return cache[key]

def summaries(rows):
    groups={}
    for z in rows:
        key=f'{z["cohort"]}/{z["size"]}/{z["kind"]}'
        groups.setdefault(key,[]).append(z["support"])
    result={}
    for key,items in groups.items():
        ok=[z for z in items if z["available"]]
        result[key]={"tested":len(items),"available":len(ok),"different_rank":len(items)-len(ok),
           "minimum_lower":min((z["lower"] for z in ok),default=None),
           "maximum_upper":max((z["upper"] for z in ok),default=None),
           "median_sampled":float(np.median([z["sampled"] for z in ok])) if ok else None,
           "maximum_sampled":max((z["sampled"] for z in ok),default=None)}
    return result

def native_controls():
    cache={};orbit_cache={};rows=[];groups={}
    for name,path,source,n in (
        ("P233",f.FOUR,"5b7ea321f083c44c63696b81f10c42f19906d742",4),
        ("P243",EIGHT,"c3ba78d0de3a5402631663e1b0c65a6e980be6bc",8)):
        views,grid=load_group(path,source,n)
        groups[name]=views
        for j,size in enumerate(SIZES):
            channel=f"{size}/minimized"
            k=f.q.VISIBLE.index(channel)
            measured=[[cached_support(d["stages"][j][1],cache,orbit_cache) for d in phases]
                      for phases in views]
            for pair,(i,l) in enumerate(combinations(range(n),2)):
                rows.append({"cohort":name,"size":size,"kind":"between_nominal","pair":[i,l],
                    "grid_nominal":float(grid[pair,k,0,0]),
                    "grid_worst_phase":float(grid[pair,k].max()),
                    "support":support.compare(measured[i][0],measured[l][0])})
            for i,phases in enumerate(measured):
                for phase,z in enumerate(phases[1:],1):
                    rows.append({"cohort":name,"size":size,"kind":"within_nominal_phase",
                         "identity":i,"phase":phase,"support":support.compare(phases[0],z)})
        print(name,"native segment comparisons",sum(z["cohort"]==name for z in rows),flush=True)
    for row in json.loads((A1/"render-commutation.json").read_text()):
        if "channels" not in row:raise ValueError("missing frozen transform control")
        i=int(row["label"].split("/")[-1])
        s=f.archived.restore(row["record"]["state"])
        z=f.q.materialize(s,i,1,"fixed_affine_diagnostic")
        if z["d"] is None:raise ValueError("affine control extraction failed")
        if f.archived.read_path(row["record"]["path"]).symmetric_difference(z["d"]["region"]).area>1e-6:
            raise ValueError("affine control region replay mismatch")
        for j,size in enumerate(SIZES):
            a=cached_support(groups["P233"][i][0]["stages"][j][1],cache,orbit_cache)
            b=cached_support(z["d"]["stages"][j][1],cache,orbit_cache)
            old=next(v for v in row["channels"] if v["channel"]==f"{size}/minimized")
            rows.append({"cohort":"P233","size":size,"kind":"same_ink_affine",
                "identity":i,"transform":row["transform"],"grid":old["grid"],
                "known_inverse_region_residual":row["known_inverse_region_residual"],
                "support":support.compare(a,b)})
    if len(rows)!=414:raise RuntimeError(f"wrong native control coverage: {len(rows)}")
    return rows,summaries(rows)

def write(path,data):
    path.write_text(json.dumps(data,indent=2,allow_nan=False)+"\n")

def main(out):
    start=perf_counter();out=Path(out);out.mkdir(parents=True,exist_ok=True)
    a1=json.loads((A1/"summary.json").read_text())
    if a1["source_commit"]!="b1bd6942d7d4185dcab2c19cda43a4a609d130f9":
        raise ValueError("wrong A1 archive")
    result={"status":"STRUCTURAL_IDENTITY_ATTRIBUTION_ONLY",
        "source_commit":os.environ.get("GITHUB_SHA"),"archive_source":a1["source_commit"],
        "alphabet_generated":False,"formal_synthesis_authorized":False,
        "protected_outcomes_read":False,"historical_seed_used":False,
        "reference_used_for_synthesis":False,"gate_changed":False,
        "threshold":THRESHOLD,"capacity":attribution()}
    write(out/"summary.json",result)
    rows=mathematical();write(out/"mathematical-segment-controls.json",rows)
    result["mathematical"]={"positive":sum(z["kind"]=="positive" for z in rows),
        "negative":sum(z["kind"]=="negative" for z in rows),
        "max_positive_sampled":max(z["support"]["sampled"] for z in rows if z["kind"]=="positive"),
        "negatives_with_positive_lower_bound":sum(z["support"].get("lower",0)>0 for z in rows if z["kind"]=="negative")}
    write(out/"summary.json",result)
    rows,stats=native_controls();write(out/"native-segment-controls.json",rows)
    result["native"]={"tested":len(rows),"summaries":stats,
        "available":sum(z["support"]["available"] for z in rows)}
    result["limits"]=[
        "Capacity ablations use the unchanged stored .74 matrices, not new acceptance rules. Full affine verification is not repeated for ablated cliques.",
        "Segment-support Hausdorff bounds apply within an affine-rank stratum after convex hull moment normalization, over the remaining orthogonal group. They do not bound unrestricted approximate affine matching.",
        "Distance to full line segments includes missing edges, but does not separately establish path identity or robust junction correspondence. Exact PL equivalence remains a separate certificate.",
        "Near-rank changes and raster perturbations may invalidate this diagnostic; cross-rank scores are explicitly unavailable, not successful separations.",
        "Native controls compare the original minimized 14/18/24px views, nominal inter-identity pairs, nominal-to-other phase pairs, and archived known affine filled-region copies. No new geometry or human calibration.",
        "Old grid and region restrictions remain intact; no construction authorization."]
    result["end_to_end_seconds"]=perf_counter()-start
    write(out/"summary.json",result)

if __name__=="__main__":main(sys.argv[1])
