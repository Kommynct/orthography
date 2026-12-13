"""Exact source geometry and outcome-blind Garrett trial-design projection."""
import csv
import hashlib
import io
import json
import math
import re
import sys
import tempfile
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
from scipy.io import loadmat
from geometry_observer import optical_distances
from numeral_conjunction_schema import acquire, require
from numeral_conjunction_linkage import HEADER_SHA, digest
from peto_source_schema import error

ROOT=Path(__file__).parent
SCHEMA=ROOT/"results/numeral-conjunction-schema/numeral-conjunction-schema-20261212-02/source.json"
LINK=ROOT/"results/numeral-conjunction-linkage/numeral-conjunction-linkage-20261212-01/source.json"
SCHEMA_SHA="7a9fbceb932812772c79162e9abf2d4dd0460170b563aac020e23475b8bbf2a4"
LINK_SHA="97f20bf7c7dd77aca82a1952137c7d8fa772258db84ddae7fc3da977f00b3752"
DATA_FOLDER="8a75667a7d7fe785d9ea41f883e06148d37e240bf77ec8c3eae22e1b34c683b9"
GEOMETRY_IDS={"fbrkm","qbemf"}
PROGRAM_IDS={"7zgtb","3y27s","rcjyp"}
FIELDS=("NativeLangNumber","LanuageNumber","SessionNumber","Block","TrialNum","ConditionNumber",
        "SignalContrast","SignalContrastNumber","StimDisplayTime","MaskTime","MaxResponseTime",
        "WheelOrder","NoiseMuSigma","ParticipantID","LanuageTested","NativeLanuage")
DENIED={"Response","Accuracy","RT","MovementOnsetTime","TimeInMotion","MousePositionXY","MouseAngle","Date","ResponseDevice","SessionTested"}
NUMERIC_FIELDS=FIELDS[:11]
LABELS=("arabic","chinese","thai","dots","english","mandarin","western","numeric","numbers","dot","dotnumerals","arabicnumerals","chinesenumerals","thainumerals","australian","taiwanese")
GEOM_LABELS={"arabic":"arabic","english":"arabic","western":"arabic","numeric":"arabic","numbers":"arabic",
             "chinese":"chinese","mandarin":"chinese","thai":"thai","dot":"dots","dots":"dots",
             "dotnumerals":"dots","arabicnumerals":"arabic","chinesenumerals":"chinese","thainumerals":"thai"}
NUM=r"[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?"

def manifest():
    a,b=SCHEMA.read_bytes(),LINK.read_bytes()
    require(digest(a)==SCHEMA_SHA and digest(b)==LINK_SHA,"prior SHA256")
    s,j=json.loads(a),json.loads(b)
    require(s["status"]=="NUMERAL_CONJUNCTION_SCHEMA_ONLY" and j["status"]=="NUMERAL_CONJUNCTION_LINKAGE_ONLY" and
            not any(x["human_outcome_values_read"] or x["protected_outcomes_read"] for x in (s,j)),"prior status")
    files=s["inventory"]["files"]
    data=sorted([f for f in files if f["folder_sha256"]==DATA_FOLDER],key=lambda f:f["public_file_id"])
    require(len(data)==88 and sum(f["size"] for f in data)==108002017 and all(f["extension"]==".csv" for f in data),"exact design membership")
    others=[f for f in files if f["public_file_id"] in GEOMETRY_IDS|PROGRAM_IDS]
    require(len(others)==5 and len({f["public_file_id"] for f in data+others})==93,"source ID membership")
    require(all(0<f["size"]<=2500000 and re.fullmatch(r"[a-f0-9]{64}",f["sha256"] or "") for f in data+others),"file bounds")
    header=next(x["fields"] for x in j["garrett"] if x["public_file_id"]=="ah48u")
    require(len(header)==26 and set(header)==set(FIELDS)|DENIED and not set(FIELDS)&DENIED,"header scope")
    return data,others,header

def number(v,integer=False):
    v=v.strip()
    require(len(v)<=40 and re.fullmatch(NUM,v) is not None,"numeric design field")
    n=float(v)
    require(math.isfinite(n) and abs(n)<=1e9,"numeric design bound")
    if integer:
        require(n==int(n),"integer design field")
        return int(n)
    return n

def vector(v,count):
    v=v.strip()
    if len(v)>256 or not re.fullmatch(r"[\d\s.,;\[\]{}()+eE\-]+",v):return None
    vals=re.findall(NUM,v)
    if len(vals)!=count:return None
    x=[float(a) for a in vals]
    return x if all(math.isfinite(a) and abs(a)<=1e9 for a in x) else None

def label(v):
    v=re.sub(r"[\s_-]+","",v.strip().lower())
    return v if v in LABELS else "unknown"

