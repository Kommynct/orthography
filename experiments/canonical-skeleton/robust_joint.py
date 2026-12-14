"""Unqualified, bounded joint signed-field experiment. No historical seeds."""
import hashlib
import io
import json
import math
import os
from pathlib import Path
import subprocess
import sys
import tarfile

import cairosvg
import numpy as np
from PIL import Image
from scipy import ndimage as ndi
from skimage.measure import find_contours, approximate_polygon
import torch
from torch.nn import functional as F

import native_diagnostic as d

HERE=Path(__file__).resolve().parent
ROOT=d.ROOT
LABELS=d.LABELS
N=36
CASE=LABELS[:26]+LABELS[:26].upper()+LABELS[26:]
SEED=20261214
ADV=18
STYLES=("regular","bold","italic","bolditalic")
STAGES=((6,5),(12,9),(24,18))
CYCLE=(("clean","pixel"),("blur085","optical"),("contrast","pixel"),
       ("subpixel","optical"),("blur18","optical"),("component","optical"),
       ("component","pixel"),("canonical","optical"),("band","optical"),
       ("small","optical"),("clean","optical"))
STRUCT=np.ones((3,3),bool)
SIGMAS=d.FROZEN_BLURS_PX

def pins():
    values=json.loads((HERE/"robust-joint-pins.json").read_text())
    for path,sha in values.items():
        if d.gitblob((ROOT/path).read_bytes())!=sha:
            raise ValueError("input blob mismatch: "+path)
    return values

def field(p,h=48,w=36):
    y,x=torch.meshgrid(torch.linspace(0,24,h),torch.linspace(0,ADV,w),indexing="ij")
    edge=(F.relu((1.8-x)/1.8)+F.relu((x-(ADV-1.8))/1.8)
          +F.relu((3-y)/3)+F.relu((y-22.5)/1.5))
    return F.interpolate(p,(h,w),mode="bicubic",align_corners=True)-12*edge

def initial():
    p=torch.full((N,1,*STAGES[0]),-.65)
    if not bool((field(p)<0).all()):
        raise ValueError("initial geometry is not empty")
    rng=torch.Generator().manual_seed(SEED)
    z=torch.rand(p.shape,generator=rng)-.5
    p=p+.18*(z-z.mean(0,keepdim=True))
    if not bool((field(p)<0).all()):
        raise ValueError("initial perturbation introduced a seed")
    return torch.nn.Parameter(p)

def raster(p,sharp):
    a=torch.sigmoid(sharp*field(p))
    return F.pad(F.avg_pool2d(a,2),(3,3,0,0))

def blur(a,s):
    r=int(4*s+.5)
    x=torch.arange(-r,r+1,dtype=a.dtype)
    k=torch.exp(-.5*(x/s)**2);k=k/k.sum()
    return F.conv2d(F.conv2d(a,k.view(1,1,1,-1),padding=(0,r)),k.view(1,1,-1,1),padding=(r,0))

def shift(a,dx,dy):
    n=len(a);h,w=a.shape[-2:]
    t=torch.zeros((n,2,3),dtype=a.dtype)
    t[:,0,0]=t[:,1,1]=1
    t[:,0,2]=-2*dx/(w-1);t[:,1,2]=-2*dy/(h-1)
    return F.grid_sample(a,F.affine_grid(t,a.shape,align_corners=True),align_corners=True)

def embed(a,model):
    if model=="pixel":
        return a.flatten(1)/math.sqrt(a.shape[-1]*a.shape[-2])
    return torch.cat([F.normalize(blur(a,s).flatten(1),dim=1,eps=1e-9)
                      for s in SIGMAS],dim=1)/math.sqrt(len(SIGMAS))

def distance(q,t,model):
    if model=="optical":
        return 1-q@t.T
    return (q.square().sum(1)[:,None]+t.square().sum(1)[None,:]-2*q@t.T).clamp_min(0)

def component_masks(a):
    # Full connected components and eroded cores, no component count reward.
    masks=[]
    for i,ink in enumerate(a):
        b=ink>.5
        for kind,source in (("component",b),("core",ndi.binary_erosion(b,structure=STRUCT))):
            labels,n=ndi.label(source,structure=STRUCT)
            for k in range(1,n+1):
                masks.append((i,kind,k,labels==k))
    return masks

