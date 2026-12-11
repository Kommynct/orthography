"""Locked development comparison: aggregate ambiguity -> sensory evidence -> actual RTNet choices."""
import hashlib, json, tempfile
from collections import Counter
from pathlib import Path
import numpy as np
from scipy.io import loadmat
from scipy.special import logsumexp
import pyarrow as pa
import pyarrow.parquet as pq

from ambiguity_lineage import HF_BASE, HF, REV, SOFT, DESIGN, verified, pixels
from rtnet_geometry_audit import get_mnist, idx_images, idx_labels
from rtnet_noise import bank, background, pool, recover, positive, shift
from rtnet_density import blocks, pooled_sd, OFFSETS, GAINS, scores
from rtnet_density_run import evaluate, compare
from rtnet_resolution_run import json_scalar
from rtnet_source_audit import SPECS, download
from rtnet_schedule_audit import CONDITIONS
from rtnet_run import gate, source_images, read_choices, published_sample, sample_summary
from rtnet_choice import balanced_folds

HERE=Path(__file__).resolve().parent
LINEAGE=HERE/"results/ambiguity-lineage/lineage-20261211-01/source.json"
LINEAGE_SHA="367b661759a5d648b09c955f153cf00943f16b2fa859cc8286f2207f5a1c6e15"
TRAIN_IMAGE_SHA="440fcabf73cc546fa21475e81ea370265605f56be210a4024d2ca8f203523609"
TRAIN_LABEL_SHA="3552534a0a558bbed6aed32b30c495cca23d567ec52cac8be1a0730e8010255c"
LEAD="soft_weighted_density14_bias/factorial"
CONTROLS=("matched_original_density14_bias/factorial","matched_majority_density14_bias/factorial",
          "deformation_bias/factorial","density_14_bias/factorial","density_7_bias/factorial")

def read_design(parquet,native,labels):
    ids=[]; rows=[]; groups=Counter(); unmatched=Counter()
    design=parquet.read(columns=list(DESIGN)).to_pylist()
    if len(design)!=5530: raise ValueError("locked source row count")
    for j,row in enumerate(design):
        source=row["source"]
        if source!="mnist":
            if source!="mukhoti": raise ValueError("unexpected source")
            unmatched["synthetic_excluded"]+=1
            continue
        i=row["indices"]
        if not isinstance(i,int) or i<0: raise ValueError("invalid original index")
        if i>=len(native):
            unmatched["outside_original_train_index"]+=1
            continue
        a=pixels(row["images"],"unit")
        if a is None or not np.array_equal(a,native[i]):
            unmatched["unverified_exact_pixel"]+=1
            continue
        # Exact source image, index and original train label, before response access.
        old=np.asarray(row["original_labels"],dtype=float)
        if old.shape!=(10,) or not np.array_equal(old,np.eye(10)[labels[i]]):
            raise ValueError("original training label mismatch")
        ids.append(i); rows.append(j); groups[row["split"]]+=1
    if len(ids)!=2407 or sum(unmatched.values())!=5530-2407:
        raise ValueError("locked lineage count mismatch")
    return np.asarray(ids),np.asarray(rows),{"eligible_rows":len(ids),"unique_original_train_indices":len(set(ids)),
             "original_train_label_mismatches":0,"derived_split_counts":dict(groups),"excluded":dict(unmatched),
             "index_convention":"zero_based_original_train_then_test","encoding":"unit_float_native_uint8"}

def composition(raw):
    # Serialized JSON list, not categorical observations or annotation counts.
    a=np.asarray(json.loads(raw) if isinstance(raw,str) else raw,dtype=float)
    if a.shape!=(11,) or not np.isfinite(a).all() or np.any(a<0) or abs(a.sum()-1)>1e-5:
        raise ValueError("invalid aggregate annotation composition")
    return a/a.sum()

def read_eligible(parquet,ids,rows,native,labels):
    # Do not decode excluded row annotation values. PyArrow projection is followed
    # by row selection before conversion to Python or semantic interpretation.
    t=parquet.read(columns=["soft_label","soft_label_yes_unc_equal","human_uncert_mean","pct_ann_unsure"])
    data=t.take(pa.array(rows,type=pa.int64())).to_pylist()
    w=np.stack([composition(r["soft_label"]) for r in data])
    e=np.stack([composition(r["soft_label_yes_unc_equal"]) for r in data])
    u=np.array([[r["human_uncert_mean"],r["pct_ann_unsure"]] for r in data],dtype=float)
    if not np.isfinite(u).all() or np.any((u<0)|(u>1)): raise ValueError("invalid uncertainty summaries")
    # A duplicated original image gets one unit of weight; aggregate duplicate rows
    # without treating them as independent readers or independent images.
    unique,inv=np.unique(ids,return_inverse=True)
    counts=np.bincount(inv)
    def group(x):
        out=np.zeros((len(unique),x.shape[1]),dtype=float)
        np.add.at(out,inv,x)
        return out/counts[:,None]
    w,e,u=group(w),group(e),group(u)
    hard=np.eye(11)[labels[unique]]
    return unique,native[unique].astype(np.float32)/255,labels[unique],{
        "original":hard,"majority":np.eye(11)[w.argmax(axis=1)],"weighted":w,"equal":e},u

