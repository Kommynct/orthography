"""Phase245B1: held native path relationship and correspondence controls."""
import gzip
import json
import os
from fractions import Fraction as F
from itertools import combinations
from pathlib import Path
import sys
from time import perf_counter

import numpy as np
from PIL import Image, ImageDraw

import structural_identity_foundation as f
import structural_identity_attribution as a
import structural_region_frame_controls as prior
import structural_region_frames as frames
import structural_identity_orbits as orbit
import structural_metric_graph as graph

A3=f.ROOT/"results/structural-region-frames/structural-region-frames-20261215-01"
PHASES=f.PHASES
CHANNELS=tuple(f.q.VISIBLE)
PHASE_PAIRS=list(combinations(range(len(PHASES)),2))
CHANNEL_PAIRS=list(combinations(range(len(CHANNELS)),2))

def write(path,data):
    path.write_text(json.dumps(data,indent=2,allow_nan=False)+"\n")

def values(z):
    return [[float(v) if np.isfinite(v) else None for v in row] for row in z]

def compare_math(g,h):
    g,h=orbit.reduce(g),orbit.reduce(h)
    x,y=np.asarray(g.points,float),np.asarray(h.points,float)
    span=max(float(np.ptp(x,axis=0).max()),1.)
    center=x.mean(axis=0)
    G=graph.build((x-center)/span,g.edges)
    H=graph.build((y-center)/span,h.edges)
    numbers,witness=graph.compare(G,H,witness=True)
    return {"metrics":values(numbers),"witnesses":witness,
            "source":graph.serialize(G),"target":graph.serialize(H)}

def mathematical():
    old=json.loads((a.A1/"mathematical-controls.json").read_text())
    rows=[]
    for kind in ("positive","negative"):
        for z in old[kind]:
            source=old["original_graphs"][z["shape"]] if kind=="positive" else z["source"]
            g=a.graph_from_json(source);h=a.graph_from_json(z["target"])
            if kind=="positive":
                w=z["witness"]["target_to_source"]
                h=orbit.transformed(h,tuple(tuple(F(x) for x in row) for row in w["matrix"]),
                                    tuple(F(x) for x in w["offset"]))
            result=compare_math(g,h)
            n=np.asarray(result["metrics"],float)
            if kind=="positive" and np.any(n[np.isfinite(n)]>1e-8):
                raise RuntimeError("known affine graph relation changed "+z["shape"])
            rows.append({"kind":kind,"shape":z["shape"],"transform":z.get("transform"),**result})
    # Same underlying path with different subdivisions; controlled spurs
    # with identical support elsewhere. Mathematical controls, never seeds.
    base=orbit.graph([(0,0),(4,0),(8,0)],[(0,1),(1,2)])
    subdivision=orbit.graph([(0,0),(2,0),(4,0),(6,0),(8,0)],[(0,1),(1,2),(2,3),(3,4)])
    r=compare_math(base,subdivision)
    if np.nanmax(np.asarray(r["metrics"],float))>1e-8:raise RuntimeError("subdivision response")
    rows.append({"kind":"subdivision","shape":"straight_path",**r})
    for length in (F(1,20),F(1),F(3)):
        spur=orbit.graph([(0,0),(4,0),(8,0),(4,length)],[(0,1),(1,2),(1,3)])
        r=compare_math(base,spur)
        n=np.asarray(r["metrics"],float)
        # Projection and geodesic response must grow with the actual added
        # path, not its arbitrary vertex count.
        if abs(n[:,0].max()-float(length)/8)>1e-8:
            raise RuntimeError("spur support length response")
        rows.append({"kind":"added_spur","shape":"straight_path","length":str(length),**r})
    if len(rows)!=40:raise RuntimeError("incomplete mathematical controls")
    return rows

