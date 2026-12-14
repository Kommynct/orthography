"""Frozen Phase199 geometry-only control comparison. No human outcomes."""
import hashlib
import importlib.metadata as metadata
import json
import os
from pathlib import Path
import subprocess
import sys
import tarfile

import numpy as np
from scipy import ndimage as ndi
from scipy.spatial.distance import cdist
from PIL import Image, ImageDraw, ImageFont, features
from geometry_observer import FROZEN_BLURS_PX, optical_distances
from structural_correspondence import describe, correspondence

ROOT=Path(__file__).resolve().parents[2]
HERE=Path(__file__).resolve().parent
LABELS="abcdefghijklmnopqrstuvwxyz0123456789"
FAMILIES=("bmstw346d","ij","cl","ahp2","k01v","grxy9")
SIZES=(12,18,24,48)
STRUCT=("clean","blur085","shift1","erode","band_attenuate")
EPS=1e-10

def gitblob(data):
    return hashlib.sha1(b"blob "+str(len(data)).encode()+b"\0"+data).hexdigest()

def verify_pins():
    pins=json.loads((HERE/"native-diagnostic-pins.json").read_text())
    for path,sha in pins.items():
        if gitblob((ROOT/path).read_bytes())!=sha:
            raise ValueError("input blob mismatch: "+path)
    return pins

def connector_certificate():
    path=ROOT/"experiments/canonical-skeleton/results/native-diagnostic/native-diagnostic-20261214-01/connector-parity.json"
    data=path.read_bytes()
    if gitblob(data)!="2265badced7177ad3f482850a93657c69e0fcc94":
        raise ValueError("connector certificate hash")
    cert=json.loads(data)
    if (cert["status"]!="EXACT_CONNECTOR_REPLAY_HOSTED_PARITY_FAILED"
            or cert["numeric_values"]!=1134 or cert["unequal_numeric_values"]!=0
            or cert["maximum_absolute_error"]>cert["tolerance"]
            or cert["tolerance"]!=1e-8 or not cert["fit_identical_to_phase161_inputs"]
            or any(cert[k] for k in ("protected_outcomes_read","new_human_outcomes_read","fit_performed"))):
        raise ValueError("connector certificate invalid")
    for path,sha in cert["pins"].items():
        if gitblob((ROOT/path).read_bytes())!=sha:
            raise ValueError("connector input pin "+path)
    return cert

def shifted(a,y,x):
    return ndi.shift(a,(0,y,x),order=1,mode="constant",cval=0,prefilter=False)

