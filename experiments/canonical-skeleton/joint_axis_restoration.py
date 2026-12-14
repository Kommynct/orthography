"""Phase213: joint, structurally constrained axis/vector feasibility controls.

Four anonymous states. No random glyph pool, previous inventory, human outcomes,
or alphabet synthesis. Frozen-transform transport derivatives are proposals;
actual exported ink, full skeleton grid and region witnesses decide acceptance.
"""
from dataclasses import dataclass
from itertools import combinations
import json
import math
import os
from pathlib import Path
import sys

import numpy as np
from numpy.polynomial.legendre import Legendre
from scipy.fft import dct
from scipy.optimize import minimize
from scipy.spatial import cKDTree
from PIL import Image, ImageDraw
import shapely as S

import constructive_information as c
import configural_constructor as x
import vector_topology_constructor as v
import structural_restoration as sr
import visible_chain_constructor as vc
import visible_skeleton as old
import affine_region_exchange as affine
import joint_inverse_core as core
from trust_region import linear_step

ADV=22.
N=4
LABELS=tuple(str(i) for i in range(N))
STEPS=3
ID=(1.,1.,False,0)
CHANNELS=("axis",)+tuple(f"{size}/{kind}" for size in sr.SIZES for kind in ("raw","minimized"))
MATRICES=old.transform_matrices(old.FINE)

@dataclass(frozen=True)
class Graph:
    nodes: np.ndarray  # physical x,y and radius
    edges: tuple
    handles: np.ndarray  # offsets from straight cubic handles
    def pack(self):
        return np.r_[self.nodes.ravel(),self.handles.ravel()]
    def unpack(self,a):
        return Graph(np.asarray(a[:self.nodes.size]).reshape(self.nodes.shape).copy(),
                     self.edges,np.asarray(a[self.nodes.size:]).reshape(self.handles.shape).copy())
    def serial(self):
        return {"nodes":self.nodes.tolist(),"edges":self.edges,"handles":self.handles.tolist()}

def curves(g):
    for k,(i,j) in enumerate(g.edges):
        p=np.asarray(c.line(g.nodes[i,:2],g.nodes[j,:2]))
        p[1:3]+=g.handles[k]
        r=np.linspace(g.nodes[i,2],g.nodes[j,2],4)
        yield p,r

def dense(g):
    B=c.bezier(33)
    return np.concatenate([B@p for p,r in curves(g)])

def arc_data(g):
    lines=[c.bezier(65)@p for p,r in curves(g)]
    mid=np.concatenate([(p[:-1]+p[1:])/2 for p in lines])
    weights=np.concatenate([np.linalg.norm(np.diff(p,axis=0),axis=1) for p in lines])
    return mid,weights

def recenter(g):
    p,w=arc_data(g)
    nodes=g.nodes.copy()
    nodes[:,:2]+=np.array([12.,12.])-np.average(p,axis=0,weights=w)
    return Graph(nodes,g.edges,g.handles.copy())

def connected(g):
    if not g.edges or not len(g.nodes):
        return False
    seen={0}
    while True:
        more=seen|{b for a,b in g.edges if a in seen}|{a for a,b in g.edges if b in seen}
        if more==seen:
            return len(seen)==len(g.nodes)
        seen=more

def birth(empty):
    if len(empty)!=N or any(g is not None for g in empty):
        raise ValueError("requires jointly empty graph state")
    simplex=np.zeros((N,N-1))
    for k in range(N-1):
        q=math.sqrt((k+1)*(k+2))
        simplex[:k+1,k]=1/q
        simplex[k+1,k]=-(k+1)/q
    coeff=2.9*simplex@dct(np.eye(N-1),axis=0,norm="ortho")
    # Common neutral axis is a coordinate chart for collective deformation,
    # not an admitted glyph or topology class assigned to any identity.
    result=[]
    for z in coeff:
        f=Legendre(np.r_[0.,0.,z])
        def point(t):
            return np.array([12.+f(t),12.+6.2*t])
        def tangent(t):
            return np.array([f.deriv()(t),6.2])
        ts=(-1.,0.,1.)
        nodes=np.array([[*point(t),1.0+.18*(1-t*t)] for t in ts])
        handles=[]
        for l,h in zip(ts,ts[1:]):
            p=np.stack((point(l),point(l)+tangent(l)*(h-l)/3,
                        point(h)-tangent(h)*(h-l)/3,point(h)))
            handles.append(p[1:3]-np.asarray(c.line(p[0],p[-1]))[1:3])
        result.append(fit_parameter_chart(recenter(Graph(nodes,((0,1),(1,2)),np.asarray(handles)))))
    return tuple(result),{"empty_identities":N,"joint_birth_transactions":1,
                          "free_continuous_modes":coeff.tolist()}

