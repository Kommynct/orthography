"""Phase204: construct from continuous graphs and score actual visible skeletons."""
import copy
import hashlib
import json
import math
import os
from pathlib import Path
import sys

import cairosvg
import numpy as np
from scipy import ndimage as ndi

import transform_first as t
import skeleton_first as s
import robust_joint as g
import cohesive_joint as c
import native_diagnostic as d
import engine

SEED=2026121405
STEPS=2400
LIMIT=t.LIMIT
S=t.S
CHANNELS=("centerline","raw14","minimized14")
COARSE=t.grid(t.SEARCH_SCALE,45)
RATIOS=sorted({round(x/y,10) for x in t.SEARCH_SCALE for y in t.SEARCH_SCALE})
VISIBLE=[(x,1.,flip,angle) for x in RATIOS for flip in (False,True) for angle in range(0,360,45)]
FINE=t.grid(t.AUDIT_SCALE,15)
OLD=g.HERE/"results/transform-first/transform-first-20261214-01/graphs.json"
CFG=json.loads((g.HERE/"config.json").read_text())
CFG14={**CFG,"skeleton_observer_sizes_px":[CFG["skeleton_observer_sizes_px"][0]],
       "simplification_blurs":[CFG["simplification_blurs"][0]]}
SHAPE_KEYS=("center","underfill","overlap","graph_extra","visible_extra","span","coverage")

def verify():
    pins=json.loads((g.HERE/"visible-skeleton-pins.json").read_text())
    for path,sha in pins.items():
        if d.gitblob((g.ROOT/path).read_bytes())!=sha:raise ValueError("pin "+path)
    if CFG["collision_threshold"]!=LIMIT or CFG14["skeleton_observer_sizes_px"]!=[14] or len(VISIBLE)!=80:
        raise ValueError("configuration")
    return pins

def transform_matrices(grid):
    rows=[]
    for x,y,flip,angle in grid:
        a=math.radians(angle);cs=math.cos(a);sn=math.sin(a)
        rows.append(np.array([[cs,-sn],[sn,cs]])@np.diag([-x if flip else x,y]))
    return np.stack(rows)

# This immutable table contains the public ordinary transforms only.
_FINE_BYTES = np.asarray(FINE,dtype=np.float64).tobytes()
_FINE_MATRICES = transform_matrices(FINE)
_FINE_MATRICES.setflags(write=False)


def point_vectors(points,grid,*,dtype=np.float32):
    # Translation and uniform scale normalized after each transform.
    points=np.asarray(points,dtype=float)
    if len(points)<2:raise engine.InvalidGeometry("degenerate visible skeleton")
    points=points-points.mean(0)
    if dtype!=np.float64 or len(grid)<=64:
        return _planes(points,transform_matrices(grid),dtype)
    public = grid is FINE and np.asarray(grid,dtype=np.float64).tobytes()==_FINE_BYTES
    matrices = _FINE_MATRICES if public else transform_matrices(grid)
    output = np.empty((len(grid),S*S),dtype=np.float64)
    # No filtering or normalization across planes. Reassemble the full
    # ordered field before any dot product, comparison or tie resolution.
    for start in range(0,len(grid),64):
        rows = slice(start,start+64)
        output[rows] = _planes(points,matrices[rows],dtype)
    return output


def _planes(points,matrices,dtype):
    xy=np.einsum("tij,nj->tni",matrices,points)
    radius=np.linalg.norm(xy,axis=2).max(1)
    if (radius<=1e-8).any():raise engine.InvalidGeometry("zero visible radius")
    xy=xy/radius[:,None,None]*11.75+15.75
    floor=np.floor(xy).astype(np.intp);f=xy-floor
    base=np.zeros((len(matrices),S,S),dtype=dtype)
    ids=np.arange(len(matrices))[:,None]
    for dx in (0,1):
        for dy in (0,1):
            weight=(f[:,:,0] if dx else 1-f[:,:,0])*(f[:,:,1] if dy else 1-f[:,:,1])
            np.add.at(base,(ids,floor[:,:,1]+dy,floor[:,:,0]+dx),weight)
    base=ndi.gaussian_filter(base,(0,1.15,1.15)).reshape(len(matrices),-1)
    base/=np.maximum(np.linalg.norm(base,axis=1,keepdims=True),1e-9)
    return base

