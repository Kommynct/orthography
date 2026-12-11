"""Execute frozen RTNet clean-prior comparison without clean test image access."""
import hashlib,json,tempfile
from pathlib import Path
import numpy as np
from scipy.io import loadmat
from rtnet_run import gate,source_images,read_choices,published_sample,sample_summary
from rtnet_source_audit import SPECS,download
from rtnet_schedule_audit import CONDITIONS
from rtnet_geometry_audit import get_mnist,idx_images,idx_labels
from rtnet_choice import K,balanced_folds,visual_features,fit_readout,predict_readout,metrics,repeat_consistency
from rtnet_evaluate import partitions,crossfit_visual,group_calibration,repeat_indices,paired_bootstrap
from rtnet_noise import bank,background
from rtnet_density import scores,fit_bias,predict_bias,fit_prior

BASE="multiscale_ridge/factorial"
CENTROID="multiscale_centroid/factorial"
LEAD="density_7_bias/factorial"
DEFORMATION="deformation_exemplar/factorial"

def compare(z,control):
    return {"full_nll":z["full_nll"]<control["full_nll"],
            "wrong_nll":z["wrong_nll"]<control["wrong_nll"],
            "brier":z["brier"]<=control["brier"],
            "severe_recall":z["top10_recall"]>=control["top10_recall"],
            "worst_pair":z["worst_observed_pair"]["abs_error"]<=control["worst_observed_pair"]["abs_error"],
            "max_pair":z["max_pair_abs_error"]<=control["max_pair_abs_error"]}

def evaluate(images,y,bases,d,s,sub,visual,n_boot=1000):
    ix,reader,r,rep=(sub[k] for k in ("image","subject","response","repeat"))
    rf=balanced_folds(reader,"reader",5)
    bf=balanced_folds(bases,"base",5)
    parts=list(partitions(rf,bf[ix],5))
    features=visual_features(images,True)
    names=list(visual)+["multiscale_centroid","multiscale_ridge"]
    pred={"uniform":np.full((len(ix),K),1/K)}
    fits={}
    for name in names:
        model=name+"/factorial"
        p=np.full((len(ix),K),np.nan); fits[model]=[]
        for bb in range(5):
            z=visual[name] if name in visual else crossfit_visual(features,y,bf,bb,name,5)
            train_img=bf!=bb
            for rr,outer,train,test in parts:
                if outer!=bb: continue
                counts=np.zeros((len(images),K),dtype=int)
                np.add.at(counts,(ix[train],r[train]),1)
                assert not counts[~train_img].any()
                if name=="prior_only":
                    prior=fit_prior(counts[train_img])
                    p[test]=prior
                    f={"readout":"response_prior","parameters":prior.tolist(),"boundary":False,
                       "fisher_eigenvalues":[0.],"train_count":int(counts.sum())}
                elif name.endswith("_bias"):
                    f=fit_bias(z[train_img],d[train_img],s[train_img],counts[train_img])
                    p[test]=predict_bias(z[ix[test]],d[ix[test]],s[ix[test]],f)
                else:
                    f=fit_readout(z[train_img],d[train_img],s[train_img],counts[train_img],"factorial")
                    p[test]=predict_readout(z[ix[test]],d[ix[test]],s[ix[test]],f)
                fits[model].append({"reader_fold":rr,"base_fold":bb,**f})
        if not np.isfinite(p).all(): raise ValueError("incomplete prediction")
        pred[model]=p
    target=y[ix]; a,b,missing=repeat_indices(reader,ix,rep)
    out={}
    for name,p in pred.items():
        m=metrics(p,target,r)
        m["response_marginals"]={"observed":(np.bincount(r,minlength=K)/len(r)).tolist(),"predicted":p.mean(axis=0).tolist()}
        m["repeat"]=repeat_consistency(p[a],p[b],target[a],r[a],r[b])
        m["repeat"]["incomplete_pairs"]=missing
        m["reader_calibration"]=group_calibration(p,target,r,reader)
        m["base_calibration"]=group_calibration(p,target,r,bases[ix])
        m["condition_calibration"]=group_calibration(p,target,r,2*d[ix]+s[ix])
        m["conditions"]={str(k):metrics(p[2*d[ix]+s[ix]==k],target[2*d[ix]+s[ix]==k],
                                       r[2*d[ix]+s[ix]==k]) for k in range(4)}
        if name!=DEFORMATION: m["paired_vs_deformation"]=paired_bootstrap(p,pred[DEFORMATION],target,r,reader,bases[ix],n_boot)
        if name in fits: m["fold_fits"]=fits[name]
        out[name]=m
    criteria={n:compare(out[LEAD],out[n]) for n in (BASE,CENTROID,DEFORMATION)}
    wrong_uniform=out[LEAD]["wrong_nll"]<np.log(7)
    return {"models":out,"folds":len(parts),"lead":LEAD,"lead_criteria":criteria,
            "wrong_below_uniform":bool(wrong_uniform),
            "development_success":bool(wrong_uniform and all(all(v.values()) for v in criteria.values()))}