def component_queries(a):
    raw=a.detach().numpy()[:,0]
    masks=component_masks(raw)
    ids=[];atten=[];seen=set()
    for i,_,_,m in masks:
        ids.append(i);atten.append(m);seen.add(i)
    for i in range(N):
        if i not in seen:
            ids.append(i);atten.append(np.ones(raw.shape[1:],bool))
    ids=torch.tensor(ids)
    gains=1-.5*torch.from_numpy(np.stack(atten)).to(a.dtype)[:,None]
    return a[ids]*gains,ids

def canonical(a):
    h,w=a.shape[-2:]
    yy,xx=torch.meshgrid(torch.linspace(-1,1,h),torch.linspace(-1,1,w),indexing="ij")
    mass=a.sum((-1,-2),keepdim=True).clamp_min(1e-8)
    cx=(a*xx).sum((-1,-2),keepdim=True)/mass
    cy=(a*yy).sum((-1,-2),keepdim=True)/mass
    radius=torch.sqrt((a*((xx-cx).square()+(yy-cy).square())).sum((-1,-2),keepdim=True)/mass+1e-9)
    scale=(radius/.42).clamp(.55,1.6)
    t=torch.zeros((len(a),2,3),dtype=a.dtype)
    t[:,0,0]=t[:,1,1]=scale.flatten()
    t[:,0,2]=cx.flatten();t[:,1,2]=cy.flatten()
    return F.grid_sample(a,F.affine_grid(t,a.shape,align_corners=True),align_corners=True)

def transforms(a):
    return (a,a.flip(-1),a.flip(-2),a.flip((-1,-2)),torch.rot90(a,1,(-2,-1)),torch.rot90(a,3,(-2,-1)))

def margins(a,condition,model):
    ids=torch.arange(N)
    if condition=="canonical":
        a=canonical(a);t=embed(a,model);off=~torch.eye(N,dtype=torch.bool)
        return torch.cat([distance(embed(q,model),t,model)[off] for q in transforms(a)])
    if condition=="small":
        a=F.avg_pool2d(a,2)
    t=embed(a,model)
    q=a
    if condition=="blur085":q=blur(a,.85)
    elif condition=="blur18":q=blur(a,1.8)
    elif condition=="contrast":q=a*.5
    elif condition=="subpixel":q=shift(a,.5,.5)
    elif condition=="band":
        gain=torch.ones_like(a);gain[:,:,9:15,:]=.5;q=a*gain
    elif condition=="component":q,ids=component_queries(a)
    m=distance(embed(q,model),t,model)
    correct=m[torch.arange(len(ids)),ids]
    off=torch.arange(N)[None,:]!=ids[:,None]
    return (m-correct[:,None])[off]

def objective(p,condition,model,sharp):
    a=raster(p,sharp)
    m=margins(a,condition,model)
    tau=.008 if model=="pixel" else .018
    # Worst-margin feasibility pressure, not a model mixture.
    loss=tau*F.softplus(torch.logsumexp(-m/tau,dim=0))
    mass=a.sum((-1,-2,-3))
    peak=field(p).amax((1,2,3))
    feasibility=2*F.relu((6-mass)/6).square().mean()+.5*F.relu(.2-peak).square().mean()
    return loss+feasibility,float(m.min().detach()),float(feasibility.detach())

def export(p):
    high=field(p,192,144)[:,0].detach().numpy()
    paths=[]
    for a in high:
        if np.max(a)<=0 or np.max(np.r_[a[0],a[-1],a[:,0],a[:,-1]])>=0:
            raise ValueError("empty or boundary-reaching continuous identity")
        pieces=[]
        for poly in find_contours(a,0):
            if not np.allclose(poly[0],poly[-1],atol=1e-9):
                raise ValueError("open contour")
            poly=approximate_polygon(poly,tolerance=.25)
            if len(poly)<4:
                continue
            xy=np.c_[poly[:,1]*ADV/(a.shape[1]-1),poly[:,0]*24/(a.shape[0]-1)]
            pieces.append("M"+" ".join(f"{x:.4f},{y:.4f}" for x,y in xy)+"Z")
        if not pieces:raise ValueError("no exported contour")
        paths.append("".join(pieces))
    return paths

def glyph(path,style="regular",upper=False):
    slant=' transform="matrix(1 0 -0.12 1 1.44 0)"' if "italic" in style else ""
    stroke=' stroke="black" stroke-width=".65" stroke-linejoin="round"' if "bold" in style else ""
    bar=('<path d="M2,1.2H16" stroke="black" fill="none" stroke-width="'+
         ("1.1" if "bold" in style else ".85")+'"/>') if upper else ""
    return f'<g{slant}><path d="{path}" fill="black" fill-rule="evenodd"{stroke}/>{bar}</g>'