def materialize(controls):
    cache={};descriptions={};registration={};records={}
    for label,z in controls.items():
        mean,_,W,_=f.sr.affine.moments(z["region"])
        registration[label]=(mean,W)
        channels={name:[] for name in CHANNELS}
        for phase,d in zip(PHASES,z["phases"],strict=True):
            for j,size in enumerate(f.sr.SIZES):
                physical=f.a.vc.inverse_frame(d["ink"],size)
                for k,kind in enumerate(("raw","minimized")):
                    name=f"{size}/{kind}"
                    channels[name].append(graph.from_mask(d["stages"][j][k],physical,phase,mean,W,cache))
        descriptions[label]=channels
        records[label]={"mean":mean.tolist(),"whiten":W.tolist(),
            "channels":{k:[graph.serialize(g) for g in v] for k,v in channels.items()}}
        print("native metric graph",label,flush=True)
    return descriptions,registration,records

def summary(numbers):
    # Directional maxima retain both source perspectives. An unavailable
    # relation is not treated as a zero discrepancy.
    z=np.asarray(numbers,float).reshape(-1,2,len(graph.FIELDS))
    result={}
    for k,name in enumerate(graph.FIELDS):
        ok=np.isfinite(z[:,:,k]).all(axis=1)
        v=z[ok,:,k].max(axis=1)
        result[name]={"tested":len(z),"complete":len(v),
            "minimum":float(v.min()) if len(v) else None,
            "median":float(np.median(v)) if len(v) else None,
            "maximum":float(v.max()) if len(v) else None}
    return result

def self_controls(descriptions,out):
    results={};rows={}
    for j,(label,channels) in enumerate(descriptions.items()):
        phase=np.empty((6,len(PHASE_PAIRS),2,len(graph.FIELDS)))
        across=np.empty((len(CHANNEL_PAIRS),len(PHASES),2,len(graph.FIELDS)))
        witnesses={}
        for k,name in enumerate(CHANNELS):
            views=channels[name]
            for n,(i,l) in enumerate(PHASE_PAIRS):
                phase[k,n],w=graph.compare(views[i],views[l],witness=i==0)
                if w is not None:witnesses[f"{name}/{i}/{l}"]=w
        for k,(i,l) in enumerate(CHANNEL_PAIRS):
            left,right=CHANNELS[i],CHANNELS[l]
            for n,(G,H) in enumerate(zip(channels[left],channels[right],strict=True)):
                across[k,n],w=graph.compare(G,H,witness=n==0)
                if w is not None:witnesses[f"{left}/{right}/nominal"]=w
        name=f"self-{j:02d}"
        np.savez_compressed(out/(name+".npz"),phase=phase,across_channels=across,
            channels=np.asarray(CHANNELS),phase_pairs=np.asarray(PHASE_PAIRS),
            channel_pairs=np.asarray(CHANNEL_PAIRS),fields=np.asarray(graph.FIELDS))
        with gzip.open(out/(name+"-projections.json.gz"),"wt",encoding="utf-8") as fp:
            json.dump(witnesses,fp,allow_nan=False)
        results[label]=phase
        rows[label]={"directory":name,"phase":{v:summary(phase[k]) for k,v in enumerate(CHANNELS)},
            "across_channels":{CHANNELS[i]+" -> "+CHANNELS[l]:summary(across[k])
                               for k,(i,l) in enumerate(CHANNEL_PAIRS)}}
    return results,rows

def separation(numbers,left,right):
    result={}
    for k,name in enumerate(graph.FIELDS):
        between=numbers[:,:,:,k].reshape(-1,2)
        within=np.concatenate((left[:,:,k],right[:,:,k]),axis=0)
        if not np.isfinite(between).all() or not np.isfinite(within).all():
            result[name]={"available":False};continue
        v=between.max(axis=1);w=within.max(axis=1)
        result[name]={"available":True,"minimum_between":float(v.min()),
            "maximum_within":float(w.max()),"sampled_margin":float(v.min()-w.max()),
            "nominal":float(numbers[0,0,:,k].max())}
    return result

