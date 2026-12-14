"""Phase208: finite coupled birth and cohesive structural transactions."""
import hashlib
import itertools
import json
import math
import os
from pathlib import Path
import sys

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import shortest_path
import shapely as S
from shapely.geometry import Polygon
import constructive_information as c
import configural_constructor as x
import vector_topology_constructor as v
import skeleton_geometry as sk

SEED=2026121409
N=6
PROPOSALS=14
STEPS=4
ARMS=("contrast","cohesive")

def whole_path(rng,advance):
    """Fresh continuous trajectory. No glyph templates or persistent anchors."""
    count=int(rng.integers(3,7))
    # Continuous independently located free knots; no topology class is assigned.
    p=rng.uniform([12-advance/2+2,3.5],[12+advance/2-2,20.5],(count,2))
    # Follow a free trajectory, not a triangulation or a spanning tree.
    # The endpoint tangents are allowed to differ from the interior tangents.
    tangent=np.empty_like(p)
    tangent[0]=p[1]-p[0]
    tangent[-1]=p[-1]-p[-2]
    tangent[1:-1]=(p[2:]-p[:-2])/2
    tangent*=rng.uniform(.35,1.15,(count,1))
    radii=rng.uniform(.8,1.4,count)
    sweeps=[]
    parts=[]
    for i in range(count-1):
        q=np.stack((p[i],p[i]+tangent[i]/3,p[i+1]-tangent[i+1]/3,p[i+1]))
        r=np.linspace(radii[i],radii[i+1],4)
        sweeps.append((q.tolist(),r.tolist()))
        parts.append(v.sweep(q,r))
    return v.repair(v.polygonal(S.union_all(parts)),advance),sweeps

def body(g,ink):
    # Component mass concentration after optical filtering and mild erosion.
    # No reward for making a connected body thicker; retention is separate.
    rows=[]
    for size in c.CFG["skeleton_observer_sizes_px"]:
        blur=ndi.gaussian_filter(ink,len(ink)*.65/size)>.35
        for erosion in (0.,.35):
            solid=blur if erosion==0 else ndi.distance_transform_edt(blur)>len(ink)*erosion/size
            lab,k=ndi.label(solid,np.ones((3,3)))
            counts=np.bincount(lab.ravel())[1:]
            rows.append({"size":size,"erosion_px":erosion,"components":int(k),
                         "dominant_share":float(counts.max()/counts.sum()) if len(counts) else 0.,
                         "retained":float(solid.sum()/max(1,blur.sum()))})
    parts=[p.area for p in S.get_parts(g) if not p.is_empty]
    return {"vector_share":float(max(parts)/sum(parts)),"visible":rows}

def relations(mask):
    """Broad pair relations on actual minimized graph, not topology quotas.

    Connected pairs only: joint distribution of normalized chord and graph
    distance. Disconnected-pair coverage is reported separately, never
    rewarded as structural novelty. Relative distances are scale invariant.
    """
    chains,pts=sk._chains(mask)
    pointset=pts
    pts=sorted(pts)
    n=len(pts)
    if n<2:
        return None
    p=np.asarray(pts,float)
    ids={q:i for i,q in enumerate(pts)}
    a=[];b=[];w=[]
    for q in pts:
        for t in sk._neighbors(q,pointset):
            a.append(ids[q]);b.append(ids[t]);w.append(math.dist(q,t))
    graph=csr_matrix((w,(a,b)),shape=(n,n))
    distance=shortest_path(graph,directed=False)
    chord=np.linalg.norm(p[:,None]-p[None,:],axis=2)
    i,j=np.triu_indices(n,1)
    use=np.isfinite(distance[i,j])
    if not use.any():
        return None
    scale=max(float(chord[i,j].max()),1e-9)
    u=chord[i,j][use]/scale
    # Geodesic can exceed chord for a meaningful curve/loop.
    z=np.minimum(distance[i,j][use]/scale,4.)
    hist=np.histogram2d(u,z,bins=(np.linspace(0,1.000001,9),np.linspace(0,4.000001,17)))[0]
    hist/=hist.sum()
    return {"hist":hist,"connected_pair_fraction":float(use.mean()),
            "chains":len(chains),"points":n}

def relation_distance(a,b):
    # Cumulative histogram comparison; report independently of spatial contrast.
    if a is None or b is None:
        return None
    aa=a["hist"].cumsum(0).cumsum(1)
    bb=b["hist"].cumsum(0).cumsum(1)
    return float(np.mean(abs(aa-bb)))

def describe(g,advance,baseline=None):
    # Physical size bounds for this development experiment only.
    q=c.quality(v.raster(v.path(g),112)) if not g.is_empty else None
    if q is None or q["area"]<20 or q["span"]<9:
        return None,"birth_body"
    ds,why=v.describe(g,advance,baseline or q)
    if ds is None:
        return None,why
    ds["body"]=body(g,ds["ink"])
    ds["relations"]=[relations(mini) for raw,mini in ds["stages"]]
    return ds,None

