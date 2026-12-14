"""Phase209: construct from visible structural chains rather than accidental ink."""
import hashlib
import itertools
import json
import math
import os
from pathlib import Path
import sys

import numpy as np
from scipy import ndimage as ndi
from scipy.spatial import cKDTree
import shapely as S
from shapely.geometry import Point, Polygon
from shapely.ops import nearest_points

import constructive_information as c
import configural_constructor as x
import vector_topology_constructor as v
import joint_birth_constructor as j
import description_models as mdl
import skeleton_geometry as sk
import visible_skeleton as old

SEED=2026121410
STEPS=4
SIZE=18
ARMS=("region","visible_chain")

def inverse_frame(ink,size):
    # Same crop, rounded resize and integer padding as engine.center_shape.
    cfg=c.CFG
    blur=cfg["simplification_blurs"][cfg["skeleton_observer_sizes_px"].index(size)]
    visible=ndi.gaussian_filter(ink,cfg["analysis_px"]*blur/size)
    fg=np.argwhere(visible>.18)
    if len(fg)<2:
        raise ValueError("invisible source")
    low=fg.min(0)
    dims=fg.max(0)+1-low
    scale=(cfg["canonical_canvas"]-16)/max(dims)
    new=np.maximum(1,np.rint(dims*scale).astype(int))
    offset=(cfg["canonical_canvas"]-new)//2
    def physical(yx):
        yx=np.asarray(yx,float)
        source=(yx-offset+.5)*dims/new+low
        return source[...,::-1]*24/len(ink)
    return physical

def quad_to_cubic(q):
    a,b,z=np.asarray(q,float)
    return np.stack((a,(a+2*b)/3,(z+2*b)/3,z))

def fit_chain(chain,physical):
    # Split only to represent a closed path; all vertices/edges remain covered.
    sections=[chain]
    if chain[0]==chain[-1] and len(chain)>3:
        k=int(np.argmax(np.linalg.norm(np.asarray(chain)-chain[0],axis=1)))
        if 0<k<len(chain)-1:
            sections=[chain[:k+1],chain[k:]]
    pieces=[]
    cost=0.
    for part in sections:
        if len(part)<2:
            continue
        fitted=mdl.describe_chain(part,False,False,1.35,0.,terminal_run=0.,terminal_tolerance=0.)
        for item in fitted:
            p=physical(item.coordinates)
            bez=np.asarray(c.line(p[0],p[-1])) if item.kind=="line" else quad_to_cubic(p)
            pieces.append(bez)
            cost+=item.cost
    return pieces,cost

def graph_model(desc):
    """All visible graph edges, including cycles, short chains and singletons."""
    ink=desc["ink"]
    mask=desc["stages"][c.CFG["skeleton_observer_sizes_px"].index(SIZE)][1]
    physical=inverse_frame(ink,SIZE)
    chains,points=sk._chains(mask)
    distance=ndi.distance_transform_edt(ink>.5)*24/len(ink)
    def radii(p):
        # Retain locally useful stroke thickness, but do not reconstruct
        # overlapping thick blobs as arbitrarily huge circles.
        idx=(np.asarray(p)[...,::-1]*len(ink)/24-.5).T
        return np.clip(ndi.map_coordinates(distance,idx,order=1,mode="nearest"),.85,1.45)
    model=[]
    covered=set()
    total_cost=0.
    all_edges={tuple(sorted((p,q))) for p in points for q in sk._neighbors(p,points)}
    for chain in chains:
        pp,cost=fit_chain(chain,physical)
        if not pp:
            continue
        # Junction and chain endpoint sharing are exact, not proximity based.
        for a,b in zip(chain,chain[1:]):
            covered.add(tuple(sorted((a,b))))
        total_cost+=cost
        model.append({"source":chain,"curves":pp,"radii":[radii(p) for p in pp],
                      "terminal":[len(sk._neighbors(chain[0],points))==1,
                                  len(sk._neighbors(chain[-1],points))==1],
                      "cost":cost})
    if covered!=all_edges:
        raise ValueError("incomplete visible chain coverage")
    isolated=[physical(p) for p in sorted(points) if not sk._neighbors(p,points)]
    report={"size":SIZE,"edges":len(all_edges),"covered_edges":len(covered),
            "chains":len(chains),"fitted_chains":len(model),"closed_chains":sum(ch[0]==ch[-1] for ch in chains),
            "isolated":len(isolated),"primitives":sum(len(q["curves"]) for q in model),
            "chain_fit_cost":total_cost,"isolated_cost_unassigned":len(isolated)}
    return model,isolated,report

def render_model(model,isolated,advance):
    parts=[v.sweep(p,r) for ch in model for p,r in zip(ch["curves"],ch["radii"])]
    parts.extend(Point(*p).buffer(.95,quad_segs=12) for p in isolated)
    if not parts:
        return Polygon()
    return v.repair(v.polygonal(S.union_all(parts)),advance)

