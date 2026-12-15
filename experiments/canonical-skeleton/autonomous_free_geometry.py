"""Phase225: bounded, target-free joint direct search on genuinely free states.

No reference outlines, glyph bank, assigned topology or previous inventory.
Only jointly measured transactions can enter the current four-state group.
"""
from itertools import combinations, product
import json
import math
import os
from pathlib import Path
import sys

import numpy as np
from PIL import Image, ImageDraw
from scipy.spatial import cKDTree
import shapely as S
from shapely import affinity
from shapely.geometry import Polygon, MultiPolygon

import free_geometry_state as f
import boundary_conforming as b
import geometry_access_audit as ga
import joint_axis_restoration as a
import implicit_curve_constructor as ic
import cohesive_curve_constructor as cc
import structural_support_constructor as ss
import structural_restoration as sr
import constructive_information as c
import vector_topology_constructor as v

N=4
LABELS=tuple(str(i) for i in range(N))
BIRTH_POLLS=8
ROUNDS=4
AFFINE_TRIALS=4
GRID=ga.GRID
LIMITS=ss.LIMITS
OPS=("free_path","branch","bridge","delete","reconnect","merge",
     "deform","split_deform","fill","cut","boundary_deform")
VISIBLE=a.CHANNELS[1:]
PAIRS=tuple(combinations(range(N),2))
PRIMES=np.array([2,3,5,7,11,13,17,19,23,29,31,37,41,43,47,53,
                 59,61,67,71,73,79,83,89,97,101,103,107,109,113,127,131],float)

def poll(k):
    # Deterministic continuous direct-search directions, not glyph samples
    # from a finite latent chart. No persistent candidate bank.
    return (float(k)*np.sqrt(PRIMES)+.5)%1.

def pick(u,n):
    if n<=0:raise ValueError("no available incidence")
    return min(int(u*n),n-1)

def disk(u,radius=6.8,center=(12.,12.)):
    theta=2*np.pi*u[1]
    return np.asarray(center)+radius*np.sqrt(u[0])*np.array([np.cos(theta),np.sin(theta)])

def joint_empty():
    return tuple(f.State(precision=GRID) for _ in range(N))

def translated(s,delta):
    g=s.graph
    nodes=g.nodes.copy()
    nodes[:,:2]+=delta
    return f.State(a.Graph(nodes,g.edges,g.handles.copy()),
                   affinity.translate(s.added,xoff=delta[0],yoff=delta[1]),
                   affinity.translate(s.cut,xoff=delta[0],yoff=delta[1]),s.precision)

def center(s):
    z=s.region(v.FINE_TOL)
    if z.is_empty:return s
    return translated(s,12.-np.array([z.centroid.x,z.centroid.y]))

def conflicts(i,descs,rows):
    # Actual current group witnesses. No new observer, no fixed rival.
    trees=[]
    if descs is None:return trees
    for name in VISIBLE:
        incident=[r for r in rows if i in r["pair"] and r["channel"]==name]
        if not incident:raise ValueError("missing incident visible response")
        r=max(incident,key=lambda z:z["similarity"])
        M,t=ic.skeleton_witness(descs,r)
        source,target=r["source"],r["target"]
        if i==target:
            z=descs[source]["physical"][name][0]@M.T+t
        else:
            z=(descs[target]["physical"][name][0]-t)@np.linalg.inv(M).T
        trees.append(cKDTree(z))
    return trees

def destination(k,trees):
    if not trees:return disk(poll(k))
    # Fresh continuous poll locations; maximize minimum distance to actual
    # aligned rivals, used ONLY for the proposal direction.
    points=np.stack([disk(poll(k+j)) for j in range(12)])
    clearance=np.min(np.stack([t.query(points)[0] for t in trees]),axis=0)
    return points[int(np.argmax(clearance))]

