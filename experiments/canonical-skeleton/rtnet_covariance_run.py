"""One-shot exposed RTNet covariance comparison using the unchanged evaluator."""
import hashlib,json,tempfile
from pathlib import Path
import numpy as np
from scipy.io import loadmat
from rtnet_run import gate,source_images,read_choices,published_sample,sample_summary
from rtnet_source_audit import SPECS,download
from rtnet_schedule_audit import CONDITIONS
from rtnet_geometry_audit import get_mnist,idx_images,idx_labels
from rtnet_noise import bank
from rtnet_density import scores as density_scores
from rtnet_density_run import compare
from rtnet_choice import K,balanced_folds,visual_features,fit_readout,predict_readout,metrics,repeat_consistency
from rtnet_density import fit_bias,predict_bias
from rtnet_evaluate import partitions,crossfit_visual,group_calibration,repeat_indices,paired_bootstrap
from rtnet_covariance import scores as covariance_scores

HERE=Path(__file__).resolve().parent
OLD=HERE/"results/rtnet-density/rtnet-density-20261211-01/results.json"
OLD_SHA="1257d1e33fb8d57fdfc2bee4eea5a0161ac43364c0a11313591857bbf3dcd78b"
LEAD="cov_class_bias/factorial"
CONTROLS=("deformation_exemplar/factorial","deformation_bias/factorial","density_14_bias/factorial",
          "density_7_bias/factorial","multiscale_centroid/factorial","multiscale_ridge/factorial",
          "cov_shared_bias/factorial","cov_class_trace_bias/factorial","cov_isotropic_bias/factorial",
          "cov_mismatched_bias/factorial")
REPLAY=("uniform",*CONTROLS[:6])
METRICS=("full_nll","wrong_nll","brier","observed_error","predicted_error","top10_recall",
         "top10_error_coverage","max_pair_abs_error","directional_asymmetry_mae")

def previous():
    raw=OLD.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=OLD_SHA: raise ValueError("prior density archive mismatch")
    result=json.loads(raw)
    if result["status"]!="RTNET_DENSITY_COMPETITION_DEVELOPMENT_ONLY" or result["protected_outcomes_read"] or result["independent_qualified"]:
        raise ValueError("unexpected prior result eligibility")
    return result

def archived_fit_map(model):
    rows=model["fold_fits"]
    fits={(v["reader_fold"],v["base_fold"]):v for v in rows}
    if len(rows)!=25 or set(fits)!={(r,b) for r in range(5) for b in range(5)}:
        raise ValueError("archived fold coverage")
    return fits


def replay_fit(fit,train_count,bias):
    n=11 if bias else 4
    if (fit["train_count"]!=train_count or fit["readout"]!=("response_bias" if bias else "factorial")
            or fit["design_rank"]!=3 or len(fit["parameters"])!=n
            or not np.isfinite(fit["parameters"]).all() or not np.isfinite(fit["scale"]) or fit["scale"]<=0):
        raise ValueError("archived readout provenance")
    return fit


def predictions(images,y,bases,d,s,sub,visual,names,old=None):
    ix,reader,r=(sub[k] for k in ("image","subject","response"))
    rf=balanced_folds(reader,"reader",5); bf=balanced_folds(bases,"base",5)
    parts=list(partitions(rf,bf[ix],5)); features=visual_features(images,True)
    pred={}; fits={}
    for model in names:
        if model=="uniform":
            pred[model]=np.full((len(ix),K),1/K)
            continue
        name,readout=model.split("/")
        if readout!="factorial": raise ValueError("unexpected readout")
        frozen=archived_fit_map(old["models"][model]) if old is not None else None
        p=np.full((len(ix),K),np.nan); fits[model]=[]
        for bb in range(5):
            z=visual[name] if name in visual else crossfit_visual(features,y,bf,bb,name,5)
            train_img=bf!=bb
            for rr,outer,train,test in parts:
                if outer!=bb: continue
                counts=np.zeros((len(images),K),dtype=int)
                np.add.at(counts,(ix[train],r[train]),1)
                if counts[~train_img].any(): raise ValueError("base leakage")
                bias=name.endswith("_bias")
                if frozen is not None:
                    f=replay_fit(frozen[rr,bb],int(counts.sum()),bias)
                elif bias:
                    f=fit_bias(z[train_img],d[train_img],s[train_img],counts[train_img])
                else:
                    f=fit_readout(z[train_img],d[train_img],s[train_img],counts[train_img],"factorial")
                predict=predict_bias if bias else predict_readout
                p[test]=predict(z[ix[test]],d[ix[test]],s[ix[test]],f)
                fits[model].append({"reader_fold":rr,"base_fold":bb,**f})
        if not np.isfinite(p).all() or not np.allclose(p.sum(axis=1),1,rtol=0,atol=1e-12):
            raise ValueError("incomplete or unnormalized held predictions")
        pred[model]=p
    return pred,fits


