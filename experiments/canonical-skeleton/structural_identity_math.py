"""Fixed mathematical identity controls; no construction or candidate admission."""
from fractions import Fraction as F
from itertools import combinations
import json
from pathlib import Path
import sys

import numpy as np
from PIL import Image, ImageDraw

import structural_identity_orbits as orbit
import structural_restoration as sr
import joint_axis_restoration as a

TRANSFORMS=(
    ("reflection_rotation_scale",((F(-6,5),F(-4,5)),(F(-8,5),F(3,5))),(F(3,7),F(-5,3))),
    ("shear",((1,3),(0,1)),(7,-9)),
    ("extreme_scale",((F(1,1000),0),(0,1000)),(0,0)),
    ("combined",((2,5),(-3,1)),(17,-13)))

def mask_orbit(mask,cache):
    mask=np.asarray(mask,bool)
    key=(mask.shape,np.packbits(mask).tobytes())
    if key not in cache:
        points=sorted(tuple(map(int,p)) for p in np.argwhere(mask))
        lookup={p:i for i,p in enumerate(points)}
        pixels=set(points)
        edges=[(i,lookup[z]) for i,p in enumerate(points) for z in sr.sk._neighbors(p,pixels)
               if i<lookup[z]]
        cache[key]=orbit.canonical(orbit.graph([(x,y) for y,x in points],edges))
    return cache[key]

def grid_score(x,y):
    x,y=np.asarray(x,float),np.asarray(y,float)
    rx=a.old.point_vectors(x,[a.ID])[0]
    ry=a.old.point_vectors(y,[a.ID])[0]
    fw=float((ry@a.old.point_vectors(x,a.old.FINE).T).max())
    bw=float((rx@a.old.point_vectors(y,a.old.FINE).T).max())
    return {"source_to_target":fw,"target_to_source":bw,"worst":max(fw,bw),
            "flag":max(fw,bw)>sr.LIMIT}

def cubic_points(cp,n=16):
    cp=tuple(tuple(orbit.rational(x) for x in p) for p in cp)
    points=[]
    for k in range(n+1):
        t=F(k,n);u=1-t;w=(u**3,3*u*u*t,3*u*t*t,t**3)
        points.append(tuple(sum(w[j]*cp[j][i] for j in range(4)) for i in range(2)))
    return orbit.graph(points,[(i,i+1) for i in range(n)])

def gallery(groups,out):
    im=Image.new("L",(980,28+len(groups)*140),255);draw=ImageDraw.Draw(im)
    draw.text((6,5),"Exact rational PL controls; each panel uniformly fit for display",fill=0)
    for k,(label,graphs) in enumerate(groups):
        y=28+k*140;draw.text((6,y+4),label,fill=0)
        for j,(name,g) in enumerate(graphs):
            z=np.asarray(g.points,float);lo=z.min(0);hi=z.max(0)
            pts=(z-(lo+hi)*.5)*(102./max(float(np.max(hi-lo)),1e-9))+[180+j*160+75,y+68]
            for u,w in g.edges:draw.line([tuple(pts[u]),tuple(pts[w])],fill=0,width=2)
            for p in pts:draw.ellipse((p[0]-1,p[1]-1,p[0]+1,p[1]+1),fill=0)
            draw.text((180+j*160+3,y+122),name[:23],fill=0)
    im.save(out/"mathematical-graphs.png")

def serialize(g):
    return {"points":[[str(x) for x in p] for p in g.points],"edges":g.edges}

def run(out):
    out=Path(out);out.mkdir(parents=True,exist_ok=True)
    cp=[(0,0),(2,5),(5,-1),(8,3)]
    shapes={
        "point":orbit.graph([(0,0)],[]),
        "line":orbit.graph([(0,0),(4,0)],[(0,1)]),
        "collinear_gaps":orbit.graph([(0,0),(2,0),(3,0),(5,0)],[(0,1),(2,3)]),
        "open_bend":orbit.graph([(0,0),(4,0),(5,3)],[(0,1),(1,2)]),
        "four_landmark_path":orbit.graph([(0,0),(2,1),(3,4),(7,3)],[(0,1),(1,2),(2,3)]),
        "branch":orbit.graph([(0,0),(3,0),(5,2),(4,5),(2,4)],[(0,1),(1,2),(1,3),(3,4)]),
        "loop":orbit.graph([(0,0),(4,0),(6,3),(3,7),(1,4)],[(0,1),(1,2),(2,3),(3,4),(4,0)]),
        "sampled_cubic":cubic_points(cp)}
    positive=[];negative=[];galleries=[]
    for name,g in shapes.items():
        src=orbit.canonical(g);panels=[("original",g)]
        for label,M,t in TRANSFORMS:
            z=orbit.transformed(g,M,t)
            if name=="sampled_cubic":
                matrix=tuple(tuple(orbit.rational(x) for x in row) for row in M)
                offset=tuple(orbit.rational(x) for x in t)
                direct=cubic_points([orbit.add(orbit.mv(matrix,p),offset) for p in cp])
                if direct!=z:raise RuntimeError("cubic sample transformation mismatch")
            w=orbit.witness(src,orbit.canonical(z))
            if not w["equivalent"]:raise RuntimeError("lost known exact affine copy")
            positive.append({"shape":name,"transform":label,"witness":w,
                "grid":grid_score(g.points,z.points) if len(g.points)>1 else None,
                "target":serialize(z)})
            panels.append((label,z))
        galleries.append((name,panels))
    for name,g,h in [
        ("collinear_gap_change",shapes["collinear_gaps"],
         orbit.graph([(0,0),(2,0),(4,0),(6,0)],[(0,1),(2,3)])),
        ("nonaffine_same_topology",shapes["four_landmark_path"],
         orbit.graph([(0,0),(2,1),(3,4),(8,3)],[(0,1),(1,2),(2,3)])),
        ("removed_edge",shapes["loop"],orbit.graph(shapes["loop"].points,shapes["loop"].edges[:-1])),
        ("cubic_control_change_sampled",shapes["sampled_cubic"],cubic_points([(0,0),(2,6),(5,-1),(8,3)]))]:
        w=orbit.witness(orbit.canonical(g),orbit.canonical(h))
        if w["equivalent"]:raise RuntimeError("unexpected exact equivalence in negative control "+name)
        negative.append({"shape":name,"witness":w,"grid":grid_score(g.points,h.points),
                         "source":serialize(g),"target":serialize(h)})
        galleries.append((name,[("source",g),("changed",h)]))
    gallery(galleries,out)
    result={"positive":positive,"negative":negative,"original_graphs":{k:serialize(g) for k,g in shapes.items()},
            "grid_missed_exact_copies":sum(z["grid"] is not None and not z["grid"]["flag"] for z in positive),
            "model":"exact noded rational PL support; sampled cubic equivalence only for the given sampling"}
    (out/"mathematical-controls.json").write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")
    return {"positive":len(positive),"negative":len(negative),"grid_missed_exact_copies":result["grid_missed_exact_copies"]}

if __name__=="__main__":run(sys.argv[1])