def share(desc):
    return min(d["body"]["vector_share"] for d in desc),min(
        row["dominant_share"] for d in desc for row in d["body"]["visible"])

def pair_record(a,b):
    r=np.stack([np.minimum(x.directed_contrast(p,q),x.directed_contrast(q,p))
                for p,q in zip(a["vectors"],b["vectors"])])
    return {"clean":r[:,0].tolist(),"attenuated":r[:,1:].min(axis=1).tolist(),
            "relational":[relation_distance(p,q) for p,q in zip(a["relations"],b["relations"])]}

def pair_rows(desc):
    return [dict(pair=[i,j],**pair_record(a,b)) for i,a in enumerate(desc)
            for j,b in enumerate(desc) if j>i]

def finite_birth(advance,rng):
    # The inventory is empty until one simultaneous finite-block transaction.
    # Temporary continuous region proposals are never retained as a glyph bank.
    state=tuple(Polygon() for _ in range(N))
    pool=[];descs=[];meta=[];failed={}
    for i in range(PROPOSALS):
        g,axes=whole_path(rng,advance)
        d,why=describe(g,advance)
        if why:
            failed[why]=failed.get(why,0)+1
            continue
        pool.append(g);descs.append(d);meta.append({"proposal":i,"axes_before_fit":axes})
    if len(pool)<N:
        raise ValueError("insufficient finite-region birth alternatives")
    pair={(i,j):pair_record(descs[i],descs[j]) for i,j in itertools.combinations(range(len(pool)),2)}
    def ranking(ids):
        r=[pair[i,j] for i,j in itertools.combinations(ids,2)]
        # Exact all-pair finite-block choice; no identity receives an
        # independently accepted initial shape or assigned structural class.
        return tuple(sorted(min(z["attenuated"]) for z in r))
    candidates=math.comb(len(pool),N)
    selected=max(itertools.combinations(range(len(pool)),N),key=ranking)
    assert all(g.is_empty for g in state)
    state=tuple(pool[i] for i in selected)
    ds=[descs[i] for i in selected]
    info={"empty_count":N,"proposals":PROPOSALS,"feasible":len(pool),"failed":failed,
          "joint_subsets_evaluated":candidates,"chosen":[meta[i] for i in selected],
          "initial_paths":[v.path(g) for g in state],"joint_birth_rank":ranking(selected)}
    return state,ds,info

def bend_region(g,axis,amount):
    """Coherent nonaffine displacement of all boundary points."""
    axis=np.asarray(axis,float)
    perp=np.array([-axis[1],axis[0]])
    center=np.array([g.centroid.x,g.centroid.y])
    parts=v.rings_of(g)
    scale=max(np.max(abs((r-center)@axis)) for p in parts for r in p)
    if scale<1e-9:
        return g
    out=[]
    for p in parts:
        rings=[]
        for r in p:
            t=(r-center)@axis/scale
            rings.append(r+amount*(1-t*t)[:,None]*perp)
        out.append(Polygon(rings[0],rings[1:]))
    z=S.MultiPolygon(out) if len(out)>1 else out[0]
    return v.polygonal(z) if z.is_valid else None

def operation(g,rival,advance,rng,native,kind):
    if kind=="bend":
        # Direction from own and rival major axes, not arbitrary local hooks.
        p=np.vstack((v.boundary_samples(g,rng),v.boundary_samples(rival,rng)))
        _,U=np.linalg.eigh(np.cov(p.T))
        a=U[:,-1]
        a=a if a[1]>=0 else -a
        z=bend_region(g,a,float(rng.choice([-1,1]))*2.8)
    else:
        add,cut=v.patch(g,rival,advance,rng,kind,native)
        z=v.transaction(g,add,cut,True)
    return v.repair(z,advance) if z is not None else None

def serial(ds,gs,rows):
    return {"rows":rows,"geometry":[d["geometry"] for d in ds],
            "topology":[list(v.curves.topology(g)) for g in gs],
            "body":[d["body"] for d in ds],
            "mdl":[d["mdl"] for d in ds],
            "relation_coverage":[[None if q is None else {k:z for k,z in q.items() if k!="hist"}
                                  for q in d["relations"]] for d in ds]}

