"""Phase219 user-requested 36-identity visual diagnostic, never formal synthesis.

Continuous jointly allocated curve fields, exact weighted moment
normalization of active arc mass, simultaneous free geometric deformation,
and one joint physical projection. No shape bank, prior glyph seed, fixed
stroke families, recognition, assignment or width optimization.
"""
from itertools import combinations
import json
import math
import os
from pathlib import Path
import sys

import numpy as np
from scipy.fft import dct
from scipy.optimize import milp, Bounds, LinearConstraint
from PIL import Image, ImageDraw
import cairosvg
import shapely as S

import cohesive_curve_constructor as cc
import implicit_curve_constructor as ic
import joint_axis_restoration as a
import physical_support_constructor as physical
import structural_support_constructor as support
import structural_restoration as sr
import constructive_information as c
import vector_topology_constructor as v
import affine_region_exchange as affine
import adaptive_reader_diagnostic as render

N=36
LABELS="abcdefghijklmnopqrstuvwxyz0123456789"
LAYERS=3
K=7
D=K*K
MODES=16
R=cc.R
CLEAR=cc.CLEAR
LIMITS={**cc.LIMITS,"generated_peripheral":[cc.LIMITS["generated_peripheral"][0]]*N}
MATRICES=support.MATRICES[::3]
STEPS=2
SIZES=(12,18,24,48)
STYLES=("regular","bold","italic","bolditalic")

class Basis:
    def __init__(self):
        self.centers=np.linspace(3.,21.,K)
        self.spacing=self.centers[1]-self.centers[0]
        z=(np.arange(48)+.5)*.5
        x,y=np.meshgrid(z,z)
        self.xy=np.stack((x,y),axis=-1)
        self.B=self.design(self.xy)

    def design(self,points):
        p=np.asarray(points,float)
        x,_=ic.cardinal((p[...,0,None]-self.centers)/self.spacing)
        y,_=ic.cardinal((p[...,1,None]-self.centers)/self.spacing)
        B=(y[..., :,None]*x[...,None,:]).reshape(*p.shape[:-1],D)
        return B/np.maximum(B.sum(-1,keepdims=True),1e-12)

def fields(b,empty):
    if empty.shape!=(N,LAYERS,D) or np.any(empty):
        raise ValueError("collectively empty state required")
    B=b.B.reshape(-1,D)
    p=b.xy.reshape(-1,2)
    weight=np.exp(-np.sum((p-12.)**2,axis=1)/50.)
    _,_,V=np.linalg.svd((weight@B)[None,:],full_matrices=True)
    Z=V[1:].T
    _,s,U=np.linalg.svd(np.sqrt(weight[:,None])*(B@Z),full_matrices=False)
    modes=Z@U[:MODES].T
    simplex=np.zeros((N,N-1))
    for j in range(N-1):
        z=math.sqrt((j+1)*(j+2))
        simplex[:j+1,j]=1/z
        simplex[j+1,j]=-(j+1)/z
    mix=dct(np.eye(LAYERS*MODES),axis=0,norm="ortho")
    directions=(simplex@mix[1:N]).reshape(N,LAYERS,MODES)
    result=directions@modes.T
    for i in range(N):
        for j in range(LAYERS):
            f=B@result[i,j]
            result[i,j]/=max(np.sqrt(weight@(f*f)/weight.sum()),1e-9)
    return result,s[:MODES].tolist()

def quadrature(ch):
    p=[];w=[];idx=[]
    for k,q in enumerate(ch.paths):
        p.extend((q.points[1:]+q.points[:-1])/2)
        w.extend(np.diff(q.arc))
        idx.extend([k]*(len(q.arc)-1))
    return np.asarray(p),np.asarray(w),np.asarray(idx,dtype=int)

def descriptors(data,g):
    p,w,idx=data
    w=w*g[idx]
    mass=float(w.sum())
    if mass<=1e-10:raise ValueError("empty relaxed arc distribution")
    d=p-np.average(p,axis=0,weights=w)
    cov=(d.T*w)@d/mass
    lam,U=np.linalg.eigh(cov)
    W=(U*np.maximum(lam,1e-5)**-.5)@U.T
    z=d@W.T
    # A monotone rotation-equivariant compactification prevents cropped
    # latent mass. It is only a smooth constructive descriptor.
    z=z/np.sqrt(1+np.sum(z*z,axis=1,keepdims=True)/9)
    return support.splat(z,w,MATRICES)