def region(g,tol=v.TOL,*,allow_disconnected=False):
    if not allow_disconnected and not connected(g):
        raise ValueError("disconnected graph in connected-body control")
    return v.polygonal(S.union_all([v.sweep(p,r,tol) for p,r in curves(g)]))

def axis_points(g):
    # Approximate uniform physical arclength sampling per edge. The exact
    # generated cubic controls are archived separately.
    points=[]
    for p,r in curves(g):
        z=c.bezier(97)@p
        s=np.r_[0.,np.cumsum(np.linalg.norm(np.diff(z,axis=0),axis=1))]
        if s[-1]<=1e-9:
            raise ValueError("degenerate curve")
        t=np.linspace(0,s[-1],max(3,math.ceil(s[-1]/.35)+1))
        points.append(np.column_stack([np.interp(t,s,z[:,k]) for k in range(2)]))
    return np.concatenate(points)

def axis_quality(g):
    p,w=arc_data(g)
    center=sr.center_rows(p,w,ADV)
    speed=[];turn=[];length=[];ideal=0.
    t=np.linspace(0,1,65)
    B=np.stack(((1-t)**2,2*t*(1-t),t*t),axis=1)
    for p,r in curves(g):
        z=c.bezier(65)@p
        ds=np.linalg.norm(np.diff(z,axis=0),axis=1)
        tangent=B@(3*np.diff(p,axis=0))
        vel=np.linalg.norm(tangent,axis=1)
        unit=tangent/np.maximum(vel[:,None],1e-9)
        angle=np.arccos(np.clip(np.sum(unit[1:]*unit[:-1],axis=1),-1,1))
        length.append(float(ds.sum()))
        speed.append(float(vel.min()/max(vel.mean(),1e-9)))
        turn.append(float(angle.max()))
        ideal+=float(2*ds@((c.bezier(65)@r)[:-1]+(c.bezier(65)@r)[1:])/2)
    return {"center":center,"length":float(sum(length)),"shortest_edge":min(length),
            "minimum_relative_speed":min(speed),"max_sample_turn":max(turn),
            "ideal_area":ideal,"radius_range":[float(g.nodes[:,2].min()),float(g.nodes[:,2].max())]}

def describe(g,*,allow_disconnected=False,region_override=None):
    z=region(g,allow_disconnected=allow_disconnected) if region_override is None else region_override
    if z.is_empty or not z.is_valid:
        raise ValueError("invalid vector sweep")
    ink=v.raster(v.path(z),c.CFG["analysis_px"])
    q=sr.body_rows(ink,ADV)
    aq=axis_quality(g)
    aq["coverage"]=float(z.area/max(aq["ideal_area"],1e-9))
    q["generated_axis"]=aq
    q["vector_topology"]=list(v.curves.topology(z))
    q["bounds"]=list(z.bounds)
    pts={"axis":axis_points(g)}
    maps={"axis":(pts["axis"],np.ones(2))}
    q["axes"]={}
    stages=v.engine.observer_skeleton_stages(ink,c.CFG)
    for size,(raw,mini) in zip(sr.SIZES,stages):
        physical=vc.inverse_frame(ink,size)
        scale=1./(physical([1.,1.])-physical([0.,0.]))
        for kind,mask in (("raw",raw),("minimized",mini)):
            name=f"{size}/{kind}"
            p=np.argwhere(mask)[:,::-1].astype(float)
            if len(p)<2:
                raise ValueError("degenerate "+name)
            pts[name]=p
            maps[name]=(physical(p[:,::-1]),scale)
            q["axes"][name]=sr.axis_rows(ink,mask,size,ADV)
    return {"region":z,"ink":ink,"quality":q,"points":pts,"physical":maps,"stages":stages}