def gallery(channels,out,labels):
    # Actual common-frame embedded skeletons and their nominal projection
    # witnesses, not generated illustrations. One common display scale.
    im=Image.new("RGB",(560,6*155+32),"white");draw=ImageDraw.Draw(im)
    draw.text((8,8),("source: "+labels[0]+" | target: "+labels[1])[:86],fill="black")
    for j,(name,(G,H,w)) in enumerate(channels.items()):
        y=32+j*155
        draw.text((8,y),name+"  (blue/black: paths; red: projections)",fill="black")
        allpts=np.concatenate((G.points,H.points))
        extent=max(float(np.max(np.abs(allpts))),1e-9)
        scale=57/extent
        for side,(left,right,witness) in enumerate(((G,H,w[0]),(H,G,w[1]))):
            center=np.array([140.+280*side,y+80.])
            def screen(z):return tuple(np.asarray(z)*scale+center)
            k=np.asarray(witness["projection_edges"],int)
            t=np.asarray(witness["projection_fractions"])
            dest=right.starts[k]+t[:,None]*right.vectors[k]
            for a,b in zip(left.samples,dest,strict=True):
                draw.line([screen(a),screen(b)],fill=(232,158,151),width=1)
            for i,l in right.edges:draw.line([screen(right.points[i]),screen(right.points[l])],fill=(28,93,155),width=2)
            for i,l in left.edges:draw.line([screen(left.points[i]),screen(left.points[l])],fill=(24,24,24),width=2)
            draw.text((int(center[0])-75,y+138),("left to right" if side==0 else "right to left"),fill="black")
    im.save(out/"nominal-correspondence.png")

def paired(case,direction,controls,views,registration,within,oldrow,scale,out):
    l,r=case["labels"]
    labels=[r,l] if direction=="a_to_b" else [l,r]
    if labels!=oldrow["labels"] or direction!=oldrow["direction"]:raise ValueError("frame ordering changed")
    target,source=(controls[k] for k in labels)
    pair,region=frames.shared_frames(target["region"],source["region"],case["witnesses"][direction],scale)
    mean,W=registration[labels[1]]
    M=(pair[1].matrix/scale)@np.linalg.inv(W)
    if not np.allclose(pair[1].matrix@mean+pair[1].offset,frames.CENTER,atol=1e-6,rtol=0):
        raise ValueError("source mean/frame mismatch")
    if not np.allclose(pair[0].matrix/scale,registration[labels[0]][1],atol=1e-6,rtol=0):
        raise ValueError("target frame changed")
    metrics={};witnesses={};gallery_rows={};arrays={};parity=[]
    with np.load(A3/oldrow["directory"]/"distances.npz",allow_pickle=False) as old:
        for k,name in enumerate(CHANNELS):
            left=views[labels[0]][name]
            right=[graph.rotate(g,M) for g in views[labels[1]][name]]
            numbers=np.empty((9,9,2,len(graph.FIELDS)));cover=np.empty((9,9))
            for i,G in enumerate(left):
                for j,H in enumerate(right):
                    numbers[i,j],w=graph.compare(G,H,witness=i==j==0)
                    cover[i,j]=max(G.cover,H.cover)
                    if w is not None:
                        witnesses[name]=w;gallery_rows[name]=(G,H,w)
            key="post_extraction_"+name.replace("/","_")+"_between"
            prior_distance=old[key]
            sampled=numbers[:,:,:,0].max(axis=2)
            # Both are sampled lower bounds for the same fixed-frame
            # continuous support distance; their cover intervals must meet.
            lo=np.maximum(0.,sampled-1e-8);hi=sampled+cover+1e-8
            if np.any(lo>prior_distance[:,:,1]+1e-7) or np.any(prior_distance[:,:,0]>hi+1e-7):
                raise RuntimeError("original segment-support frame parity failed "+name)
            parity.append(float(np.max(abs(sampled-prior_distance[:,:,2]))))
            arrays[name.replace("/","_")]=numbers
            metrics[name]={"between":summary(numbers),
                "separation":separation(numbers,within[labels[0]][k],within[labels[1]][k])}
    np.savez_compressed(out/"metrics.npz",**arrays)
    write(out/"nominal-projections.json",witnesses)
    gallery(gallery_rows,out,labels)
    result={"labels":labels,"direction":direction,"kind":case["kind"],"cohort":case["cohort"],
        "region":region,"residual_orthogonal_map":M.tolist(),"metrics":metrics,
        "max_sampled_support_difference":max(parity),"support_interval_parity":True}
    write(out/"frame.json",result)
    return result

