"""Bounded fresh continuous graph exploration, not a production solver."""
import copy
import hashlib
import json
import math
import os
from pathlib import Path
import sys

import cairosvg
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi

import robust_joint as g
import cohesive_joint as c
import native_diagnostic as d
import engine

SEED=2026121403
STEPS=2400
CENTER=np.array([9.,12.5])
LOW=np.array([2.,3.2])
HIGH=np.array([16.,21.6])
WIDTH=1.8
S=32
T=np.linspace(0,1,25)[:,None]
WEIGHTS=np.array([.60,.40,.45,.18,.12,.08])
OFF=np.triu_indices(g.N,1)

def verify():
    pins=json.loads((g.HERE/"skeleton-first-pins.json").read_text())
    for path,sha in pins.items():
        if d.gitblob((g.ROOT/path).read_bytes())!=sha:
            raise ValueError("input pin "+path)
    return pins

def point(rng):
    return np.clip(CENTER+rng.normal(0,[3.5,4.5]),LOW,HIGH).tolist()

def edge(rng,a,b):
    return {"a":a,"b":b,"u":rng.normal(0,1.7,2).tolist(),"v":rng.normal(0,1.7,2).tolist()}

def curves(graph):
    result=[]
    for e in graph["edges"]:
        a=np.array(graph["nodes"][e["a"]]);b=np.array(graph["nodes"][e["b"]])
        u=a+(b-a)/3+np.array(e["u"])
        v=a+2*(b-a)/3+np.array(e["v"])
        result.append((a,u,v,b))
    return result

def samples(graph):
    return [(1-T)**3*a+3*(1-T)**2*T*u+3*(1-T)*T*T*v+T**3*b for a,u,v,b in curves(graph)]

def arc_data(lines):
    mid=np.concatenate([(l[:-1]+l[1:])/2 for l in lines])
    length=np.concatenate([np.linalg.norm(np.diff(l,axis=0),axis=1) for l in lines])
    return mid,length

def valid(graph):
    if not graph["edges"] or len(graph["nodes"])>12 or len(graph["edges"])>16:
        return False
    lines=samples(graph);allp=np.concatenate(lines)
    if not np.isfinite(allp).all() or (allp<LOW-1e-8).any() or (allp>HIGH+1e-8).any():
        return False
    lengths=np.array([np.linalg.norm(np.diff(l,axis=0),axis=1).sum() for l in lines])
    return bool(np.all(lengths>1.1) and 6<=lengths.sum()<=100 and np.ptp(allp,axis=0).max()>=5)

def fresh(rng):
    graph={"nodes":[],"edges":[]}
    if graph["nodes"] or graph["edges"]:raise ValueError("nonempty start")
    for _ in range(1000):
        graph={"nodes":[point(rng),point(rng)],"edges":[edge(rng,0,1)]}
        if valid(graph):return graph
    raise ValueError("birth feasibility")

def components(graph):
    parent=list(range(len(graph["nodes"])))
    def root(i):
        while parent[i]!=i:i=parent[i]
        return i
    for e in graph["edges"]:parent[root(e["a"])]=root(e["b"])
    return len({root(i) for i in range(len(parent))})

def clean(graph):
    live=sorted({e[k] for e in graph["edges"] for k in ("a","b")})
    remap={v:i for i,v in enumerate(live)}
    graph["nodes"]=[graph["nodes"][i] for i in live]
    for e in graph["edges"]:
        e["a"]=remap[e["a"]];e["b"]=remap[e["b"]]
    return graph

def split(graph,i):
    e=graph["edges"][i]
    a,u,v,b=curves(graph)[i]
    p=(a+u)/2;q=(u+v)/2;r=(v+b)/2
    s=(p+q)/2;t=(q+r)/2;m=(s+t)/2
    j=len(graph["nodes"]);graph["nodes"].append(m.tolist())
    def as_edge(ia,ib,A,U,V,B):
        return {"a":ia,"b":ib,"u":(U-A-(B-A)/3).tolist(),
                "v":(V-A-2*(B-A)/3).tolist()}
    graph["edges"][i]=as_edge(e["a"],j,a,p,s,m)
    graph["edges"].append(as_edge(j,e["b"],m,t,r,b))
    return j