def compare(desc):
    """Same full old fine grid, each direction, all pairs, actual extraction."""
    rows=[]
    for name in CHANNELS:
        points=[d["points"][name] for d in desc]
        refs=np.stack([old.point_vectors(p,[ID])[0] for p in points])
        score=np.zeros((len(desc),len(desc)))
        winner=np.zeros_like(score,dtype=int)
        for j,p in enumerate(points):
            z=old.point_vectors(p,old.FINE)
            sim=refs@z.T
            score[:,j]=sim.max(1)
            winner[:,j]=sim.argmax(1)
        for i,j in combinations(range(len(desc)),2):
            a,b=(i,j) if score[i,j]>=score[j,i] else (j,i)
            rows.append({"channel":name,"pair":[i,j],"similarity":float(score[a,b]),
                         "target":a,"source":b,"transform":int(winner[a,b])})
    return rows

def rank(rows):
    excess=np.array([max(0.,p["similarity"]-sr.LIMIT) for p in rows])
    return (float(excess.max()),int(np.count_nonzero(excess)),float(excess.sum()),
            max(r["similarity"] for r in rows))

def geometry_limits(desc):
    # Fixed engineering preferences for this connected-body probe only.
    # Derived once at birth, so deterioration cannot accumulate by reset.
    q=[d["quality"] for d in desc]
    center=[z["ink_center"]["peripheral_excess"] for z in q]
    center.extend(z["generated_axis"]["center"]["peripheral_excess"] for z in q)
    center.extend(a["peripheral_excess"] for z in q for a in z["axes"].values())
    return {"peripheral":max(center)+.005,
            "generated_peripheral":[z["generated_axis"]["center"]["peripheral_excess"]+.003 for z in q],
            "erosion_dominant":min(a["dominant_share"] for z in q for k,a in z["views"].items() if k.endswith("/0.35")),
            "erosion_retained":.75*min(a["retained_fraction"] for z in q for k,a in z["views"].items() if k.endswith("/0.35"))}

def geometry_failures(desc,limits):
    bad=[]
    for i,d in enumerate(desc):
        q=d["quality"];a=q["generated_axis"]
        x0,y0,x1,y1=q["bounds"]
        center=[q["ink_center"],a["center"],*q["axes"].values()]
        if max(z["peripheral_excess"] for z in center)>limits["peripheral"]+1e-10 or a["center"]["peripheral_excess"]>limits["generated_peripheral"][i]+1e-10:
            bad.append([i,"radial_center"])
        if max(z["centroid_squared"] for z in center)>.12:
            bad.append([i,"centroid"])
        if q["vector_topology"][0]!=1 or q["native_components"]!=1 or any(z["components"]!=1 for k,z in q["views"].items() if k.endswith("/0.0")):
            bad.append([i,"connected_body"])
        if any(z["dominant_share"]<limits["erosion_dominant"]-1e-10 or z["retained_fraction"]<limits["erosion_retained"]-1e-10 for k,z in q["views"].items() if k.endswith("/0.35")):
            bad.append([i,"erosion_survival"])
        if q["span"]<9 or not 12<=q["physical_area"]<=75 or x0<1.65 or x1>22.35 or y0<1.5 or y1>22.5:
            bad.append([i,"extent_or_area"])
        if a["shortest_edge"]<1.5 or a["minimum_relative_speed"]<.12 or a["max_sample_turn"]>.60 or a["coverage"]<.70:
            bad.append([i,"curve_regularity_or_overlap"])
        if a["radius_range"][0]<.85-1e-8 or a["radius_range"][1]>1.50+1e-8:
            bad.append([i,"radius"])
    return bad

def frozen_transport(graphs,desc,rows):
    """Transport observed points with their nearest continuous generating axis.

    This is a local, frozen-correspondence surrogate, not a derivative of
    skeletonization. Physical displacements are mapped back to the exact
    extraction frame. Each pair's actual winning transform is held fixed for
    the linear proposal; all 1200 transforms are reevaluated on trial exports.
    """
    base=[dense(g) for g in graphs]
    tracks=[]
    for i,d in enumerate(desc):
        tree=cKDTree(base[i])
        tracks.append({k:(tree.query(p)[1],scale) for k,(p,scale) in d["physical"].items()})
    def predict(gs):
        displacement=[dense(g)-p for g,p in zip(gs,base)]
        cache={}
        def feature(i,name,k):
            key=(i,name,k)
            if key not in cache:
                idx,scale=tracks[i][name]
                pts=desc[i]["points"][name]+displacement[i][idx]*scale
                cache[key]=old.point_vectors(pts,[ID if k<0 else old.FINE[k]])[0]
            return cache[key]
        return np.array([feature(r["target"],r["channel"],-1)@feature(r["source"],r["channel"],r["transform"]) for r in rows],float)
    return predict