def main(output):
    gate()
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp); paths={}; source={}
        for name,spec in SPECS.items():
            paths[name],source[name]=download(root,name,*spec)
        tr,source["train_images"]=get_mnist(root,"train-images-idx3-ubyte.gz")
        tl,source["train_labels"]=get_mnist(root,"train-labels-idx1-ubyte.gz")
        clean,labels=bank(idx_images(tr,60000),idx_labels(tl,60000))
        images,y,bases,d,s,key_map=source_images(paths)
        mat=loadmat(paths["images"])["mnist"]
        info=[background(mat[c][0,0]) for c in CONDITIONS]
        mean=np.concatenate([z[0] for z in info]); span=np.concatenate([z[1] for z in info])
        diagnostic={c:{"columns":["min","max","mean","std","std_over_range","saturation"],
                       "quantiles":np.quantile(z[2],[0,.25,.5,.75,1],axis=0).tolist()}
                    for c,z in zip(CONDITIONS,info)}
        flat=np.concatenate([mat[c][0,0] for c in CONDITIONS],axis=0)
        visual,density_stats=scores(clean,labels,images,flat)
        # Visual evidence generated before outcome decoding, only training bank and stored pixels.
        sensory={}
        for name,z in visual.items():
            if name.endswith("_bias") or name=="prior_only": continue
            top=z.argmax(axis=1)
            matrix=np.zeros((K,K),dtype=int)
            np.add.at(matrix,(y,top),1)
            sensory[name]={"top1_accuracy":float(np.mean(top==y)),
                "top1_directed_counts":matrix.tolist(),
                "class_mean_target_rank":[float((1+(z[y==k]>z[y==k,k,None]).sum(axis=1)).mean()) for k in range(K)],
                "margin_quantiles":np.quantile(np.sort(z,axis=1)[:,-1]-np.sort(z,axis=1)[:,-2],[0,.25,.5,.75,1]).tolist()}
        a=read_choices(paths["behavior"],key_map,y,bases,d,s)
        args=(a["subject"],s[a["image"]],a["rt"],a["confidence"],a["response"]==y[a["image"]])
        cohorts=[published_sample(*args,apply_accuracy=v) for v in (False,True)]
        assert not np.any(cohorts[1][0]&~cohorts[0][0])
        result={"status":"RTNET_DENSITY_COMPETITION_DEVELOPMENT_ONLY","sources":source,
                "protected_outcomes_read":False,"alphabet_synthesis_paused":True,
                "independent_qualified":False,"clean_test_images_read":False,
                "exact_physical_transform_verified":False,"background_diagnostics":diagnostic,
                "sensory_diagnostics":sensory,"density_diagnostics":density_stats,"cohorts":{}}
        for (keep,meta),n,acc in zip(cohorts,(60,57),(0,3)):
            if (meta["included_readers"]!=n or meta["included_trials"]!=n*960 or
                meta["speed_instruction_exclusions"]!=2 or meta["confidence_floor_exclusions"]!=0 or
                meta["confidence_ceiling_exclusions"]!=2 or meta["accuracy_exclusions"]!=acc or
                meta["literal_accuracy_violations_after_speed"]!=3):
                raise ValueError("locked cohort mismatch")
            sub={k:v[keep] for k,v in a.items()}
            z=evaluate(images,y,bases,d,s,sub,visual)
            z.update(inclusion=meta,sample_summary=sample_summary(sub,y,d,s))
            result["cohorts"][meta["accuracy_policy"]]=z
    output=Path(output)
    output.write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")
    digest=hashlib.sha256(output.read_bytes()).hexdigest()
    lines=["# RTNet normalized density and response competition","",
           "No independent qualification. Exact stored noise generation remains unverified. Published-rule membership not certified.",
           "", "Full results SHA256: "+digest,""]
    compact={k:v for k,v in result.items() if k!="cohorts"}; compact["cohorts"]={}
    keys=("full_nll","wrong_nll","brier","observed_error","predicted_error","top10_recall","top10_error_coverage",
          "worst_observed_pair","max_pair_abs_error","directional_asymmetry_mae","zero_observed_expected_errors",
          "repeat","reader_calibration","base_calibration","condition_calibration","response_marginals")
    for name,z in result["cohorts"].items():
        compact["cohorts"][name]={k:v for k,v in z.items() if k!="models"}
        compact["cohorts"][name]["models"]={}
        lines.extend(["","## "+name,"","| Model | NLL | Wrong NLL | Brier | Recall | Worst pair error | Max pair error |",
                      "|---|---:|---:|---:|---:|---:|---:|"])
        for model,m in z["models"].items():
            entry={k:m[k] for k in keys}
            if "paired_vs_deformation" in m: entry["paired_vs_deformation"]=m["paired_vs_deformation"]
            if "fold_fits" in m:
                entry["boundary_fits"]=sum(f["boundary"] for f in m["fold_fits"])
                entry["min_fisher_eigenvalue"]=min(min(f["fisher_eigenvalues"]) for f in m["fold_fits"])
                if "response_bias" in m["fold_fits"][0]: entry["mean_response_bias"]=np.mean([f["response_bias"] for f in m["fold_fits"]],axis=0).tolist()
            compact["cohorts"][name]["models"][model]=entry
            lines.append(f"| {model} | {m['full_nll']:.6f} | {m['wrong_nll']:.6f} | {m['brier']:.6f} | {m['top10_recall']:.3f} | {m['worst_observed_pair']['abs_error']:.6f} | {m['max_pair_abs_error']:.6f} |")
        lines.extend(["","Fixed lead success: "+str(z["development_success"])])
    compact["result_sha256"]=digest
    (output.parent/"summary.json").write_text(json.dumps(compact,indent=2,allow_nan=False)+"\n")
    (output.parent/"REPORT.md").write_text("\n".join(lines)+"\n")
    print("RESULT_SHA256",digest)

if __name__=="__main__":
    import sys
    main(sys.argv[1])
