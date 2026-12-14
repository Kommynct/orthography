"""Matched nonqualifying primary-body/graded-cohesion experiment."""
import hashlib
import json
import math
import os
from pathlib import Path
import sys

import cairosvg
import numpy as np
from scipy import ndimage as ndi
import torch
from torch.nn import functional as F

import robust_joint as g
import native_diagnostic as d

SEED=2026121402
CYCLE=tuple(("primary",m) if c=="component" else (c,m) for c,m in g.CYCLE)+(("primary_canonical","optical"),)
ARMS=("body_only","body_cohesion")
OLD=g.HERE/"results/robust-joint/robust-joint-20261214-01/paths.json"

def verify_pins():
    pins=json.loads((g.HERE/"cohesive-joint-pins.json").read_text())
    for path,sha in pins.items():
        if d.gitblob((g.ROOT/path).read_bytes())!=sha:
            raise ValueError("pin mismatch: "+path)
    return pins

def initial():
    p=torch.full((g.N,1,*g.STAGES[0]),-.65)
    if not bool((g.field(p)<0).all()):
        raise ValueError("nonempty initial field")
    z=torch.rand(p.shape,generator=torch.Generator().manual_seed(SEED))-.5
    p=p+.18*(z-z.mean(0,keepdim=True))
    if not bool((g.field(p)<0).all()):
        raise ValueError("nonempty perturbed field")
    return torch.nn.Parameter(p)

def body_masks(a):
    out=[];present=[]
    for ink in a:
        labels,n=ndi.label(ink>.5,structure=g.STRUCT)
        if n==0:
            out.append(np.ones(ink.shape,bool));present.append(False);continue
        count=np.bincount(labels.ravel())[1:]
        k=1+int(np.argmax(count))
        if n==1:
            out.append(np.ones(ink.shape,bool))
        else:
            ix=ndi.distance_transform_edt(labels==0,return_distances=False,return_indices=True)
            out.append(labels[tuple(ix)]==k)
        present.append(True)
    return np.stack(out),np.asarray(present)

def body(a):
    mask,present=body_masks(a.detach().numpy()[:,0])
    return a*torch.from_numpy(mask)[:,None].to(a.dtype),present

def reconstruct(a):
    v=a.flatten(1)
    k=v.detach().argmax(dim=1,keepdim=True)
    r=torch.zeros_like(v).scatter(1,k,v.gather(1,k)).reshape_as(a)
    steps=0
    for i in range(64):
        nxt=torch.minimum(a,F.max_pool2d(r,3,1,1))
        steps=i+1
        if torch.equal(nxt.detach(),r.detach()):
            break
        r=nxt
    return r,steps

def residual(a):
    r,steps=reconstruct(a)
    den=a.square().sum((1,2,3)).clamp_min(1e-4)
    return (a-r).square().sum((1,2,3))/den,steps

def cohesion(a):
    s,ns=residual(a)
    core=-F.max_pool2d(-a,3,1,1)
    c,nc=residual(core)
    return s,c,ns,nc

def primary_margins(a,condition,model):
    q,_=body(a)
    off=~torch.eye(g.N,dtype=torch.bool)
    if condition=="primary_canonical":
        q=g.canonical(q)
        t=g.embed(q,model)
        return torch.cat([g.distance(g.embed(z,model),t,model)[off] for z in g.transforms(q)])
    dist=g.distance(g.embed(q,model),g.embed(a,model),model)
    return (dist-dist.diagonal()[:,None])[off]

def objective(p,condition,model,sharp,coherent):
    a=g.raster(p,sharp)
    m=primary_margins(a,condition,model) if condition.startswith("primary") else g.margins(a,condition,model)
    tau=.008 if model=="pixel" else .018
    loss=tau*F.softplus(torch.logsumexp(-m/tau,dim=0))
    mass=a.sum((-1,-2,-3));peak=g.field(p).amax((1,2,3))
    feasibility=2*F.relu((6-mass)/6).square().mean()+.5*F.relu(.2-peak).square().mean()
    if coherent:
        s,c,ns,nc=cohesion(a)
        extra=.35*s.mean()+.15*c.mean()
        record={"support_residual":float(s.mean().detach()),"core_residual":float(c.mean().detach()),"iterations":[ns,nc]}
    else:
        extra=0.;record={}
    return loss+feasibility+extra,{"min_margin":float(m.min().detach()),"feasibility":float(feasibility.detach()),**record}