def insertion(s,k,mode,trees=()):
    u=poll(k);g=s.graph
    ends=[None,None]
    # Arbitrary free endpoints, independent handles and variable radii.
    if not g.edges:
        angle=2*np.pi*u[2]
        d=np.array([np.cos(angle),np.sin(angle)])
        mid=disk(u,1.8)
        span=7.5+4.5*u[3]
        start,end=mid-.5*span*d,mid+.5*span*d
    else:
        start=disk(u)
        end=destination(k+37,trees)
        if mode=="branch":
            s,j=s.split(pick(u[4],len(g.edges)),.15+.7*u[5])
            g=s.graph;ends[0]=j;start=g.nodes[j,:2]
        elif mode=="bridge":
            i=pick(u[4],len(g.nodes))
            js=[j for j in range(len(g.nodes)) if j!=i]
            j=js[pick(u[5],len(js))]
            ends=[i,j];start,end=g.nodes[[i,j],:2]
    p=np.asarray(c.line(start,end),float)
    scale=min(4.5,max(1.5,float(np.linalg.norm(end-start))*.65))
    p[1:3]+=scale*(2*u[6:10].reshape(2,2)-1)
    radii=.85+.65*u[10:12]
    for i,j in enumerate(ends):
        if j is not None:radii[i]=g.nodes[j,2]
    return s.insert(p,radii,tuple(ends))[0]

def patch(k,trees=(),large=False):
    u=poll(k)
    ctr=12.+.4*(destination(k+11,trees)-12.) if trees else disk(u,1.5)
    count=3+pick(u[2],4)
    # A freely placed, independently handled closed boundary; the point
    # count is a poll budget, never a required count in the final geometry.
    z=np.stack([poll(k+71*(j+1))[:6] for j in range(count)])
    angles=np.sort(2*np.pi*z[:,0])
    radii=(3.7+3.*z[:,1]) if large else (1.4+3.1*z[:,1])
    pts=ctr+radii[:,None]*np.stack((np.cos(angles),np.sin(angles)),axis=1)
    controls=[]
    for j,(x,y) in enumerate(zip(pts,np.roll(pts,-1,axis=0))):
        q=np.asarray(c.line(x,y),float)
        q[1:3]+=(2*z[j,2:6].reshape(2,2)-1)*min(2.5,np.linalg.norm(y-x)*.4)
        controls.append(q)
    return b.cubic_region([controls],precision=GRID)

def birth(s,k):
    if s.graph.edges or not s.region().is_empty:raise ValueError("birth must start empty")
    u=poll(k)
    # A bounded local transaction can activate either signed boundary or
    # free sweep operations, and can activate several at once. No topology
    # is assigned to an identity; all alternatives have joint evaluation.
    if u[0]<.23:
        s=s.surgery(add=patch(k+13,large=True))
    else:
        s=insertion(s,k,"free_path")
    for j in range(pick(u[1],4)):
        z=poll(k+101*(j+1));op=pick(z[0],5)
        if op<3:s=insertion(s,k+101*(j+1),("free_path","branch","bridge")[op])
        elif op==3:s=s.surgery(add=patch(k+101*(j+1)))
        else:s=s.surgery(cut=patch(k+101*(j+1)))
    return center(s)

def merge(s,k):
    g=s.graph
    edges={tuple(sorted(e)) for e in g.edges}
    pairs=[(i,j) for i,j in combinations(range(len(g.nodes)),2) if (i,j) not in edges]
    if not pairs:return None
    pairs.sort(key=lambda z:np.linalg.norm(g.nodes[z[0],:2]-g.nodes[z[1],:2]))
    i,j=pairs[pick(poll(k)[0],len(pairs))]
    nodes=g.nodes.copy()
    nodes[i]=(nodes[i]+nodes[j])*.5
    lookup={n:(i if n==j else n) for n in range(len(nodes))}
    used=sorted(set(lookup.values()))
    idx={n:t for t,n in enumerate(used)}
    edges=tuple((idx[lookup[x]],idx[lookup[y]]) for x,y in g.edges)
    return s.replace_graph(a.Graph(nodes[used],edges,g.handles.copy()))

def deform(s,k,trees,split=False,step=1.):
    g=s.graph
    if not g.edges:return None
    u=poll(k)
    if split:
        s,j=s.split(pick(u[0],len(g.edges)),.15+.7*u[1])
        g=s.graph
    else:j=pick(u[0],len(g.nodes))
    nodes=g.nodes.copy();handles=g.handles.copy()
    for i in range(len(nodes)):
        d=2*poll(k+23*(i+1))[:2]-1
        if trees:
            _,idx=trees[0].query(nodes[i,:2])
            away=nodes[i,:2]-trees[0].data[idx]
            d+=away/max(1.,np.linalg.norm(away))
        nodes[i,:2]+=step*d*(1. if i==j else .3)
        nodes[i,2]=np.clip(nodes[i,2]+step*.18*(2*poll(k+19*(i+1))[2]-1),.85,1.50)
    for i in range(len(handles)):
        handles[i]+=step*(2*poll(k+31*(i+1))[4:8].reshape(2,2)-1)
    return s.replace_graph(a.Graph(nodes,g.edges,handles))