def sampled(ch):
    return np.concatenate([c.bezier(21)@p for p in ch["curves"]])

def aligned_rival(own,rival):
    p=np.asarray(own,float);q=np.asarray(rival,float)
    a=x.affine_registration(p,q)
    if a["method"]=="whitened_affine_witness":
        mat=np.asarray(a["matrix"])
    else:
        # Legacy witness fallback on rank-deficient shapes.
        mat=(x.rotation(a["angle_rad"])@np.diag([(-1 if a["reflection"] else 1)*a["axis_ratio"],1])).T
    z=c.normalize(c.normalize(q)@mat)
    rms=np.sqrt(np.mean(np.sum((p-p.mean(0))**2,axis=1)))
    return p.mean(0)+z*rms,a["method"]

def choose_common(model,rival):
    tree=cKDTree(rival)
    def merit(ch):
        p=sampled(ch)
        length=sum(np.linalg.norm(np.diff(c.bezier(21)@q,axis=0),axis=1).sum() for q in ch["curves"])
        return float(length*np.mean(np.exp(-tree.query(p)[0]**2/4)))
    return max(range(len(model)),key=lambda i:merit(model[i]))

def reroute(model,index,rival,sign):
    """Replace a broad chain in a continuous coordinate field.

    Nonterminal shared junctions remain fixed. Free terminal(s) can move.
    No new branch, ink blob or local tiny cut is required to make a difference.
    """
    ch=model[index]
    pp=ch["curves"]
    length=np.array([np.linalg.norm(np.diff(c.bezier(33)@p,axis=0),axis=1).sum() for p in pp])
    starts=np.r_[0.,np.cumsum(length)]
    p=sampled(ch)
    chord=p[-1]-p[0]
    if np.linalg.norm(chord)<.5:
        _,U=np.linalg.eigh(np.cov(p.T))
        chord=U[:,-1]
    normal=np.array([-chord[1],chord[0]])/max(np.linalg.norm(chord),1e-9)
    tree=cKDTree(rival)
    directions=(normal,-normal)
    def potential(d):
        return float(np.mean(np.minimum(tree.query(p+3*d)[0],6)))
    normal=max(directions,key=potential)*sign
    curves=[]
    for k,q in enumerate(pp):
        t=(starts[k]+np.linspace(0,1,4)*length[k])/max(starts[-1],1e-9)
        weight=np.sin(np.pi*t)
        if ch["terminal"][0]:
            weight=np.maximum(weight,(1-t)**2)
        if ch["terminal"][1]:
            weight=np.maximum(weight,t*t)
        # Exact continuity at shared knots, including closed cycles.
        if k==0 and not ch["terminal"][0]:
            weight[0]=0.
        if k==len(pp)-1 and not ch["terminal"][1]:
            weight[-1]=0.
        curves.append(q+3.2*weight[:,None]*normal)
    new=list(model)
    new[index]={**ch,"curves":curves}
    return new

def bridge(model,rival,sign):
    # Connect existing broad axis sites across a genuine gap, not a local hook.
    p=np.concatenate([sampled(ch)[::5] for ch in model])
    tree=cKDTree(p)
    other=cKDTree(rival)
    i,k=np.triu_indices(len(p),1)
    length=np.linalg.norm(p[i]-p[k],axis=1)
    good=(length>4)&(length<13)
    if not good.any():
        return model
    i,k=i[good],k[good]
    mid=(p[i]+p[k])/2
    value=tree.query(mid)[0]+.5*other.query(mid)[0]
    z=int(np.argmax(value))
    a,b=p[i[z]],p[k[z]]
    q=np.asarray(c.line(a,b))
    normal=np.array([a[1]-b[1],b[0]-a[0]])/np.linalg.norm(b-a)
    q[1:3]+=sign*1.2*normal
    return model+[{"source":[],"curves":[q],"radii":[np.full(4,1.05)],
                   "terminal":[False,False],"cost":None}]

def connect_fragments(g,advance):
    """One broad continuous joining proposal, not a forced topology rule."""
    parts=sorted((p for p in S.get_parts(g) if not p.is_empty),key=lambda p:p.area,reverse=True)
    if len(parts)<2:
        return g
    a,b=nearest_points(parts[0],parts[1])
    q=c.line(np.array(a.coords[0]),np.array(b.coords[0]))
    return v.repair(v.polygonal(g.union(v.sweep(q,[1.05]*4))),advance)

