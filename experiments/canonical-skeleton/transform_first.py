"""Explicit transform collision protection, development only."""
import hashlib
import json
import os
from pathlib import Path
import sys
import math

import cairosvg
import numpy as np
from PIL import Image
from scipy import ndimage as ndi

import skeleton_first as s
import robust_joint as g
import cohesive_joint as c
import native_diagnostic as d
import engine

SEED=2026121404
STEPS=3600
LIMIT=.74
S=32
OFF=np.triu_indices(g.N,1)
SEARCH_SCALE=(.75,1.,4/3)
AUDIT_SCALE=(.67,.8,1.,1.25,1.5)
OLD=g.HERE/"results/skeleton-first/skeleton-first-20261214-01/graphs.json"

def verify():
    values=json.loads((g.HERE/"transform-first-pins.json").read_text())
    for path,sha in values.items():
        if d.gitblob((g.ROOT/path).read_bytes())!=sha:raise ValueError("pin "+path)
    cfg=json.loads((g.HERE/"config.json").read_text())
    if cfg["collision_threshold"]!=LIMIT:raise ValueError("development threshold mismatch")
    return values

def grid(scales,delta):
    return [(float(x),float(y),flip,angle) for x in scales for y in scales
            for flip in (False,True) for angle in range(0,360,delta)]

def normalized(lines):
    mid,length=s.arc_data(lines)
    center=(mid*length[:,None]).sum(0)/length.sum()
    radius=np.linalg.norm(np.concatenate(lines)-center,axis=1).max()
    if radius<=1e-8:raise ValueError("degenerate centerline")
    return [(l-center)/radius for l in lines]

def raster(lines):
    # Supersample continuous coordinates to avoid integer-grid identity cues.
    a=s.line_raster([l*23.5+31.5 for l in lines],64,2)
    a=np.asarray(Image.fromarray(np.uint8(a*255)).resize((S,S),Image.Resampling.BOX),np.float32)/255
    a=ndi.gaussian_filter(a,1.15)
    v=a.ravel();return v/max(float(np.linalg.norm(v)),1e-9)

def descriptor(graph,transforms):
    lines=normalized(s.samples(graph))
    ref=raster(lines)
    variants=[]
    # Recenter after anisotropic scaling; isotropic magnitude cancels.
    for sx,sy,flip,angle in transforms:
        a=math.radians(angle);cs=math.cos(a);sn=math.sin(a)
        R=np.array([[cs,sn],[-sn,cs]])
        z=normalized([(l*np.array([-sx if flip else sx,sy]))@R for l in lines])
        variants.append(raster(z))
    return ref,np.stack(variants).astype(np.float32)

def matrices(desc,old=None,changed=None):
    n=len(desc);nv=len(desc[0][1]);refs=np.stack([v[0] for v in desc])
    if changed is None:
        changed=np.arange(n);m=np.zeros((n,n),np.float32);w=np.zeros((n,n),np.int32)
    else:
        changed=np.asarray(changed);m=old[0].copy();w=old[1].copy()
    variants=np.stack([v[1] for v in desc])
    a=(refs[changed]@variants.reshape(n*nv,-1).T).reshape(len(changed),n,nv)
    m[changed]=a.max(2);w[changed]=a.argmax(2)
    b=(refs@variants[changed].reshape(len(changed)*nv,-1).T).reshape(n,len(changed),nv)
    m[:,changed]=b.max(2);w[:,changed]=b.argmax(2)
    return m,w

def rank(mat,prefs):
    m=np.maximum(mat,mat.T);v=m[OFF];excess=np.maximum(v-LIMIT,0)
    cost=float(.6*v.max()+.4*np.sort(v)[-g.N:].mean()+np.array([.45,.18,.12,.08])@np.array(
          [np.mean([x[0] for x in prefs]),np.mean([x[1] for x in prefs]),
           np.mean([x[2] for x in prefs]),max(x[2] for x in prefs)]))
    return (float(excess.max()),int(np.count_nonzero(excess)),float(excess.sum()),cost)

def pref(graph):
    _,center,graph_extra,raster_extra=s.descriptor(graph)
    return center,graph_extra,raster_extra

