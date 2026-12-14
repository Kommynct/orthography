"""Phase218: geometry-conditioned structural normalization and exact conflict exchange.

Keep the Phase217 continuous multilayer curve construction and physical
constraints. Every candidate chooses its own centroid/radius frame jointly
with active supports. Exact observed pair failures become conditional cuts
on the current latent chart; no independently generated glyph bank.
"""
from itertools import combinations, product
import json
import math
import os
from pathlib import Path
import sys

import numpy as np
from scipy.optimize import milp, Bounds, LinearConstraint
from scipy.spatial import cKDTree

import cohesive_curve_constructor as cc
import implicit_curve_constructor as ic
import physical_support_constructor as physical
import joint_axis_restoration as a
import structural_restoration as sr

N=a.N
D=ic.D
LIMITS=cc.LIMITS
SIDE=12
CENTER_OFFSETS=(-2.,0.,2.)
CENTER_TOL=1.
RADII=(3.75,5.25,6.75,8.25,9.75,11.25)
RADIUS_TOL=.75
BRUSHES=(.13,.22)
BUDGETS=(180.,160.,160.)
ANGLES=(0.,math.pi/4)

def grid():
    z=(np.arange(SIDE)+.5)*2.4/SIDE-1.2
    x,y=np.meshgrid(z,z)
    return np.stack((x,y),axis=-1).reshape(-1,2)

def normalized_cover(ch,center,radius,brush,angle=0.):
    cs,sn=math.cos(angle),math.sin(angle)
    M=np.array([[cs,-sn],[sn,cs]])
    return np.column_stack([
        cKDTree(((p.points-center)/radius)@M.T).query(grid())[0]<=brush
        for p in ch.paths])

def moments(ch):
    lengths=np.array([p.length for p in ch.paths])
    means=np.stack([np.average((p.points[:-1]+p.points[1:])/2,axis=0,
                               weights=np.diff(p.arc)) for p in ch.paths])
    return lengths,means

def exact_frame(ch,bits):
    lengths,means=moments(ch)
    active=np.asarray(bits,dtype=bool)
    if not active.any():raise ValueError("empty active geometry")
    center=np.average(means[active],axis=0,weights=lengths[active])
    points=np.concatenate([p.points for p,k in zip(ch.paths,active) if k])
    radius=float(np.linalg.norm(points-center,axis=1).max())
    return center,radius

class Model(cc.Normalized):
    def __init__(self):
        super().__init__()
        self.unions={}
    def union(self,x,cover):
        z=np.full(len(cover),-1,dtype=int)
        for i,mask in enumerate(cover):
            active=tuple(sorted(set(int(k) for k in x[mask] if k>=0)))
            if not active:continue
            if len(active)==1:z[i]=active[0];continue
            if active not in self.unions:
                q=self.var();self.unions[active]=q
                for j in active:self.row([(q,1),(j,-1)],lo=0.)
                self.row([(q,1)]+[(j,-1) for j in active],hi=0.)
            z[i]=self.unions[active]
        return z

def frame_block(m,x,ch):
    """One selected frame, with conditional arc moments and extreme radius.

    Active frame-path variables are binary by construction although their
    integrality is implied by the frame and support selections. Numerical
    center/radius bins are not physical glyph anchors.
    """
    lengths,means=moments(ch)
    frames=[]
    assignments=[[] for _ in x]
    for dx,dy in product(CENTER_OFFSETS,repeat=2):
        center=np.array([12.+dx,12.+dy])
        reach=np.array([np.linalg.norm(p.points-center,axis=1).max() for p in ch.paths])
        for radius in RADII:
            eligible=np.flatnonzero(reach<=radius+RADIUS_TOL+1e-9)
            outer=eligible[reach[eligible]>=radius-RADIUS_TOL-1e-9]
            if not len(outer) or lengths[eligible].sum()<8.-1e-9:continue
            f=m.var(integer=True)
            w=np.full(len(x),-1,int)
            for j in eligible:
                w[j]=m.var()
                m.row([(w[j],1),(f,-1)],hi=0.)
                assignments[j].append(w[j])
            for k in range(2):
                for sign in (-1.,1.):
                    coeff=lengths*(sign*(means[:,k]-center[k])-CENTER_TOL)
                    m.row(list(zip(w,coeff)),hi=0.)
            m.row([(w[j],1) for j in outer]+[(f,-1)],lo=0.)
            frames.append((center,radius,f,w))
    m.row([(f,1) for _,_,f,_ in frames],lo=1.,hi=1.)
    for j,e in enumerate(x):
        m.row([(q,1) for q in assignments[j]]+[(e,-1)],lo=0.,hi=0.)
    return frames

