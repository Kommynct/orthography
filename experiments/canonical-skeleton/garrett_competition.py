"""Frozen Garrett conditional response competition: development fit and sealed held prediction."""
import csv
import hashlib
import io
import json
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
from scipy.optimize import minimize
from scipy.special import logsumexp

from garrett_design import manifest, project, number
from garrett_prescore import ROOT, C, FAMILIES, GRID, SEED, load_prior, split, label_info, mapping_from_labels
from numeral_conjunction_schema import acquire, require
from numeral_conjunction_linkage import digest

PRESCORE=ROOT/"results/garrett-prescore/garrett-prescore-20261213-04"
PRESCORE_BLOB="a956c07a3c8cefd2a90d48ec45a845a1c9c44c07"
PRESCORE_REPORT_SHA="c50d63aca0e362686606c7897bff2c91c3fc814acc0085dcead8770fb95cb992"
PRESCORE_SHA="e1cf902688959be55ee7ec205a47e72d41b937ad80435e31040a7c7b9ef12c4e"
SPLIT_SHA="c86e05c40010c6fffd8e927a343e124fdb1e94d15a204887f6a79ea3d3fe36d0"
MODELS=("contrast_uniform","registered_optical","pixel_squared","diagonal_gaussian","correlated_gaussian")
BOUNDS=((-10.,5.),(-2.,2.),(0.,.30))
STARTS=tuple((a,b,l) for a in (-9.,-5.,-1.) for b in (-1.,0.,1.) for l in (.02,.15))
OPT_OPTIONS={"maxiter":300,"xtol":1e-7,"ftol":1e-10}
FAMILY_ROW=np.array([0,-1,1,2],dtype=int)
COUNTS={1:36266,2:15210,3:10530,4:15208}
READERS={1:31,2:13,3:9,4:13}

def blob_sha(raw):
    return hashlib.sha1(b"blob "+str(len(raw)).encode()+bytes(1)+raw).hexdigest()

def npz(raw):
    with np.load(io.BytesIO(raw),allow_pickle=False) as a:
        return {k:a[k] for k in a.files}

def load_frozen():
    j,x,op,d2=load_prior()
    raw=(PRESCORE/"source.json").read_bytes()
    require(blob_sha(raw)==PRESCORE_BLOB and digest(raw)==PRESCORE_REPORT_SHA,"prescore report pin")
    report=json.loads(raw)
    require(report["status"]=="GARRETT_FROZEN_PRESCORE_ONLY" and not report["errors"] and
            not report["human_outcome_values_read"] and not report["protected_outcomes_read"] and
            not report["independent_qualified"] and report["prescore"]["sha256"]==PRESCORE_SHA,"prescore status")
    raw=(PRESCORE/"prescore.npz").read_bytes()
    require(digest(raw)==PRESCORE_SHA,"prescore NPZ pin")
    a=npz(raw)
    require(set(a)=={"split","family","target","familiar","snr","optical","squared_pixel","grid","competition","geometry_rows"},"prescore keys")
    mapping={int(k):v for k,v in report["family_mapping"].items()}
    require(mapping_from_labels(report["source_label_sets"])==mapping,"source labels pin")
    expected,held,counts=split(x,mapping)
    require(held==report["held_reader_groups"] and counts==report["splits"],"split metadata")
    require(all(np.array_equal(a[k],v) for k,v in expected.items()) and
            digest(a["split"].tobytes())==SPLIT_SHA,"split array parity")
    require(np.array_equal(a["geometry_rows"],[0,2,3]) and a["grid"].shape==GRID.shape and np.allclose(a["grid"],GRID,rtol=1e-14,atol=0) and
            np.array_equal(a["optical"],op[[0,2,3]]) and np.array_equal(a["squared_pixel"],d2[[0,2,3]]),"basis parity")
    tables=a["competition"]
    require(tables.shape==(3,2,114,9,9) and np.isfinite(tables).all() and
            np.all(tables>0) and np.allclose(tables.sum(axis=-1),1,rtol=0,atol=1e-12),"competition probabilities")
    require(all(int((a["split"]==k).sum())==n and len(np.unique(x[a["split"]==k,C["reader"]]))==READERS[k]
                for k,n in COUNTS.items()),"split counts")
    require(np.isfinite(a["optical"]).all() and np.isfinite(a["squared_pixel"]).all() and
            np.all(a["optical"]>=0) and np.all(a["squared_pixel"]>=0),"distance basis")
    return j,x,a,mapping