def pair_report(m,w,transforms):
    sym=np.maximum(m,m.T)
    i,j=np.triu_indices(len(m),1)
    order=np.argsort(sym[i,j])[::-1]
    rows=[]
    for k in order:
        a,b=int(i[k]),int(j[k])
        x,y=(a,b) if m[a,b]>=m[b,a] else (b,a)
        sx,sy,flip,angle=transforms[int(w[x,y])]
        rows.append({"pair":g.LABELS[a]+g.LABELS[b],"similarity":float(sym[a,b]),
                     "query":g.LABELS[x],"transformed":g.LABELS[y],
                     "scale_x":sx,"scale_y":sy,"mirror":flip,"degrees":angle})
    return {"max":rows[0]["similarity"],"violations":sum(r["similarity"]>LIMIT for r in rows),
            "pairs":rows}

def construct(out):
    rng=np.random.default_rng(SEED)
    blank=[{"nodes":[],"edges":[]} for _ in range(g.N)]
    assert all(not v["edges"] for v in blank)
    graphs=[s.fresh(rng) for _ in blank]
    (out/"initial-graphs.json").write_text(json.dumps(graphs,separators=(",",":"))+"\n")
    transforms=grid(SEARCH_SCALE,45)
    z=[descriptor(v,transforms) for v in graphs];prefs=[pref(v) for v in graphs]
    m,w=matrices(z);score=rank(m,prefs);trace=[{"step":0,"rank":score}]
    accepted=0
    for step in range(1,STEPS+1):
        n=3 if step<STEPS//2 else 2
        if rng.random()<.5:
            sym=np.maximum(m,m.T);k=int(np.argmax(sym[OFF]))
            target=int(rng.choice([OFF[0][k],OFF[1][k]]))
            ids=[target,*map(int,rng.choice([j for j in range(g.N) if j!=target],n-1,replace=False))]
        else:ids=rng.choice(g.N,n,replace=False).tolist()
        q=list(graphs);z2=list(z);p2=list(prefs);changed=[]
        for i in ids:
            # Reuse Phase202 schedule over a normalized step coordinate.
            q[i]=s.proposal(graphs[i],rng,int(step*s.STEPS/STEPS))
            if q[i] is not graphs[i]:
                z2[i]=descriptor(q[i],transforms);p2[i]=pref(q[i]);changed.append(i)
        if changed:
            m2,w2=matrices(z2,(m,w),changed)
            score2=rank(m2,p2)
            if score2<score:
                graphs,z,prefs,m,w,score=q,z2,p2,m2,w2,score2;accepted+=1
        if step%100==0:
            trace.append({"step":step,"rank":score,"accepted":accepted})
            if step%600==0:print("Joint proposals "+str(step),flush=True)
    full,fw=matrices(z)
    if not np.allclose(m,full,rtol=0,atol=2e-6):raise ValueError("incremental matrix parity")
    (out/"graphs.json").write_text(json.dumps({"labels":g.LABELS,"graphs":graphs},indent=2)+"\n")
    (out/"trace.json").write_text(json.dumps(trace,indent=2)+"\n")
    return graphs,pair_report(full,fw,transforms),trace

def finer(graphs):
    # Stream transformed references per identity: avoid the full 36 x 1200 x
    # 1024 allocation. All 36 queries are offered to every transformed rival.
    transforms=grid(AUDIT_SCALE,15)
    refs=np.stack([raster(normalized(s.samples(v))) for v in graphs])
    m=np.empty((g.N,g.N),np.float32);w=np.empty((g.N,g.N),np.int32)
    for j,v in enumerate(graphs):
        _,z=descriptor(v,transforms);scores=refs@z.T
        m[:,j]=scores.max(1);w[:,j]=scores.argmax(1)
    return pair_report(m,w,transforms)