def point_descriptor(mask,grid):
    pts=np.argwhere(mask)[:,::-1]
    ref=point_vectors(pts,[(1.,1.,False,0)])[0]
    return ref,point_vectors(pts,grid)

def actual_ink(graph):
    path=s.paths_for([graph])[0]
    return g.masks([path],"a",CFG["analysis_px"])[0]

def quality(graph,ink):
    lines=s.samples(graph);mid,length=s.arc_data(lines)
    center=(mid*length[:,None]).sum(0)/length.sum()
    radial=np.sqrt((((mid-s.CENTER)/[7.,9.2])**2).sum(1))
    ys,xs=np.indices(ink.shape,dtype=float)
    x=(xs+.5)*24/ink.shape[1]-3
    y=(ys+.5)*24/ink.shape[0]
    mass=ink.sum()
    if mass<=1e-8:raise engine.InvalidGeometry("empty native ink")
    ic=np.array([(x*ink).sum(),(y*ink).sum()])/mass
    center_cost=float(np.sum(((center-s.CENTER)/[7.,9.2])**2)
        +.45*np.average(np.maximum(radial-.55,0)**2,weights=length)
        +np.sum(((ic-s.CENTER)/[7.,9.2])**2))
    span=float(np.ptp(np.concatenate(lines),axis=0).max())
    area=float(mass*(24/ink.shape[0])**2)
    coverage=area/(s.WIDTH*length.sum())
    _,count=ndi.label(ink>.5,structure=g.STRUCT)
    if count==0:raise engine.InvalidGeometry("empty thresholded ink")
    return np.array([center_cost,(max(0.,11.-span)/5.)**2,
                     (max(0.,.70-coverage)/.70)**2,s.components(graph)-1,count-1,span,coverage])

def descriptor(graph):
    ink=actual_ink(graph)
    raw,mini=engine.observer_skeleton_stages(ink,CFG14)[0]
    q=quality(graph,ink)
    return (t.descriptor(graph,COARSE),point_descriptor(raw,VISIBLE),
            point_descriptor(mini,VISIBLE)),q

def component_labels(graph):
    parent=list(range(len(graph["nodes"])))
    def root(i):
        while parent[i]!=i:i=parent[i]
        return i
    for e in graph["edges"]:parent[root(e["a"])]=root(e["b"])
    return np.asarray([root(i) for i in range(len(parent))])

def proposal(graph,rng,step):
    if rng.random()<.25 and s.components(graph)>1 and len(graph["edges"])<16:
        labels=component_labels(graph);pts=np.asarray(graph["nodes"])
        dist=np.linalg.norm(pts[:,None]-pts[None,:],axis=2)
        dist[labels[:,None]==labels[None,:]]=np.inf
        i,j=np.unravel_index(dist.argmin(),dist.shape)
        q=copy.deepcopy(graph);q["edges"].append(s.edge(rng,int(i),int(j)))
        if s.valid(q):return q
    return s.proposal(graph,rng,int(step*s.STEPS/STEPS))

def matrix_set(z,old=None,changed=None):
    return [t.matrices([v[k] for v in z],None if old is None else old[k],changed)
            for k in range(len(CHANNELS))]

def score(mats,prefs):
    channels={}
    risks=[]
    for name,(m,_) in zip(CHANNELS,mats):
        sim=np.maximum(m,m.T)[t.OFF]
        excess=np.maximum(sim-LIMIT,0)
        tail=float(np.sort(excess)[-g.N:].mean())
        risks.append(.65*float(excess.max())+.35*tail+.15*float(excess.mean()))
        channels[name]={"max":float(sim.max()),"violations":int(np.count_nonzero(excess)),
                        "mean_excess":float(excess.mean()),"tail_excess":tail}
    q=np.stack(prefs)
    means=q.mean(0)
    shape=float(np.array([.35,.12,.20,.12,.30])@means[:5]+.18*q[:,4].max())
    risk=float(np.mean(risks))
    return {"objective":risk+.25*shape,"collision_energy":risk,"shape_cost":shape,
            "violations":sum(v["violations"] for v in channels.values()),"channels":channels,
            "mean_geometry":dict(zip(SHAPE_KEYS,map(float,means))),
            "max_extra_visible":int(q[:,4].max())}

def better(new,old):
    if old["violations"]==0 and new["violations"]>0:return False
    if new["violations"]==0 and old["violations"]>0:return True
    return new["objective"]<old["objective"]-1e-8

