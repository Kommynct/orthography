"""Phase245B2: diagnose topology loss versus independent projection error.

Replay B1's archived actual native graphs and all its fixed comparisons.
No new rendering, candidates, affine fits, or gates.
"""
import gzip
import json
import os
from pathlib import Path
import sys
from time import perf_counter

import numpy as np
from PIL import Image, ImageDraw

import structural_metric_graph as metric
import structural_metric_graph_controls as prior
import structural_path_correspondence as path

ARCHIVE=prior.f.ROOT/"results/structural-metric-graph/structural-metric-graph-20261215-01"
CHANNELS=prior.CHANNELS
PHASES=prior.PHASES
PHASE_PAIRS=prior.PHASE_PAIRS
CHANNEL_PAIRS=prior.CHANNEL_PAIRS
FIELDS=path.FIELDS
STATUS={name:i for i,name in enumerate(path.STATUSES)}
TOL=1e-8

def write(file,value):
    file.write_text(json.dumps(value,indent=2,allow_nan=False)+"\n")

def restore(rec):
    edges=[(u,v) for u,v in rec["edges"] if u!=v]
    g=metric.build(rec["points"],edges)
    if g.edges.tolist()!=rec["edges"] or g.sample_edges.tolist()!=rec["sample_edges"]:
        raise ValueError("archived sample incidence mismatch")
    if not (np.allclose(g.sample_fractions,rec["sample_fractions"],atol=1e-12,rtol=0) and
            np.allclose(g.sample_weights,rec["sample_weights"],atol=1e-12,rtol=0) and
            abs(g.cover-rec["cover"])<=1e-12):
        raise ValueError("archived sample geometry mismatch")
    if len(g.samples)!=rec["sample_count"] or len(g.points)!=rec["vertex_count"]:
        raise ValueError("archived sample coverage mismatch")
    return path.decompose(g)

def json_metrics(result):
    answer={k:v for k,v in result.items() if k!="metrics"}
    if "metrics" in result:answer["metrics"]=prior.values(result["metrics"])
    return answer

def mathematical(out):
    rows=[]
    for old in json.loads((ARCHIVE/"mathematical-controls.json").read_text()):
        a,b=restore(old["source"]),restore(old["target"])
        r=path.compare(a,b,details=True)
        if old["kind"] in ("positive","subdivision"):
            if r["status"]!="matched" or np.any(r["metrics"][np.isfinite(r["metrics"])]>TOL):
                raise RuntimeError("known identical path correspondence failed")
        if old["shape"]=="removed_edge" or old["kind"]=="added_spur":
            if r["status"]!="topology_mismatch":raise RuntimeError("known topology change lost")
        if old["kind"]=="negative" and old["shape"]!="removed_edge":
            if r["status"]!="matched" or r["metrics"][:,0].max()<=TOL:
                raise RuntimeError("known non-affine path change lost")
        rows.append({"kind":old["kind"],"shape":old["shape"],"length":old.get("length"),
                     "transform":old.get("transform"),"nearest":old["metrics"],**json_metrics(r)})
    if len(rows)!=40:raise ValueError("incomplete math archive")
    write(out/"mathematical-controls.json",rows)
    return {kind:sum(x["kind"]==kind for x in rows)
            for kind in ("positive","negative","subdivision","added_spur")}

def compare(a,b,old,details=False):
    r=path.compare(a,b,details=details)
    value=np.full((2,len(FIELDS)),np.nan)
    if "metrics" in r:
        value=r["metrics"]
        # Independent nearest support samples cannot exceed the displacement
        # of a complete map on those same source samples.
        if np.any(np.asarray(old)[:,0]>value[:,0]+1e-7):
            raise RuntimeError("whole-path witness contradicts nearest support")
    return value,STATUS[r["status"]],r