def warp_boundary(g,k,step):
    if g.is_empty:return g
    u=poll(k);parts=[]
    rings=[r for p in S.get_parts(g) for r in (p.exterior,*p.interiors)]
    ring=rings[pick(u[0],len(rings))]
    xy=np.asarray(ring.coords)[:-1]
    origin=xy[pick(u[1],len(xy))]
    delta=step*(2*u[2:4]-1)
    def moved(r):
        p=np.asarray(r.coords)[:-1]
        return p+np.exp(-np.sum((p-origin)**2,axis=1)/8.)[:,None]*delta
    for p in S.get_parts(g):
        parts.append(Polygon(moved(p.exterior),[moved(r) for r in p.interiors]))
    z=parts[0] if len(parts)==1 else MultiPolygon(parts)
    if not z.is_valid:raise ValueError("invalid boundary poll")
    return z

def edit(s,k,op,trees,step):
    g=s.graph;u=poll(k)
    if op in ("free_path","branch","bridge"):
        h=insertion(s,k,op,trees)
    elif op in ("delete","reconnect"):
        if not g.edges:return None
        h=s.delete([pick(u[0],len(g.edges))])
        if op=="reconnect":h=insertion(h,k+43,"branch",trees)
    elif op=="merge":
        h=merge(s,k)
    elif op in ("deform","split_deform"):
        h=deform(s,k,trees,op=="split_deform",step)
    elif op in ("fill","cut"):
        z=patch(k,trees)
        h=s.surgery(**{("add" if op=="fill" else "cut"):z})
    elif op=="boundary_deform":
        if s.added.is_empty and s.cut.is_empty:return None
        h=f.State(g,warp_boundary(s.added,k,step),warp_boundary(s.cut,k+11,step),s.precision)
    else:raise ValueError("unknown free operation")
    return center(h) if h is not None else None

def visible_description(z):
    # Identical exported-ink observer and physical maps as a.describe,
    # without inventing a generating axis for a filled-only state.
    ink=v.raster(v.path(z),c.CFG["analysis_px"])
    quality=sr.body_rows(ink,a.ADV)
    quality.update(generated_axis=None,vector_topology=list(v.curves.topology(z)),
                   bounds=list(z.bounds),axes={})
    stages=v.engine.observer_skeleton_stages(ink,c.CFG)
    pts={};maps={}
    for size,(raw,mini) in zip(sr.SIZES,stages):
        physical=a.vc.inverse_frame(ink,size)
        scale=1./(physical([1.,1.])-physical([0.,0.]))
        for kind,mask in (("raw",raw),("minimized",mini)):
            name=f"{size}/{kind}"
            p=np.argwhere(mask)[:,::-1].astype(float)
            if len(p)<2:raise ValueError("degenerate "+name)
            pts[name]=p;maps[name]=(physical(p[:,::-1]),scale)
            quality["axes"][name]=sr.axis_rows(ink,mask,size,a.ADV)
    return {"region":z,"ink":ink,"quality":quality,"points":pts,"physical":maps,"stages":stages}