def selected_rows(a,allowed):
    require(tuple(allowed) in ((1,),(2,3,4)),"authorized split")
    return np.flatnonzero(np.isin(a["split"],allowed))

def verify_file(f,expected,header,mapping,path):
    raw=acquire("https://osf.io/download/"+f["id"]+"/",path,f["size"],sha256=f["sha256"])
    projected,key,_,cohorts,summary=project(raw,header)
    require(np.array_equal(projected,expected[:,2:]),"full file design parity")
    require(summary["rows"]==f["rows"] and summary["wheel_unresolved"]==0 and
            summary["noise_unresolved"]==0,"full file summary")
    require(key[0] in (1,2) and set(cohorts)=={(key[0],{1:"english",2:"chinese"}[key[0]])},"cohort labels")
    labels=label_info(raw,header)
    require(set(labels)==set(expected[:,C["family"]]),"full family coverage")
    from garrett_prescore import ALIAS
    require(all(k in mapping and {ALIAS.get(v) for v in names}=={mapping[k]}
                for k,names in labels.items()),"full family labels")
    return key

def decode_choices(raw,header,mask,target,check_accuracy=False):
    """Access only the authorized response field, and held correctness if requested."""
    rows=csv.reader(io.StringIO(raw.decode("utf-8-sig"),newline=""),strict=True)
    require(next(rows)==header,"outcome header")
    ri=header.index("Response")
    ai=header.index("Accuracy") if check_accuracy else None
    result=np.full(len(mask),-2,dtype=np.int8)
    count=0
    for i,row in enumerate(rows):
        require(i<len(mask) and len(row)==len(header),"outcome row parity")
        count+=1
        if not mask[i]:
            continue
        v=number(row[ri],integer=True)
        require(v==666 or 1<=v<=9,"selected response encoding")
        result[i]=-1 if v==666 else v-1
        if check_accuracy and v!=666:
            correct=number(row[ai],integer=True)
            require(correct in (0,1) and correct==int(v-1==target[i]),"source correctness parity")
    require(count==len(mask) and np.all(result[mask]>=-1) and np.all(result[~mask]==-2),"outcome row coverage")
    return result

def outcomes(j,x,a,mapping,allowed,report):
    # Preflight every authorized file before any interpretation of choices.
    ids=selected_rows(a,allowed)
    file_indices=np.unique(x[ids,C["file"]].astype(int))
    pins,_,header=manifest()
    require(len(pins)==len(j["files"]),"source manifest count")
    for pin,f in zip(pins,j["files"]):
        require((pin["public_file_id"],pin["size"],pin["sha256"])==(f["id"],f["size"],f["sha256"]),"source manifest pin")
    report["source_files_expected"]=len(file_indices)
    report["source_files_verified"]=0
    report["source_errors"]=[]
    report["authorized_splits"]=list(allowed)
    report["attempted_outcome_files"]=[]
    result=np.full(len(x),-2,dtype=np.int8)
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp)
        def preflight(i):
            f=j["files"][i]
            try:
                key=verify_file(f,x[x[:,C["file"]]==i],header,mapping,root/f["id"])
                return i,key,None
            except Exception as e:
                return i,None,{"file_index":int(i),"exception":type(e).__name__}
        keys={}
        with ThreadPoolExecutor(max_workers=6) as pool:
            for i,key,err in pool.map(preflight,file_indices.tolist()):
                if err:
                    report["source_errors"].append(err)
                else:
                    report["source_files_verified"]+=1
                    group=j["files"][i]["reader_group"]
                    require(key not in keys or keys[key]==group,"repeated source key")
                    keys[key]=group
        require(not report["source_errors"] and report["source_files_verified"]==len(file_indices) and
                len(keys)==len(file_indices),"authorized source preflight")
        report["stage"]="authorized_choice_decoding"
        report["human_outcome_values_read"]=True
        for i in file_indices:
            f=j["files"][i]
            at=np.flatnonzero(x[:,C["file"]]==i)
            mask=np.isin(a["split"][at],allowed)
            raw=(root/f["id"]).read_bytes()
            require(len(raw)==f["size"] and digest(raw)==f["sha256"],"decode source pin")
            report["attempted_outcome_files"].append(int(i))
            result[at]=decode_choices(raw,header,mask,a["target"][at],check_accuracy=tuple(allowed)==(2,3,4))
    require(np.all(result[ids]>=-1) and np.count_nonzero(result!=-2)==len(ids),"authorized choice coverage")
    return result