def proposal(graph,rng,step):
    q=copy.deepcopy(graph);n=len(q["nodes"]);m=len(q["edges"])
    scale=1.5*(1-step/STEPS)+.25
    op=int(rng.choice(7,p=[.29,.23,.20,.10,.07,.08,.03]))
    if op==0:
        i=int(rng.integers(n))
        q["nodes"][i]=np.clip(np.asarray(q["nodes"][i])+rng.normal(0,scale,2),LOW,HIGH).tolist()
    elif op==1:
        i=int(rng.integers(m));k="u" if rng.random()<.5 else "v"
        q["edges"][i][k]=(np.asarray(q["edges"][i][k])+rng.normal(0,scale,2)).tolist()
    elif op in (2,3):
        if op==3 and n<11 and m<15:i=split(q,int(rng.integers(m)))
        else:i=int(rng.integers(n))
        j=len(q["nodes"]);q["nodes"].append(point(rng));q["edges"].append(edge(rng,i,j))
    elif op==4:
        i,j=map(int,rng.choice(n,2,replace=False))
        if not any({e["a"],e["b"]}=={i,j} for e in q["edges"]):q["edges"].append(edge(rng,i,j))
    elif op==5 and m>1:
        q["edges"].pop(int(rng.integers(m)));clean(q)
    elif op==6:
        q["nodes"].extend([point(rng),point(rng)]);q["edges"].append(edge(rng,n,n+1))
    return q if valid(q) else graph

def line_raster(lines,size,thickness=1):
    im=Image.new("L",(size,size))
    draw=ImageDraw.Draw(im)
    for l in lines:
        pts=[tuple(map(float,p)) for p in l]
        draw.line(pts,fill=255,width=thickness,joint="curve")
    return np.asarray(im,dtype=np.float32)/255

def descriptor(graph):
    lines=samples(graph);mid,length=arc_data(lines)
    center=(mid*length[:,None]).sum(0)/length.sum()
    radial=((mid-CENTER)/[7.,9.2])**2
    cc=float(np.sum(((center-CENTER)/[7.,9.2])**2)+.45*np.average(np.maximum(np.sqrt(radial.sum(1))-.55,0)**2,weights=length))
    allp=np.concatenate(lines);radius=np.abs(allp-center).max()
    canonical=[(l-center)*(12.5/max(radius,1e-8))+(S-1)/2 for l in lines]
    a=line_raster(canonical,S,1)
    a=ndi.gaussian_filter(a,1.15)
    v=np.stack([np.rot90(z,k) for z in (a,a[:,::-1]) for k in range(4)]).reshape(8,-1)
    v/=np.maximum(np.linalg.norm(v,axis=1,keepdims=True),1e-9)
    native=line_raster([l+[3,0] for l in lines],24,2)
    _,n=ndi.label(native>.5,structure=g.STRUCT)
    return v.astype(np.float32),cc,components(graph)-1,max(0,int(n)-1)

def terms(desc):
    v=np.stack([x[0] for x in desc])
    # Each canonical query faces every transformed rival, in both directions.
    sim=(v[:,0]@v.reshape(-1,S*S).T).reshape(g.N,g.N,8).max(2)
    sim=np.maximum(sim,sim.T)
    upper=sim[OFF];tail=np.sort(upper)[-g.N:]
    values=np.array([upper.max(),tail.mean(),np.mean([x[1] for x in desc]),
                     np.mean([x[2] for x in desc]),np.mean([x[3] for x in desc]),max(x[3] for x in desc)])
    return values,float(values@WEIGHTS)

def construct(out):
    rng=np.random.default_rng(SEED)
    blank=[{"nodes":[],"edges":[]} for _ in range(g.N)]
    assert all(not x["edges"] for x in blank)
    graphs=[fresh(rng) for _ in blank]
    (out/"initial-graphs.json").write_text(json.dumps(graphs,separators=(",",":"))+"\n")
    desc=[descriptor(x) for x in graphs];val,loss=terms(desc)
    trace=[{"step":0,"terms":val.tolist(),"objective":loss,"accepted":True}]
    accepted=0
    for step in range(1,STEPS+1):
        # Whole inventory remains the unit of acceptance; simultaneous local
        # moves are proposed on a variable subset, not individually admitted.
        count=3 if step<STEPS//2 else 2
        ids=rng.choice(g.N,count,replace=False)
        q=list(graphs);z=list(desc)
        for i in ids:
            q[i]=proposal(graphs[i],rng,step)
            if q[i] is not graphs[i]:z[i]=descriptor(q[i])
        new,score=terms(z)
        ok=score<loss-1e-8
        if ok:
            graphs,desc,val,loss=q,z,new,score;accepted+=1
        if step%50==0 or step==STEPS:
            trace.append({"step":step,"terms":val.tolist(),"objective":loss,"accepted_moves":accepted})
    (out/"trace.json").write_text(json.dumps(trace,indent=2,allow_nan=False)+"\n")
    (out/"graphs.json").write_text(json.dumps({"labels":g.LABELS,"graphs":graphs},indent=2,allow_nan=False)+"\n")
    return graphs,trace

def paths_for(graphs):
    return ["".join("M%.6f,%.6fC%.6f,%.6f %.6f,%.6f %.6f,%.6f"%tuple(np.concatenate((a,u,v,b))) for a,u,v,b in curves(graph)) for graph in graphs]