def masks(paths,labels,n,style="regular"):
    by=dict(zip(LABELS,paths))
    out=[]
    for ch in labels:
        svg=f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24"><g transform="translate(3 0)">{glyph(by[ch.lower()],style,ch.isupper())}</g></svg>'
        png=cairosvg.svg2png(bytestring=svg.encode(),output_width=n,output_height=n)
        out.append(np.asarray(Image.open(io.BytesIO(png)).convert("RGBA"),dtype=float)[:,:,3]/255)
    return np.stack(out)

def chart(paths):
    width,height=960,650
    out=[f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" height="{height}">',
         '<rect width="100%" height="100%" fill="white"/>',
         '<g fill="black" font-family="sans-serif"><text x="20" y="24" font-size="16">Phase200 diagnostic — unqualified</text>']
    by=dict(zip(LABELS,paths))
    for i,ch in enumerate(LABELS):
        x=20+i%9*102;y=35+i//9*108
        out.append(f'<g transform="translate({x+21} {y}) scale(3.4)">{glyph(by[ch])}</g>')
        out.append(f'<text x="{x+51}" y="{y+99}" text-anchor="middle" font-size="14">{ch}</text>')
    lines=("quick nymph bugs vex fjord waltz","QUICK NYMPH BUGS VEX FJORD WALTZ","0123456789")
    for row,line in enumerate(lines):
        for col,ch in enumerate(line):
            if ch!=" ":
                out.append(f'<g transform="translate({20+col*28} {484+row*49}) scale(1.5)">{glyph(by[ch.lower()],upper=ch.isupper())}</g>')
    return "\n".join(out)+"</g></svg>\n"

def row_minima(q,t,labels,ids,model):
    f=d.pixel if model=="pixel" else d.optical
    dist=f(q,t)
    rows=[]
    for k,i in enumerate(ids):
        row=dist[k]
        if not q[k].any() or not np.isfinite(row).all():
            rows.append({"id":labels[i],"unavailable":True});continue
        j=min((j for j in range(len(labels)) if j!=i),key=lambda j:(row[j],j))
        rows.append({"id":labels[i],"rival":labels[j],"self":float(row[i]),"wrong":float(row[j]),"margin":float(row[j]-row[i])})
    return rows,dist

def feature_audit(a,mat,key):
    records=[];queries=[];ids=[]
    for i,kind,k,m in component_masks(a):
        for attenuation in (.5,0.) if kind=="component" else (.5,):
            q=a[i]*(1-(1-attenuation)*m)
            if attenuation==0 and not np.any(q>.5):
                # Complete removal is not partial feature loss.
                records.append({"id":LABELS[i],"kind":kind,"index":k,"gain":attenuation,"unavailable":"no remaining thresholded component"})
                continue
            records.append({"id":LABELS[i],"kind":kind,"index":k,"gain":attenuation,"pixels":int(m.sum()),"query_index":len(queries)})
            queries.append(q);ids.append(i)
    models={}
    if queries:
        for model in ("pixel","optical"):
            rows,dist=row_minima(np.stack(queries),a,LABELS,ids,model)
            mat[key+"__feature__"+model]=dist
            valid=[r for r in rows if "margin" in r]
            per_id={}
            for ch in LABELS:
                z=[r for r in valid if r["id"]==ch]
                per_id[ch]=min(z,key=lambda r:r["margin"]) if z else None
            models[model]={"rows":rows,"minimum":min((r["margin"] for r in valid),default=None),
                           "nonpositive":sum(r["margin"]<=d.EPS for r in valid),"worst_per_identity":per_id}
    comps=[]
    for i,ink in enumerate(a):
        l,n=ndi.label(ink>.5,structure=STRUCT);z=np.bincount(l.ravel())[1:]
        comps.append({"id":LABELS[i],"count":int(n),"ink":int(z.sum()),"sizes":z.tolist(),
                      "largest_fraction":float(z.max()/z.sum()) if len(z) else None})
    canon=canonical(torch.from_numpy(a.astype(np.float32))[:,None])
    t=embed(canon,"optical")
    trans=[]
    for k,q in enumerate(transforms(canon)):
        D=distance(embed(q,"optical"),t,"optical").detach().numpy()
        mat[key+"__canonical__"+str(k)]=D
        D=D.copy()
        np.fill_diagonal(D,np.inf)
        i,j=np.unravel_index(np.argmin(D),D.shape)
        trans.append({"transform":("identity","mirror_x","mirror_y","rotate180","rotate90","rotate270")[k],"minimum":float(D[i,j]),"pair":LABELS[i]+LABELS[j]})
    return {"components":comps,"challenges":records,"models":models,"canonical_cross_other":trans}