def pair_pull(features):
    f=np.stack(features)
    scores=np.einsum("id,jtd->ijt",f[:,0],f,optimize=True)
    winner=scores.argmax(2)
    sim=scores.max(2)
    valid=~np.eye(len(f),dtype=bool)
    worst=float(sim[valid].max())
    weights=np.zeros_like(sim)
    weights[valid]=np.exp((sim[valid]-worst)/.065)
    weights/=weights.sum()
    pull=np.zeros_like(f)
    for i in range(len(f)):
        for j in range(len(f)):
            if i==j:continue
            k=winner[i,j]
            pull[i,0]+=weights[i,j]*f[j,k]
            pull[j,k]+=weights[i,j]*f[i,0]
    return {"worst":worst,"mean":float(sim[valid].mean()),
            "directed_pairs":int(valid.sum())},pull

def project(g,length,target):
    lo,hi=-2.,2.
    for _ in range(40):
        mid=(lo+hi)/2
        z=np.clip(g-mid,.02,.98)
        if z@length>target:lo=mid
        else:hi=mid
    return np.clip(g-(lo+hi)/2,.02,.98)

def warp(points,q):
    p=np.asarray(points,float)
    x,y=((p-12.)/8.).T
    z=np.stack((x*y,x*x-y*y,x*x+y*y-.5),axis=-1)
    return p+z@np.asarray(q).reshape(3,2)

def deform(ch,q):
    nodes=warp(ch.nodes,q)
    paths=tuple(cc.path(p.ends,[warp(z,q) for z in p.controls],p.kind) for p in ch.paths)
    return cc.Chart(nodes,paths)

def allocate(charts):
    lengths=[np.array([p.length for p in ch.paths]) for ch in charts]
    target=[min(20.,.88*z.sum()) for z in lengths]
    gates=[project(np.full(len(z),t/z.sum()),z,t) for z,t in zip(lengths,target)]
    trace=[]
    for k in range(STEPS):
        data=[quadrature(ch) for ch in charts]
        f,retained=zip(*(descriptors(q,g) for q,g in zip(data,gates)))
        before,pull=pair_pull(f)
        next_charts=[];next_gates=[]
        for i,(ch,q,g,L,t) in enumerate(zip(charts,data,gates,lengths,target)):
            grad=np.zeros_like(g)
            for j in range(len(g)):
                u=g.copy();z=g.copy()
                u[j]=min(.99,u[j]+.015);z[j]=max(.01,z[j]-.015)
                f0,_=descriptors(q,u);f1,_=descriptors(q,z)
                grad[j]=np.sum(pull[i]*(f0-f1))/(u[j]-z[j])
            # Free control-point changes, not rotations/scales of a rigid glyph.
            dg=np.zeros(6)
            for j in range(6):
                d=np.zeros(6);d[j]=.05
                u=deform(ch,d);z=deform(ch,-d)
                f0,_=descriptors(quadrature(u),g)
                f1,_=descriptors(quadrature(z),g)
                dg[j]=np.sum(pull[i]*(f0-f1))/.10
            step=-.32*dg/max(float(np.max(abs(dg))),1e-9)
            new=deform(ch,step)
            LL=np.array([p.length for p in new.paths])
            next_charts.append(new)
            next_gates.append(project(g-.18*grad/max(float(np.max(abs(grad))),1e-9),LL,
                                      min(t,.88*LL.sum())))
        trial,rr=zip(*(descriptors(quadrature(ch),g) for ch,g in zip(next_charts,next_gates)))
        after,_=pair_pull(trial)
        record={"step":k+1,"before":before,"after":after,
                "retained_min_before":min(float(z.min()) for z in retained),
                "retained_min_after":min(float(z.min()) for z in rr)}
        ok=(after["worst"],after["mean"])<(before["worst"],before["mean"])
        record["accepted_relaxed"]=ok
        trace.append(record)
        if not ok:break
        charts,gates=next_charts,next_gates
        lengths=[np.array([p.length for p in ch.paths]) for ch in charts]
        target=[float(g@z) for g,z in zip(gates,lengths)]
    return charts,gates,trace

