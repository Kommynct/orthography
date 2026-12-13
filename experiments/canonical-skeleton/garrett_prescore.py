"""Outcome-blind Garrett split, mapping and noise-competition probability basis."""
import csv
import hashlib
import io
import json
import re
import sys
import tempfile
from pathlib import Path

import numpy as np
from scipy.special import ndtri
from scipy.stats import qmc
from garrett_design import manifest,project
from numeral_conjunction_schema import acquire,require
from numeral_conjunction_linkage import digest

ROOT=Path(__file__).parent
PRIOR=ROOT/"results/garrett-design/garrett-design-20261212-02"
BLOB="f73f97ad3ed904522c2cac4d3519d1265cb2066e"
DESIGN_SHA="b8ba4fdfae56e69d1a6da21ee9b9531fcd2f15a6a91c8a010a3e8987c907e451"
GEOM_SHA="53a5bfa43211697139196a79598963a23cb64f1ec7a618e5d1428fd57568616c"
MODEL_SHA="876815992bb841ebd5f64694baa05e8cd16d6f1fc67f41a3e012502849214505"
FAMILIES=("arabic","dots","chinese","thai")
GRID=np.r_[0.,np.geomspace(1e-6,10.,113)]
SEED=20261213
POINTS=2**15
ALPHA=.5
# Source label only (never participant IDs). No inferred mappings from numeric codes.
ALIAS={
 "arabic":"arabic","arabicnumerals":"arabic","arabicnumbers":"arabic",
 "english":"arabic","englishnumerals":"arabic","englishnumbers":"arabic","eng":"arabic","en":"arabic",
 "western":"arabic","westernnumerals":"arabic","arabicnumeral":"arabic","arabicnumber":"arabic","ara":"arabic",
 "chinese":"chinese","chinesenumerals":"chinese","chinesenumbers":"chinese","chinesenumeral":"chinese","chinesenumber":"chinese","chi":"chinese","chn":"chinese","cn":"chinese",
 "mandarin":"chinese","thai":"thai","thainumerals":"thai","thainumbers":"thai","thainumeral":"thai","thainumber":"thai","tha":"thai","thi":"thai",
 "dot":"dots","dots":"dots","dotpatterns":"dots","dotnumerals":"dots","dotnumbers":"dots","dotpattern":"dots",
 "number":"arabic","numeral":"arabic","numbers":"arabic","numerals":"arabic",
}
SAFE_LABEL=re.compile(r"[A-Za-z][A-Za-z0-9 _()-]{0,40}\Z")
# Pure source semantics: exact design columns fixed by preceding run.
C={"file":0,"reader":1,"row":2,"cohort":3,"family":4,"session":5,"block":6,"trial":7,
   "target":8,"contrast":9,"level":10,"duration":11,"mask":12,"max_response":13,
   "noise_mu":23,"noise_sigma":24}

def load_prior():
    raw=(PRIOR/"source.json").read_bytes()
    require(hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()==BLOB,"source blob")
    j=json.loads(raw)
    require(j["status"]=="GARRETT_DESIGN_AND_GEOMETRY_ONLY" and not j["human_outcome_values_read"] and not j["protected_outcomes_read"] and
            not j["source_errors"] and j["reader_groups"]==88 and len(j["files"])==88 and
            j["programs"]["7zgtb"]["family_order"]==list(FAMILIES) and j["dot_array_exact_mask_matches"]==[0,8,0,0],
            "prior design")
    require(digest((ROOT/"geometry_observer.py").read_bytes())==MODEL_SHA,"observer pin")
    arrays=[]
    for name,sha in (("design.npz",DESIGN_SHA),("geometry-prescore.npz",GEOM_SHA)):
        raw=(PRIOR/name).read_bytes()
        require(digest(raw)==sha,"NPZ hash")
        with np.load(io.BytesIO(raw),allow_pickle=False) as archive:
            arrays.append({k:archive[k] for k in archive.files})
    x=arrays[0]["design"]; op=arrays[1]["optical"]; d2=arrays[1]["squared_pixel"]
    require(x.shape==(114804,25) and op.shape==d2.shape==(5,9,9) and np.isfinite(x).all() and np.isfinite(op).all() and np.isfinite(d2).all(),"archive shape")
    require(np.count_nonzero(x[:,C["block"]]!=0)==102924,"nonpractice count")
    return j,x,op,d2