def physical(s,d):
    q=d["quality"];g=s.graph
    x0,y0,x1,y1=q["bounds"]
    centers=[q["ink_center"],*q["axes"].values()]
    aq=q["generated_axis"]
    if aq is not None:centers.append(aq["center"])
    bad=[]
    if max(z["peripheral_excess"] for z in centers)>LIMITS["peripheral"]+1e-10 or (
            aq is not None and aq["center"]["peripheral_excess"]>LIMITS["generated_peripheral"][0]+1e-10):
        bad.append("radial_center")
    if max(z["centroid_squared"] for z in centers)>.12:bad.append("centroid")
    if q["span"]<9 or not 12<=q["physical_area"]<=75 or x0<1.65 or x1>22.35 or y0<1.5 or y1>22.5:
        bad.append("extent_or_area")
    if any(z["retained_fraction"]<LIMITS["erosion_retained"]-1e-10 for k,z in q["views"].items() if k.endswith("/0.35")):
        bad.append("erosion_survival")
    # Connectedness is a preference; any component or counter erased or
    # introduced by actual optical extraction is a separate instability.
    topology=q["vector_topology"]
    if any(z["topology"]!=topology for z in q["axes"].values()):
        bad.append("visible_topology_instability")
    if list(v.curves.topology(s.region(v.TOL)))!=topology:bad.append("sweep_resolution_instability")
    legacy=None;lengths=[];exposure=[];sweep=None
    if aq is not None:
        legacy=[k for _,k in a.geometry_failures([d],{**LIMITS,"generated_peripheral":[LIMITS["generated_peripheral"][0]]})]
        lengths=ga.path_lengths(g);exposure=cc.exposure_rows(g)
        sweep=ga.legacy_parts(g,a.region(g,v.FINE_TOL,allow_disconnected=True).area)
        if min(lengths)<1.5:bad.append("short_coherent_path")
        if aq["minimum_relative_speed"]<.12 or aq["max_sample_turn"]>.60:
            bad.append("legacy_parameter_regularity")
        if sweep["metrics"]["coverage"]<.70 or any(not r["exposed_samples"] for r in exposure):
            bad.append("redundant_overlap")
        if aq["radius_range"][0]<.85-1e-8 or aq["radius_range"][1]>1.50+1e-8:bad.append("radius")
        for path in cc.structural_paths(g):
            if not S.intersects_xy(d["region"],path.points).any():
                bad.append("unsupported_axis_path");break
    # Independent center/cohesion preferences, no weighted sum.
    cohesion=(max(z["components"] for z in q["views"].values()),
              1.-min(z["dominant_share"] for z in q["views"].values()))
    radial=max(z["radial_second_moment"] for z in centers)
    return {"bad":bad,"legacy":legacy,"coherent_lengths":lengths,
            "coherent_exposure":exposure,"sweep_regularity":sweep,
            "cohesion":cohesion,"radial":radial,"generated_axis_present":aq is not None}

def serial(s):
    return {"graph":s.graph.serial(),"added":v.path(s.added),"cut":v.path(s.cut),"precision":s.precision}

def materialize(s,identity,number,op):
    rec={"identity":identity,"number":number,"operation":op,"state":serial(s),"path":"","decision":"rejected"}
    d=None
    try:
        z=s.region(v.FINE_TOL);rec["path"]=v.path(z)
        if z.is_empty or not z.is_valid:raise ValueError("empty or invalid free region")
        d=a.describe(s.graph,allow_disconnected=True,region_override=z) if s.graph.edges else visible_description(z)
        rec["quality"]=d["quality"]
        rec["physical"]=physical(s,d)
        rec["decision"]="joint_option"
    except (ValueError,v.engine.InvalidGeometry,S.errors.GEOSException) as exc:
        d=None;rec["error"]=str(exc);rec["decision"]="extraction_or_geometry_reject"
    return {"s":s,"d":d,"record":rec}

def pair_tables(options):
    flat=[(i,j,q["d"]) for i,block in enumerate(options) for j,q in enumerate(block)]
    table={(i,j,u,w):[] for i,j in PAIRS for u in range(len(options[i])) for w in range(len(options[j]))}
    for name in a.CHANNELS:
        present=[(i,j,d) for i,j,d in flat if name in d["points"]]
        if not present:continue
        refs=np.stack([a.old.point_vectors(d["points"][name],[a.ID])[0] for i,j,d in present])
        scores=np.zeros((len(present),len(present)));winner=np.zeros_like(scores,dtype=int)
        for t,(_,_,d) in enumerate(present):
            z=a.old.point_vectors(d["points"][name],a.old.FINE)
            sim=refs@z.T;scores[:,t]=sim.max(1);winner[:,t]=sim.argmax(1)
        for x,y in combinations(range(len(present)),2):
            i,u,_=present[x];j,w,_=present[y]
            if i==j:continue
            target,source=(x,y) if scores[x,y]>=scores[y,x] else (y,x)
            table[i,j,u,w].append({"channel":name,"pair":[i,j],
                                   "similarity":float(scores[target,source]),
                                   "target":present[target][0],"source":present[source][0],
                                   "transform":int(winner[target,source])})
    for key,rows in table.items():
        if {r["channel"] for r in rows}&set(VISIBLE)!=set(VISIBLE):
            raise ValueError("missing actual visible pair response")
    return table

def group_rows(table,choice):
    return [r for i,j in PAIRS for r in table[i,j,choice[i],choice[j]]]