def masks(m,ch,frames,brush,angle):
    if not frames:return np.full(SIDE*SIDE,-1,int)
    vars=[];cov=[]
    for center,radius,_,w in frames:
        keep=w>=0
        vars.extend(w[keep])
        cov.append(normalized_cover(ch,center,radius,brush,angle)[:,keep])
    return m.union(np.asarray(vars,int),np.concatenate(cov,axis=1))

def hamming_cut(m,x,patterns):
    # Sum of deviations from an already measured failing assignment >= 1.
    # Other identities and unmeasured support configurations stay free.
    terms=[];ones=0
    for i,bits in patterns:
        if len(bits)!=len(x[i]):raise ValueError("cut chart mismatch")
        for var,bit in zip(x[i],bits):
            if bit not in (0,1):raise ValueError("nonbinary cut")
            terms.append((var,-1. if bit else 1.))
            ones+=int(bit)
    m.row(terms,lo=1.-ones)

def conflict_cuts(bits,data,rows,w):
    cuts={}
    def add(ids,reason,score=None):
        key=tuple((i,tuple(int(k) for k in bits[i])) for i in sorted(ids))
        item=cuts.setdefault(key,{"patterns":[[i,list(z)] for i,z in key],"reasons":[]})
        item["reasons"].append({"reason":reason,"score":score})
    for i,_ in data.get("errors",[]):add([i],"missing_extraction")
    for i,reason in data.get("geometry_failures",[]):add([i],reason)
    if rows is not None:
        for row in rows:
            if row["similarity"]>sr.LIMIT:
                add(row["pair"],row["channel"],float(row["similarity"]))
        for row in w["pairs"]:
            if row["exact_control_tolerance_flag"]:
                add([int(i) for i in row["pair"]],"exact_affine_duplicate",float(row["residual"]))
    return list(cuts.values())

def cut_key(cut):
    return tuple((i,tuple(z)) for i,z in cut["patterns"])

def merge_cuts(old,new):
    keys={cut_key(c) for c in old}
    fresh=[c for c in new if cut_key(c) not in keys]
    return old+fresh,len(fresh)

def sampled_mismatch(charts,bits,frames):
    scores=[]
    for brush in BRUSHES:
        z=[[np.any(normalized_cover(ch,center,radius,brush,ang)[:,np.asarray(bb,bool)],axis=1)
            for ang in ANGLES] for ch,bb,(center,radius) in zip(charts,bits,frames)]
        for i,j in combinations(range(N),2):
            values=[]
            for source,target in ((i,j),(j,i)):
                u=z[target][0]
                for ang in range(len(ANGLES)):
                    for perm in physical.dihedral():
                        v=z[source][ang][perm]
                        total=int(u.sum()+v.sum())
                        values.append(float(np.count_nonzero(u!=v)/max(total,1)))
            scores.append({"pair":[i,j],"brush":brush,"minimum":min(values)})
    return {"minimum":min(q["minimum"] for q in scores),"pairs":scores}