def design_features(a,ids):
    return np.column_stack([a[k][ids] for k in ("family","target","familiar","snr")])

def log_prob(model,theta,features,a):
    theta=np.asarray(theta,dtype=float)
    require(theta.shape==(3,) and np.isfinite(theta).all() and
            all(lo<=v<=hi for v,(lo,hi) in zip(theta,BOUNDS)),"parameter bounds")
    f,t,known=features[:,:3].astype(int).T
    snr=features[:,3]
    require(np.array_equal(features[:,:3],np.column_stack((f,t,known))) and
            np.all(np.isin(f,[0,2,3])) and np.all((t>=0)&(t<9)) and
            np.all(np.isin(known,[0,1])) and np.isfinite(snr).all() and np.all(snr>=0),"prediction design")
    fi=FAMILY_ROW[f]
    h=np.exp(theta[0]+theta[1]*known)*snr
    boundaries=None
    if model<3:
        if model==0:
            distance=(np.arange(9)[None,:]!=t[:,None]).astype(float)
        else:
            distance=a["optical"][fi,t] if model==1 else a["squared_pixel"][fi,t]/1000.
        z=-h[:,None]*distance
        lp=z-logsumexp(z,axis=1,keepdims=True)
    else:
        h=h*.5
        grid=a["grid"]
        boundaries={"zero":int((h==0).sum()),"below_first_positive":int(((h>0)&(h<grid[1])).sum()),
                    "above_maximum":int((h>grid[-1]).sum()),"at_or_above_maximum":int((h>=grid[-1]).sum())}
        h=np.clip(h,0.,grid[-1])
        hi=np.clip(np.searchsorted(grid,h,side="right"),1,len(grid)-1)
        lo=hi-1
        w=np.empty_like(h)
        first=lo==0
        w[first]=h[first]/grid[1]
        w[~first]=(np.log(h[~first])-np.log(grid[lo[~first]]))/(np.log(grid[hi[~first]])-np.log(grid[lo[~first]]))
        w=np.clip(w,0.,1.)
        # Prescore model order: full covariance first, diagonal second.
        tables=a["competition"]
        g=1 if model==3 else 0
        prob=(1-w[:,None])*tables[fi,g,lo,t]+w[:,None]*tables[fi,g,hi,t]
        lp=np.log(prob)
    lapse=theta[2]
    if lapse>0:
        lp=np.logaddexp(np.log1p(-lapse)+lp,np.log(lapse/9.))
    require(np.isfinite(lp).all() and np.allclose(logsumexp(lp,axis=1),0.,rtol=0,atol=1e-10),"prediction normalization")
    return lp,boundaries

def fit_counts(a,choices):
    ids=np.flatnonzero((a["split"]==1)&(choices>=0))
    require(len(ids)>0 and np.all(choices[a["split"]!=1]==-2),"development-only choices")
    features,inverse=np.unique(design_features(a,ids),axis=0,return_inverse=True)
    counts=np.zeros((len(features),9),dtype=np.int64)
    np.add.at(counts,(inverse,choices[ids]),1)
    require(int(counts.sum())==len(ids),"development counts")
    return features,counts

def fit_model(model,a,features,counts):
    n=int(counts.sum())
    def loss(theta):
        lp,_=log_prob(model,theta,features,a)
        return -float((counts*lp).sum())/n
    runs=[]
    for start in STARTS:
        res=minimize(loss,start,method="Powell",bounds=BOUNDS,options=OPT_OPTIONS)
        theta=np.asarray(res.x,dtype=float)
        val=loss(theta)
        runs.append({"start":list(start),"parameters":theta.tolist(),"nll":val,
                     "success":bool(res.success),"iterations":int(res.nit),"evaluations":int(res.nfev)})
    eligible=[v for v in runs if v["success"] and np.isfinite(v["nll"])]
    require(bool(eligible),"optimizer convergence")
    best=min(eligible,key=lambda v:(v["nll"],v["parameters"]))
    return np.asarray(best["parameters"]),{"nll":best["nll"],"starts":runs,
            "successful_starts":len(eligible),"bound_hits":[abs(v-lo)<=1e-6 or abs(v-hi)<=1e-6
                for v,(lo,hi) in zip(best["parameters"],BOUNDS)]}