def statistics(value,status,old):
    value=np.asarray(value).reshape(-1,2,len(FIELDS))
    status=np.asarray(status).reshape(-1)
    old=np.asarray(old).reshape(-1,2,len(metric.FIELDS))
    if len(status)!=len(value) or len(status)!=len(old):raise ValueError("comparison coverage mismatch")
    matched=status==STATUS["matched"]
    result={"tested":len(status),"status":{k:int((status==v).sum()) for k,v in STATUS.items()},"metrics":{}}
    for i,name in enumerate(FIELDS):
        ok=matched&np.isfinite(value[:,:,i]).all(axis=1)
        q=value[ok,:,i].max(axis=1)
        item={"complete":len(q),"minimum":float(q.min()) if len(q) else None,
              "median":float(np.median(q)) if len(q) else None,
              "maximum":float(q.max()) if len(q) else None}
        if i<3:
            same=ok&np.isfinite(old[:,:,i]).all(axis=1)
            x=value[same,:,i].max(axis=1);y=old[same,:,i].max(axis=1)
            delta=x-y
            item["nearest_on_matched_subset"]={"tested":len(delta),
                "lower_than_nearest":int((delta<-TOL).sum()),"higher_than_nearest":int((delta>TOL).sum()),
                "equal_within_tolerance":int((abs(delta)<=TOL).sum()),
                "median_delta":float(np.median(delta)) if len(delta) else None,
                "maximum_nearest":float(y.max()) if len(y) else None}
            eligible=np.flatnonzero(np.isfinite(old[:,:,i]).all(axis=1))
            if len(eligible):
                k=int(eligible[np.argmax(old[eligible,:,i].max(axis=1))])
                item["worst_nearest_case"]={"flat_index":k,"status":path.STATUSES[status[k]],
                    "nearest":float(old[k,:,i].max()),
                    "whole_path":float(value[k,:,i].max()) if np.isfinite(value[k,:,i]).all() else None}
        result["metrics"][name]=item
    return result

def self_controls(views,out):
    old_rows=json.loads((ARCHIVE/"self-controls.json").read_text())
    results={};report={}
    for label,channels in views.items():
        name=old_rows[label]["directory"]
        with np.load(ARCHIVE/(name+".npz"),allow_pickle=False) as old:
            if old["fields"].tolist()!=list(metric.FIELDS) or old["channels"].tolist()!=list(CHANNELS):
                raise ValueError("B1 channel order changed")
            if old["phase_pairs"].tolist()!=[list(x) for x in PHASE_PAIRS] or old["channel_pairs"].tolist()!=[list(x) for x in CHANNEL_PAIRS]:
                raise ValueError("B1 comparison order changed")
            phase=np.empty((6,len(PHASE_PAIRS),2,len(FIELDS)))
            ps=np.empty((6,len(PHASE_PAIRS)),np.int8)
            across=np.empty((len(CHANNEL_PAIRS),len(PHASES),2,len(FIELDS)))
            cs=np.empty((len(CHANNEL_PAIRS),len(PHASES)),np.int8)
            witnesses={}
            for k,ch in enumerate(CHANNELS):
                for n,(i,j) in enumerate(PHASE_PAIRS):
                    phase[k,n],ps[k,n],w=compare(channels[ch][i],channels[ch][j],old["phase"][k,n],details=i==0)
                    if i==0:witnesses[f"{ch}/{i}/{j}"]=json_metrics(w)
            for k,(i,j) in enumerate(CHANNEL_PAIRS):
                a,b=CHANNELS[i],CHANNELS[j]
                for n,(g,h) in enumerate(zip(channels[a],channels[b],strict=True)):
                    across[k,n],cs[k,n],w=compare(g,h,old["across_channels"][k,n],details=n==0)
                    if n==0:witnesses[a+"/"+b+"/nominal"]=json_metrics(w)
            report[label]={"directory":name,
                "phase":{ch:statistics(phase[k],ps[k],old["phase"][k]) for k,ch in enumerate(CHANNELS)},
                "across_channels":{CHANNELS[i]+" -> "+CHANNELS[j]:statistics(across[k],cs[k],old["across_channels"][k])
                                   for k,(i,j) in enumerate(CHANNEL_PAIRS)}}
        np.savez_compressed(out/(name+".npz"),phase=phase,phase_status=ps,
            across_channels=across,cross_status=cs,channels=np.asarray(CHANNELS),
            phase_pairs=np.asarray(PHASE_PAIRS),channel_pairs=np.asarray(CHANNEL_PAIRS),
            fields=np.asarray(FIELDS),statuses=np.asarray(path.STATUSES))
        with gzip.open(out/(name+"-witnesses.json.gz"),"wt",encoding="utf-8") as fp:
            json.dump(witnesses,fp,allow_nan=False)
        results[label]=(phase,ps)
    write(out/"self-controls.json",report)
    return results,report