def report_mats(mats):
    return {name:t.pair_report(m,w,COARSE if name=="centerline" else VISIBLE)
            for name,(m,w) in zip(CHANNELS,mats)}

def construct(out):
    rng=np.random.default_rng(SEED)
    blank=[{"nodes":[],"edges":[]} for _ in range(g.N)]
    assert all(not v["edges"] for v in blank)
    graphs=[];z=[];prefs=[]
    # Fresh random births in one set; no pair evaluated until all are born.
    for _ in blank:
        for attempt in range(1000):
            graph=s.fresh(rng)
            try:desc,pref=descriptor(graph)
            except engine.InvalidGeometry:continue
            graphs.append(graph);z.append(desc);prefs.append(pref);break
        else:raise ValueError("unable to birth visible graph")
    (out/"initial-graphs.json").write_text(json.dumps(graphs,separators=(",",":"))+"\n")
    mats=matrix_set(z);state=score(mats,prefs)
    trace=[{"step":0,**state}];accepted=0;unavailable=0
    for step in range(1,STEPS+1):
        if rng.random()<.5:
            worst=np.maximum.reduce([np.maximum(m,m.T) for m,w in mats])
            pair=int(np.argmax(worst[t.OFF]))
            target=int(rng.choice([t.OFF[0][pair],t.OFF[1][pair]]))
            ids=[target,int(rng.choice([j for j in range(g.N) if j!=target]))]
        else:ids=rng.choice(g.N,2,replace=False).tolist()
        q=list(graphs);z2=list(z);p2=list(prefs);changed=[]
        valid=True
        for i in ids:
            q[i]=proposal(graphs[i],rng,step)
            if q[i] is graphs[i]:continue
            try:z2[i],p2[i]=descriptor(q[i])
            except engine.InvalidGeometry:
                unavailable+=1;valid=False;break
            changed.append(i)
        if valid and changed:
            m2=matrix_set(z2,mats,changed);state2=score(m2,p2)
            if better(state2,state):
                graphs,z,prefs,mats,state=q,z2,p2,m2,state2;accepted+=1
        if step%100==0:
            trace.append({"step":step,"accepted":accepted,"unavailable_proposals":unavailable,**state})
            if step%400==0:print("Visible skeleton joint proposals "+str(step),flush=True)
    full=matrix_set(z)
    for (m,w),(m2,w2) in zip(mats,full):
        if not np.allclose(m,m2,rtol=0,atol=2e-6):raise ValueError("matrix parity")
    (out/"graphs.json").write_text(json.dumps({"labels":g.LABELS,"graphs":graphs},indent=2)+"\n")
    (out/"trace.json").write_text(json.dumps(trace,indent=2,allow_nan=False)+"\n")
    return graphs,report_mats(full),trace

def visible_fine(paths,out):
    out.mkdir(parents=True,exist_ok=True)
    a=g.masks(paths,g.LABELS,CFG["analysis_px"])
    stages=[];missing=[]
    for i,ink in enumerate(a):
        try:stages.append(engine.observer_skeleton_stages(ink,CFG))
        except engine.InvalidGeometry as exc:
            stages.append(None);missing.append({"id":g.LABELS[i],"reason":str(exc)})
    result={};mats={}
    for k,n in enumerate(CFG["skeleton_observer_sizes_px"]):
        result[str(n)]={}
        for mode,name in enumerate(("raw","minimized")):
            ids=[i for i,v in enumerate(stages) if v is not None and v[k][mode].sum()>=2]
            m=np.full((g.N,g.N),np.nan,np.float32);w=np.zeros((g.N,g.N),np.int32)
            if len(ids)>1:
                refs=np.stack([point_vectors(np.argwhere(stages[i][k][mode])[:,::-1],[(1.,1.,False,0)])[0] for i in ids])
                for j in ids:
                    _,z=point_descriptor(stages[j][k][mode],FINE)
                    v=refs@z.T
                    m[ids,j]=v.max(1);w[ids,j]=v.argmax(1)
            mats[str(n)+"__"+name]=m
            sym=np.maximum(m,m.T);rows=[]
            for i,j in zip(*t.OFF):
                if not np.isfinite(sym[i,j]):continue
                x,y=(i,j) if m[i,j]>=m[j,i] else (j,i)
                sx,sy,flip,angle=FINE[int(w[x,y])]
                rows.append({"pair":g.LABELS[i]+g.LABELS[j],"similarity":float(sym[i,j]),
                             "query":g.LABELS[x],"transformed":g.LABELS[y],
                             "scale_x":sx,"scale_y":sy,"mirror":flip,"degrees":angle})
            rows.sort(key=lambda v:v["similarity"],reverse=True)
            result[str(n)][name]={"complete":len(ids),"max":rows[0]["similarity"] if rows else None,
                                  "violations":sum(v["similarity"]>LIMIT for v in rows),"pairs":rows}
    np.savez_compressed(out/"visible-fine-matrices.npz",**mats)
    return {"missing":missing,"stages":result}