def glyph(path,style="regular",upper=False):
    slant=' transform="matrix(1 0 -0.12 1 1.44 0)"' if "italic" in style else ""
    width=WIDTH+(.65 if "bold" in style else 0)
    bar=('<path d="M2,1.2H16" stroke="black" fill="none" stroke-width="'+("1.1" if "bold" in style else ".85")+'"/>') if upper else ""
    return f'<g{slant}><path d="{path}" fill="none" stroke="black" stroke-width="{width}" stroke-linecap="round" stroke-linejoin="round"/>{bar}</g>'

def skeleton_chart(rows,out):
    # Original free curves and actual old-engine minimized skeleton masks.
    im=Image.new("L",(9*150,4*170),255);dr=ImageDraw.Draw(im)
    for i,(label,masks) in enumerate(zip(g.LABELS,rows)):
        x=i%9*150;y=i//9*170
        dr.text((x+6,y+5),label,fill=0)
        for k,m in enumerate(masks):
            tile=Image.fromarray(np.uint8(255-255*m)).resize((42,42),Image.Resampling.NEAREST)
            im.paste(tile,(x+4+k*48,y+26))
        dr.text((x+6,y+74),"14   18   24 px",fill=0)
    im.save(out/"extracted-skeletons.png")

def skeleton_audit(paths,out):
    cfg=json.loads((g.HERE/"config.json").read_text())
    a=g.masks(paths,g.LABELS,cfg["analysis_px"])
    rows=[];missing=[];stage_rows=[]
    for i,ink in enumerate(a):
        try:
            stages=engine.observer_skeleton_stages(ink,cfg)
        except (engine.InvalidGeometry,ValueError) as e:
            missing.append({"id":g.LABELS[i],"reason":str(e)})
            stages=[(np.zeros((64,64),bool),np.zeros((64,64),bool)) for _ in range(3)]
        rows.append([m for _,m in stages]);stage_rows.append(stages)
    skeleton_chart(rows,out)
    res={}
    for k,n in enumerate(cfg["skeleton_observer_sizes_px"]):
        res[str(n)]={}
        for mode in (0,1):
            valid_ids=[i for i,s in enumerate(stage_rows) if s[k][mode].any()]
            values=[]
            for i in valid_ids:
                ori,shift,variants=engine._shape_descriptor_arrays(stage_rows[i][k][mode],cfg)
                values.append((shift,variants))
            if len(values)>1:
                shifts=np.concatenate([x[0] for x in values])
                vars=np.concatenate([x[1] for x in values])
                count=len(values);a0=len(values[0][0]);b0=len(values[0][1])
                pair=(vars@shifts.T).reshape(count,b0,count,a0).max((1,3))
                pair=np.maximum(pair,pair.T)
                rr,cc=np.triu_indices(count,1);rank=np.argsort(pair[rr,cc])[::-1][:10]
                worst=[{"pair":g.LABELS[valid_ids[rr[j]]]+g.LABELS[valid_ids[cc[j]]],"similarity":float(pair[rr[j],cc[j]])} for j in rank]
            else:worst=[]
            res[str(n)]["raw" if mode==0 else "minimized"]={"complete":len(valid_ids),"worst":worst}
    return {"missing":missing,"stages":res}

def main(out):
    out=Path(out);out.mkdir(parents=True,exist_ok=True);pins=verify()
    graphs,trace=construct(out);paths=paths_for(graphs)
    (out/"paths.json").write_text(json.dumps({"labels":g.LABELS,"advance":g.ADV,"em":24,"stroke_width":WIDTH,"paths":paths},indent=2)+"\n")
    # Scoped rendering adapter: retain all pinned Phase200 evaluation logic.
    original=g.glyph
    try:
        g.glyph=glyph
        svg=g.chart(paths).replace("Phase200 diagnostic","Phase202 skeleton-first diagnostic")
        (out/"chart.svg").write_text(svg);cairosvg.svg2png(bytestring=svg.encode(),write_to=str(out/"chart.png"))
        c.specimens(paths,out)
        results=g.evaluate(paths,out)
        audit=skeleton_audit(paths,out)
    finally:
        g.glyph=original
    (out/"details.json").write_text(json.dumps({"evaluation":results,"skeleton":audit},separators=(",",":"),allow_nan=False)+"\n")
    summary={"status":"SKELETON_EXPLORATORY_UNQUALIFIED","source_commit":os.environ.get("GITHUB_SHA"),
             "seed":SEED,"steps":STEPS,"pins":pins,"empty_start":True,"historical_seed_used":False,
             "protected_outcomes_read":False,"new_human_outcomes_read":False,"fit_performed":False,
             "independent_qualified":False,"formal_synthesis_authorized":False,"accepted_inventory_changed":False,
             "trace":trace,"component_counts":[components(x) for x in graphs],"native":c.compact(results),
             "skeleton":audit,"files":{f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in sorted(out.iterdir()) if f.is_file()}}
    (out/"summary.json").write_text(json.dumps(summary,indent=2,allow_nan=False)+"\n")

if __name__=="__main__":main(sys.argv[1])