def label_info(raw,header):
    rows=csv.reader(io.StringIO(raw.decode("utf-8-sig"),newline=""),strict=True)
    require(next(rows)==header,"header order")
    family_i=header.index("LanuageNumber"); label_i=header.index("LanuageTested")
    result={}
    for row in rows:
        require(len(row)==26,"row width")
        code=int(row[family_i])
        name=row[label_i].strip()
        require(SAFE_LABEL.fullmatch(name) is not None,"nonstandard family label")
        name=re.sub(r"[\s_-]+","",name.lower())
        result.setdefault(code,set()).add(name)
    return {k:sorted(v) for k,v in sorted(result.items())}

def mapping_from_labels(label_sets):
    result={}
    for code,ls in label_sets.items():
        mapped={ALIAS.get(v,"unknown") for v in ls}
        require(len(mapped)==1 and "unknown" not in mapped,"family label unresolved")
        result[int(code)]=mapped.pop()
    require(set(result)=={0,1,2,3} and set(result.values())==set(FAMILIES),"family mapping not bijective")
    return result

FAILED=ROOT/"results/garrett-prescore/garrett-prescore-20261213-01/source.json"
FAILED_BLOB="d24472122eba97b8613faf2efd2e4d97c6462c8c"

def select_mapping_files(x):
    # Select deterministically by observed cohort and numeric family, never label order.
    file=x[:,C["file"]]
    cohort=x[:,C["cohort"]]
    family=x[:,C["family"]]
    require(set(cohort)=={1,2} and set(family)=={0,1,2,3},"mapping strata")
    strata={}
    for c in (1,2):
        for k in (0,1,2,3):
            m=(cohort==c)&(family==k)
            if np.any(m):
                strata[(c,k)]=int(np.min(file[m]))
    return strata

def linkage(j,x):
    # Prior design grouped by the actual (native cohort, ParticipantID) key,
    # not file index. Do not expose raw IDs or assert cross-cohort identity.
    groups={}
    for idx,f in enumerate(j["files"]):
        rows=x[x[:,C["file"]]==idx]
        require(len(rows)==f["rows"] and len(rows)>0,"file linkage")
        keys=np.unique(rows[:,[C["reader"],C["cohort"]]],axis=0)
        require(len(keys)==1 and keys[0,0]==f["reader_group"],"file linkage")
        g,c=map(int,keys[0])
        require(g not in groups or groups[g]["cohort"]==c,"file linkage")
        rec=groups.setdefault(g,{"cohort":c,"files":[],"family_codes":set()})
        rec["files"].append(idx)
        rec["family_codes"].update(map(int,rows[:,C["family"]]))
    require(set(x[:,C["file"]])==set(range(len(j["files"]))) and
            len(groups)==j["reader_groups"],"file linkage")
    return {"key":"NativeLangNumber + ParticipantID (prior source projection)",
            "reader_groups":len(groups),
            "groups_with_multiple_files":sum(len(v["files"])>1 for v in groups.values()),
            "groups_with_multiple_families":sum(len(v["family_codes"])>1 for v in groups.values()),
            "groups_per_cohort":{str(c):sum(v["cohort"]==c for v in groups.values()) for c in (1,2)},
            "interpretation":"Distinct source keys within cohorts; cross-cohort aliases or unreported repeated readers cannot be ruled out."}