def chain_options(g,desc,rival,rd,advance,rng,native):
    model,isolated,report=graph_model(desc)
    other,_,_=graph_model(rd)
    if not model or not other:
        return None,report
    p=np.concatenate([sampled(ch) for ch in model])
    q=np.concatenate([sampled(ch) for ch in other])
    aligned,method=aligned_rival(p,q)
    idx=choose_common(model,aligned)
    # Fixed operator budget; each is a constructive alternative, not a retry.
    opt=[render_model(model,isolated,advance),
         render_model(reroute(model,idx,aligned,1),isolated,advance),
         render_model(reroute(model,idx,aligned,-1),isolated,advance),
         render_model(bridge(model,aligned,1),isolated,advance),
         render_model(bridge(model,aligned,-1),isolated,advance)]
    # Retain free signed topology, but propose a constructive connection when
    # the operation would scatter the main body.
    add,cut=v.patch(g,rival,advance,rng,"field",native)
    signed=v.repair(v.transaction(g,add,cut,True),advance)
    opt.append(connect_fragments(signed,advance))
    return opt,{**report,"common_chain":idx,"registration":method}

def geometry_record(ds,gs,rows):
    return j.serial(ds,gs,rows)

def solve(initial,initial_ds,advance,arm,native,seed):
    rng=np.random.default_rng(seed)
    gs=initial
    ds=list(initial_ds)
    base=[d["geometry"] for d in ds]
    rr=j.pair_rows(ds)
    trace=[geometry_record(ds,gs,rr)]
    attempts=0
    rejected={}
    accepted=[]
    model_reports=[]
    for step in range(STEPS):
        i,k=min(rr,key=lambda r:min(r["attenuated"]))["pair"]
        oldkey=x.key(rr)
        options={}
        if arm=="visible_chain":
            for a,b in ((i,k),(k,i)):
                try:
                    opt,report=chain_options(gs[a],ds[a],gs[b],ds[b],advance,rng,native)
                except (ValueError,v.engine.InvalidGeometry) as exc:
                    opt,report=None,{"unavailable":str(exc)}
                options[a]=opt
                model_reports.append({"step":step,"id":a,**report})
        improvements=[]
        # Identical budget and all-pair evaluation. Selection preference matches
        # Phase208, so comparison tests access, not a new primary objective.
        kinds=(("bend","bend"),("extend","bridge"),("bridge","cut"),("field","field"),("bend","bridge"),("cut","extend"))
        for t,op in enumerate(kinds):
            attempts+=1
            new=list(gs);dd=list(ds);why=None
            for pos,(a,b) in enumerate(((i,k),(k,i))):
                if arm=="region":
                    new[a]=j.operation(gs[a],gs[b],advance,rng,native,op[pos])
                else:
                    new[a]=None if options[a] is None else options[a][(t+(2 if pos else 0))%6]
                if new[a] is None:
                    why="unavailable_constructor"
                    break
                dd[a],why=j.describe(new[a],advance,base[a])
                if why:
                    break
            if why:
                rejected[why]=rejected.get(why,0)+1
                continue
            r=j.pair_rows(dd)
            if x.key(r)>oldkey:
                improvements.append((tuple(new),dd,r,t))
        if improvements:
            gs,ds,rr,t=max(improvements,key=lambda z:(*j.share(z[1]),*x.key(z[2])))
            accepted.append(t)
        else:
            accepted.append(None)
        trace.append(geometry_record(ds,gs,rr))
    final=[{"pair":[a,b],"legacy":c.compare_masks(ds[a]["ink"],ds[b]["ink"])}
           for a,b in itertools.combinations(range(j.N),2)]
    return gs,ds,{"evaluations":attempts,"rejected":rejected,"accepted":accepted,
                  "model_reports":model_reports,"trace":trace,"final_comparison":final,
                  "exports":[{"path":v.path(g),"native":{str(n):float(np.mean(abs(v.raster(v.path(g),n)-v.exact_area(g,n))))
                             for n in (12,18,24,48)}} for g in gs]}

