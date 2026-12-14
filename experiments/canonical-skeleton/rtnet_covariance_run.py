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
from rtnet_density_run import evaluate,compare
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

def parity(now,old):
    if now["folds"]!=old["folds"] or now["inclusion"]!=old["inclusion"]:
        raise ValueError("cohort/fold replay mismatch")
    max_delta=0.
    for name in REPLAY:
        a,b=now["models"][name],old["models"][name]
        if a["n"]!=b["n"] or a["errors"]!=b["errors"]: raise ValueError("trial count parity")
        for x,y in [(a,b),*((a["conditions"][k],b["conditions"][k]) for k in ("0","1","2","3"))]:
            for key in METRICS:
                d=abs(x[key]-y[key])
                if d>1e-7: raise ValueError("original control metric mismatch: "+name+" "+key)
                max_delta=max(max_delta,d)
            if len(x["pairs"])!=56 or len(y["pairs"])!=56: raise ValueError("directed pair coverage")
            for u,v in zip(x["pairs"],y["pairs"],strict=True):
                if any(u[k]!=v[k] for k in ("target","rival","offers","observed_count")): raise ValueError("pair observation parity")
                d=abs(u["predicted_risk"]-v["predicted_risk"])
                if d>1e-7: raise ValueError("prior pair prediction mismatch: "+name)
                max_delta=max(max_delta,d)
    return max_delta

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
        for (keep,meta),n in zip(cohorts,(60,57),strict=True):
            name=meta["accuracy_policy"]
            if meta!=old["cohorts"][name]["inclusion"] or meta["included_readers"]!=n or int(keep.sum())!=n*960:
                raise ValueError("locked inclusion mismatch")
            sub={k:v[keep] for k,v in a.items()}
            z=evaluate(images,y,bases,d,s,sub,visual)
            z.update(inclusion=meta,sample_summary=sample_summary(sub,y,d,s))
            replay=parity(z,old["cohorts"][name])
            criteria={k:compare(z["models"][LEAD],z["models"][k]) for k in CONTROLS}
            wrong_below=bool(z["models"][LEAD]["wrong_nll"]<np.log(7))
            z["original_density_lead"]={k:z[k] for k in ("lead","lead_criteria","wrong_below_uniform","development_success")}
            z.update(lead=LEAD,lead_criteria=criteria,wrong_below_uniform=wrong_below,
                     development_success=bool(wrong_below and all(all(v.values()) for v in criteria.values())),
                     control_replay_max_delta=replay)
            result["cohorts"][name]=z
    result["development_success"]=all(z["development_success"] for z in result["cohorts"].values())
    output=Path(output)
    output.write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")
    digest=hashlib.sha256(output.read_bytes()).hexdigest()
    lines=["# RTNet exemplar covariance — development only","","No independent qualification. Exact physical display and cohort membership remain uncertified.",
           "Original control replay verified. Same previously exposed cohorts; no new human source or fit against protected outcomes.",
           "","Result SHA256: "+digest,""]
    for name,c in result["cohorts"].items():
        lines.extend(["## "+name,"","| Model | Full NLL | Wrong NLL | Brier | Severe recall | Worst pair error | Max pair error |",
                      "|---|---:|---:|---:|---:|---:|---:|"])
        for k,m in c["models"].items():
            lines.append(f"| {k} | {m['full_nll']:.6f} | {m['wrong_nll']:.6f} | {m['brier']:.6f} | {m['top10_recall']:.3f} | {m['worst_observed_pair']['abs_error']:.6f} | {m['max_pair_abs_error']:.6f} |")
        lines.extend(["","Fixed lead success: "+str(c["development_success"]),
                      "Control replay max absolute delta: "+str(c["control_replay_max_delta"]),""])
    lines.append("Conjunctive development success: "+str(result["development_success"]))
    (output.parent/"REPORT.md").write_text("\n".join(lines)+"\n")
    print("RESULT_SHA256",digest)

if __name__=="__main__":
    import sys
    main(sys.argv[1])