def rank_values(values):
    if not values:return (0.,0,0.,0.)
    p=np.array(values);excess=np.maximum(0.,p-sr.LIMIT)
    return (float(excess.max()),int(np.count_nonzero(excess)),float(excess.sum()),float(p.max()))

def rank(rows,phys):
    hard=[len(q["bad"]) for q in phys]
    vr=rank_values([r["similarity"] for r in rows if r["channel"]!="axis"])
    ar=rank_values([r["similarity"] for r in rows if r["channel"]=="axis"])
    # All actual visible pairs mandatory; axis is independently applicable
    # only if both generate one. Missing axis is never a passing legacy row.
    return (max(hard),sum(hard),max(vr[0],ar[0]),vr[0],vr[1],ar[0],ar[1],
            max(q["cohesion"][0] for q in phys),max(q["cohesion"][1] for q in phys),
            max(q["radial"] for q in phys),vr[2],ar[2],vr[3],ar[3])

def phys_for(options,choice):
    return [options[i][j]["record"]["physical"] for i,j in enumerate(choice)]

def visible_rank(rows):
    return rank_values([r["similarity"] for r in rows if r["channel"]!="axis"])

def ranked_choices(options,table,baseline=None,base_rows=None,base_phys=None):
    old=None if baseline is None else rank(base_rows,base_phys)
    ranked=[]
    for choice in product(*(range(len(block)) for block in options)):
        if baseline is not None and not any(choice):continue
        rows=group_rows(table,choice)
        phys=phys_for(options,choice)
        k=rank(rows,phys)
        if old is not None:
            if k>=old:continue
            # Removing an axis cannot win solely by erasing its comparison.
            # Any such edit must improve actual visible distinction.
            if sum(q["generated_axis_present"] for q in phys)<sum(q["generated_axis_present"] for q in base_phys):
                if visible_rank(rows)>=visible_rank(base_rows):continue
        ranked.append((k,choice))
    ranked.sort()
    return ranked

def audit_affine(ds,cache):
    # Every pair in both directions on actual exported regions. Reuse only
    # exact polygon-path-identical pair results within this one experiment.
    rows=[]
    for i,j in PAIRS:
        key=(v.path(ds[i]["region"]),v.path(ds[j]["region"]))
        if key not in cache:
            w=sr.affine.bidirectional(ds[i]["region"],ds[j]["region"],72)
            residual=min(q["residual"] for q in w.values())
            cache[key]={"residual":residual,"exact_control_tolerance_flag":residual<=sr.EXACT_CONTROL_TOL,"witnesses":w}
        rows.append({"pair":[i,j],**cache[key]})
    return {"pairs":rows,"tested":len(rows),"expected":len(PAIRS),
            "exact_flags":sum(r["exact_control_tolerance_flag"] for r in rows)}

def affine_ok(w,old):
    if old is None:return w["exact_flags"]==0
    if any(not q["exact_control_tolerance_flag"] and z["exact_control_tolerance_flag"] for q,z in zip(old["pairs"],w["pairs"])):
        return False
    return min(q["residual"] for q in w["pairs"])>=min(q["residual"] for q in old["pairs"])-1e-8

def group_summary(group,rows,w):
    phys=[q["record"]["physical"] for q in group]
    channels={}
    for name in a.CHANNELS:
        r=[x for x in rows if x["channel"]==name]
        channels[name]={"tested":len(r),"expected":len(PAIRS),
                        "flags":sum(x["similarity"]>sr.LIMIT for x in r),
                        "worst":max((x["similarity"] for x in r),default=None),"pairs":r}
    visible_ok=all(channels[name]["tested"]==len(PAIRS) and channels[name]["flags"]==0 for name in VISIBLE)
    axis_ok=channels["axis"]["flags"]==0 and channels["axis"]["tested"]==len(PAIRS)
    physical_ok=not any(q["bad"] for q in phys)
    legacy_ok=all(q["legacy"]==[] for q in phys)
    return {"rank":rank(rows,phys),"channels":channels,"physical":phys,"affine":w,
            "geometry":[q["record"]["quality"] for q in group],
            "states":[q["record"]["state"] for q in group],"paths":[q["record"]["path"] for q in group],
            "visible_pass":visible_ok,"generated_axis_all_pairs_pass":axis_ok,"physical_diagnostic_pass":physical_ok,
            "legacy_physical_all_pass":legacy_ok,
            "structurally_feasible":bool(visible_ok and axis_ok and physical_ok and legacy_ok and w["exact_flags"]==0)}