def legacy_matrix(values):
    # Legacy references have shape (4096,9); variants (72,4096).
    count=len(values);a0=values[0][0].shape[1];b0=len(values[0][1])
    shifts=np.concatenate([v[0] for v in values],axis=1)
    variants=np.concatenate([v[1] for v in values],axis=0)
    pair=(variants@shifts).reshape(count,b0,count,a0).max((1,3))
    pair=np.maximum(pair,pair.T)
    # Exact original formula on representative pairs.
    for i,j in ((0,count-1),(count//2,0)):
        expect=max(float(np.max(values[i][1]@values[j][0])),float(np.max(values[j][1]@values[i][0])))
        if abs(float(pair[i,j])-expect)>2e-6:raise ValueError("legacy matrix parity")
    return pair

def skeleton_audit(paths,out):
    out.mkdir(parents=True,exist_ok=True)
    cfg=json.loads((g.HERE/"config.json").read_text())
    a=g.masks(paths,g.LABELS,cfg["analysis_px"]);rows=[];missing=[];stage_rows=[]
    for i,ink in enumerate(a):
        try:stages=engine.observer_skeleton_stages(ink,cfg)
        except (engine.InvalidGeometry,ValueError) as e:
            missing.append({"id":g.LABELS[i],"reason":str(e)})
            stages=[(np.zeros((64,64),bool),np.zeros((64,64),bool)) for _ in range(3)]
        rows.append([m for _,m in stages]);stage_rows.append(stages)
    s.skeleton_chart(rows,out)
    res={};mats={}
    for k,n in enumerate(cfg["skeleton_observer_sizes_px"]):
        res[str(n)]={}
        for mode in (0,1):
            name="raw" if mode==0 else "minimized"
            ids=[i for i,st in enumerate(stage_rows) if st[k][mode].any()]
            values=[]
            for i in ids:
                _,shift,variants=engine._shape_descriptor_arrays(stage_rows[i][k][mode],cfg)
                values.append((shift,variants))
            matrix=np.full((g.N,g.N),np.nan,np.float32);pairs=[]
            if len(ids)>1:
                pair=legacy_matrix(values)
                matrix[np.ix_(ids,ids)]=pair
                rr,cc=np.triu_indices(len(ids),1)
                for j in np.argsort(pair[rr,cc])[::-1]:
                    pairs.append({"pair":g.LABELS[ids[rr[j]]]+g.LABELS[ids[cc[j]]],"similarity":float(pair[rr[j],cc[j]])})
            mats[str(n)+"__"+name]=matrix
            res[str(n)][name]={"complete":len(ids),"max":pairs[0]["similarity"] if pairs else None,
                                "violations":sum(v["similarity"]>LIMIT for v in pairs),"pairs":pairs}
    np.savez_compressed(out/"skeleton-matrices.npz",**mats)
    return {"missing":missing,"stages":res}

def main(out):
    out=Path(out);out.mkdir(parents=True,exist_ok=True);pins=verify()
    graphs,search,trace=construct(out);paths=s.paths_for(graphs)
    (out/"paths.json").write_text(json.dumps({"labels":g.LABELS,"advance":g.ADV,"em":24,"stroke_width":s.WIDTH,"paths":paths},indent=2)+"\n")
    original=g.glyph
    try:
        g.glyph=s.glyph
        svg=g.chart(paths).replace("Phase200 diagnostic","Phase203 transform-constrained skeletons")
        (out/"chart.svg").write_text(svg);cairosvg.svg2png(bytestring=svg.encode(),write_to=str(out/"chart.png"))
        c.specimens(paths,out)
        result=g.evaluate(paths,out)
        (out/"native-details.json").write_text(json.dumps(result,separators=(",",":"),allow_nan=False)+"\n")
        audit=skeleton_audit(paths,out)
        old=json.loads(OLD.read_text())
        if old["labels"]!=g.LABELS:raise ValueError("old labels")
        prior=old["graphs"];oldout=out/"phase202_replay";oldout.mkdir(exist_ok=True)
        oldaudit=skeleton_audit(s.paths_for(prior),oldout)
        print("Legacy skeleton audit complete",flush=True)
    finally:g.glyph=original
    fine=finer(graphs);oldfine=finer(prior)
    complete=not audit["missing"] and all(v["complete"]==36 for st in audit["stages"].values() for v in st.values())
    collisions=search["violations"]+fine["violations"]+sum(v["violations"] for st in audit["stages"].values() for v in st.values())
    summary={"status":"TRANSFORM_DIAGNOSTIC_UNQUALIFIED","source_commit":os.environ.get("GITHUB_SHA"),
             "seed":SEED,"steps":STEPS,"pins":pins,"empty_start":True,"historical_seed_used":False,
             "protected_outcomes_read":False,"new_human_outcomes_read":False,"fit_performed":False,
             "independent_qualified":False,"formal_synthesis_authorized":False,"accepted_inventory_changed":False,
             "threshold":LIMIT,"transform_diagnostic_pass":complete and collisions==0,
             "search":search,"fine":fine,"legacy":audit,"phase202_replay":{"fine":oldfine,"legacy":oldaudit},
             "trace":trace,"native":c.compact(result),"component_counts":[s.components(v) for v in graphs],
             "files":{str(f.relative_to(out)):hashlib.sha256(f.read_bytes()).hexdigest() for f in sorted(out.rglob("*")) if f.is_file()}}
    (out/"summary.json").write_text(json.dumps(summary,indent=2,allow_nan=False)+"\n")

if __name__=="__main__":main(sys.argv[1])