def solve(charts,blank,cuts=(),seconds=180.):
    if len(blank)!=N or any(len(q)!=len(ch.paths) or np.any(q) for q,ch in zip(blank,charts)):
        raise ValueError("all latent supports must start inactive")
    if any(not ch.paths for ch in charts):return None,{"reason":"empty latent chart"}
    m=Model()
    x=[np.array([m.var(integer=True) for _ in ch.paths]) for ch in charts]
    for q,ch in zip(x,charts):cc.geometry(m,q,ch)
    frames=[frame_block(m,q,ch) for q,ch in zip(x,charts)]
    if any(not f for f in frames):return None,{"reason":"no compatible numerical frame"}
    for cut in cuts:hamming_cut(m,x,cut["patterns"])
    t=m.var()
    # Relative brush width, center, and radius are normalized before all
    # rotation/reflection witnesses. The exact all-affine audit is separate.
    for brush in BRUSHES:
        z=[[masks(m,ch,f,brush,ang) for ang in ANGLES] for ch,f in zip(charts,frames)]
        for i,j in combinations(range(N),2):
            for source,target in ((i,j),(j,i)):
                for ang in range(len(ANGLES)):
                    for perm in physical.dihedral():
                        m.mismatch(t,z[target][0],z[source][ang][perm])
    A=m.matrix()
    objective=np.zeros(len(m.lo));objective[t]=-1.
    res=milp(objective,integrality=np.asarray(m.integer),bounds=Bounds(m.lo,m.hi),
             constraints=LinearConstraint(A,m.rl,m.ru),
             options={"time_limit":float(seconds),"mip_rel_gap":.10})
    info={"status":int(res.status),"message":str(res.message),"variables":len(m.lo),
          "integer_variables":int(sum(m.integer)),"constraints":len(m.rl),
          "frame_counts":[len(f) for f in frames],"exact_cuts":len(cuts)}
    for key in ("mip_node_count","mip_dual_bound","mip_gap","fun"):
        value=getattr(res,key,None)
        info[key]=float(value) if value is not None and np.isfinite(value) else None
    if res.x is None:return None,info
    y=np.asarray(res.x);z=A@y;integer=np.asarray(m.integer,bool)
    err=max(float(np.max(np.asarray(m.lo)-y)),float(np.max(y-np.asarray(m.hi))),
            float(np.max(np.asarray(m.rl)-z)),float(np.max(z-np.asarray(m.ru))),
            float(np.max(abs(y[integer]-np.rint(y[integer])))))
    info["incumbent_max_violation"]=err
    if not np.isfinite(y).all() or err>1e-5:return None,{**info,"reason":"invalid_incumbent"}
    bits=[np.rint(y[q]).astype(int) for q in x]
    selected=[];chosen_frames=[];exact_frames=[]
    for ch,fs,bb in zip(charts,frames,bits):
        choices=[(center,radius) for center,radius,f,_ in fs if y[f]>.5]
        if len(choices)!=1:raise ValueError("ambiguous normalization frame")
        center,radius=choices[0]
        exact_center,exact_radius=exact_frame(ch,bb)
        about_selected=max(float(np.linalg.norm(p.points-center,axis=1).max())
                           for p,k in zip(ch.paths,bb) if k)
        chosen_frames.append((center,radius));exact_frames.append((exact_center,exact_radius))
        selected.append({"center":center.tolist(),"radius":radius,
                         "actual_arc_center":exact_center.tolist(),"actual_arc_radius":exact_radius,
                         "center_error":float(np.linalg.norm(center-exact_center)),
                         "radius_error_about_selected":float(abs(radius-about_selected))})
    for cut in cuts:
        if all(np.array_equal(bits[i],pattern) for i,pattern in cut["patterns"]):
            raise ValueError("violated exact conflict cut")
    sampled=sampled_mismatch(charts,bits,chosen_frames)
    if y[t]>sampled["minimum"]+1e-6:
        raise ValueError("selected-frame objective parity")
    info.update(normalized_minimum_mismatch=float(y[t]),bits=[q.tolist() for q in bits],frames=selected,
                selected_frame_mismatch=sampled,exact_arc_frame_mismatch=sampled_mismatch(charts,bits,exact_frames))
    return bits,info

def rank(data):
    # Only exact exported geometry and actual skeleton rows rank results.
    return (len(data.get("errors",[])),len(data.get("geometry_failures",[])),
            tuple(data.get("rank",[math.inf])),len(data.get("legacy_geometry_failures",[])))