def solve(initial,initial_ds,advance,arm,native,seed):
    rng=np.random.default_rng(seed)
    gs=initial
    ds=list(initial_ds)
    base=[d["geometry"] for d in ds]
    rr=pair_rows(ds)
    trace=[serial(ds,gs,rr)]
    rejected={}
    accepted=[]
    attempts=0
    for step in range(STEPS):
        i,j=min(rr,key=lambda r:min(r["attenuated"]))["pair"]
        oldkey=x.key(rr)
        improvements=[]
        for kinds in (("bend","bend"),("extend","bridge"),("bridge","cut"),("field","field"),("bend","bridge"),("cut","extend")):
            attempts+=1
            new=list(gs)
            dd=list(ds)
            why=None
            for k,l,kind in ((i,j,kinds[0]),(j,i,kinds[1])):
                new[k]=operation(gs[k],gs[l],advance,rng,native,kind)
                if new[k] is None:
                    why="invalid_transport"
                    break
                dd[k],why=describe(new[k],advance,base[k])
                if why:
                    break
            if why:
                rejected[why]=rejected.get(why,0)+1
                continue
            r=pair_rows(dd)
            if x.key(r)<=oldkey:
                continue
            improvements.append((tuple(new),dd,r,kinds))
        if improvements:
            if arm=="cohesive":
                # Explicit preference among actual positive structural gains.
                # A detached feature remains possible if it is the only useful
                # transaction; no fixed component count or tradeoff weights.
                choice=max(improvements,key=lambda z:(*share(z[1]),*x.key(z[2])))
            else:
                choice=max(improvements,key=lambda z:x.key(z[2]))
            gs,ds,rr,op=choice
            accepted.append(list(op))
        else:
            accepted.append(None)
        trace.append(serial(ds,gs,rr))
    final=[]
    for i,j in itertools.combinations(range(N),2):
        final.append({"pair":[i,j],"legacy":c.compare_masks(ds[i]["ink"],ds[j]["ink"])})
    exports=[{"path":v.path(g),"topology":list(v.curves.topology(g)),
              "native":{str(n):float(np.mean(abs(v.raster(v.path(g),n)-v.exact_area(g,n))))
                        for n in (12,18,24,48)}} for g in gs]
    return gs,{"evaluations":attempts,"rejected":rejected,"accepted":accepted,"trace":trace,
               "final_comparison":final,"exports":exports}

def charts(groups,out):
    ink=Image.new("L",(180+N*120,32+len(groups)*120),255)
    mini=Image.new("L",(180+N*3*67,32+len(groups)*78),255)
    di,dm=ImageDraw.Draw(ink),ImageDraw.Draw(mini)
    di.text((8,8),"Phase208 anonymous joint controls, not an alphabet",fill=0)
    dm.text((8,8),"Extracted minimized skeletons: 14 / 18 / 24px per control",fill=0)
    for row,(name,gs) in enumerate(groups):
        y=32+row*120; yy=32+row*78
        di.text((8,y),name,fill=0);dm.text((8,yy),name,fill=0)
        for i,g in enumerate(gs):
            a=v.raster(v.path(g),112)
            ink.paste(Image.fromarray(np.uint8(np.rint((1-a)*255))),(180+i*120,y))
            stages=v.engine.observer_skeleton_stages(a,c.CFG)
            for j,(_,m) in enumerate(stages):
                mini.paste(Image.fromarray(np.uint8(255-255*m)),(180+i*201+j*67,yy))
    ink.save(out/"controls.png")
    mini.save(out/"minimized-controls.png")
    for n in (12,18,24,48):
        im=Image.new("L",(180+N*n,28+len(groups)*(n+8)),255)
        dr=ImageDraw.Draw(im)
        dr.text((8,8),f"Exact native {n}px",fill=0)
        for row,(name,gs) in enumerate(groups):
            y=28+row*(n+8)
            dr.text((8,y),name,fill=0)
            for i,g in enumerate(gs):
                a=v.raster(v.path(g),n)
                im.paste(Image.fromarray(np.uint8(np.rint((1-a)*255))),(180+i*n,y))
        im.save(out/f"native-{n}.png")

def main(out):
    out=Path(out);out.mkdir(parents=True,exist_ok=True)
    native=v.Native(24,24)
    result={"status":"JOINT_BIRTH_CONTROLS_UNQUALIFIED","source_commit":os.environ.get("GITHUB_SHA"),
            "seed":SEED,"anonymous_controls":N,"full_alphabet_generated":False,
            "formal_synthesis_authorized":False,"historical_seed_used":False,"protected_outcomes_read":False,
            "legacy_threshold":c.LIMIT,"births":{},"interventions":{}}
    groups=[]
    for advance in (18,22):
        initial,ds,info=finite_birth(advance,np.random.default_rng(SEED))
        result["births"][str(advance)]=info
        groups.append((f"{advance}/joint birth",initial))
        for arm in ARMS:
            gs,r=solve(initial,ds,advance,arm,native,SEED+1)
            name=f"{advance}/{arm}"
            result["interventions"][name]=r
            groups.append((name,gs))
            print("Completed "+name,flush=True)
            (out/"partial.json").write_text(json.dumps(result,allow_nan=False)+"\n")
    charts(groups,out)
    (out/"partial.json").unlink()
    result["files"]={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(out.glob("*.png"))}
    (out/"summary.json").write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")

if __name__=="__main__":
    main(sys.argv[1])