def make_held_predictions(a,params):
    ids=selected_rows(a,(2,3,4))
    features=design_features(a,ids)
    logp=[];boundaries=[]
    for m,theta in enumerate(params):
        lp,b=log_prob(m,theta,features,a)
        logp.append(lp)
        # Also report boundary counts by evaluation split.
        by_split={}
        for k in (2,3,4):
            _,bb=log_prob(m,theta,features[a["split"][ids]==k],a)
            by_split[str(k)]=bb
        boundaries.append({"all_held":b,"by_split":by_split})
    out=np.asarray(logp,dtype=np.float64)
    require(out.shape==(len(MODELS),len(ids),9) and np.isfinite(out).all(),"complete held predictions")
    return ids,out,boundaries

def calibration(dest):
    dest=Path(dest)
    report={"status":"GARRETT_CALIBRATION_PARTIAL","stage":"frozen_prescore_verification",
            "human_outcome_values_read":False,"held_outcomes_read":False,
            "protected_outcomes_read":False,"independent_qualified":False,"prescore_sha256":PRESCORE_SHA,
            "prescore_report_blob":PRESCORE_BLOB,"split_sha256":SPLIT_SHA,"model_order":list(MODELS),
            "bounds":BOUNDS,"optimizer":"scipy Powell","optimizer_options":OPT_OPTIONS,"errors":[]}
    try:
        j,x,a,mapping=load_frozen()
        report["stage"]="source_preflight"
        choices=outcomes(j,x,a,mapping,(1,),report)
        dev=np.flatnonzero(a["split"]==1)
        valid=choices[dev]>=0
        report["development"]={"opportunities":len(dev),"valid_choices":int(valid.sum()),
                               "omissions":int((choices[dev]==-1).sum()),"readers":READERS[1]}
        require(np.any(valid),"valid development choices")
        report["stage"]="development_fit"
        features,counts=fit_counts(a,choices)
        params=[];diagnostics=[]
        for m in range(len(MODELS)):
            v,d=fit_model(m,a,features,counts)
            params.append(v);diagnostics.append(d)
        params=np.asarray(params)
        report["parameters"]=params.tolist()
        report["fit_diagnostics"]=diagnostics
        report["stage"]="freeze_held_predictions"
        ids,logp,bounds=make_held_predictions(a,params)
        # Recompute grouped training probabilities only for boundary-use accounting.
        report["development_grid_boundaries"]=[log_prob(m,v,design_features(a,dev),a)[1] for m,v in enumerate(params)]
        path=dest/"held_predictions.npz"
        np.savez_compressed(path,rows=ids.astype(np.int64),log_probabilities=logp,parameters=params)
        report["held_predictions"]={"sha256":digest(path.read_bytes()),"shape":list(logp.shape),
                                    "row_hash":digest(ids.astype(np.int64).tobytes()),
                                    "grid_boundaries":bounds,"rows_per_split":{str(k):COUNTS[k] for k in (2,3,4)}}
        report["status"]="GARRETT_DEVELOPMENT_FIT_HELD_PREDICTIONS_FROZEN"
        report["stage"]="complete"
    except Exception as e:
        report["errors"].append({"stage":report["stage"],"exception":type(e).__name__,
                                 "check":str(e) if isinstance(e,ValueError) and str(e) in {
                                     "authorized source preflight","selected response encoding","source correctness parity",
                                     "optimizer convergence","parameter bounds","prediction normalization",
                                     "complete held predictions","development-only choices","valid development choices",
                                     "prescore report pin","prescore NPZ pin","prescore status","split array parity",
                                     "source manifest pin","distance basis","repeated source key","decode source pin"} else None})
    (dest/"source.json").write_text(json.dumps(report,indent=2,allow_nan=False)+"\n")

if __name__=="__main__":
    calibration(sys.argv[1])