def main(out):
    out=Path(out);out.mkdir(parents=True,exist_ok=True)
    b=ic.Basis();fields,s=cc.potentials(b,cc.empty())
    charts=[cc.chart(b,q) for q in fields]
    blank=[np.zeros(len(q.paths),int) for q in charts]
    edits=np.zeros((N,D))
    result={"status":"NORMALIZED_CURVE_CONTROLS_ONLY","source_commit":os.environ.get("GITHUB_SHA"),
            "alphabet_generated":False,"formal_synthesis_authorized":False,"historical_seed_used":False,
            "protected_outcomes_read":False,"birth":{"empty_identities":N,"layers":cc.LAYERS,
            "joint_birth_transactions":1,"potentials":fields.tolist(),"singular_values":s,
            "latent_paths":[len(q.paths) for q in charts]},
            "limits":LIMITS,"budgets":BUDGETS,"trace":[],"accepted_transactions":0}
    cuts=[];states=[];best=None;best_graphs=None;best_ds=None;best_rows=None;best_w=None
    for k,seconds in enumerate(BUDGETS):
        if k and not fresh:break
        bits,info=solve(charts,blank,cuts,seconds)
        rec={"kind":"joint_normalized_birth" if k==0 else "exact_conflict_exchange",
             "proposal":info}
        if k==0:result["birth"]["solver"]=info
        if bits is None:
            rec["decision"]="no_incumbent";result["trace"].append(rec)
            print(k,info.get("status"),"no_incumbent",flush=True);break
        gs=tuple(cc.graph(ch,q) for ch,q in zip(charts,bits))
        label="Normalized birth" if k==0 else f"Exact exchange {k}"
        data,ds,rows,w=cc.export(b,gs,edits,label)
        states.append((label,gs,ds));rec["result"]=data
        if k==0:
            result["initial"]=data
            best,best_graphs,best_ds,best_rows,best_w=data,gs,ds,rows,w
            rec["decision"]="initial_diagnostic"
        elif best_rows is not None:
            ok,reason=cc.decision(best,data,best_rows,rows,best_w,w)
            rec["decision"]=reason
            if ok:
                best,best_graphs,best_ds,best_rows,best_w=data,gs,ds,rows,w
                result["accepted_transactions"]+=1
        elif rank(data)<rank(best):
            best,best_graphs,best_ds,best_rows,best_w=data,gs,ds,rows,w
            rec["decision"]="extraction_restoration"
            result["accepted_transactions"]+=1
        else:rec["decision"]="no_exact_progress"
        new=conflict_cuts(bits,data,rows,w)
        cuts,fresh=merge_cuts(cuts,new)
        rec["new_exact_cuts"]=fresh
        result["trace"].append(rec)
        a.charts(states,out)
        print(k,info.get("normalized_minimum_mismatch"),data.get("rank"),fresh,rec["decision"],flush=True)
        (out/"partial.json").write_text(json.dumps(result,allow_nan=False)+"\n")
        if data["structurally_feasible"] or not fresh:break
    # One separate, free continuous geometry transaction. Exact support cuts
    # are not transferred to the deformed chart, where they would be invalid.
    if best_rows is not None and not best["structurally_feasible"]:
        try:
            bounded=tuple(a.fit_parameter_chart(g) for g in best_graphs)
            if any(q.serial()!=z.serial() for q,z in zip(best_graphs,bounded)):
                dd,ss,nr,nw=cc.export(b,bounded,edits,"Exact subdivision")
                states.append(("Exact subdivision",bounded,ss));result["subdivision_audit"]=dd
                if nr is None:raise ValueError("bounded chart extraction")
            else:ss,nr=best_ds,best_rows
            trial,proposal=a.smooth_proposal(bounded,ss,nr,LIMITS,.25)
        except (ValueError,RuntimeError) as exc:
            trial=None;proposal={"reason":"solver_error","detail":str(exc)}
        rec={"kind":"free_cubic_refinement","proposal":proposal}
        if trial is not None:
            dd,ss,nr,nw=cc.export(b,trial,edits,"Free cubic trial")
            states.append(("Free cubic trial",trial,ss))
            ok,why=cc.decision(best,dd,best_rows,nr,best_w,nw)
            rec.update(result=dd,decision=why)
            if ok:best=dd;result["accepted_transactions"]+=1
        else:rec["decision"]="unavailable"
        result["trace"].append(rec)
        a.charts(states,out)
    result["final"]=best;result["exact_cuts"]=cuts
    result["limitations"]=[
        "Conditional centroid/radius bins approximate intrinsic normalization; quantization may still distort mismatch.",
        "Normalized support overlap covers rotations/reflections at 45-degree increments; independent-axis scaling and full combined transforms are checked with the unchanged exact legacy grid and continuous region witnesses, not fully represented in the birth objective.",
        "Exact cuts are valid only for unchanged fixed latent support chart, radius and signed geometry. They are not a continuous infeasibility certificate.",
        "Two fresh exact-cut exchange opportunities, no repeated solve without new measured constraints.",
        "Adaptive continuous field layers and free signed-boundary joint optimization remain incomplete.",
        "No human-performance, formal qualification, recognition, mapping or width claims."
    ]
    (out/"summary.json").write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")
    if (out/"partial.json").exists():(out/"partial.json").unlink()

if __name__=="__main__":
    main(sys.argv[1])