def summarize(pred,fits,sub,y,bases,d,s,n_boot=1000):
    ix,reader,r,rep=(sub[k] for k in ("image","subject","response","repeat"))
    target=y[ix]; a,b,missing=repeat_indices(reader,ix,rep)
    out={}
    # Same source-specific metrics and resampling as the original evaluator.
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
        if name!="deformation_exemplar/factorial":
            m["paired_vs_deformation"]=paired_bootstrap(p,pred["deformation_exemplar/factorial"],target,r,reader,bases[ix],n_boot)
        if name in fits: m["fold_fits"]=fits[name]
        out[name]=m
    return out


def parity(now,old,names=REPLAY):
    if now["folds"]!=old["folds"] or now["inclusion"]!=old["inclusion"]:
        raise ValueError("cohort/fold replay mismatch")
    max_delta=0.
    mismatches=[]
    for name in names:
        a,b=now["models"][name],old["models"][name]
        if a["n"]!=b["n"] or a["errors"]!=b["errors"]: raise ValueError("trial count parity")
        cells=[("all",a,b),*((k,a["conditions"][k],b["conditions"][k]) for k in ("0","1","2","3"))]
        for condition,x,y in cells:
            for key in METRICS:
                v,w=x[key],y[key]
                if not np.isfinite(v) or not np.isfinite(w): raise ValueError("nonfinite control metric")
                delta=abs(v-w)
                if delta>1e-7: mismatches.append({"model":name,"condition":condition,"metric":key,
                                                   "replayed":v,"archived":w,"abs_delta":delta})
                max_delta=max(max_delta,delta)
            if len(x["pairs"])!=56 or len(y["pairs"])!=56: raise ValueError("directed pair coverage")
            for u,v in zip(x["pairs"],y["pairs"],strict=True):
                if any(u[k]!=v[k] for k in ("target","rival","offers","observed_count")): raise ValueError("pair observation parity")
                a_risk,b_risk=u["predicted_risk"],v["predicted_risk"]
                if not np.isfinite(a_risk) or not np.isfinite(b_risk): raise ValueError("nonfinite pair probability")
                delta=abs(a_risk-b_risk)
                if delta>1e-7: mismatches.append({"model":name,"condition":condition,"metric":"predicted_risk",
                    "target":u["target"],"rival":u["rival"],"replayed":a_risk,"archived":b_risk,"abs_delta":delta})
                max_delta=max(max_delta,delta)
    return {"passed":not mismatches,"tolerance":1e-7,"max_delta":max_delta,"mismatches":mismatches}