def duplicates(a):
    b=a>.5
    pairs=[]
    for k,q in enumerate((b,b[:,:,::-1],b[:,::-1,:],b[:,::-1,::-1],np.rot90(b,1,(1,2)),np.rot90(b,3,(1,2)))):
        for i in range(N):
            for j in range(i+1,N):
                if np.array_equal(q[i],b[j]):pairs.append({"transform":k,"pair":LABELS[i]+LABELS[j]})
    return pairs

def negative152():
    with tarfile.open(ROOT/"phase152/results.tar.xz") as tar:
        data=tar.extractfile("phase152/selected.json").read()
    if d.gitblob(data)!="866636109cbd80dab1290cccb1760726aa4d6ff9":raise ValueError("negative selected hash")
    src="""const fs=require('node:fs'),j=JSON.parse(fs.readFileSync(0,'utf8'));
const r=Function(fs.readFileSync('phase163/negative.js','utf8'))();
const old=JSON.parse(fs.readFileSync('phase163/negative-results.json','utf8'));
if(JSON.stringify(j.score.mapping)!==JSON.stringify(old.mapping))throw Error('mapping');
const a=j.score.mapping.map((i,k)=>{const v=r.raster(JSON.parse(j.regions[i]),1,24);if(Math.abs(v.area-old.area[k])>1e-7||v.error>1e-7)throw Error('area');return Array.from(v.a)});
process.stdout.write(JSON.stringify(a));"""
    a=subprocess.check_output(["node","-e",src],input=data,cwd=ROOT)
    return np.asarray(json.loads(a),float).reshape(N,24,24)

def negative147():
    path=HERE/"results/diagnostic-joint-field/diagnostic-joint-field-20261212-01/diagnostic.npz"
    with np.load(path,allow_pickle=False) as z:
        a=z["masks"]
    if a.shape!=(N,84,52) or not np.isin(a,[0,1]).all():
        raise ValueError("historical masks")
    original=[ndi.label(v,structure=STRUCT)[1] for v in a]
    if sum(original)!=147:raise ValueError("historical component parity")
    out=np.zeros((N,24,24))
    for i,v in enumerate(a):
        out[i,:,4:19]=np.asarray(Image.fromarray((v*255).astype(np.uint8)).resize((15,24),Image.Resampling.BOX),float)/255
    return out

def evaluate(paths,out):
    mat={};result={"native":{},"styles":{},"case":{},"sequence":{},"features":{}}
    for n in d.SIZES:
        a=masks(paths,LABELS,n)
        result["native"][str(n)]={}
        for cond,q in (d.interventions(a) if n==24 else {"clean":a}).items():
            key=f"native__{n}__{cond}"
            z=d.measure(a,q,n==24 and cond in d.STRUCT,cond=="clean",False,mat,key)
            if cond=="clean":
                z["optical_parity"]=d.parity(a,mat[key+"__optical"])
                z["duplicates"]=duplicates(a)
            result["native"][str(n)][cond]=z
        ca=masks(paths,CASE,n)
        result["case"][str(n)]={}
        for model,f in (("pixel",d.pixel),("optical",d.optical),("shift_tolerant_pixel",d.displacement)):
            D=f(ca,ca);mat[f"case__{n}__{model}"]=D
            result["case"][str(n)][model]=d.row_summary(D,CASE)
        if n==24:
            regular=a;case_regular=ca
    for style in STYLES:
        a=masks(paths,LABELS,24,style)
        ca=masks(paths,CASE,24,style)
        z=d.measure(regular,a,True,style=="regular",False,mat,"style__"+style)
        z["overhang_ink"]=(a[:,:,:3].sum((1,2))+a[:,:,21:].sum((1,2))).tolist()
        z["case_overhang_ink"]=(ca[:,:,:3].sum((1,2))+ca[:,:,21:].sum((1,2))).tolist()
        z["case"]={}
        for model,f in (("pixel",d.pixel),("optical",d.optical),("shift_tolerant_pixel",d.displacement)):
            D=f(ca,case_regular);mat["style_case__"+style+"__"+model]=D
            z["case"][model]=d.row_summary(D,CASE)
        result["styles"][style]=z
    for flank in "am0":
        for advance in (12,14,18):
            strip,crop=d.sequence(regular,regular[LABELS.index(flank)],advance)
            for region,x in (("strip",strip),("crop",crop)):
                for model,f in (("pixel",d.pixel),("optical",d.optical)):
                    D=f(x,x);key=f"sequence__{flank}__{advance}__{region}__{model}"
                    mat[key]=D;result["sequence"][key]=d.row_summary(D)
    controls={"generated":regular,"phase152_rejected":negative152(),"historical_147_resampled":negative147()}
    for family,expected in json.loads((ROOT/"environment.json").read_text())["fonts"].items():
        controls[family]=d.font_set(family,24,expected)[0]
    for name,a in controls.items():
        result["features"][name]=feature_audit(a,mat,name)
    np.savez_compressed(out/"matrices.npz",**mat)
    return result

