"""Held-only Garrett evaluation; frozen decisions, no parameter fitting."""
import json
import sys
from pathlib import Path

import numpy as np

from garrett_competition import (MODELS, BOUNDS, COUNTS, READERS, SEED, C, FAMILIES, PRESCORE_SHA,
    SPLIT_SHA, load_frozen, outcomes, selected_rows, make_held_predictions, npz, blob_sha, digest, require)

BOOTSTRAPS=2000
TOP=8
BINS=10

def load_predictions(a,fit,report_blob,archive_sha):
    raw=(fit/"source.json").read_bytes()
    require(blob_sha(raw)==report_blob,"fit report pin")
    j=json.loads(raw)
    require(j["status"]=="GARRETT_DEVELOPMENT_FIT_HELD_PREDICTIONS_FROZEN" and not j["errors"] and
            j["human_outcome_values_read"] and not j["held_outcomes_read"] and not j["protected_outcomes_read"] and
            j["prescore_sha256"]==PRESCORE_SHA and j["split_sha256"]==SPLIT_SHA and
            j["model_order"]==list(MODELS) and j["authorized_splits"]==[1] and
            j["held_predictions"]["sha256"]==archive_sha,"fit report status")
    raw=(fit/"held_predictions.npz").read_bytes()
    require(digest(raw)==archive_sha,"held prediction pin")
    p=npz(raw)
    require(set(p)=={"rows","log_probabilities","parameters"},"held archive keys")
    params=np.asarray(j["parameters"],dtype=float)
    require(params.shape==(5,3) and np.array_equal(p["parameters"],params),"parameter parity")
    require(all(lo<=v<=hi for row in params for v,(lo,hi) in zip(row,BOUNDS)),"parameter bounds")
    ids,lp,_=make_held_predictions(a,params)
    require(np.array_equal(ids,p["rows"]) and np.allclose(lp,p["log_probabilities"],rtol=1e-13,atol=1e-12) and
            digest(ids.astype(np.int64).tobytes())==j["held_predictions"]["row_hash"],"frozen held prediction parity")
    return p["rows"],p["log_probabilities"]

def metrics(lp,chosen,target,family):
    prob=np.exp(lp)
    n=len(chosen)
    require(n>0 and lp.shape==(n,9),"metric shape")
    wrong=(chosen!=target).astype(float)
    risk=1.-prob[np.arange(n),target]
    actual_cells=[];pred_cells=[];labels=[]
    for f in sorted(set(family)):
        for t in range(9):
            m=(family==f)&(target==t)
            require(np.any(m),"directed cell support")
            obs=np.bincount(chosen[m],minlength=9)/m.sum()
            pred=prob[m].mean(axis=0)
            for rival in range(9):
                if rival!=t:
                    labels.append((FAMILIES[f],t+1,rival+1))
                    actual_cells.append(float(obs[rival]));pred_cells.append(float(pred[rival]))
    observed=np.asarray(actual_cells)
    predicted=np.asarray(pred_cells)
    error=np.abs(predicted-observed)
    true_top=sorted(range(len(labels)),key=lambda i:(-observed[i],labels[i]))[:TOP]
    pred_top=sorted(range(len(labels)),key=lambda i:(-predicted[i],labels[i]))[:TOP]
    bins=np.minimum((np.clip(risk,0.,1.)*BINS).astype(int),BINS-1)
    cal=[];ece=0.
    for b in range(BINS):
        m=bins==b
        if np.any(m):
            av=float(risk[m].mean());ov=float(wrong[m].mean())
            cal.append({"bin":b,"n":int(m.sum()),"predicted":av,"observed":ov})
            ece+=float(m.mean())*abs(av-ov)
    return {"nll":-float(lp[np.arange(n),chosen].mean()),"wrong_identity_brier":float(np.mean((risk-wrong)**2)),
            "predicted_wrong_risk":float(risk.mean()),"observed_wrong_risk":float(wrong.mean()),
            "wrong_identity_ece":ece,"calibration":cal,
            "mean_directed_absolute_error":float(error.mean()),"worst_directed_absolute_error":float(error.max()),
            "severe_top8_hits":len(set(true_top)&set(pred_top)),
            "actual_top8":[{"cell":labels[i],"risk":actual_cells[i]} for i in true_top],
            "predicted_top8":[{"cell":labels[i],"risk":pred_cells[i]} for i in pred_top],
            "directed_cells":[{"cell":lab,"actual":actual_cells[i],"predicted":pred_cells[i]} for i,lab in enumerate(labels)]}