def geometric_weights(query,train):
    # Fixed 32-neighbor, 16th-neighbor scale, pooled translation-tolerant geometry.
    # Held source images excluded from exemplar support by original index.
    def feat(x):
        z=blocks(positive(x),14).reshape(len(x),-1)
        return z/np.maximum(np.linalg.norm(z,axis=1,keepdims=True),1e-6)
    a=feat(train); an=(a*a).sum(axis=1)[None,:]
    dist=np.full((len(query),len(train)),np.inf,dtype=np.float32)
    for dy,dx in OFFSETS:
        q=feat(shift(query,dy,dx))
        d=np.maximum((q*q).sum(axis=1)[:,None]+an-2*(q@a.T),0)
        np.minimum(dist,d,out=dist)
    if len(train)<32: raise ValueError("insufficient exemplars")
    ix=np.argsort(dist,axis=1,kind="stable")[:,:32]
    dd=np.take_along_axis(dist,ix,axis=1)
    wt=np.exp(-dd/np.maximum(dd[:,15:16],1e-5))
    return ix,wt/wt.sum(axis=1,keepdims=True)

def mix(ix,wt,y):
    return np.einsum("ij,ijk->ik",wt,y[ix])

def clean_crossfit(ids,x,y,targets,u):
    f=balanced_folds(ids,"soft-digit-original",5)
    pred={name:np.full_like(targets["weighted"],np.nan) for name in targets}
    up=np.full_like(u,np.nan)
    for k in range(5):
        test=f==k; train=~test
        ix,wt=geometric_weights(x[test],x[train])
        for name,t in targets.items():
            pred[name][test]=.99*mix(ix,wt,t[train])+.01/11
        up[test]=mix(ix,wt,u[train])
    truth=targets["weighted"]; out={}
    for name,z in pred.items():
        if not np.isfinite(z).all(): raise ValueError("incomplete held-source prediction")
        ce=-(truth*np.log(z)).sum(axis=1)
        l2=((truth-z)**2).sum(axis=1)
        observed=1-truth[np.arange(len(y)),y]
        predicted=1-z[np.arange(len(y)),y]
        risk_obs=np.stack([truth[y==k].mean(axis=0) for k in range(10)])
        risk_pred=np.stack([z[y==k].mean(axis=0) for k in range(10)])
        mask=np.ones((10,11),bool); mask[np.arange(10),np.arange(10)]=False
        out[name]={"mean_composition_cross_entropy":float(ce.mean()),"composition_brier":float(l2.mean()),
                   "original_identity_nonmass_observed":float(observed.mean()),
                   "original_identity_nonmass_predicted":float(predicted.mean()),
                   "directed_ambiguity_max_abs_error":float(np.max(np.abs(risk_obs-risk_pred)[mask])),
                   "directed_ambiguity_observed":risk_obs.tolist(),"directed_ambiguity_predicted":risk_pred.tolist(),
                   "rejection_mse":float(np.mean((truth[:,10]-z[:,10])**2)),
                   "fold_cross_entropy":[float(ce[f==k].mean()) for k in range(5)]}
    return {"models":out,"folds":5,"fold_counts":np.bincount(f,minlength=5).tolist(),
            "uncertainty_summary_mse":np.mean((u-up)**2,axis=0).tolist(),
            "note":"Equal-image compositional scores; not multinomial trial likelihoods, no reader split available."}

def weighted_density(clean,targets,query,flat,side=14):
    # Same approximate physical model as existing density observer; only exemplar
    # label weights differ across matched banks. Target-independent query evidence.
    mean,span,_=background(flat)
    sd=pooled_sd(flat,side)
    head=np.maximum(1-np.asarray(span,dtype=np.float32),.05)
    q=((blocks(query,side)-mean[:,None,None])/head[:,None,None]).reshape(len(query),-1).astype(np.float32)
    var=(sd/head)**2
    qn=(q*q).sum(axis=1)[:,None]
    acc=np.full((len(q),len(clean)),-np.inf)
    for dy,dx in OFFSETS:
        a=blocks(shift(clean,dy,dx),side).reshape(len(clean),-1)
        an=(a*a).sum(axis=1)[None,:]
        dot=q@a.T
        for gain in GAINS:
            d=np.maximum(qn+gain**2*an-2*gain*dot,0)
            acc=np.logaddexp(acc,-.5*d/var[:,None])
    acc-=np.log(len(OFFSETS)*len(GAINS))
    return {name:weighted_columns(acc,t) for name,t in targets.items()}