def specimens(paths,out):
    lines=("quick nymph bugs vex fjord waltz","QUICK NYMPH BUGS VEX FJORD WALTZ","0123456789")
    w=24*math.ceil((max(map(len,lines))*g.ADV+24)/24)
    h=96
    by=dict(zip(g.LABELS,paths))
    svg=[f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}"><rect width="100%" height="100%" fill="white"/>']
    for row,line in enumerate(lines):
        for col,ch in enumerate(line):
            if ch!=" ":
                svg.append(f'<g transform="translate({12+col*g.ADV} {6+row*30})">{g.glyph(by[ch.lower()],upper=ch.isupper())}</g>')
    data=("".join(svg)+"</svg>").encode()
    for n in d.SIZES:
        cairosvg.svg2png(bytestring=data,write_to=str(out/f"specimen-{n}px.png"),
                        output_width=w*n//24,output_height=h*n//24)

def generate(arm,out):
    out.mkdir(parents=True,exist_ok=True)
    p=initial();trace=[]
    for stage,shape in enumerate(g.STAGES):
        if stage:
            p=torch.nn.Parameter(F.interpolate(p.detach(),shape,mode="bicubic",align_corners=True))
        opt=torch.optim.Adam([p],lr=(.065,.040,.025)[stage])
        for step in range(100):
            global_step=100*stage+step
            sharp=5+11*global_step/299
            condition,model=CYCLE[global_step%len(CYCLE)]
            opt.zero_grad()
            loss,metrics=objective(p,condition,model,sharp,arm=="body_cohesion")
            if not torch.isfinite(loss):raise ValueError("nonfinite objective")
            loss.backward()
            if not torch.isfinite(p.grad).all():raise ValueError("nonfinite gradient")
            opt.step()
            with torch.no_grad():p.clamp_(-3,3)
            trace.append({"stage":stage,"step":step,"condition":condition,"model":model,"loss":float(loss.detach()),**metrics})
        np.savez_compressed(out/f"field-stage-{stage}.npz",parameters=p.detach().numpy())
        print(arm+" stage "+str(stage),flush=True)
    (out/"trace.json").write_text(json.dumps(trace,separators=(",",":"),allow_nan=False)+"\n")
    paths=g.export(p)
    (out/"paths.json").write_text(json.dumps({"labels":g.LABELS,"advance":g.ADV,"em":24,"paths":paths},indent=2)+"\n")
    svg=g.chart(paths).replace("Phase200 diagnostic","Phase201 "+arm.replace("_"," "))
    (out/"chart.svg").write_text(svg)
    cairosvg.svg2png(bytestring=svg.encode(),write_to=str(out/"chart.png"))
    specimens(paths,out)
    return paths

def body_audit(a,mat,name):
    x=torch.from_numpy(a.astype(np.float32))[:,None]
    with torch.no_grad():
        primary,present=body(x)
        support,core,ns,nc=cohesion(x)
        q=primary[:,0].numpy().astype(float)
        canon=g.canonical(primary)
        t=g.embed(canon,"optical")
        trans=[]
        for k,z in enumerate(g.transforms(canon)):
            D=g.distance(g.embed(z,"optical"),t,"optical").numpy()
            D[~present,:]=np.nan;D[:,~present]=np.nan
            mat[name+"__body_canonical__"+str(k)]=D
            score=D.copy();np.fill_diagonal(score,np.inf)
            eligible=np.isfinite(score)
            if not eligible.any():
                trans.append({"transform":k,"minimum":None,"pair":None})
            else:
                score[~eligible]=np.inf;i,j=np.unravel_index(score.argmin(),score.shape)
                trans.append({"transform":k,"minimum":float(score[i,j]),"pair":g.LABELS[i]+g.LABELS[j]})
    rec={}
    for m,f in (("pixel",d.pixel),("optical",d.optical)):
        D=f(q,a);D[~present]=np.nan
        mat[name+"__body_query__"+m]=D
        rec[m]=d.row_summary(D)
    comp=[]
    for i,v in enumerate(a):
        l,n=ndi.label(v>.5,structure=g.STRUCT)
        lc,nc=ndi.label(ndi.binary_erosion(v>.5,structure=g.STRUCT),structure=g.STRUCT)
        counts=np.bincount(l.ravel())[1:]
        core_counts=np.bincount(lc.ravel())[1:]
        comp.append({"id":g.LABELS[i],"components":int(n),"cores":int(nc),
                     "largest_fraction":float(counts.max()/counts.sum()) if n else None,
                     "largest_core_fraction":float(core_counts.max()/core_counts.sum()) if nc else None,
                     "primary_ink_fraction":float(q[i].sum()/v.sum()) if v.any() and present[i] else None,
                     "support_residual":float(support[i]),"core_residual":float(core[i])})
    return {"present":int(present.sum()),"rows":comp,"query":rec,"canonical_cross_other":trans}

def compact(r):
    return {n:{cond:{k:{x:v[x] for x in ("complete_rows","nonpositive","min","median","digit_min","worst5")}
                     for k,v in val["metrics"].items()} for cond,val in a.items()} for n,a in r["native"].items()}

def main(out):
    out=Path(out);out.mkdir(parents=True,exist_ok=True)
    pins=verify_pins()
    if torch.__version__!="2.10.0+cpu":raise ValueError("torch runtime")
    torch.set_num_threads(2);torch.set_num_interop_threads(1)
    # Both fresh arms completed before any historical geometry is loaded.
    generated={arm:generate(arm,out/arm) for arm in ARMS}
    old=json.loads(OLD.read_text())
    if old["labels"]!=g.LABELS or old["advance"]!=g.ADV or old["em"]!=24:raise ValueError("archived geometry identity")
    oldout=out/"phase200_native_specimens";oldout.mkdir(exist_ok=True)
    specimens(old["paths"],oldout)
    results={}
    for arm,paths in generated.items():
        r=g.evaluate(paths,out/arm)
        (out/arm/"details.json").write_text(json.dumps(r,separators=(",",":"),allow_nan=False)+"\n")
        results[arm]={"native":compact(r),
            "case":{n:{m:{k:v[k] for k in ("complete_rows","nonpositive","min")} for m,v in r0.items()} for n,r0 in r["case"].items()},
            "feature_loss":{m:{str(gain):{"opportunities":sum(x.get("query_index") is not None for x in r["features"]["generated"]["challenges"] if x["kind"]=="component" and x["gain"]==gain),
                       "nonpositive":sum(v["rows"][x["query_index"]].get("margin",float("inf"))<=d.EPS for x in r["features"]["generated"]["challenges"] if x["kind"]=="component" and x["gain"]==gain and "query_index" in x)}
                       for gain in (.5,0.)} for m,v in r["features"]["generated"]["models"].items()}}
    controls={arm:g.masks(paths,g.LABELS,24) for arm,paths in generated.items()}
    controls.update(phase200=g.masks(old["paths"],g.LABELS,24),phase152=g.negative152(),historical147=g.negative147())
    for family,expected in json.loads((g.ROOT/"environment.json").read_text())["fonts"].items():
        controls[family]=d.font_set(family,24,expected)[0]
    mat={}
    audits={name:body_audit(a,mat,name) for name,a in controls.items()}
    np.savez_compressed(out/"body-matrices.npz",**mat)
    summary={"status":"MATCHED_EXPLORATORY_UNQUALIFIED","source_commit":os.environ.get("GITHUB_SHA"),
             "seed":SEED,"steps_per_arm":300,"arms":results,"primary_body_audit":audits,"pins":pins,
             "empty_start":True,"historical_seed_used":False,"protected_outcomes_read":False,
             "new_human_outcomes_read":False,"fit_performed":False,"independent_qualified":False,
             "formal_synthesis_authorized":False,"accepted_inventory_changed":False,
             "files":{str(f.relative_to(out)):hashlib.sha256(f.read_bytes()).hexdigest() for f in sorted(out.rglob("*")) if f.is_file()}}
    (out/"summary.json").write_text(json.dumps(summary,indent=2,allow_nan=False)+"\n")

if __name__=="__main__":main(sys.argv[1])