def separation(value,status,left,right,k):
    lv,ls=left;rv,rs=right
    result={"between_all_matched":bool(np.all(status==STATUS["matched"])),
            "between_all_topology_mismatch":bool(np.all(status==STATUS["topology_mismatch"])),
            "within_all_matched":bool(np.all(ls[k]==STATUS["matched"]) and np.all(rs[k]==STATUS["matched"])),
            "metrics":{}}
    result["persistent_incidence_difference"]=result["between_all_topology_mismatch"] and result["within_all_matched"]
    for j,name in enumerate(FIELDS):
        b=value[:,:,:,j].reshape(-1,2);w=np.concatenate((lv[k,:,:,j],rv[k,:,:,j]),axis=0)
        if not (result["between_all_matched"] and result["within_all_matched"] and np.isfinite(b).all() and np.isfinite(w).all()):
            result["metrics"][name]={"available":False};continue
        low=float(b.max(axis=1).min());high=float(w.max(axis=1).max())
        result["metrics"][name]={"available":True,"minimum_between":low,"maximum_within":high,"margin":low-high}
    return result

def gallery(data,out,labels):
    im=Image.new("RGB",(560,6*155+32),"white");draw=ImageDraw.Draw(im)
    draw.text((8,8),("source: "+labels[0]+" | target: "+labels[1])[:86],fill="black")
    for j,(name,(G,H,w)) in enumerate(data.items()):
        y=32+j*155
        draw.text((8,y),name+" | "+w["status"],fill="black")
        g,h=G.graph,H.graph
        extent=max(float(np.max(np.abs(np.concatenate((g.points,h.points))))),1e-9)
        scale=57/extent
        for side,(left,right) in enumerate(((g,h),(h,g))):
            center=np.array([140.+280*side,y+80.])
            def screen(z):return tuple(np.asarray(z)*scale+center)
            if "projections" in w:
                witness=w["projections"][side];k=np.asarray(witness["projection_edges"],int)
                t=np.asarray(witness["projection_fractions"])
                dest=right.starts[k]+t[:,None]*right.vectors[k]
                for a,b in zip(left.samples,dest,strict=True):
                    draw.line([screen(a),screen(b)],fill=(232,158,151),width=1)
            for i,l in right.edges:draw.line([screen(right.points[i]),screen(right.points[l])],fill=(28,93,155),width=2)
            for i,l in left.edges:draw.line([screen(left.points[i]),screen(left.points[l])],fill=(24,24,24),width=2)
            draw.text((int(center[0])-75,y+138),("left to right" if side==0 else "right to left"),fill="black")
    im.save(out/"nominal-correspondence.png")

def paired(row,views,within,out):
    labels=row["labels"];M=np.asarray(row["residual_orthogonal_map"],float)
    metrics={};arrays={};witnesses={};gallery_rows={}
    with np.load(ARCHIVE/row["directory"]/"metrics.npz",allow_pickle=False) as old:
        for k,ch in enumerate(CHANNELS):
            left=views[labels[0]][ch]
            right=[path.rotate(g,M) for g in views[labels[1]][ch]]
            key=ch.replace("/","_")
            value=np.empty((9,9,2,len(FIELDS)));status=np.empty((9,9),np.int8)
            for i,G in enumerate(left):
                for j,H in enumerate(right):
                    value[i,j],status[i,j],w=compare(G,H,old[key][i,j],details=i==j==0)
                    if i==j==0:witnesses[ch]=json_metrics(w);gallery_rows[ch]=(G,H,w)
            arrays[key]=value;arrays[key+"_status"]=status
            metrics[ch]={"between":statistics(value,status,old[key]),
                "separation":separation(value,status,within[labels[0]],within[labels[1]],k)}
    np.savez_compressed(out/"metrics.npz",**arrays,fields=np.asarray(FIELDS),statuses=np.asarray(path.STATUSES))
    write(out/"nominal-witnesses.json",witnesses)
    gallery(gallery_rows,out,labels)
    result={k:row[k] for k in ("labels","direction","kind","cohort","region","directory")}
    result["metrics"]=metrics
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
        out[key]={"frames":len(items),
            "status":{name:sum(x["between"]["status"][name] for x in items) for name in STATUS},
            "all_matched_frames":sum(x["separation"]["between_all_matched"] for x in items),
            "persistent_incidence_difference_frames":sum(x["separation"]["persistent_incidence_difference"] for x in items),
            "metrics":{}}
        for name in FIELDS:
            ok=[x["separation"]["metrics"][name] for x in items if x["separation"]["metrics"][name]["available"]]
            lo=min((z["minimum_between"] for z in ok),default=None)
            hi=max((z["maximum_within"] for z in ok),default=None)
            out[key]["metrics"][name]={"complete_frames":len(ok),
                "positive_pairwise_margins":sum(x["margin"]>0 for x in ok),
                "matched_subset_margin":lo-hi if ok else None,
                "all_frames_complete":len(ok)==len(items)}
    return out