def aggregate(rows):
    groups={}
    for row in rows:
        for channel,z in row["metrics"].items():
            key="/".join((row["cohort"],row["kind"],channel))
            groups.setdefault(key,[]).append(z)
    out={}
    for key,items in groups.items():
        out[key]={}
        for name in graph.FIELDS:
            ok=[x["separation"][name] for x in items if x["separation"][name]["available"]]
            lo=min((z["minimum_between"] for z in ok),default=None)
            hi=max((z["maximum_within"] for z in ok),default=None)
            out[key][name]={"frames":len(items),"complete":len(ok),
                "positive_pairwise_sampled_margins":sum(z["sampled_margin"]>0 for z in ok),
                "minimum_between":lo,"maximum_within":hi,
                "global_sampled_margin":lo-hi if ok else None,
                "maximum_nominal":max((z["nominal"] for z in ok),default=None)}
    return out

def main(out):
    out=Path(out);out.mkdir(parents=True,exist_ok=True);start=perf_counter()
    old=json.loads((A3/"summary.json").read_text())
    if old["source_commit"]!="4e1f58aec77dca1c26dec0da21ae67439f34c5a9" or len(old["frames"])!=84:
        raise ValueError("wrong frozen A3 archive")
    report={"status":"NATIVE_METRIC_GRAPH_RELATION_CONTROLS_ONLY",
        "source_commit":os.environ.get("GITHUB_SHA"),"archive_source":old["source_commit"],
        "alphabet_generated":False,"formal_synthesis_authorized":False,"protected_outcomes_read":False,
        "historical_seed_used":False,"reference_used_for_synthesis":False,"gate_changed":False,
        "threshold":f.sr.LIMIT,"fields":graph.FIELDS,"sample_step":graph.STEP,"frames":[]}
    math=mathematical();write(out/"mathematical-controls.json",math)
    report["mathematical"]={kind:sum(x["kind"]==kind for x in math)
                          for kind in ("positive","negative","subdivision","added_spur")}
    controls,cases=prior.load()
    views,registration,records=materialize(controls)
    with gzip.open(out/"native-graphs.json.gz","wt",encoding="utf-8") as fp:
        json.dump(records,fp,allow_nan=False)
    within,rows=self_controls(views,out)
    write(out/"self-controls.json",rows)
    report.update(fixed_controls=len(controls),fixed_pairs=len(cases),channels=CHANNELS,phases=PHASES,
                  self_phase_comparisons=len(controls)*6*len(PHASE_PAIRS),
                  self_cross_channel_comparisons=len(controls)*len(CHANNEL_PAIRS)*len(PHASES))
    write(out/"summary.json",report)
    for i,case in enumerate(cases):
        for j,direction in enumerate(("a_to_b","b_to_a")):
            oldrow=old["frames"][2*i+j]
            name=oldrow["directory"];directory=out/name;directory.mkdir()
            row=paired(case,direction,controls,views,registration,within,oldrow,old["common_scale"],directory)
            row["directory"]=name;report["frames"].append(row)
        print("paired",i,case["labels"],flush=True)
        write(out/"summary.json",report)
    report["between_phase_comparisons"]=len(report["frames"])*6*81
    report["aggregate"]=aggregate(report["frames"])
    report["limits"]=[
        "Nearest segment projections are explicit deterministic correspondences, not a globally optimal, injective, incidence-preserving matching. Numerical equidistance is reported. Near-ties can amplify path distortions.",
        "Graph geodesics at sample positions are shortest path lengths along the original PL graph, not an exact continuum bound on relation distortion. Arc mean is quadrature over mutually connected sampled pairs; connectivity losses/gains are separate.",
        "All physical views are unchanged. Fixed area-whitened region frames and stored affine witnesses do not optimize skeleton matching. No normalized re-rendering.",
        "All 6 channels and nine independent phases; cross-channel comparisons use matched phases. Every original A3 support interval is independently checked for overlap.",
        "Sampled margins are diagnostic comparisons against observed variability, not admission thresholds or guarantees. No arbitrary continuous curve or human perceptual identity certificate.",
        "Fixed historical and mathematical controls only; no new constructor, candidate generation, or gate relaxation."]
    report["end_to_end_seconds"]=perf_counter()-start
    write(out/"summary.json",report)

if __name__=="__main__":main(sys.argv[1])