def main(output):
    gate()
    old=previous()
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp); paths={}; source={}
        for name,spec in SPECS.items(): paths[name],source[name]=download(root,name,*spec)
        tr,source["train_images"]=get_mnist(root,"train-images-idx3-ubyte.gz")
        tl,source["train_labels"]=get_mnist(root,"train-labels-idx1-ubyte.gz")
        if source!=old["sources"]: raise ValueError("exact replay source hashes differ")
        clean,labels=bank(idx_images(tr,60000),idx_labels(tl,60000))
        images,y,bases,d,s,key_map=source_images(paths)
        mat=loadmat(paths["images"])["mnist"]
        flat=np.concatenate([mat[c][0,0] for c in CONDITIONS],axis=0)
        visual,_=density_scores(clean,labels,images,flat)
        # Reuse only the fixed archival visual controls needed for this comparison.
        visual={k:visual[k] for k in ("deformation_exemplar","deformation_bias","density_14_bias","density_7_bias")}
        visual.update(covariance_scores(clean,labels,images,flat))
        sensory={name:{"top1_accuracy":float(np.mean(z.argmax(axis=1)==y)),
                  "class_mean_target_rank":[float((1+(z[y==k]>z[y==k,k,None]).sum(axis=1)).mean()) for k in range(8)]}
                  for name,z in visual.items()}
        # No participant choice rows are decoded until all query-blind visual scores exist.
        a=read_choices(paths["behavior"],key_map,y,bases,d,s)
        args=(a["subject"],s[a["image"]],a["rt"],a["confidence"],a["response"]==y[a["image"]])
        cohorts=[published_sample(*args,apply_accuracy=v) for v in (False,True)]
        if np.any(cohorts[1][0]&~cohorts[0][0]): raise ValueError("cohort relationship")
        result={"status":"RTNET_COVARIANCE_DEVELOPMENT_ONLY","sources":source,
                "prior_density_sha256":OLD_SHA,"protected_outcomes_read":False,"new_human_sources":False,
                "independent_qualified":False,"alphabet_synthesis_paused":True,"clean_test_images_read":False,
                "exact_physical_transform_verified":False,"lead":LEAD,"controls":list(CONTROLS),
                "sensory_diagnostics":sensory,"cohorts":{}}
        # Recover both sets of historical predictions before fitting any new model.
        recovered={}
        result["control_replay"]={}
        result["control_readouts"]="archived_parameters_no_refit"
        result["new_model_fit_performed"]=False
        for (keep,meta),n in zip(cohorts,(60,57),strict=True):
            name=meta["accuracy_policy"]
            if meta!=old["cohorts"][name]["inclusion"] or meta["included_readers"]!=n or int(keep.sum())!=n*960:
                raise ValueError("locked inclusion mismatch")
            sub={k:v[keep] for k,v in a.items()}
            p,f=predictions(images,y,bases,d,s,sub,visual,REPLAY,old["cohorts"][name])
            m=summarize(p,f,sub,y,bases,d,s)
            z={"models":m,"folds":25,"inclusion":meta}
            result["control_replay"][name]=parity(z,old["cohorts"][name])
            recovered[name]=(sub,meta,p,f,m)
        result["parity_passed"]=all(x["passed"] for x in result["control_replay"].values())
        if result["parity_passed"]:
            new_names=tuple(k+"/factorial" for k in visual if k.startswith("cov_"))
            result["new_model_fit_performed"]=True
            for name,(sub,meta,p,f,m) in recovered.items():
                q,g=predictions(images,y,bases,d,s,sub,visual,new_names)
                # Only new candidates are fit; controls retain their exact archived coefficients.
                new_metrics=summarize({"deformation_exemplar/factorial":p["deformation_exemplar/factorial"],**q},g,sub,y,bases,d,s)
                del new_metrics["deformation_exemplar/factorial"]
                models={**m,**new_metrics}
                criteria={k:compare(models[LEAD],models[k]) for k in CONTROLS}
                wrong_below=bool(models[LEAD]["wrong_nll"]<np.log(7))
                prior=old["cohorts"][name]
                result["cohorts"][name]={"models":models,"folds":25,"inclusion":meta,
                    "sample_summary":sample_summary(sub,y,d,s),"lead":LEAD,"lead_criteria":criteria,
                    "wrong_below_uniform":wrong_below,
                    "development_success":bool(wrong_below and all(all(v.values()) for v in criteria.values())),
                    "original_density_lead":{k:prior[k] for k in ("lead","lead_criteria","wrong_below_uniform","development_success")},
                    "control_replay_max_delta":result["control_replay"][name]["max_delta"]}
            result["development_success"]=all(z["development_success"] for z in result["cohorts"].values())
        else:
            result["status"]="RTNET_COVARIANCE_CONTROL_PARITY_FAILED"
            result["development_success"]=False
            # No new-model human score or fit on a failed control gate.
            result["sensory_diagnostics"]={}
    output=Path(output)
    output.write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")
    digest=hashlib.sha256(output.read_bytes()).hexdigest()
    lines=["# RTNet exemplar covariance — development only","","No independent qualification. Exact physical display and cohort membership remain uncertified.",
           "Archived readout replay: "+str(result["parity_passed"])+". Same previously exposed cohorts; no new human source or fit against protected outcomes.",
           "","Result SHA256: "+digest,""]
    for name,check in result["control_replay"].items():
        lines.append(f"Control parity {name}: {check['passed']}; maximum delta {check['max_delta']:.12g}; {len(check['mismatches'])} mismatches.")
    lines.append("")
    for name,c in result["cohorts"].items():
        lines.extend(["## "+name,"","| Model | Full NLL | Wrong NLL | Brier | Severe recall | Worst pair error | Max pair error |",
                      "|---|---:|---:|---:|---:|---:|---:|"])
        for k,m in c["models"].items():
            lines.append(f"| {k} | {m['full_nll']:.6f} | {m['wrong_nll']:.6f} | {m['brier']:.6f} | {m['top10_recall']:.3f} | {m['worst_observed_pair']['abs_error']:.6f} | {m['max_pair_abs_error']:.6f} |")
        lines.extend(["","Fixed lead success: "+str(c["development_success"]),
                      "Control replay max absolute delta: "+str(c["control_replay_max_delta"]),""])
    lines.append("Conjunctive development success: "+str(result["development_success"]) if result["parity_passed"] else "Execution closed at control parity; no scientific comparison performed.")
    (output.parent/"REPORT.md").write_text("\n".join(lines)+"\n")
    print("RESULT_SHA256",digest)

if __name__=="__main__":
    import sys
    main(sys.argv[1])