def interventions(a):
    band=a.copy()
    n=a.shape[1]
    band[:,3*n//8:5*n//8,:]*=.5
    top=a.copy()
    top[:,:n//2,:]=ndi.minimum_filter(a,size=(1,3,3),mode="constant")[:,:n//2,:]
    return {
        "clean":a,"blur085":ndi.gaussian_filter(a,(0,.85,.85),mode="constant"),
        "blur18":ndi.gaussian_filter(a,(0,1.8,1.8),mode="constant"),
        "contrast05":a*.5,"subpixel":shifted(a,.5,.5),"shift1":shifted(a,0,1),
        "erode":ndi.minimum_filter(a,size=(1,3,3),mode="constant"),
        "dilate":ndi.maximum_filter(a,size=(1,3,3),mode="constant"),
        "upper_erode":top,"mirror":a[:,:,::-1],"rotate180":a[:,::-1,::-1],
        "band_attenuate":band,
    }

def pixel(q,t):
    return cdist(q.reshape(len(q),-1),t.reshape(len(t),-1),"euclidean")/np.sqrt(q.shape[1]*q.shape[2])

def optical(q,t):
    def embed(a):
        v=np.stack([ndi.gaussian_filter(a,(0,s,s)).reshape(len(a),-1) for s in FROZEN_BLURS_PX],axis=1)
        norm=np.linalg.norm(v,axis=2,keepdims=True)
        return (v/np.maximum(norm,1e-12)).reshape(len(a),-1)/np.sqrt(len(FROZEN_BLURS_PX))
    d=np.maximum(0,1-embed(q)@embed(t).T)
    d[~q.any(axis=(1,2))]=np.nan
    d[:,~t.any(axis=(1,2))]=np.nan
    return d

def displacement(q,t):
    return np.minimum.reduce([pixel(shifted(q,y,x),t) for y,x in ((0,0),(0,1),(0,-1),(1,0),(-1,0))])

def descriptors(a):
    out=[]
    for v in a:
        try: out.append(describe(np.pad(v,2)))
        except ValueError: out.append(None)
    return out

def structural(q,t,clean=False):
    a=descriptors(q)
    b=a if clean else descriptors(t)
    d=np.full((3,len(a),len(b)),np.nan)
    for i,x in enumerate(a):
        if x is None: continue
        for j,y in enumerate(b):
            if y is None: continue
            if clean and j<i:
                d[:,i,j]=d[:,j,i]
                continue
            spatial,amount=correspondence(x,y)
            local,_=correspondence(x,y,False)
            d[:,i,j]=spatial,local,amount
    return dict(zip(("struct_spatial","struct_local","struct_amount"),d))

def row_summary(d,labels=LABELS):
    rows=[]
    for i,l in enumerate(labels):
        row=d[i]
        if not np.isfinite(row[i]):
            rows.append({"id":l,"unavailable":"self"})
            continue
        eligible=[j for j in range(len(labels)) if j!=i and np.isfinite(row[j])]
        if len(eligible)!=len(labels)-1:
            rows.append({"id":l,"unavailable":"incomplete offered set","valid_rivals":len(eligible)})
            continue
        j=min(eligible,key=lambda j:(row[j],j))
        item={"id":l,"rival":labels[j],"self":float(row[i]),"wrong":float(row[j]),"margin":float(row[j]-row[i])}
        if l.isdigit():
            digits=[k for k in eligible if labels[k].isdigit()]
            if digits:
                k=min(digits,key=lambda k:(row[k],k))
                item.update(digit_rival=labels[k],digit_margin=float(row[k]-row[i]))
        rows.append(item)
    valid=sorted((r for r in rows if "margin" in r),key=lambda r:(r["margin"],r["id"]))
    return {"rows":rows,"complete_rows":len(valid),"nonpositive":sum(r["margin"]<=EPS for r in valid),
            "min":valid[0]["margin"] if valid else None,"median":float(np.median([r["margin"] for r in valid])) if valid else None,
            "worst5":[r["id"] for r in valid[:5]],
            "digit_min":min((r["digit_margin"] for r in valid if "digit_margin" in r),default=None)}

def family_auc(d):
    pairs=[(float(min(d[i,j]-d[i,i],d[j,i]-d[j,j])),any(LABELS[i] in f and LABELS[j] in f for f in FAMILIES))
           for i in range(len(LABELS)) for j in range(i+1,len(LABELS)) if np.isfinite([d[i,j],d[j,i],d[i,i],d[j,j]]).all()]
    a=[v for v,k in pairs if k];b=[v for v,k in pairs if not k]
    if not a or not b: return None
    return float(np.mean(np.array(a)[:,None]<np.array(b))+.5*np.mean(np.array(a)[:,None]==np.array(b)))

def disagreement(results):
    names=list(results)
    out={}
    for i,a in enumerate(names):
        for b in names[i+1:]:
            ar={r["id"]:r["rival"] for r in results[a]["rows"] if "rival" in r}
            br={r["id"]:r["rival"] for r in results[b]["rows"] if "rival" in r}
            common=ar.keys()&br.keys()
            out[a+"|"+b]={"compared":len(common),"same_rival":sum(ar[k]==br[k] for k in common),
                         "worst5_overlap":len(set(results[a]["worst5"])&set(results[b]["worst5"]))}
    return out

def sequence(a,flank,advance):
    n=a.shape[1]
    canvas=np.zeros((len(a),n,n+2*advance))
    for start,v in ((0,np.broadcast_to(flank,a.shape)),(advance,a),(2*advance,np.broadcast_to(flank,a.shape))):
        canvas[:,:,start:start+n]=np.maximum(canvas[:,:,start:start+n],v)
    center=advance+n//2
    left=center-advance//2
    return canvas,canvas[:,:,left:left+advance]

def parity(a,d):
    upper=d[np.triu_indices(len(a),1)]
    median=np.median(upper)
    if median<1e-9: raise ValueError("degenerate parity set")
    expected=optical_distances(dict(zip(LABELS,a)),labels=LABELS)
    actual=d/median
    np.fill_diagonal(actual,0)
    error=float(np.max(np.abs(expected-actual)))
    if error>5e-5: raise ValueError("optical parity "+str(error))
    return error

def font_set(family,n,expected):
    file=subprocess.check_output(["fc-match","-f","%{file}",family],text=True)
    if hashlib.sha256(Path(file).read_bytes()).hexdigest()!=expected["sha256"]:
        raise ValueError("font hash "+family)
    font=ImageFont.truetype(file,n)
    masks=[]; bounds=[]
    for ch in LABELS:
        im=Image.new("L",(n,n))
        draw=ImageDraw.Draw(im)
        xy=(n/2,round(.79*n))
        bbox=draw.textbbox(xy,ch,font=font,anchor="ms")
        draw.text(xy,ch,fill=255,font=font,anchor="ms")
        bounds.append({"id":ch,"bbox":list(bbox),"advance":font.getlength(ch)})
        masks.append(np.asarray(im,dtype=float)/255)
    return np.stack(masks),bounds

def measure(a,q,model_struct,clean,negative,matrices,key):
    vals={"pixel":pixel(q,a),"optical":optical(q,a),"shift_tolerant_pixel":displacement(q,a)}
    # Explicit absence, not a favorable empty-shape score.
    for d in vals.values():
        d[~q.any(axis=(1,2))]=np.nan
        d[:,~a.any(axis=(1,2))]=np.nan
    if model_struct: vals.update(structural(q,a,clean))
    results={}
    for name,d in vals.items():
        matrices[key+"__"+name]=d
        z=row_summary(d)
        if clean and negative: z["qualitative_family_auc"]=family_auc(d)
        results[name]=z
    return {"metrics":results,"disagreement":disagreement(results),
            "ink_mass":q.sum(axis=(1,2)).tolist(),
            "border_ink":(q[:,0,:].sum(axis=1)+q[:,-1,:].sum(axis=1)+q[:,1:-1,0].sum(axis=1)+q[:,1:-1,-1].sum(axis=1)).tolist()}

def main(out):
    pins=verify_pins()
    certificate=connector_certificate()
    out=Path(out);out.mkdir(parents=True,exist_ok=True)
    with tarfile.open(ROOT/"phase152/results.tar.xz") as tar:
        data=tar.extractfile("phase152/selected.json").read()
    if gitblob(data)!="866636109cbd80dab1290cccb1760726aa4d6ff9":
        raise ValueError("selected blob mismatch")
    selected=out/"selected.tmp";selected.write_bytes(data)
    temp=out/"geometry.tmp"
    subprocess.run(["node",str(HERE/"native_diagnostic_geometry.mjs"),str(selected),str(temp)],cwd=ROOT,check=True)
    geometry=json.loads(temp.read_text())
    selected.unlink();temp.unlink()
    negative=geometry.pop("rasters")
    geometry["connector_structural_parity"]=certificate
    geometry["hosted_elastic_eligible_for_inference"]=False
    fonts=json.loads((ROOT/"environment.json").read_text())["fonts"]
    sets=["phase152_rejected",*fonts]
    matrices={}
    compact={};full={}
    for name in sets:
        full[name]={};compact[name]={}
        for n in SIZES:
            if name=="phase152_rejected":
                a=np.asarray(negative[str(n)],float).reshape(len(LABELS),n,n)
                bounds=[{"id":l,"advance":14*n/24} for l in LABELS]
            else:
                a,bounds=font_set(name,n,fonts[name])
            conditions=interventions(a) if n==24 else {"clean":a}
            for cond,q in conditions.items():
                key=f"{name}__{n}__{cond}"
                result=measure(a,q,n==24 and cond in STRUCT,cond=="clean",name=="phase152_rejected",matrices,key)
                if cond=="clean":
                    result["optical_parity_max_error"]=parity(a,matrices[key+"__optical"])
                    result["bounds"]=bounds
                full[name][f"{n}/{cond}"]=result
                compact[name][f"{n}/{cond}"]={k:{x:v[x] for x in ("complete_rows","nonpositive","min","median","digit_min","worst5","qualitative_family_auc") if x in v} for k,v in result["metrics"].items()}
            if n==24:
                seq={}
                for flank in "am0":
                    for advance in (12,14,18):
                        strip,crop=sequence(a,a[LABELS.index(flank)],advance)
                        for region,x in (("strip",strip),("crop",crop)):
                            for model,f in (("pixel",pixel),("optical",optical)):
                                d=f(x,x)
                                key=f"{name}__sequence__{flank}__{advance}__{region}__{model}"
                                matrices[key]=d
                                z=row_summary(d)
                                seq[key]={"min":z["min"],"median":z["median"],"digit_min":z["digit_min"],"complete_rows":z["complete_rows"],"worst5":z["worst5"],"nonpositive":z["nonpositive"]}
                full[name]["sequence"]=seq
        print("Completed "+name,flush=True)
    result={"status":"NONQUALIFYING_NATIVE_CONTROL_DIAGNOSTIC",
            "source_commit":os.environ.get("GITHUB_SHA"),"pins":pins,"labels":LABELS,
            "new_human_outcomes_read":False,"protected_outcomes_read":False,"fit_performed":False,
            "geometry_generated":False,"formal_synthesis_authorized":False,"independent_qualified":False,
            "versions":{"python":sys.version,"node":subprocess.check_output(["node","--version"],text=True).strip(),
                        "freetype":features.version_module("freetype2"),**{k:metadata.version(k) for k in ("numpy","scipy","pillow")}},
            "geometry_parity":geometry,"compact":compact}
    (out/"summary.json").write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")
    (out/"details.json").write_text(json.dumps(full,separators=(",",":"),allow_nan=False)+"\n")
    np.savez_compressed(out/"matrices.npz",**matrices)

if __name__=="__main__": main(sys.argv[1])