def galleries(proposals,out,round_index):
    cols=8;nr=math.ceil(len(proposals)/cols)
    im=Image.new("L",(cols*124,30+nr*140),255);axes=Image.new("L",im.size,255)
    draw=ImageDraw.Draw(im);da=ImageDraw.Draw(axes)
    draw.text((8,8),"Actual local proposals including rejected",fill=0)
    da.text((8,8),"Original generating axes (blank for boundary-only)",fill=0)
    views={(size,kind):Image.new("L",(cols*84,28+nr*88),255) for size in sr.SIZES for kind in ("raw","minimized")}
    vd={key:ImageDraw.Draw(img) for key,img in views.items()}
    for key,d in vd.items():d.text((8,6),f"Actual {key[0]}px {key[1]}",fill=0)
    for j,q in enumerate(proposals):
        rec=q["record"];s=q["s"];d=q["d"];x=j%cols*124;y=30+j//cols*140
        label=f'{rec["identity"]}:{rec["number"]} {rec["decision"]}'
        if rec["path"]:im.paste(Image.fromarray(np.uint8(np.rint(255*(1-v.raster(rec["path"],112))))),(x+4,y))
        draw.text((x+4,y+113),label[:23],fill=0);da.text((x+4,y+113),label[:23],fill=0)
        for p,_ in a.curves(s.graph):
            da.line([tuple(z) for z in v.curves.flatten(p,.02)*112/24+[x+4,y]],fill=0,width=1)
        xx=j%cols*84;yy=28+j//cols*88
        for k,size in enumerate(sr.SIZES):
            for t,kind in enumerate(("raw","minimized")):
                key=(size,kind)
                if d is not None:views[key].paste(Image.fromarray(np.uint8(255-255*d["stages"][k][t])),(xx+4,yy))
                vd[key].text((xx+4,yy+69),f'{rec["identity"]}:{rec["number"]}',fill=0)
    im.save(out/f"proposals-{round_index}.png");axes.save(out/f"proposal-axes-{round_index}.png")
    for (size,kind),img in views.items():img.save(out/f"proposal-{kind}-{size}-{round_index}.png")

def phase_audit(group):
    rows=[]
    for dx,dy in ((.05,0.),(-.05,0.),(0.,.05),(0.,-.05)):
        ds=[];errors=[]
        for i,q in enumerate(group):
            s=translated(q["s"],np.array([dx,dy]))
            z=s.region(v.FINE_TOL)
            try:
                d=a.describe(s.graph,allow_disconnected=True,region_override=z) if s.graph.edges else visible_description(z)
                ds.append(d)
            except (ValueError,v.engine.InvalidGeometry,S.errors.GEOSException) as exc:
                errors.append([i,str(exc)])
        record={"phase":[dx,dy],"errors":errors}
        if not errors:
            options=[[{"d":d}] for d in ds]
            rr=group_rows(pair_tables(options),(0,)*N)
            record.update(visible_rank=visible_rank(rr),rows=rr,
                          topology=[{k:z["topology"] for k,z in d["quality"]["axes"].items()} for d in ds])
        rows.append(record)
    return rows