def prior_dot_samples(j,x,strata):
    raw=FAILED.read_bytes()
    require(hashlib.sha1(b"blob "+str(len(raw)).encode()+bytes(1)+raw).hexdigest()==FAILED_BLOB,"failed mapping blob")
    previous=json.loads(raw)
    require(previous["status"]=="GARRETT_PRESCORE_PARTIAL" and
            not previous["human_outcome_values_read"] and not previous["protected_outcomes_read"] and
            previous["prior_design_blob"]==BLOB and
            previous["source_label_sets"]=={"3":["dot"]},"prior dot mapping")
    selected={v for (c,k),v in strata.items() if k==3}
    samples=previous["mapping_samples"]
    require({s["file_index"] for s in samples}==selected,"prior dot mapping")
    for s in samples:
        i=s["file_index"]
        require(s["id"]==j["files"][i]["id"] and s["design_parity"] is True and
                s["labels"]=={"3":["dot"]} and
                set(x[x[:,C["file"]]==i,C["family"]])=={3},"prior dot mapping")
    return [{**s,"labels":{3:["dot"]},"reused_from":FAILED_BLOB} for s in samples]

def mapping_check(j,x,root,header):
    strata=select_mapping_files(x)
    report=prior_dot_samples(j,x,strata)
    combined={3:{"dot"}}
    selected=sorted(set(strata.values())-{s["file_index"] for s in report})
    for idx in selected:
        f=j["files"][idx]; ident=f["id"]
        raw=acquire(f"https://osf.io/download/{ident}/",root/ident,f["size"],sha256=f["sha256"])
        a,_,_,_,_=project(raw,header)
        expected=x[x[:,C["file"]]==idx,2:]
        require(np.array_equal(a,expected),"sample design parity")
        info=label_info(raw,header)
        require(set(info)==set(expected[:,C["family"]-2]),"sample family coverage")
        for k,v in info.items():combined.setdefault(k,set()).update(v)
        report.append({"file_index":idx,"id":ident,"labels":info,"design_parity":True})
    return report,{k:sorted(v) for k,v in sorted(combined.items())}


COMPLETE_MAPPING=ROOT/"results/garrett-prescore/garrett-prescore-20261213-03/source.json"
COMPLETE_MAPPING_BLOB="df2d1c88d3d4ca55e3c8b72f33b343155114d2aa"

def archived_mapping(j,x):
    """Reuse the exact eight successful design-only samples; no repeat downloads."""
    raw=COMPLETE_MAPPING.read_bytes()
    require(hashlib.sha1(b"blob "+str(len(raw)).encode()+bytes(1)+raw).hexdigest()==COMPLETE_MAPPING_BLOB,"mapping archive blob")
    old=json.loads(raw)
    require(old["status"]=="GARRETT_PRESCORE_PARTIAL" and
            old["errors"]==[{"exception":"ValueError","check":"family label unresolved"}] and
            not old["human_outcome_values_read"] and not old["protected_outcomes_read"] and
            old["prior_design_blob"]==BLOB,"mapping archive status")
    strata=select_mapping_files(x)
    require(old["mapping_strata"]==[{"cohort":c,"code":k,"file_index":i} for (c,k),i in sorted(strata.items())] and
            old["reader_linkage"]==linkage(j,x),"mapping archive strata")
    dots=prior_dot_samples(j,x,strata)
    samples=old["mapping_samples"]
    require(len(samples)==len(set(strata.values())) and
            {s["file_index"] for s in samples}==set(strata.values()),"mapping archive coverage")
    require(all(s in samples for s in [{**s,"labels":{str(k):v for k,v in s["labels"].items()}} for s in dots]),"prior dot mapping")
    combined={}
    for s in samples:
        i=s["file_index"]
        require(s["id"]==j["files"][i]["id"] and s["design_parity"] is True,"mapping archive parity")
        require(set(map(int,s["labels"]))==set(x[x[:,C["file"]]==i,C["family"]]),"sample family coverage")
        for k,v in s["labels"].items():
            combined.setdefault(int(k),set()).update(v)
    labels={k:sorted(v) for k,v in sorted(combined.items())}
    require({str(k):v for k,v in labels.items()}==old["source_label_sets"],"mapping archive labels")
    return [{**s,"verified_mapping_archive":COMPLETE_MAPPING_BLOB} for s in samples],labels