class Model(physical.Model):
    def guard(self,terms,flag,lo=-np.inf,hi=np.inf):
        terms=[(int(j),float(w)) for j,w in terms if j>=0 and w]
        lower=sum(w*(self.lo[j] if w>=0 else self.hi[j]) for j,w in terms)
        upper=sum(w*(self.hi[j] if w>=0 else self.lo[j]) for j,w in terms)
        if np.isfinite(lo):self.row(terms+[(flag,max(0.,lo-lower))],lo=lo)
        if np.isfinite(hi):self.row(terms+[(flag,-max(0.,upper-hi))],hi=hi)

def geometry(m,x,ch,flag):
    K=len(ch.nodes);E=len(ch.paths)
    incident=[np.array([j for j,p in enumerate(ch.paths) if i in p.ends],int)
              for i in range(K)]
    used=[];roots=[];source=[]
    for es in incident:
        y=m.var();used.append(y)
        for e in x[es]:m.row([(y,1),(e,-1)],lo=0.)
        m.row([(y,1)]+[(e,-1) for e in x[es]],hi=0.)
        root=m.var(integer=True);roots.append(root)
        m.row([(root,1),(y,-1)],hi=0.)
        f=m.var(hi=K);source.append(f)
        m.row([(f,1),(root,-K)],hi=0.)
    m.row([(q,1) for q in roots],lo=1.,hi=1.)
    balance=[[(source[i],1),(used[i],-1)] for i in range(K)]
    for e,p in zip(x,ch.paths):
        i,j=p.ends
        for u,v0 in ((i,j),(j,i)):
            f=m.var(hi=K)
            m.row([(f,1),(e,-K)],hi=0.)
            balance[u].append((f,-1));balance[v0].append((f,1))
    for q in balance:m.row(q,lo=0.,hi=0.)
    lengths=np.array([p.length for p in ch.paths])
    m.row(list(zip(x,lengths)),lo=1.5)
    m.guard(list(zip(x,lengths)),flag,lo=8.,hi=34.)
    span=[]
    for i,p in enumerate(ch.paths):
        if np.ptp(p.points,axis=0).max()>=7.1:span.append(x[i])
        for j in range(i):
            q=ch.paths[j]
            if np.ptp(np.vstack((p.points,q.points)),axis=0).max()>=7.1:
                u=m.var();span.append(u)
                m.row([(u,1),(x[i],-1)],hi=0.)
                m.row([(u,1),(x[j],-1)],hi=0.)
    m.guard([(q,1) for q in span],flag,lo=1.)
    arc_center=[];arc_peripheral=[]
    for e,p in enumerate(ch.paths):
        mid=(p.points[:-1]+p.points[1:])/2
        w=np.diff(p.arc)
        r=sr.radial_coordinates(mid,a.ADV)
        arc_center.append(np.average(r,axis=0,weights=w))
        arc_peripheral.append(np.average(np.maximum(np.linalg.norm(r,axis=1)-.55,0.)**2,weights=w))
        if p.length<1.5:
            # Not a tiny terminal. Numerical pieces can remain in longer
            # physical chains, with true branch length verified on export.
            for u in p.ends:
                m.guard([(x[j],1) for j in incident[u] if j!=e]+[(x[e],-1)],flag,lo=0.)
        exposure=[]
        for bad in cc.witness_conflicts(ch,e):
            if e in bad:continue
            z=m.var();exposure.append(z)
            m.row([(z,1),(x[e],-1)],hi=0.)
            for j in bad:m.row([(z,1),(x[j],1)],hi=1.)
        m.guard([(z,1) for z in exposure]+[(x[e],-1)],flag,lo=0.)
    m.guard(list(zip(x,lengths*(np.asarray(arc_peripheral)-LIMITS["generated_peripheral"][0]))),flag,hi=0.)
    for k in range(2):
        for sign in (-1.,1.):
            m.guard(list(zip(x,lengths*(sign*np.asarray(arc_center)[:,k]-math.sqrt(.06)))),flag,hi=0.)
    pts=physical.grid(24)
    ink=m.union(x,cc.cover(ch,pts,R))
    radial=sr.radial_coordinates(pts,a.ADV)
    cost=np.maximum(np.linalg.norm(radial,axis=1)-.55,0.)**2
    m.guard([(q,1) for q in ink],flag,lo=12.,hi=75.)
    m.guard(list(zip(ink,cost-LIMITS["peripheral"])),flag,hi=0.)
    m.guard([(q,1) for q in ink]+list(zip(x,-.70*2*R*lengths)),flag,lo=0.)
    for k in range(2):
        for sign in (-1.,1.):
            m.guard(list(zip(ink,sign*radial[:,k]-math.sqrt(.06))),flag,hi=0.)
    return lengths