def weighted_columns(log_evidence,labels):
    # Balanced class-conditional likelihood; no source-curation class priors.
    # RTNet offers only 1..8. Rejection and unavailable identities are not choices.
    w=np.asarray(labels,dtype=float)[:,1:9]
    if w.shape!=(log_evidence.shape[1],8) or np.any(w<0) or np.any(w.sum(axis=0)<=0):
        raise ValueError("missing offered-identity support")
    out=[]
    for k in range(8):
        keep=w[:,k]>0
        out.append(logsumexp(log_evidence[:,keep]+np.log(w[keep,k]),axis=1)-np.log(w[:,k].sum()))
    return np.stack(out,axis=1)

def main(output):
    gate()
    raw=LINEAGE.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=LINEAGE_SHA: raise ValueError("source audit hash")
    audit=json.loads(raw)
    if audit["sources"]["soft_digits"]["candidate_conventions"]!=[{"encoding":"unit","index_offset":0,"rows":2407}]:
        raise ValueError("locked convention mismatch")
    result={"status":"SOFT_DIGITS_RTNET_DEVELOPMENT_ONLY","protected_outcomes_read":False,
            "clean_test_images_read":False,"alphabet_synthesis_paused":True,"independent_qualified":False,
            "soft_digits_scope":"Only original-training exact-index/pixel/label matches; no synthetic or unresolved labels interpreted.",
            "source_audit_sha256":LINEAGE_SHA,"outcomes_interpreted":False,"sources":{},"cohorts":{}}
    output=Path(output)
    with tempfile.TemporaryDirectory() as td:
        root=Path(td); src=result["sources"]
        tr,src["train_images"]=get_mnist(root,"train-images-idx3-ubyte.gz")
        tl,src["train_labels"]=get_mnist(root,"train-labels-idx1-ubyte.gz")
        if src["train_images"]["sha256"]!=TRAIN_IMAGE_SHA or src["train_labels"]["sha256"]!=TRAIN_LABEL_SHA:
            raise ValueError("original train hash")
        native=idx_images(tr,60000); labels=idx_labels(tl,60000)
        name="image_level.parquet"; size,digest=SOFT[name]
        pf=verified(root,name,f"{HF_BASE}/datasets/{HF}/resolve/{REV}/{name}",size,digest)
        src["soft_digits"]={"revision":REV,"sha256":digest,"bytes":size}
        parquet=pq.ParquetFile(pf)
        ids,rows,admission=read_design(parquet,native,labels)
        result["lineage_admission"]=admission
        # Archive admission before annotation interpretation, so failures are visible.
        output.with_name("admission.json").write_text(json.dumps(admission,indent=2)+"\n")
        result["outcomes_interpreted"]=True
        ids,x,orig,targets,u=read_eligible(parquet,ids,rows,native,labels)
        result["soft_digits_clean"]=clean_crossfit(ids,x,orig,targets,u)
        result["label_mass"]={name:t.sum(axis=0).tolist() for name,t in targets.items()}
        result["mean_uncertainty_summaries"]=u.mean(axis=0).tolist()
        paths={}
        for name,spec in SPECS.items(): paths[name],src[name]=download(root,name,*spec)
        images,y,bases,d,s,key_map=source_images(paths)
        m=loadmat(paths["images"])["mnist"]
        flat=np.concatenate([m[c][0,0] for c in CONDITIONS])
        conventional,stats=scores(*bank(native,labels),images,flat)
        # Keep unchanged conventional controls and matched-bank ablations.
        visual={k:conventional[k] for k in ("deformation_exemplar","deformation_bias","density_14_bias","density_7_bias")}
        weighted=weighted_density(x,targets,images,flat)
        visual.update({"matched_original_density14_bias":weighted["original"],
                       "matched_majority_density14_bias":weighted["majority"],
                       "soft_weighted_density14_bias":weighted["weighted"],
                       "soft_equal_density14_bias":weighted["equal"]})
        result["sensory_top1"]={name:float(np.mean(z.argmax(axis=1)==y)) for name,z in visual.items()}
        a=read_choices(paths["behavior"],key_map,y,bases,d,s)
        args=(a["subject"],s[a["image"]],a["rt"],a["confidence"],a["response"]==y[a["image"]])
        for apply,n,acc in ((False,60,0),(True,57,3)):
            keep,meta=published_sample(*args,apply_accuracy=apply)
            if (meta["included_readers"]!=n or meta["included_trials"]!=n*960 or
                meta["speed_instruction_exclusions"]!=2 or meta["accuracy_exclusions"]!=acc or
                meta["literal_accuracy_violations_after_speed"]!=3 or meta["confidence_floor_exclusions"]!=0 or
                meta["confidence_ceiling_exclusions"]!=2):
                raise ValueError("locked cohort mismatch")
            sub={k:v[keep] for k,v in a.items()}
            z=evaluate(images,y,bases,d,s,sub,visual)
            z["legacy_density_lead_criteria"]=z.pop("lead_criteria")
            z["legacy_density_development_success"]=z.pop("development_success")
            z["legacy_density_lead"]=z.pop("lead")
            z["lead"]=LEAD
            z["lead_criteria"]={k:compare(z["models"][LEAD],z["models"][k]) for k in CONTROLS}
            # Existing immutable comparisons not relaxed; supplementary stricter
            # paired CI vs unchanged deformation control for average error scores.
            ci=z["models"][LEAD]["paired_vs_deformation"]["crossed"]
            z["crossed_improvement_vs_deformation"]={k:ci[k+"_delta_ci"][1]<0 for k in ("full_nll","wrong_nll")}
            z["development_success"]=bool(all(all(v.values()) for v in z["lead_criteria"].values())
                and z["models"][LEAD]["wrong_nll"]<np.log(7)
                and all(z["crossed_improvement_vs_deformation"].values()))
            z.update(inclusion=meta,sample_summary=sample_summary(sub,y,d,s))
            result["cohorts"][meta["accuracy_policy"]]=z
    output.write_text(json.dumps(result,indent=2,allow_nan=False,default=json_scalar)+"\n")
    digest=hashlib.sha256(output.read_bytes()).hexdigest()
    keys=("full_nll","wrong_nll","brier","observed_error","predicted_error","top10_recall","top10_error_coverage",
          "worst_observed_pair","max_pair_abs_error","directional_asymmetry_mae","zero_observed_expected_errors","repeat",
          "reader_calibration","base_calibration","condition_calibration")
    compact={k:v for k,v in result.items() if k!="cohorts"}; compact["cohorts"]={}
    lines=["# Soft-digits sensory ambiguity transfer — development only","",
           "Source annotations are aggregate normalized judgments, not RTNet choices. No independent qualification.",
           "",f"Original train rows: {admission['eligible_rows']}; unique images: {admission['unique_original_train_indices']}.",
           "",f"Full results SHA256: {digest}","","## Held-image clean judgment prediction","",
           "| Model | Compositional CE | Brier | Max ambiguity error | Rejection MSE |",
           "|---|---:|---:|---:|---:|"]
    for name,m in result["soft_digits_clean"]["models"].items():
        lines.append(f"| {name} | {m['mean_composition_cross_entropy']:.6f} | {m['composition_brier']:.6f} | {m['directed_ambiguity_max_abs_error']:.6f} | {m['rejection_mse']:.6f} |")
    for name,z in result["cohorts"].items():
        compact["cohorts"][name]={k:v for k,v in z.items() if k!="models"}
        compact["cohorts"][name]["models"]={}
        lines.extend(["","## "+name,"","| Model | Full NLL | Wrong NLL | Brier | Recall | Max pair error |",
                      "|---|---:|---:|---:|---:|---:|"])
        for model,m in z["models"].items():
            entry={k:m[k] for k in keys}
            if "paired_vs_deformation" in m: entry["paired_vs_deformation"]=m["paired_vs_deformation"]
            if "fold_fits" in m:
                entry["boundary_fits"]=sum(f["boundary"] for f in m["fold_fits"])
                entry["min_fisher_eigenvalue"]=min(min(f["fisher_eigenvalues"]) for f in m["fold_fits"])
            compact["cohorts"][name]["models"][model]=entry
            lines.append(f"| {model} | {m['full_nll']:.6f} | {m['wrong_nll']:.6f} | {m['brier']:.6f} | {m['top10_recall']:.3f} | {m['max_pair_abs_error']:.6f} |")
        lines.extend(["","Fixed lead success: "+str(z["development_success"])])
    compact["result_sha256"]=digest
    output.with_name("summary.json").write_text(json.dumps(compact,indent=2,allow_nan=False,default=json_scalar)+"\n")
    output.with_name("REPORT.md").write_text("\n".join(lines)+"\n")

if __name__=="__main__":
    import sys
    main(sys.argv[1])