def paired_bootstrap(loss,readers):
    groups,inv=np.unique(readers,return_inverse=True)
    require(len(groups)>=2,"bootstrap readers")
    n=np.bincount(inv)
    sums=np.stack([np.bincount(inv,weights=row) for row in loss])
    draws=np.random.default_rng(SEED).integers(0,len(groups),size=(BOOTSTRAPS,len(groups)))
    totals=n[draws].sum(axis=1)
    out={}
    for m in range(4):
        diff=(sums[4]-sums[m])[draws].sum(axis=1)/totals
        out[MODELS[m]]={"paired_nll_difference":float((loss[4]-loss[m]).mean()),
                         "ci95":[float(v) for v in np.quantile(diff,[.025,.975])]}
    return out

def evaluate_split(lp,choices,target,family,reader):
    valid=choices>=0
    require(np.any(valid) and np.all(choices>=-1),"held choice coverage")
    l=lp[:,valid,:];y=choices[valid];t=target[valid];f=family[valid];r=reader[valid]
    scores={name:metrics(l[m],y,t,f) for m,name in enumerate(MODELS)}
    loss=-l[:,np.arange(len(y)),y]
    return {"opportunities":len(choices),"valid_choices":int(valid.sum()),"omissions":int((~valid).sum()),
            "readers":len(np.unique(reader)),"readers_with_valid_choice":len(np.unique(r)),
            "models":scores,"paired_reader_bootstrap":paired_bootstrap(loss,r)}

def admission(splits):
    primary=splits["3"]
    p=primary["models"]
    full=p[MODELS[4]]
    checks={}
    for name in MODELS[:4]:
        checks["primary_nll_vs_"+name]=(full["nll"]<p[name]["nll"] and
            primary["paired_reader_bootstrap"][name]["ci95"][1]<0)
        checks["primary_severe_top8_vs_"+name]=full["severe_top8_hits"]>=p[name]["severe_top8_hits"]
    for name in (MODELS[1],MODELS[3]):
        for key in ("mean_directed_absolute_error","worst_directed_absolute_error"):
            checks[key+"_vs_"+name]=full[key]<p[name][key]
    for k in ("2","4"):
        q=splits[k]["models"]
        checks["secondary_nll_split_"+k]=q[MODELS[4]]["nll"]<=q[MODELS[1]]["nll"]
    return checks,all(checks.values())

def evaluate(dest,fit,report_blob,archive_sha):
    dest=Path(dest)
    report={"status":"GARRETT_HELD_EVALUATION_PARTIAL","stage":"frozen_prediction_verification",
            "human_outcome_values_read":False,"protected_outcomes_read":False,"independent_qualified":False,
            "fit_report_blob":report_blob,"held_predictions_sha256":archive_sha,"prescore_sha256":PRESCORE_SHA,
            "split_sha256":SPLIT_SHA,"model_order":list(MODELS),"errors":[]}
    try:
        j,x,a,mapping=load_frozen()
        rows,lp=load_predictions(a,Path(fit),report_blob,archive_sha)
        report["stage"]="held_source_preflight"
        y=outcomes(j,x,a,mapping,(2,3,4),report)
        report["stage"]="held_metrics"
        require(np.all(y[a["split"]==1]==-2),"development choice seal")
        splits={}
        for k in (2,3,4):
            m=a["split"][rows]==k
            ids=rows[m]
            require(len(ids)==COUNTS[k] and len(np.unique(x[ids,C["reader"]]))==READERS[k],"held split parity")
            splits[str(k)]=evaluate_split(lp[:,m,:],y[ids],a["target"][ids],a["family"][ids],x[ids,C["reader"]].astype(int))
        checks,admitted=admission(splits)
        report["splits"]=splits
        report["admission_checks"]=checks
        report["auxiliary_mechanism_admitted"]=admitted
        report["status"]="GARRETT_HELD_EVALUATED_AUXILIARY_ONLY"
        report["stage"]="complete"
    except Exception as e:
        report["errors"].append({"stage":report["stage"],"exception":type(e).__name__,
                                 "check":str(e) if isinstance(e,ValueError) and str(e) in {
                                    "fit report pin","fit report status","held prediction pin","frozen held prediction parity",
                                    "authorized source preflight","selected response encoding","source correctness parity",
                                    "development choice seal","held split parity","directed cell support","bootstrap readers"} else None})
    (dest/"source.json").write_text(json.dumps(report,indent=2,allow_nan=False)+"\n")

if __name__=="__main__":
    evaluate(*sys.argv[1:])