def incumbent(m,objective,seconds):
    A=m.matrix()
    res=milp(objective,integrality=np.asarray(m.integer),bounds=Bounds(m.lo,m.hi),
             constraints=LinearConstraint(A,m.rl,m.ru),
             options={"time_limit":seconds,"mip_rel_gap":.10})
    info={"status":int(res.status),"message":str(res.message),
          "variables":len(m.lo),"constraints":len(m.rl)}
    for name in ("fun","mip_gap","mip_node_count","mip_dual_bound"):
        value=getattr(res,name,None)
        info[name]=float(value) if value is not None and np.isfinite(value) else None
    if res.x is None:return None,info
    y=np.asarray(res.x);z=A@y;i=np.asarray(m.integer,bool)
    err=max(float(np.max(np.asarray(m.lo)-y)),float(np.max(y-np.asarray(m.hi))),
            float(np.max(np.asarray(m.rl)-z)),float(np.max(z-np.asarray(m.ru))),
            float(np.max(abs(y[i]-np.rint(y[i])))) if i.any() else 0.)
    info["max_violation"]=err
    if not np.isfinite(y).all() or err>1e-5:return None,{**info,"reason":"invalid_incumbent"}
    return y,info

def hard_connected_witness(ch,g,L):
    """Deterministic feasible support witness, not a candidate glyph bank.

    A whole connected component meets the hard arc constraint whenever
    any connected subset of it can meet that constraint. All other sampled
    restrictions remain explicit flagged restoration constraints.
    """
    groups=cc.components(len(ch.nodes),ch.paths)
    best=None
    w=L/L.sum()
    for nodes in groups:
        members=set(nodes)
        bits=np.array([int(p.ends[0] in members and p.ends[1] in members)
                       for p in ch.paths])
        if bits@L<1.5-1e-10:continue
        distance=float(w@abs(bits-g))
        key=(distance,tuple(bits))
        if best is None or key<best[0]:best=(key,bits)
    return None if best is None else best[1]

def projection_block(ch,g,seconds=6.):
    m=Model()
    x=np.array([m.var(integer=True) for _ in ch.paths])
    flag=m.var(integer=True)
    L=geometry(m,x,ch,flag)
    w=L/L.sum()
    constant=float(w@g)
    cost=w*(1-2*g)
    # The normalized L1 gate error is in [0,1]. A coefficient of 2
    # makes the binary flag lexicographically dominant. No new weights
    # between physical or perceptual families.
    obj=np.zeros(len(m.lo));obj[flag]=2.;obj[x]=cost
    baseline=hard_connected_witness(ch,g,L)
    if baseline is None:
        return None,{"reason":"hard_connected_support_infeasible"}
    # A certified hard-feasible restoration witness exists before the
    # numerical solve. Fix its support, flag and flow root; the remaining
    # auxiliary variables are continuous. This is verification, not a
    # second search or independently admitted glyph.
    witness=Model()
    xx=np.array([witness.var(integer=True) for _ in ch.paths])
    ff=witness.var(integer=True)
    geometry(witness,xx,ch,ff)
    root_vars=[j for j,k in enumerate(witness.integer) if k and j not in set(xx) and j!=ff]
    used=sorted({i for k,p in enumerate(ch.paths) if baseline[k] for i in p.ends})
    for j,k in zip(xx,baseline):
        witness.lo[j]=witness.hi[j]=float(k)
    witness.lo[ff]=witness.hi[ff]=1.
    if len(root_vars)!=len(ch.nodes):
        raise ValueError("unexpected connectivity variable chart")
    for i,j in enumerate(root_vars):
        witness.lo[j]=witness.hi[j]=float(i==used[0])
    witness.integer=[0]*len(witness.lo)
    witness_obj=np.zeros(len(witness.lo))
    y0,check=incumbent(witness,witness_obj,3.)
    if y0 is None:
        return None,{"reason":"hard_witness_unverified","witness":check}
    y,info=incumbent(m,obj,seconds)
    base_distance=float(w@abs(baseline-g))
    bits=baseline;fl=1;distance=base_distance;use_witness=True
    if y is not None:
        proposed=np.rint(y[x]).astype(int)
        f=int(round(y[flag]));d=float(w@abs(proposed-g))
        if (f,d)<=(fl,distance):
            bits=proposed;fl=f;distance=d;use_witness=False
    # A zero flag is automatically optimal in the first stage.
    # For a one flag, only a certified bound proving no zero-flag
    # solution is enough to establish first-stage optimality.
    bound=info.get("mip_dual_bound")
    flag_proven=fl==0 or (bound is not None and bound+constant>1.+1e-7)
    return bits,{"solver":info,"witness":check,"used_witness":use_witness,
                 "flag":fl,"distance":distance,"flag_minimum_proven":bool(flag_proven),
                 "local_objective":2*fl+distance,
                 "local_lower_bound":None if bound is None else bound+constant}