def offsets(graphs):
    return np.cumsum([0]+[len(g.pack()) for g in graphs])

def unpack(graphs,z):
    off=offsets(graphs)
    return tuple(g.unpack(z[off[i]:off[i+1]]) for i,g in enumerate(graphs))

def parameter_bounds(graphs):
    lo=[];hi=[]
    for g in graphs:
        for node in g.nodes:
            lo.extend((2.5,3.,float(node[2])));hi.extend((21.5,21.,float(node[2])))
        lo.extend([-7.]*g.handles.size);hi.extend([7.]*g.handles.size)
    base=np.concatenate([g.pack() for g in graphs])
    lo,hi=np.asarray(lo),np.asarray(hi)
    if not np.isfinite(base).all() or np.any(base<lo) or np.any(base>hi):
        raise ValueError("initial parameter chart out of bounds")
    return lo,hi

def smooth_proposal(graphs,desc,rows,limits,radius):
    base=np.concatenate([g.pack() for g in graphs])
    lo,hi=parameter_bounds(graphs)
    off=offsets(graphs)
    predict=frozen_transport(graphs,desc,rows)
    p=np.array([r["similarity"] for r in rows])
    reference=predict(graphs)
    if not np.allclose(reference,p,atol=3e-6):
        raise ValueError("frozen witness base parity")
    J=np.empty((len(p),len(base)))
    g=np.array([d["quality"]["generated_axis"]["center"]["peripheral_excess"] for d in desc])
    K=np.zeros((len(g),len(base)))
    eps=.035
    for k in range(len(base)):
        a=base.copy();a[k]+=eps
        b=base.copy();b[k]-=eps
        qa,qb=unpack(graphs,a),unpack(graphs,b)
        J[:,k]=(predict(qa)-predict(qb))/(2*eps)
        i=int(np.searchsorted(off[1:],k,side="right"))
        K[i,k]=(axis_quality(qa[i])["center"]["peripheral_excess"]-axis_quality(qb[i])["center"]["peripheral_excess"])/(2*eps)
    # Passed pair constraints cannot be sacrificed to repair another conflict.
    passing=p<=sr.LIMIT
    g=np.r_[g,p[passing]]
    K=np.vstack((K,J[passing]))
    ceilings=np.r_[limits["generated_peripheral"],np.full(int(passing.sum()),sr.LIMIT)]
    # Radius is frozen by parameter_bounds: no thickness derivative in transport.
    bounds=list(zip(np.maximum(lo-base,-radius),np.minimum(hi-base,radius)))
    if any(a>b for a,b in bounds):
        return None,{"reason":"parameter_bounds"}
    delta,history=linear_step(p,g,J,K,ceilings,bounds,full=True)
    if delta is None:
        return None,{"reason":"linear_subproblem_unresolved","lp":history}
    gain=float(p.max()-(p+J@delta).max())
    record={"reason":"proposal","lp":history,"predicted_gain":gain,
            "changed_parameter_blocks":[float(np.linalg.norm(delta[off[i]:off[i+1]])) for i in range(len(graphs))],
            "rows":len(p),"parameters":len(base),"linearization":"frozen observed-chain transport"}
    if gain<=0:
        return None,{**record,"reason":"no_predicted_gain"}
    expected=J@delta
    checks=[]
    for h in (.05,.025):
        observed=(predict(unpack(graphs,base+h*delta))-predict(unpack(graphs,base-h*delta)))/(2*h)
        err=float(np.max(abs(observed-expected)))
        scale=max(float(np.max(abs(observed))),float(np.max(abs(expected))),1e-12)
        checks.append({"fraction":h,"max_absolute_error":err,"relative_error":err/scale})
    record["directional_derivative_checks"]=checks
    if checks[-1]["relative_error"]>.35 and checks[-1]["max_absolute_error"]>.02:
        return None,{**record,"reason":"local_derivative_unreliable"}
    trial=unpack(graphs,base+delta)
    parameter_bounds(trial)
    return trial,record