def main(out):
    out=Path(out);out.mkdir(parents=True,exist_ok=True)
    empty=joint_empty()
    result={"status":"AUTONOMOUS_FREE_GEOMETRY_CONTROLS_ONLY","source_commit":os.environ.get("GITHUB_SHA"),
            "alphabet_generated":False,"formal_synthesis_authorized":False,"protected_outcomes_read":False,
            "historical_seed_used":False,"reference_used_for_synthesis":False,
            "autonomous_search_tested":True,"empty_identities":len(empty),
            "birth_polls":BIRTH_POLLS,"rounds":ROUNDS,"affine_trials":AFFINE_TRIALS,
            "operations":OPS,"trace":[],"accepted_transactions":0,"initial":None,"final":None}
    group=None;rows=None;w=None;cache={};history=[]
    for step_index in range(ROUNDS+1):
        if step_index and group is None:break
        options=[];all_proposals=[];attempts=[]
        for i in range(N):
            block=[] if group is None else [group[i]]
            trees=conflicts(i,None if group is None else [q["d"] for q in group],rows)
            ops=["birth"]*BIRTH_POLLS if group is None else OPS
            for j,op in enumerate(ops):
                k=1+step_index*100003+i*3001+j*151
                try:
                    s=birth(empty[i],k) if group is None else edit(group[i]["s"],k,op,trees,1.4/(1.+.35*(step_index-1)))
                    if s is None:
                        attempts.append({"identity":i,"number":j+1,"operation":op,"unavailable":True});continue
                    q=materialize(s,i,j+1,op);all_proposals.append(q)
                    if q["d"] is not None:block.append(q)
                except (ValueError,v.engine.InvalidGeometry,S.errors.GEOSException) as exc:
                    attempts.append({"identity":i,"number":j+1,"operation":op,"error":str(exc)})
            options.append(block)
        trial_record={"round":step_index,"option_counts":[len(q) for q in options],"attempts":attempts,"affine_trials":[]}
        if all(options):
            table=pair_tables(options)
            ranked=ranked_choices(options,table,group,rows,None if group is None else [q["record"]["physical"] for q in group])
            trial_record["joint_combinations"]=math.prod(map(len,options))
            trial_record["improving_combinations"]=len(ranked)
            for key,choice in ranked[:AFFINE_TRIALS]:
                trial=[options[i][j] for i,j in enumerate(choice)]
                dd=[q["d"] for q in trial]
                rr=group_rows(table,choice)
                ww=audit_affine(dd,cache)
                rec=group_summary(trial,rr,ww)
                accepted=affine_ok(ww,w)
                trial_record["affine_trials"].append({"choice":choice,"decision":"accepted" if accepted else "affine_reject","group":rec})
                history.append((f"r{step_index} {'selected' if accepted else 'rejected'}",[q["s"].graph for q in trial],dd))
                if accepted:
                    for i,j in enumerate(choice):
                        if group is None or j!=0:trial[i]["record"]["decision"]="selected"
                    group,rows,w=trial,rr,ww
                    result["accepted_transactions"]+=1
                    if result["initial"] is None:result["initial"]=rec
                    result["final"]=rec
                    break
            trial_record["pair_table"]=[{"key":key,"rows":rr} for key,rr in table.items()]
        trial_record["proposals"]=[q["record"] for q in all_proposals]
        galleries(all_proposals,out,step_index)
        (out/f"round-{step_index}.json").write_text(json.dumps(trial_record,allow_nan=False)+"\n")
        result["trace"].append({k:v for k,v in trial_record.items() if k not in ("proposals","pair_table","attempts","affine_trials")})
        result["trace"][-1]["affine_trials"]=[{"choice":r["choice"],"decision":r["decision"],"rank":r["group"]["rank"]} for r in trial_record["affine_trials"]]
        if history:a.charts(history,out)
        (out/"summary.json").write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")
        print("round",step_index,result["trace"][-1],flush=True)
        if group is None:break
        if result["final"]["structurally_feasible"]:break
    if group is not None:
        # Independent all-pair remeasurement of chosen state, not just lookup.
        direct=group_rows(pair_tables([[q] for q in group]),(0,)*N)
        err=max(abs(x["similarity"]-y["similarity"]) for x,y in zip(rows,direct))
        if err>1e-6:raise ValueError("joint pair table parity")
        result["final_remeasurement_max_error"]=err
        result["phase_audit"]=phase_audit(group)
    result["limits"]=[
        "Four anonymous states only; bounded deterministic local direct search, no global optimum.",
        "Continuous endpoint/handle/radius/region polls and unrestricted graph transactions, no assigned motif or reused glyph seed.",
        "Every group choice is coupled through measured all-pair visible responses; no independent physical or glyph admission.",
        "Boundary-only states have no generated axis; absent comparisons are explicit and never qualify as a legacy pass.",
        "During restoration, coupled moves can exchange individual violating pairs if the joint lexicographic rank improves. All feasible .74 rows must remain feasible once the whole group passes.",
        "Cohesion is a preference in exploratory ranking, legacy connectedness and regularity remain independently recorded, no formal gate relaxed.",
        "Continuous affine witnesses are evaluated for each shortlisted full group, not all unselected combinations.",
        "Optical phase audit is diagnostic; no reading, recognition or observer qualification."
    ]
    (out/"summary.json").write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")

if __name__=="__main__":
    main(sys.argv[1])