def joint_projection(charts,gates):
    """Exact decomposition of the previous joint physical projection.

    Once the joint continuous target is fixed, physical constraints and
    flag count are separable. At exact block optima, minimize the sum of
    binary flags by minimizing each flag, then minimize the maximum
    local distance by minimizing each local distance at that flag.
    Time-limited incumbents are explicitly NOT an optimality claim.
    No block is admitted as a glyph; materialize the assembled group once.
    """
    if len(charts)!=len(gates) or not len(charts):raise ValueError("projection shape")
    bits=[];records=[]
    for i,(ch,g) in enumerate(zip(charts,gates)):
        q,info=projection_block(ch,g)
        records.append(info)
        if q is None:
            return None,{"mode":"separable_lexicographic","blocks":records,
                         "reason":"unverified_hard_block","failed_identity":i}
        bits.append(q)
        print("projection block",i,info["flag"],round(info["distance"],4),info["used_witness"],flush=True)
    flags=[q["flag"] for q in records]
    return bits,{"mode":"separable_lexicographic","blocks":records,
                 "restoration_flag_count":sum(flags),"restoration_flags":flags,
                 "flag_count_lower_bound":sum(q["flag"] for q in records if q["flag_minimum_proven"]),
                 "all_flag_minima_proven":all(q["flag_minimum_proven"] for q in records),
                 "worst_target_distance":max(q["distance"] for q in records),
                 "bits":[q.tolist() for q in bits],
                 "used_hard_witness_count":sum(q["used_witness"] for q in records)}

def svg(content,width,height):
    return render.svg('<rect width="100%" height="100%" fill="white"/>'+content,width,height)

def charts(gs,paths,ds,out):
    parts=['<text x="18" y="22" font-size="15" font-family="sans-serif">Phase219 - fresh diagnostic, UNQUALIFIED</text>']
    axes=['<text x="18" y="22" font-size="15" font-family="sans-serif">Actual generating cubic axes</text>']
    for i,(k,path,g) in enumerate(zip(LABELS,paths,gs)):
        x=20+i%9*104;y=36+i//9*105
        start=f'<g transform="translate({x+11} {y}) scale(3.4)">'
        end=f'<text x="{x+52}" y="{y+96}" font-size="14" text-anchor="middle" font-family="sans-serif">{k.upper()}</text>'
        parts.extend((start,render.glyph(path),"</g>",end))
        ax=[]
        for p,r in a.curves(g):
            points=p.ravel()
            d="M %.7f %.7f C %.7f %.7f %.7f %.7f %.7f %.7f"%tuple(points)
            ax.append(f'<path d="{d}" fill="none" stroke="black" stroke-width=".34" stroke-linecap="round"/>')
        axes.extend((start,"".join(ax),"</g>",end))
    for name,content in (("chart",parts),("generated-axes",axes)):
        data=svg("".join(content),960,470)
        (out/f"{name}.svg").write_text(data)
        cairosvg.svg2png(bytestring=data.encode(),write_to=str(out/f"{name}.png"),
                         output_width=960,output_height=470)
    for j,size in enumerate(sr.SIZES):
        for k,mode in enumerate(("raw","minimized")):
            im=Image.new("L",(9*80,4*90+26),255);draw=ImageDraw.Draw(im)
            draw.text((8,6),f"Actual {mode} skeletons at {size}px",fill=0)
            for i,(label,d) in enumerate(zip(LABELS,ds)):
                x=i%9*80;y=24+i//9*90
                if d is not None:
                    mask=d["stages"][j][k]
                    im.paste(Image.fromarray(np.uint8(255-255*mask)),(x,y))
                draw.text((x+30,y+70),label.upper(),fill=0)
            im.save(out/f"{mode}-{size}.png")
    lines=("quick nymph bugs vex fjord waltz","QUICK NYMPH BUGS VEX FJORD WALTZ",
           "abcdefghijklmnopqrstuvwxyz","0123456789")
    by=dict(zip(LABELS,paths))
    for style in STYLES:
        content=[]
        for row,line in enumerate(lines):
            for col,k in enumerate(line):
                if k!=" ":
                    content.append(f'<g transform="translate({col*a.ADV-(24-a.ADV)/2} {row*24})">{render.glyph(by[k.lower()],style,k.isupper())}</g>')
        width=max(map(len,lines))*a.ADV
        data=svg("".join(content),width,24*len(lines))
        (out/f"specimen-{style}.svg").write_text(data)
        for n in SIZES:
            cairosvg.svg2png(bytestring=data.encode(),write_to=str(out/f"specimen-{style}-{n}px.png"),
                             output_width=round(width*n/24),output_height=len(lines)*n)
    im=Image.new("L",(36*27+100,4*34+26),255);draw=ImageDraw.Draw(im)
    for i,k in enumerate(LABELS):draw.text((100+i*27,5),k.upper(),fill=0)
    for row,style in enumerate(STYLES):
        draw.text((4,27+row*34),style,fill=0)
        for i,z in enumerate(render.masks(paths,24,style)):
            im.paste(Image.fromarray(np.uint8(np.rint((1-z)*255))),(100+i*27,23+row*34))
    im.save(out/"styles.png")