def as_handle(p):
    return p[1:3]-np.asarray(c.line(p[0],p[-1]))[1:3]

def attach(g,e,t):
    """Exact de Casteljau split with shared variable-radius junction."""
    i,j=g.edges[e]
    if t<=.12:return g,i
    if t>=.88:return g,j
    p,r=list(curves(g))[e]
    l,h=x.split_cubic(p,t)
    lr,hr=x.split_cubic(r,t)
    k=len(g.nodes)
    nodes=np.vstack((g.nodes,[*l[-1],lr[-1]]))
    edges=list(g.edges);edges[e]=(i,k);edges.append((k,j))
    handles=g.handles.copy();handles[e]=as_handle(l);handles=np.concatenate((handles,as_handle(h)[None]))
    return Graph(nodes,tuple(edges),handles),k

def fit_parameter_chart(g):
    # Exact subdivision, not clipping or loosening the optimizer box.
    for _ in range(64):
        bad=np.flatnonzero(np.max(abs(g.handles),axis=(1,2))>7.)
        if not len(bad):
            parameter_bounds([g])
            return g
        g,_=attach(g,int(bad[0]),.5)
    raise ValueError("unable to subdivide cubic into bounded chart")

def aligned_rival(i,j,desc,rows):
    q=next(r for r in rows if r["channel"]=="axis" and r["pair"]==sorted([i,j]))
    M=MATRICES[q["transform"]]
    if q["target"]!=i:M=np.linalg.inv(M)
    own=desc[i]["points"]["axis"]
    other=desc[j]["points"]["axis"]
    p=own-own.mean(0);z=(other-other.mean(0))@M.T
    return z*np.linalg.norm(p,axis=1).max()/max(np.linalg.norm(z,axis=1).max(),1e-9)+own.mean(0)