def summarize(report):
    return {k:v for k,v in report.items() if k!="pairs"}|{"worst":report["pairs"][:10]}

def summarize_stages(report):
    return {"missing":report["missing"],"stages":{n:{m:summarize(v) for m,v in st.items()}
            for n,st in report["stages"].items()}}

def stage_pass(report):
    return not report["missing"] and all(v["complete"]==36 and len(v["pairs"])==630 and v["violations"]==0
            for st in report["stages"].values() for v in st.values())

def main(out):
    out=Path(out);out.mkdir(parents=True,exist_ok=True);pins=verify()
    original=g.glyph
    try:
        g.glyph=s.glyph
        graphs,search,trace=construct(out)
        paths=s.paths_for(graphs)
        (out/"paths.json").write_text(json.dumps({"labels":g.LABELS,"advance":g.ADV,"em":24,"stroke_width":s.WIDTH,"paths":paths},indent=2)+"\n")
        svg=g.chart(paths).replace("Phase200 diagnostic","Phase204 visible-skeleton diagnostic")
        (out/"chart.svg").write_text(svg);cairosvg.svg2png(bytestring=svg.encode(),write_to=str(out/"chart.png"))
        c.specimens(paths,out)
        native=g.evaluate(paths,out)
        (out/"native-details.json").write_text(json.dumps(native,separators=(",",":"),allow_nan=False)+"\n")
        legacy=t.skeleton_audit(paths,out)
        visible=visible_fine(paths,out)
        fine=t.finer(graphs)
        print("New candidate evaluation complete",flush=True)
        # Historical controls first accessed for comparison after construction.
        prior=json.loads(OLD.read_text())
        if prior["labels"]!=g.LABELS:raise ValueError("prior labels")
        oldgraphs=prior["graphs"];oldpaths=s.paths_for(oldgraphs)
        oldvisible=visible_fine(oldpaths,out/"phase203_replay")
        quality_rows={name:[dict(zip(SHAPE_KEYS,map(float,quality(v,actual_ink(v)))))|{"id":g.LABELS[i]}
                            for i,v in enumerate(group)] for name,group in (("generated",graphs),("phase203",oldgraphs))}
        (out/"pair-reports.json").write_text(json.dumps({"search":search,"fine_centerline":fine,"legacy":legacy,
            "visible":visible,"phase203_visible":oldvisible},separators=(",",":"),allow_nan=False)+"\n")
        (out/"geometry.json").write_text(json.dumps(quality_rows,indent=2,allow_nan=False)+"\n")
    finally:g.glyph=original
    passed=all(v["violations"]==0 and len(v["pairs"])==630 for v in search.values()) and fine["violations"]==0 \
           and stage_pass(legacy) and stage_pass(visible)
    summary={"status":"VISIBLE_SKELETON_EXPLORATORY_UNQUALIFIED","source_commit":os.environ.get("GITHUB_SHA"),
             "seed":SEED,"steps":STEPS,"pins":pins,"empty_start":True,"historical_seed_used":False,
             "protected_outcomes_read":False,"new_human_outcomes_read":False,"fit_performed":False,
             "independent_qualified":False,"formal_synthesis_authorized":False,"accepted_inventory_changed":False,
             "threshold":LIMIT,"transform_diagnostic_pass":passed,"trace":trace,
             "search":{k:summarize(v) for k,v in search.items()},"fine_centerline":summarize(fine),
             "legacy":summarize_stages(legacy),"visible":summarize_stages(visible),
             "phase203_visible":summarize_stages(oldvisible),"geometry":quality_rows,
             "native":c.compact(native),"files":{str(f.relative_to(out)):hashlib.sha256(f.read_bytes()).hexdigest()
               for f in sorted(out.rglob("*")) if f.is_file()}}
    (out/"summary.json").write_text(json.dumps(summary,indent=2,allow_nan=False)+"\n")

if __name__=="__main__":main(sys.argv[1])