def aggregate_self(rows):
    groups={}
    for label,row in rows.items():
        cohort="affine_copies" if label.count("/")>1 else label.split("/")[0]
        for name,x in row["phase"].items():groups.setdefault(cohort+"/"+name,[]).append((label,x))
    result={}
    for key,items in groups.items():
        result[key]={"controls":len(items),
            "status":{name:sum(row["status"][name] for _,row in items) for name in STATUS},"worst":{}}
        for field in ("geodesic_max","geodesic_arc_mean"):
            candidates=[(label,row["metrics"][field]["worst_nearest_case"]) for label,row in items
                        if "worst_nearest_case" in row["metrics"][field]]
            if candidates:
                label,w=max(candidates,key=lambda x:x[1]["nearest"])
                result[key]["worst"][field]={"label":label,**w}
    return result

def main(out):
    start=perf_counter();out=Path(out);out.mkdir(parents=True,exist_ok=True)
    old=json.loads((ARCHIVE/"summary.json").read_text())
    if old["source_commit"]!="e410f2a70ccd720813e5602151cc56c0bf9290bf" or len(old["frames"])!=84:
        raise ValueError("wrong B1 archive")
    report={"status":"WHOLE_PATH_CORRESPONDENCE_DIAGNOSTICS_ONLY",
        "source_commit":os.environ.get("GITHUB_SHA"),"archive_source":old["source_commit"],
        "alphabet_generated":False,"formal_synthesis_authorized":False,"protected_outcomes_read":False,
        "historical_seed_used":False,"reference_used_for_synthesis":False,"gate_changed":False,
        "threshold":old["threshold"],"fields":FIELDS,"statuses":path.STATUSES,
        "node_cap":path.NODE_CAP,"cycle_shifts":path.CYCLE_SHIFTS,"frames":[]}
    report["mathematical"]=mathematical(out)
    with gzip.open(ARCHIVE/"native-graphs.json.gz","rt",encoding="utf-8") as fp:records=json.load(fp)
    views={label:{ch:[restore(rec) for rec in series] for ch,series in row["channels"].items()}
           for label,row in records.items()}
    if len(views)!=20 or any(set(x)!=set(CHANNELS) or any(len(v)!=9 for v in x.values()) for x in views.values()):
        raise ValueError("archived native graph coverage mismatch")
    within,self_rows=self_controls(views,out)
    report["self_aggregate"]=aggregate_self(self_rows)
    report.update(fixed_controls=len(views),channels=CHANNELS,phases=PHASES,
        self_phase_comparisons=len(views)*6*len(PHASE_PAIRS),
        self_cross_channel_comparisons=len(views)*len(CHANNEL_PAIRS)*len(PHASES))
    write(out/"summary.json",report)
    for i,row in enumerate(old["frames"]):
        directory=out/row["directory"];directory.mkdir()
        report["frames"].append(paired(row,views,within,directory))
        if i%2==1:
            print("paired",i//2,row["labels"],flush=True)
            write(out/"summary.json",report)
    report["between_phase_comparisons"]=len(report["frames"])*6*81
    report["aggregate"]=aggregate(report["frames"])
    report["limits"]=[
        "Global incidence matching is exhaustive only when the reported search is not capped. Topology mismatch is an explicit unavailable distance, not proof of distinct human identities.",
        "Within each path the witness uses proportional arc length. Free cycles use fixed finite shifts and vertex-alignment candidates, not all continuous phase shifts. The selected positional maximum is exact for that specified PL map up to floating point, not globally optimal over arbitrary homeomorphisms.",
        "Geodesic maximum is sampled, with a whole-path length difference bound; arc mean is quadrature. No new calibrated metric or admission threshold.",
        "Comparison against nearest projection is matched-subset only; complete separation requires all same-identity and between-identity comparisons matched. Persistent incidence difference is reported separately.",
        "All original B1 native graph observations, exact affine witnesses, region frames and physical gates retained. No new constructor or glyph geometry."]
    report["end_to_end_seconds"]=perf_counter()-start
    write(out/"summary.json",report)

if __name__=="__main__":main(sys.argv[1])