def main(out):
    out=Path(out);out.mkdir(parents=True,exist_ok=True)
    inputs=pins()
    if torch.__version__!="2.10.0+cpu":raise ValueError("unexpected pinned torch runtime")
    torch.set_num_threads(2);torch.set_num_interop_threads(1)
    p=initial()
    trace=[]
    for stage,shape in enumerate(STAGES):
        if stage:
            p=torch.nn.Parameter(F.interpolate(p.detach(),shape,mode="bicubic",align_corners=True))
        opt=torch.optim.Adam([p],lr=(.065,.040,.025)[stage])
        for step in range(100):
            sharp=5+11*(100*stage+step)/299
            condition,model=CYCLE[(100*stage+step)%len(CYCLE)]
            opt.zero_grad()
            loss,minimum,feasibility=objective(p,condition,model,sharp)
            if not torch.isfinite(loss):raise ValueError("nonfinite objective")
            loss.backward()
            if not torch.isfinite(p.grad).all():raise ValueError("nonfinite gradient")
            opt.step()
            with torch.no_grad():p.clamp_(-3,3)
            trace.append({"stage":stage,"step":step,"condition":condition,"model":model,"loss":float(loss.detach()),"margin_min":minimum,"feasibility":feasibility})
        np.savez_compressed(out/f"field-stage-{stage}.npz",parameters=p.detach().numpy())
        print("Finished joint stage "+str(stage),flush=True)
    (out/"trace.json").write_text(json.dumps(trace,separators=(",",":"),allow_nan=False)+"\n")
    paths=export(p)
    (out/"paths.json").write_text(json.dumps({"labels":LABELS,"advance":ADV,"em":24,"paths":paths},indent=2)+"\n")
    (out/"chart.svg").write_text(chart(paths))
    cairosvg.svg2png(url=str(out/"chart.svg"),write_to=str(out/"chart.png"))
    result=evaluate(paths,out)
    (out/"details.json").write_text(json.dumps(result,separators=(",",":"),allow_nan=False)+"\n")
    summary={"status":"EXPLORATORY_UNQUALIFIED","source_commit":os.environ.get("GITHUB_SHA"),
             "seed":SEED,"advance":ADV,"em":24,"stages":STAGES,"steps":300,"pins":inputs,
             "empty_start":True,"prior_geometry_seed_used":False,"protected_outcomes_read":False,
             "new_human_outcomes_read":False,"fit_performed":False,"formal_synthesis_authorized":False,
             "independent_qualified":False,"torch":torch.__version__,"python":sys.version,
             "native":{n:{cond:{k:{x:v[x] for x in ("complete_rows","nonpositive","min","median","digit_min","worst5")} for k,v in val["metrics"].items()} for cond,val in a.items()} for n,a in result["native"].items()},
             "component_summary":{name:{"counts":[v["count"] for v in r["components"]],
                                      "largest_fractions":[v["largest_fraction"] for v in r["components"]],
                                      "canonical":r["canonical_cross_other"],
                                      "feature_margins":{k:{x:v[x] for x in ("minimum","nonpositive")} for k,v in r["models"].items()}} for name,r in result["features"].items()},
             "files":{f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in sorted(out.iterdir()) if f.is_file()}}
    (out/"summary.json").write_text(json.dumps(summary,indent=2,allow_nan=False)+"\n")

if __name__=="__main__":
    main(sys.argv[1])