def describe_all(gs):
    ds=[];paths=[];errors=[];legacy=[];coherent=[];geometries=[]
    for i,g in enumerate(gs):
        region=a.region(g,allow_disconnected=True)
        paths.append(v.path(region))
        try:
            d=a.describe(g,allow_disconnected=True,region_override=region)
            ds.append(d);geometries.append(d["quality"])
            bad=a.geometry_failures([d],{**LIMITS,"generated_peripheral":[LIMITS["generated_peripheral"][i]]})
            lengths=cc.branch_lengths(g)
            q=d["quality"]["generated_axis"]
            for _,kind in bad:
                legacy.append([i,kind])
                if kind=="curve_regularity_or_overlap" and q["shortest_edge"]<1.5 and min(lengths)>=1.5 and q["minimum_relative_speed"]>=.12 and q["max_sample_turn"]<=.60 and q["coverage"]>=.70:
                    continue
                coherent.append([i,kind])
            if any(not row["exposed_samples"] for row in cc.exposure_rows(g)):
                coherent.append([i,"coherent_path_exposure"])
        except (ValueError,v.engine.InvalidGeometry,S.errors.GEOSException) as exc:
            errors.append([i,str(exc)]);ds.append(None);geometries.append(None)
    return ds,paths,{"errors":errors,"legacy_geometry_failures":legacy,
                    "geometry_failures":coherent,"geometry":geometries}

def birth(out):
    out=Path(out);out.mkdir(parents=True,exist_ok=True)
    b=Basis()
    f,s=fields(b,np.zeros((N,LAYERS,D)))
    latent=[cc.chart(b,q,n=121) for q in f]
    if any(not ch.paths for ch in latent):raise ValueError("empty latent chart")
    print("latent paths", [len(q.paths) for q in latent],flush=True)
    charts0,gates,trace=allocate(latent)
    print("collective relaxed transactions",trace,flush=True)
    bits,projection=joint_projection(charts0,gates)
    result={"status":"UNQUALIFIED_VISUAL_DIAGNOSTIC","source_commit":os.environ.get("GITHUB_SHA"),
            "user_requested_full_diagnostic":True,"alphabet_generated":False,
            "formal_synthesis_authorized":False,"protected_outcomes_read":False,
            "historical_seed_used":False,"labels":LABELS,"advance":a.ADV,
            "birth":{"empty_identities":N,"joint_birth_transactions":1,"layers":LAYERS,
            "response_modes":s,"field_coefficients":f.tolist(),"latent_paths":[len(q.paths) for q in latent],
            "relaxed_trace":trace},"projection":projection,"limits":LIMITS}
    if bits is None:
        (out/"birth.json").write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")
        return
    gs=tuple(cc.graph(ch,q) for ch,q in zip(charts0,bits))
    ds,paths,geometry0=describe_all(gs)
    result.update(geometry0,alphabet_generated=True,
                  curvature=[ic.curvature(g) for g in gs],
                  connected_graphs=sum(a.connected(g) for g in gs),
                  connected_bodies=sum(q is not None and q["vector_topology"][0]==1 for q in geometry0["geometry"]))
    (out/"graphs.json").write_text(json.dumps([g.serial() for g in gs],allow_nan=False)+"\n")
    (out/"paths.json").write_text(json.dumps({"labels":LABELS,"advance":a.ADV,"paths":paths},allow_nan=False)+"\n")
    charts(gs,paths,ds,out)
    result["limitations"]=["Explicit user-requested full visual diagnostic, not scale qualification.",
        "Continuous moment-normalized arc response is an engineering birth objective, not the actual extracted skeleton gate.",
        "Physical projection decomposes the separable lexicographic subproblem; bounded block incumbents need not be globally optimal.",
        "Physical projection may carry explicitly flagged restoration violations; no guard threshold changed.",
        "Free cubic control-point deformation before projection; finite latent curve intervals and fixed birth radius remain.",
        "Independent signed boundary optimization and full adaptive layer creation remain outstanding.",
        "Labels are display order only; no identity assignment, recognition, width or human-performance claim."]
    (out/"birth.json").write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")
    print("birth exported",result["connected_bodies"],len(geometry0["geometry_failures"]),flush=True)