def grow(graphs,desc,rows,kind):
    """Coordinated topology proposals; continuous targets, no glyph classes.

    Extension sites originate in conflict-relative free space. Bridges join
    separated existing axis sites. Every identity is eligible in the SAME
    transaction, and nothing is individually accepted.
    """
    result=[];records=[]
    for i,g in enumerate(graphs):
        incident=max((r for r in rows if i in r["pair"]),key=lambda r:r["similarity"])
        j=next(k for k in incident["pair"] if k!=i)
        own=dense(g);rival=aligned_rival(i,j,desc,rows)
        tree=cKDTree(own);other=cKDTree(rival)
        if kind=="extend":
            _,U=np.linalg.eigh(np.cov(own.T))
            center=own.mean(0)
            def merit(q):
                d=float(tree.query(q)[0]);dr=float(other.query(q)[0])
                radial=np.linalg.norm(sr.radial_coordinates(q,ADV))
                return min(d,dr)-.85*max(radial-.55,0.)**2-.8*max(d-5.5,0.)**2
            starts=[center+sign*4.5*U[:,k] for k in range(2) for sign in (-1,1)]
            bounds=[(3.,21.),(3.,21.)]
            opts=[minimize(lambda q:-merit(q),np.clip(p,3.,21.),bounds=bounds,method="Powell",
                           options={"maxiter":12,"xtol":.03,"ftol":.001}) for p in starts]
            q=max((o.x for o in opts),key=merit)
            dist,index=tree.query(q)
            if dist<3 or dist>8:
                result.append(g);records.append({"id":i,"operation":"unavailable"});continue
            a,k=attach(g,int(index)//33,(int(index)%33)/32)
            start=a.nodes[k,:2]
            end=len(a.nodes)
            nodes=np.vstack((a.nodes,[*q,.95]))
            candidate=Graph(nodes,a.edges+((k,end),),np.concatenate((a.handles,np.zeros((1,2,2)))))
            records.append({"id":i,"rival":j,"operation":"continuous_extension","target":q.tolist()})
        else:
            # Pick free arc sites across a physical gap; no predefined
            # landmarks. Existing endpoints are used only if optimal site
            # falls sufficiently close. Recompute the second attachment
            # after the exact first split to avoid index ambiguity.
            aa,bb=np.triu_indices(len(own),1)
            p,q=own[aa],own[bb]
            dist=np.linalg.norm(q-p,axis=1)
            mid=(p+q)/2
            gap=tree.query(mid)[0]
            allowed=(dist>=4)&(dist<=10)&(gap>=1.8)
            if not allowed.any():
                result.append(g);records.append({"id":i,"operation":"unavailable"});continue
            value=gap+.25*other.query(mid)[0]-.7*np.linalg.norm(sr.radial_coordinates(mid,ADV),axis=1)**2
            idx=int(np.argmax(np.where(allowed,value,-np.inf)))
            e,t=int(aa[idx])//33,(int(aa[idx])%33)/32
            a,k=attach(g,e,t)
            _,idx2=cKDTree(dense(a)).query(q[idx])
            a,l=attach(a,int(idx2)//33,(int(idx2)%33)/32)
            if k==l or any({k,l}==set(e) for e in a.edges) or np.linalg.norm(a.nodes[k,:2]-a.nodes[l,:2])<3.:
                result.append(g);records.append({"id":i,"operation":"unavailable"});continue
            candidate=Graph(a.nodes,a.edges+((k,l),),np.concatenate((a.handles,np.zeros((1,2,2)))))
            records.append({"id":i,"rival":j,"operation":"gap_bridge","nodes":[k,l]})
        result.append(recenter(candidate))
    return tuple(result),records

def accept_trial(graphs,desc,rows,witnesses,trial,limits):
    try:
        dd=[describe(g) for g in trial]
    except (ValueError,v.engine.InvalidGeometry,S.errors.GEOSException) as exc:
        return None,{"reason":"invalid_geometry","detail":str(exc)}
    bad=geometry_failures(dd,limits)
    if bad:
        return None,{"reason":"geometry_guard","violations":bad}
    r=compare(dd)
    if any(a["similarity"]<=sr.LIMIT and b["similarity"]>sr.LIMIT for a,b in zip(rows,r)):
        return None,{"reason":"new_skeleton_violation","rank":rank(r)}
    if rank(r)>=rank(rows):
        return None,{"reason":"no_exact_structural_gain","rank":rank(r)}
    # Never approve from a coarse or top-k region witness. All pairs, both
    # directions on the actual trial export before committing.
    w=sr.affine_audit([d["region"] for d in dd],LABELS)
    old_pairs=witnesses["pairs"];new_pairs=w["pairs"]
    if any(not a["exact_control_tolerance_flag"] and b["exact_control_tolerance_flag"] for a,b in zip(old_pairs,new_pairs)):
        return None,{"reason":"new_exact_affine_duplicate","rank":rank(r),"affine":w}
    if min(a["residual"] for a in new_pairs)<min(a["residual"] for a in old_pairs)-1e-8:
        return None,{"reason":"worst_affine_regression","rank":rank(r),"affine":w}
    return (trial,dd,r,w),{"reason":"accepted","rank":rank(r),"affine":w,
                         "changed_identities":sum(a.serial()!=b.serial() for a,b in zip(graphs,trial))}

def summary(desc,rows,witnesses):
    groups={}
    for channel in CHANNELS:
        r=[p for p in rows if p["channel"]==channel]
        groups[channel]={"flags":sum(z["similarity"]>sr.LIMIT for z in r),"max":max(z["similarity"] for z in r),"pairs":r}
    return {"rank":rank(rows),"channels":groups,"geometry":[d["quality"] for d in desc],
            "affine":witnesses,"paths":[v.path(d["region"]) for d in desc],
            "structurally_feasible":not any(z["flags"] for z in groups.values()) and witnesses["exact_flags"]==0}

def charts(states,out):
    im=Image.new("L",(180+N*120,32+len(states)*120),255)
    axes=Image.new("L",im.size,255)
    mini=Image.new("L",(180+N*3*68,32+len(states)*78),255)
    raw=Image.new("L",mini.size,255)
    di,da,dm,dr=ImageDraw.Draw(im),ImageDraw.Draw(axes),ImageDraw.Draw(mini),ImageDraw.Draw(raw)
    di.text((8,8),"Actual vector controls (not an alphabet)",fill=0)
    da.text((8,8),"Original generated cubic axes",fill=0)
    dm.text((8,8),"Extracted minimized 14 / 18 / 24 px",fill=0)
    dr.text((8,8),"Extracted raw 14 / 18 / 24 px",fill=0)
    for row,(label,gs,ds) in enumerate(states):
        y=32+row*120;yy=32+row*78
        di.text((8,y),label,fill=0);da.text((8,y),label,fill=0);dm.text((8,yy),label,fill=0);dr.text((8,yy),label,fill=0)
        for i,(g,d) in enumerate(zip(gs,ds)):
            x0=180+i*120
            im.paste(Image.fromarray(np.uint8(np.rint((1-d["ink"])*255))),(x0,y))
            for p,r in curves(g):
                da.line([tuple(z) for z in (c.bezier(97)@p)*112/24+[x0,y]],fill=0,width=2)
            for j,(r,m) in enumerate(d["stages"]):
                mini.paste(Image.fromarray(np.uint8(255-255*m)),(180+i*204+j*68,yy))
                raw.paste(Image.fromarray(np.uint8(255-255*r)),(180+i*204+j*68,yy))
    im.save(out/"controls.png");axes.save(out/"generated-axes.png");mini.save(out/"minimized-controls.png");raw.save(out/"raw-controls.png")

def main(out):
    out=Path(out);out.mkdir(parents=True,exist_ok=True)
    gs,b=birth([None]*N)
    ds=[describe(g) for g in gs];rows=compare(ds)
    limits=geometry_limits(ds)
    bad=geometry_failures(ds,limits)
    w=sr.affine_audit([d["region"] for d in ds],LABELS)
    result={"status":"JOINT_AXIS_RESTORATION_CONTROLS_ONLY","source_commit":os.environ.get("GITHUB_SHA"),
            "alphabet_generated":False,"formal_synthesis_authorized":False,"protected_outcomes_read":False,
            "historical_seed_used":False,"birth":b,"initial_graphs":[g.serial() for g in gs],
            "initial":summary(ds,rows,w),"initial_guard_violations":bad,"limits":limits,"trace":[]}
    states=[("Initial joint birth",gs,ds)]
    (out/"partial.json").write_text(json.dumps(result,allow_nan=False)+"\n")
    seen=set()
    if not bad:
        for k in range(STEPS):
            # One continuous LP proposal followed by two deterministic
            # full-set topology proposals. No repeated restart or new birth.
            for kind in ("smooth","extend","bridge"):
                if kind=="smooth":
                    trial,proposal=smooth_proposal(gs,ds,rows,limits,.8 if k==0 else .45)
                else:
                    trial,proposal=grow(gs,ds,rows,kind)
                if trial is None:
                    record={"reason":"unavailable_proposal"}
                elif all(a.serial()==b.serial() for a,b in zip(gs,trial)):
                    record={"reason":"unchanged_proposal"}
                else:
                    signature=json.dumps([g.serial() for g in gs]+[g.serial() for g in trial],sort_keys=True)
                    if signature in seen:
                        record={"reason":"duplicate_proposal_not_evaluated"}
                    else:
                        seen.add(signature)
                        accepted,record=accept_trial(gs,ds,rows,w,trial,limits)
                        if accepted is not None:
                            gs,ds,rows,w=accepted
                            states.append((f"{k+1}/{kind}",gs,ds))
                result["trace"].append({"round":k+1,"kind":kind,"proposal":proposal,"result":record})
                print(k+1,kind,record["reason"],flush=True)
                (out/"partial.json").write_text(json.dumps(result,allow_nan=False)+"\n")
    result["final"]=summary(ds,rows,w)
    result["final_graphs"]=[g.serial() for g in gs]
    result["mesh_parity"]=[]
    for g,d in zip(gs,ds):
        fine=region(g,v.FINE_TOL)
        result["mesh_parity"].append({"difference":affine.distance(d["region"],fine),
            "topology":list(v.curves.topology(fine)),"hausdorff":float(d["region"].boundary.hausdorff_distance(fine.boundary))})
    result["accepted_transactions"]=sum(t["result"]["reason"]=="accepted" for t in result["trace"])
    result["limitations"]=["four anonymous connected-body controls only; no new alphabet",
        "frozen point-transport finite differences are local approximate derivatives",
        "topology additions/bridges only in this test; deletion and unrestricted signed boundary integration remain",
        "bounded affine witnesses are not exhaustive absence certificates; near matches uncalibrated",
        "fine visible grid retained; independent older engine and formal gates still required",
        "engineering geometry bounds; no human recognition or reading qualification"]
    charts(states,out)
    (out/"summary.json").write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")
    (out/"partial.json").unlink()

if __name__=="__main__":
    main(sys.argv[1])