def perturbations(ds):
    # Intervene on actual rendered ink, not solely on a normalized descriptor.
    # Six identities, same physics; compare to self and every rival.
    clean=[]
    for d in ds:
        clean.append([old.point_vectors(np.argwhere(m)[:,::-1],x.FINE)
                      for _,m in d["stages"]])
    rows=[]
    for i,d in enumerate(ds):
        ink=d["ink"]
        try:
            model,_,_=graph_model(d)
        except (ValueError,v.engine.InvalidGeometry) as exc:
            rows.append({"id":i,"unavailable":str(exc)})
            continue
        if not model:
            rows.append({"id":i,"unavailable":"no visible chain"})
            continue
        p=max((sampled(ch) for ch in model),key=lambda p:float(np.linalg.norm(np.diff(p,axis=0),axis=1).sum()))
        center=p[len(p)//2]
        xx,yy=c.grid(len(ink));xx+=12;yy+=12
        distance=(xx-center[0])**2+(yy-center[1])**2
        for label,window in (("attenuate",1-.65*np.exp(-distance/8)),
                             ("remove_local",distance>1.75**2)):
            a=ink*window
            record={"id":i,"kind":label,"center":center.tolist(),"retained_mass":float(a.sum()/ink.sum())}
            if record["retained_mass"]<.5:
                record["unavailable"]="more than half ink removed"
            else:
                try:
                    stages=v.engine.observer_skeleton_stages(a,c.CFG)
                    scores=[]
                    for k,(_,m) in enumerate(stages):
                        ref=old.point_vectors(np.argwhere(m)[:,::-1],x.IDENTITY)[0]
                        similarity=[float((z[k]@ref).max()) for z in clean]
                        scores.append({"size":c.CFG["skeleton_observer_sizes_px"][k],
                                       "self":similarity[i],"rivals":[{"id":b,"similarity":s} for b,s in enumerate(similarity) if b!=i]})
                    record["scores"]=scores
                except (ValueError,v.engine.InvalidGeometry) as exc:
                    record["unavailable"]=str(exc)
            rows.append(record)
    return rows

def reachability():
    cases={}
    for label in ("variable_radius","junction","closed","disconnected"):
        g=v.vectorize(c.reachability()[label])
        desc,why=v.describe(g,22,c.quality(v.raster(v.path(g),112)))
        if desc is None:
            cases[label]={"unavailable":why}
            continue
        model,isolated,report=graph_model(desc)
        z=render_model(model,isolated,22)
        a=v.raster(v.path(z),112)
        stages=v.engine.observer_skeleton_stages(a,c.CFG)
        cases[label]={**report,"initial_path":v.path(g),"reconstructed_path":v.path(z),
                      "initial_topology":list(v.curves.topology(g)),"final_topology":list(v.curves.topology(z)),
                      "visible_topologies":[{"source":list(sk.topology(b[1])),"reconstructed":list(sk.topology(q[1]))} for b,q in zip(desc["stages"],stages)],
                      "normalized_contrast":c.contrasts(desc["ink"],a)[0]}
    return cases

def main(out):
    out=Path(out);out.mkdir(parents=True,exist_ok=True)
    native=v.Native(24,24)
    result={"status":"VISIBLE_CHAIN_CONTROLS_UNQUALIFIED","source_commit":os.environ.get("GITHUB_SHA"),
            "seed":SEED,"anonymous_controls":j.N,"full_alphabet_generated":False,
            "formal_synthesis_authorized":False,"historical_seed_used":False,"protected_outcomes_read":False,
            "legacy_threshold":c.LIMIT,"reachability":reachability(),"births":{},"interventions":{}}
    groups=[]
    (out/"partial.json").write_text(json.dumps(result,allow_nan=False)+"\n")
    for advance in (18,22):
        initial,ds,info=j.finite_birth(advance,np.random.default_rng(SEED))
        result["births"][str(advance)]=info
        groups.append((f"{advance}/joint birth",initial))
        (out/"partial.json").write_text(json.dumps(result,allow_nan=False)+"\n")
        for arm in ARMS:
            gs,dd,r=solve(initial,ds,advance,arm,native,SEED+1)
            name=f"{advance}/{arm}"
            r["feature_loss"]=perturbations(dd)
            result["interventions"][name]=r
            groups.append((name,gs))
            print("Completed "+name,flush=True)
            (out/"partial.json").write_text(json.dumps(result,allow_nan=False)+"\n")
    j.charts(groups,out)
    from PIL import Image,ImageDraw
    with Image.open(out/"controls.png") as old_chart:
        chart=old_chart.copy()
    draw=ImageDraw.Draw(chart)
    draw.rectangle((0,0,chart.width,27),fill=255)
    draw.text((8,8),"Phase209 anonymous joint controls - not an alphabet",fill=0)
    chart.save(out/"controls.png")
    rt=Image.new("L",(420,32+len(result["reachability"])*120),255)
    draw=ImageDraw.Draw(rt)
    draw.text((8,8),"Round trip: source / visible-chain reconstruction",fill=0)
    for row,(name,record) in enumerate(result["reachability"].items()):
        y=32+row*120
        draw.text((8,y),name,fill=0)
        if "unavailable" in record:
            draw.text((180,y),record["unavailable"],fill=0)
            continue
        for i,key in enumerate(("initial_path","reconstructed_path")):
            a=v.raster(record[key],112)
            rt.paste(Image.fromarray(np.uint8(np.rint((1-a)*255))),(180+i*120,y))
    rt.save(out/"roundtrip.png")
    (out/"partial.json").unlink()
    result["files"]={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(out.glob("*.png"))}
    (out/"summary.json").write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")

if __name__=="__main__":
    main(sys.argv[1])