def split(x,mapping):
    n=len(x)
    reader=x[:,C["reader"]].astype(int); cohort=x[:,C["cohort"]].astype(int); code=x[:,C["family"]].astype(int)
    target=x[:,C["target"]].astype(int)-1
    family=np.array([FAMILIES.index(mapping[int(k)]) for k in code],dtype=np.int8)
    require(np.array_equal(x[:,C["target"]],target+1) and np.all((target>=0)&(target<9)),"target identity")
    require(set(cohort)=={1,2},"cohorts")
    held=[]
    for c in (1,2):
        groups=np.unique(reader[cohort==c]).tolist()
        require(len(groups)>=12 and not any(np.any(cohort[reader==g]!=c) for g in groups),"reader cohort")
        ordered=sorted(groups,key=lambda g:hashlib.sha256(f"garrett-v1|{c}|{g}".encode()).digest())
        held.extend(ordered[:len(ordered)//3])
    h=np.isin(reader,held)
    nonpractice=x[:,C["block"]]>0
    s=np.zeros(n,dtype=np.uint8)
    # 1 train: Arabic/Chinese, development readers only.
    s[nonpractice&~h&np.isin(family,[0,2])]=1
    # 2 secondary: familiar-family transfer to held readers (not used in calibration).
    s[nonpractice&h&np.isin(family,[0,2])]=2
    # 3 primary: Thai family AND reader held out.
    s[nonpractice&h&(family==3)]=3
    # 4 secondary: Thai family transfer to development readers; never fit.
    s[nonpractice&~h&(family==3)]=4
    familiar=((family==0)|((family==2)&(cohort==2))).astype(np.uint8)
    active=s>0
    sig=x[:,C["noise_sigma"]]
    contrast=x[:,C["contrast"]]
    require(np.all(sig[active]>0) and np.all(contrast[active]>=0),"invalid contrast/noise")
    snr=np.divide(contrast,sig,out=np.zeros(n,dtype=float),where=sig>0)
    require(np.isfinite(snr[active]).all(),"finite SNR")
    require(set(reader[s==1]).isdisjoint(reader[s==3]) and set(family[s==1]).isdisjoint(family[s==3]),"crossed split")
    require(all(np.any(s==k) for k in (1,2,3,4)),"nonempty split")
    counts=[]
    for k in range(1,5):
        m=s==k
        counts.append({"split":k,"trials":int(m.sum()),"readers":len(np.unique(reader[m])),
                       "families":[FAMILIES[i] for i in sorted(set(family[m]))],
                       "cohort_counts":{str(c):int((m&(cohort==c)).sum()) for c in (1,2)},
                       "snr_range":[float(snr[m].min()),float(snr[m].max())],
                       "contrast_range":[float(contrast[m].min()),float(contrast[m].max())],
                       "noise_sigma_range":[float(sig[m].min()),float(sig[m].max())],
                       "display_durations":np.unique(x[m,C["duration"]]).tolist(),
                       "target_counts":np.bincount(target[m],minlength=9).tolist()})
    return {"split":s,"family":family,"target":target.astype(np.int8),"familiar":familiar,"snr":snr},sorted(held),counts

def gram(d):
    require(d.shape==(9,9) and np.isfinite(d).all() and np.all(d>=0) and np.allclose(d,d.T) and np.allclose(np.diag(d),0),"distance matrix")
    h=np.eye(9)-np.ones((9,9))/9
    g=-.5*h@d@h
    v,u=np.linalg.eigh(g)
    require(v.min()>=-1e-8*max(v.max(),1.),"non-Euclidean squared distances")
    return g,(u*np.sqrt(np.maximum(v,0)))@u.T

def competition(d,normal,grid=GRID):
    """Uncalibrated response basis P(choice|target,h), h=effective contrast/(2 noise).
    Equal mean offsets; only off-diagonal score covariance differs across ablation.
    """
    g,L=gram(d)
    noise=[normal@L,normal*np.sqrt(np.maximum(np.diag(g),0))]
    result=np.empty((2,len(grid),9,9),dtype=np.float64)
    for model,z in enumerate(noise):
        for gi,h in enumerate(grid):
            for t in range(9):
                winners=np.argmax(z-h*d[t],axis=1)
                counts=np.bincount(winners,minlength=9)
                result[model,gi,t]=(counts+ALPHA)/(len(z)+9*ALPHA)
    return result

def main(dest):
    dest=Path(dest)
    report={"status":"GARRETT_PRESCORE_PARTIAL","human_outcome_values_read":False,
            "protected_outcomes_read":False,"independent_qualified":False,
            "prior_design_blob":BLOB,"errors":[]}
    try:
        j,x,op,d2=load_prior()
        report["dot_disposition"]={"primary_excluded":True,"mismatch_identity":1,
            "main_foreground":j["geometry"]["fbrkm"]["cells"][1][0]["foreground_pixels"],
            "separate_foreground":j["geometry"]["qbemf"]["cells"][0][0]["foreground_pixels"],
            "exact_matches":8,"reason":"author arrays differ; no outcome-based geometry selection"}
        report["reader_linkage"]=linkage(j,x)
        report["mapping_strata"]=[{"cohort":c,"code":k,"file_index":i} for (c,k),i in sorted(select_mapping_files(x).items())]
        samples,labels=archived_mapping(j,x)
        report["mapping_samples"]=samples
        report["source_label_sets"]=labels
        mapping=mapping_from_labels(labels)
        report["family_mapping"]=mapping
        arrays,held,counts=split(x,mapping)
        report["held_reader_groups"]=held
        report["splits"]=counts
        report["ignored_practice_or_dots"]=int((arrays["split"]==0).sum())
        # Frozen low-discrepancy normal draws, same points across both models and all families.
        u=qmc.Sobol(d=9,scramble=True,seed=SEED).random_base2(m=15)
        normal=ndtri(np.clip(u,1e-12,1.-1e-12))
        require(normal.shape==(POINTS,9) and np.isfinite(normal).all(),"normal basis")
        tables=np.stack([competition(d2[i],normal) for i in (0,2,3)])
        require(np.isfinite(tables).all() and np.all(tables>0) and np.allclose(tables.sum(axis=-1),1),"choice basis")
        dest.mkdir(parents=True,exist_ok=True)
        out=dest/"prescore.npz"
        np.savez_compressed(out,**arrays,optical=op[[0,2,3]],squared_pixel=d2[[0,2,3]],grid=GRID,
                            competition=tables,geometry_rows=np.array([0,2,3],dtype=np.int8))
        report["prescore"]={"sha256":digest(out.read_bytes()),"table_shape":list(tables.shape),
                            "model_order":["correlated_gaussian","diagonal_gaussian"],
                            "family_order":["arabic","chinese","thai"],"grid_count":len(GRID),
                            "points":POINTS,"seed":SEED,"pseudocount":ALPHA,
                            "design_sha256":DESIGN_SHA,"geometry_sha256":GEOM_SHA,
                            "split_hash":digest(arrays["split"].tobytes())}
        report["status"]="GARRETT_FROZEN_PRESCORE_ONLY"
    except Exception as e:
        report["errors"].append({"exception":type(e).__name__,"check":str(e) if isinstance(e,ValueError) and str(e) in {"mapping archive blob","mapping archive status","mapping archive strata","mapping archive coverage","mapping archive parity","mapping archive labels","mapping strata","file linkage","failed mapping blob","prior dot mapping","sample family coverage","family label unresolved","family mapping not bijective","nonstandard family label","invalid contrast/noise","sample design parity","crossed split","non-Euclidean squared distances","source blob","prior design","archive shape","NPZ hash","observer pin","nonempty split","reader cohort"} else None})
    (dest/"source.json").write_text(json.dumps(report,indent=2,allow_nan=False)+"\n")

if __name__=="__main__":main(sys.argv[1])