def load_graph(q):
    return a.Graph(np.asarray(q["nodes"],float),tuple(map(tuple,q["edges"])),np.asarray(q["handles"],float))

def audit(out):
    out=Path(out)
    meta=json.loads((out/"birth.json").read_text())
    if not meta["alphabet_generated"]:return
    gs=tuple(load_graph(q) for q in json.loads((out/"graphs.json").read_text()))
    ds,paths,geometry0=describe_all(gs)
    original=json.loads((out/"paths.json").read_text())["paths"]
    if paths!=original:raise ValueError("export replay mismatch")
    ids=[i for i,d in enumerate(ds) if d is not None]
    rows=a.compare([ds[i] for i in ids]) if len(ids)>1 else []
    for row in rows:
        row["pair"]=[ids[i] for i in row["pair"]]
        row["target"]=ids[row["target"]];row["source"]=ids[row["source"]]
    stages={}
    for name in a.CHANNELS:
        z=[q for q in rows if q["channel"]==name]
        stages[name]={"tested":len(z),"expected":630,"flags":sum(q["similarity"]>sr.LIMIT for q in z),
                      "max":max((q["similarity"] for q in z),default=None),"pairs":z}
    result={"status":"UNQUALIFIED_VISUAL_DIAGNOSTIC","source_commit":meta["source_commit"],
            "threshold":sr.LIMIT,"channels":stages,"geometry_failures":geometry0["geometry_failures"],
            "legacy_geometry_failures":geometry0["legacy_geometry_failures"],"missing":geometry0["errors"],
            "affine":{"tested":0,"expected":630,"status":"pending"},
            "structurally_feasible":False}
    (out/"audit.json").write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")
    print("skeleton audit",[(k,z["tested"],z["flags"],z["max"]) for k,z in stages.items()],flush=True)
    # All pairs, both continuous directions, no raster top-k shortcut.
    regions=[a.region(g,allow_disconnected=True) for g in gs]
    ap=[]
    with (out/"affine-pairs.jsonl").open("w") as fp:
        for i,j in combinations(range(N),2):
            w=affine.bidirectional(regions[i],regions[j],72)
            residual=min(z["residual"] for z in w.values())
            row={"pair":[LABELS[i],LABELS[j]],"residual":residual,
                 "exact_control_tolerance_flag":residual<=sr.EXACT_CONTROL_TOL,"witnesses":w}
            ap.append(row);fp.write(json.dumps(row,allow_nan=False)+"\n");fp.flush()
            if len(ap)%50==0:print("affine pairs",len(ap),flush=True)
    result["affine"]={"tested":len(ap),"expected":630,"status":"complete",
                      "exact_flags":sum(q["exact_control_tolerance_flag"] for q in ap),
                      "minimum_residual":min(q["residual"] for q in ap)}
    result["structurally_feasible"]=bool(not result["missing"] and not result["legacy_geometry_failures"] and not result["geometry_failures"] and
         all(z["tested"]==630 and z["flags"]==0 for z in stages.values()) and result["affine"]["tested"]==630 and result["affine"]["exact_flags"]==0)
    (out/"audit.json").write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")

if __name__=="__main__":
    {"birth":birth,"audit":audit}[sys.argv[1]](sys.argv[2])