def project(raw,header):
    """CSV tokenizer splits fields; only explicit design columns are decoded numerically."""
    require(len(raw)<=2500000,"CSV bytes")
    end=re.search(rb"\r\n|\r|\n",raw[:65537])
    require(end is not None and digest(raw[:end.start()])==HEADER_SHA,"exact header")
    reader=csv.reader(io.StringIO(raw.decode("utf-8-sig"),newline=""),strict=True)
    require(next(reader)==header,"header order")
    ix={name:header.index(name) for name in FIELDS}
    rows=[]; readers=set(); languages=Counter(); cohorts=Counter(); wheel_bad=0; noise_bad=0
    for row_no,row in enumerate(reader,1):
        require(len(row)==26 and row_no<=1500,"CSV row width/bound")
        # Do not index any DENIED column, including selected response/correctness/RT.
        x=[number(row[ix[n]],integer=i<6 or i==7) for i,n in enumerate(NUMERIC_FIELDS)]
        native,family,session,block,trial,target,contrast,level,display,mask,response_time=x
        require(native>=0 and family>=0 and session>=0 and block>=0 and trial>=0 and 1<=target<=9,"design range")
        require(contrast>=0 and level>=0 and display>=0 and mask>=0 and response_time>=0,"exposure range")
        person=row[ix["ParticipantID"]].strip()
        require(0<len(person)<=128,"reader key")
        readers.add((int(native),person))
        lang=label(row[ix["LanuageTested"]]); cohort=label(row[ix["NativeLanuage"]])
        languages[(int(family),lang)]+=1; cohorts[(int(native),cohort)]+=1
        w=vector(row[ix["WheelOrder"]],9)
        if w is None or sorted(w)!=list(range(1,10)):
            w=[0]*9;wheel_bad+=1
        noise=vector(row[ix["NoiseMuSigma"]],2)
        if noise is None or noise[1]<0:
            noise=[math.nan,math.nan];noise_bad+=1
        rows.append([row_no,*x,*w,*noise])
    require(len(readers)==1 and 0<len(rows)<=1500,"reader file linkage")
    a=np.asarray(rows,dtype=np.float64)
    # Author excludes all rows up through practice boundary; retain rows and explicit flags.
    b=a[:,4]
    nonpractice=np.flatnonzero(b!=0)
    practice=np.flatnonzero(b==0)
    contiguous=not len(practice) or not len(nonpractice) or int(practice.max())<int(nonpractice.min())
    require(contiguous,"practice boundary not contiguous")
    require(len({(int(r[3]),int(r[4]),int(r[5])) for r in a})==len(a),"duplicate session/block/trial")
    return a,next(iter(readers)),languages,cohorts,{"rows":len(a),"practice":int(len(practice)),
           "wheel_unresolved":wheel_bad,"noise_unresolved":noise_bad,"participant_outcomes_interpreted":0}

def original(raw,expected):
    mat=loadmat(io.BytesIO(raw),variable_names=["imgarray"],struct_as_record=True,squeeze_me=False)
    require(set(k for k in mat if not k.startswith("__"))=={"imgarray"},"geometry variable")
    cells=mat["imgarray"]
    require(cells.dtype==object and cells.shape==expected,"geometry cell layout")
    masks=[];meta=[]
    for row in cells:
        current=[]; info=[]
        for image in row:
            a=np.asarray(image,dtype=np.float64)
            require(a.shape==(221,221) and np.isfinite(a).all(),"geometry shape/finiteness")
            levels,counts=np.unique(a,return_counts=True)
            require(len(levels)==2,"exact binary source geometry")
            border=np.concatenate((a[0,:],a[-1,:],a[1:-1,0],a[1:-1,-1]))
            background=float(levels[np.argmax([np.sum(border==v) for v in levels])])
            require(np.mean(border==background)>=.90,"geometry background")
            m=np.asarray(a!=background,dtype=np.float32)
            require(0<m.sum()<m.size,"foreground")
            y,x=np.where(m>0)
            info.append({"original_float64_sha256":digest(np.asarray(a,dtype="<f8").tobytes(order="C")),
                         "foreground_sha256":digest(np.asarray(m,dtype=np.uint8).tobytes(order="C")),
                         "shape":[221,221],"levels":levels.tolist(),"background":background,
                         "foreground_pixels":int(m.sum()),"bbox_xyxy":[int(x.min()),int(y.min()),int(x.max())+1,int(y.max())+1]})
            current.append(m)
        masks.append(current);meta.append(info)
    return np.asarray(masks),meta

def prescore(masks):
    require(masks.shape==(9,221,221),"nine registered images")
    d=optical_distances({str(i+1):m for i,m in enumerate(masks)},labels=[str(i+1) for i in range(9)])
    a=masks.reshape(9,-1).astype(np.float64)
    squared=np.sum((a[:,None,:]-a[None,:,:])**2,axis=2)
    return d,squared

def program(raw,ident):
    text=raw.decode("utf-8-sig")
    if ident=="7zgtb":
        m=re.search(r"(?m)^\s*fn\s*=\s*\{([^}]+)\}",text)
        require(m is not None,"author family literal")
        vals=re.findall(r"'([^']+)'",m[1])
        require(len(vals)==4,"four family labels")
        result=[GEOM_LABELS.get(re.sub(r"[\s_-]+","",v.lower()),"unknown") for v in vals]
        return {"family_order":result,"recognized_family_count":sum(v!="unknown" for v in result),
                "line":text[:m.start()].count("\n")+1}
    m=re.search(r"PracRowEnd\s*=\s*find\(\s*Data\.raw\(:,4\)==0\s*,\s*1\s*,\s*'(first|last)'\s*\)",text)
    return {"practice_boundary":m[1] if m else "unresolved","line":text[:m.start()].count("\n")+1 if m else None}

def one(f,root,header):
    ident=f["public_file_id"]
    try:
        raw=acquire(f"https://osf.io/download/{ident}/",root/ident,f["size"],sha256=f["sha256"])
        if f["extension"]==".csv":return (f,project(raw,header)),None
        if f["extension"]==".mat":return (f,original(raw,(4,9) if ident=="fbrkm" else (1,9))),None
        return (f,program(raw,ident)),None
    except Exception as exc:
        r=error(ident,exc)
        # Only fixed diagnostic labels generated locally, not raw row contents.
        if isinstance(exc,ValueError) and str(exc) in {"numeric design field","numeric design bound","integer design field","design range","exposure range","reader key","CSV row width/bound","reader file linkage","practice boundary not contiguous","duplicate session/block/trial","exact header","header order","geometry shape/finiteness","exact binary source geometry","geometry background","geometry cell layout","author family literal","four family labels"}:r["check"]=str(exc)
        return None,r

def inspect(dest):
    dest=Path(dest)
    report={"status":"GARRETT_DESIGN_PARTIAL","human_outcome_values_read":False,"protected_outcomes_read":False,
            "independent_qualified":False,"source_errors":[],"geometry":{},"files":[],"programs":{}}
    try:
        data,others,header=manifest()
        geom={}; design=[]; groups={}; langs=Counter(); natives=Counter()
        with tempfile.TemporaryDirectory() as t,ThreadPoolExecutor(max_workers=6) as pool:
            root=Path(t)
            # Download only the frozen public source files; response bytes not exported or interpreted.
            for val,err in pool.map(lambda f:one(f,root,header),others+data):
                if err:
                    report["source_errors"].append(err);continue
                f,answer=val
                ident=f["public_file_id"]
                if f["extension"]==".mat":
                    masks,meta=answer;geom[ident]=masks;report["geometry"][ident]={"source_sha256":f["sha256"],"cells":meta}
                elif f["extension"]==".m":report["programs"][ident]=answer
                else:
                    a,reader,languages,cohorts,summary=answer
                    if reader not in groups:groups[reader]=len(groups)
                    g=groups[reader];index=len(report["files"])
                    report["files"].append({"id":ident,"sha256":f["sha256"],"size":f["size"],"reader_group":g,**summary})
                    langs.update(languages);natives.update(cohorts)
                    design.append(np.column_stack((np.full(len(a),index),np.full(len(a),g),a)))
        report["reader_groups"]=len(groups)
        report["family_labels"]=[{"number":n,"label":l,"rows":v} for (n,l),v in sorted(langs.items())]
        report["cohort_labels"]=[{"number":n,"label":l,"rows":v} for (n,l),v in sorted(natives.items())]
        if design:
            all_rows=np.concatenate(design)
            report["design_columns"]=["file_index","reader_group","source_row",*NUMERIC_FIELDS,*[f"wheel_{i}" for i in range(1,10)],"noise_mu","noise_sigma"]
            report["design_rows"]=len(all_rows)
            report["nonpractice_rows"]=int(np.count_nonzero(all_rows[:,6]!=0))
            report["wheel_unresolved"]=sum(f["wheel_unresolved"] for f in report["files"])
            report["noise_unresolved"]=sum(f["noise_unresolved"] for f in report["files"])
            out=dest/"design.npz";np.savez_compressed(out,design=all_rows)
            report["design_archive"]={"sha256":digest(out.read_bytes()),"shape":list(all_rows.shape)}
        if len(geom)==2:
            main,dot=geom["fbrkm"],geom["qbemf"]
            report["dot_array_exact_mask_matches"]=[int(sum(np.array_equal(main[i,j],dot[0,j]) for j in range(9))) for i in range(4)]
            mats=np.concatenate([main,dot])
            op=[];l2=[]
            for m in mats:
                a,b=prescore(m);op.append(a);l2.append(b)
            out=dest/"geometry-prescore.npz"
            np.savez_compressed(out,optical=np.asarray(op),squared_pixel=np.asarray(l2))
            report["geometry_prescore"]={"sha256":digest(out.read_bytes()),"shape":[5,9,9],
                                         "family_order":"four main array rows then separate dot array",
                                         "optical_observer_sha256":digest((ROOT/"geometry_observer.py").read_bytes())}
        if len(report["files"])==88 and len(geom)==2 and len(report["programs"])==3 and not report["source_errors"]:
            report["status"]="GARRETT_DESIGN_AND_GEOMETRY_ONLY"
    except Exception as exc:report["exception"]=type(exc).__name__
    (dest/"source.json").write_text(json.dumps(report,indent=2,allow_nan=False)+"\n")

if __name__=="__main__":
    inspect(sys.argv[1])
