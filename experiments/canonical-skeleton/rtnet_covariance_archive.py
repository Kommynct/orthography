"""Exposed-development comparison against exact archival metrics, not replay admission."""
import hashlib,json,tempfile
from pathlib import Path
import numpy as np
from scipy.io import loadmat
from rtnet_run import gate,source_images,read_choices,published_sample,sample_summary
from rtnet_source_audit import SPECS,download
from rtnet_schedule_audit import CONDITIONS
from rtnet_geometry_audit import get_mnist,idx_images,idx_labels
from rtnet_noise import bank,background,pool,recover,positive,exemplar
from rtnet_covariance import scores as covariance_scores
from rtnet_covariance_run import previous,predictions,summarize,parity,compare,LEAD,CONTROLS,OLD_SHA,REPLAY

HERE=Path(__file__).resolve().parent
FAILURE=HERE/"results/rtnet-covariance/rtnet-covariance-20261213-02/results.json"
FAILURE_SHA="e627abc3ea5d37bc95131e993daa78b236fe56ab9d65e1819dbc9e038b87ac43"
DEFORM="deformation_exemplar/factorial"
REFERENCE=("uniform",DEFORM)
OLD_CONTROLS=CONTROLS[:6]
FIELDS=("full_nll","wrong_nll","brier","top10_recall","max_pair_abs_error",
        "observed_error","predicted_error","worst_observed_pair","directional_asymmetry_mae")

def failed_replay():
    raw=FAILURE.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=FAILURE_SHA: raise ValueError("prior failure hash")
    j=json.loads(raw)
    if (j["status"]!="RTNET_COVARIANCE_CONTROL_PARITY_FAILED" or j["parity_passed"] is not False
            or j["new_model_fit_performed"] is not False or j["protected_outcomes_read"] is not False
            or j["prior_density_sha256"]!=OLD_SHA):
        raise ValueError("prior replay disposition")
    return j["control_replay"]

def observation_signature(m):
    pairs={(p["target"],p["rival"]):(p["offers"],p["observed_count"]) for p in m["pairs"]}
    if (len(m["pairs"])!=56 or set(pairs)!={(i,j) for i in range(1,9) for j in range(1,9) if i!=j}):
        raise ValueError("complete legal offers required")
    n=wrong=0
    for i in range(1,9):
        row=[pairs[i,j] for j in range(1,9) if i!=j]
        N=row[0][0]
        if type(N) is not int or N<=0 or any(a!=N or type(b) is not int or b<0 for a,b in row):
            raise ValueError("invalid observation counts")
        total=sum(b for a,b in row)
        if total>N: raise ValueError("invalid wrong mass")
        n+=N; wrong+=total
    if n!=m["n"] or wrong!=m["errors"]:
        raise ValueError("observation denominator mismatch")
    return n,wrong,tuple(sorted(pairs.items()))

def verify_observations(a,b):
    if set(a["conditions"])!=set(b["conditions"]) or set(a["conditions"])!={"0","1","2","3"}:
        raise ValueError("condition coverage")
    for x,y in [(a,b),*((a["conditions"][k],b["conditions"][k]) for k in ("0","1","2","3"))]:
        if observation_signature(x)!=observation_signature(y):
            raise ValueError("archived observation mismatch")

def evaluate_against_archive(new,prior):
    reference=prior["models"]["uniform"]
    names=(LEAD,*CONTROLS[6:],"cov_class/factorial")
    if set(new)!=set(names): raise ValueError("new model coverage")
    for k in REPLAY: verify_observations(reference,prior["models"][k])
    for k in names: verify_observations(reference,new[k])
    archived={k:{f:prior["models"][k][f] for f in FIELDS} for k in OLD_CONTROLS}
    criteria={k:compare(new[LEAD],archived[k] if k in archived else new[k]) for k in CONTROLS}
    wrong_below=bool(new[LEAD]["wrong_nll"]<np.log(7))
    return archived,criteria,wrong_below,bool(wrong_below and all(all(v.values()) for v in criteria.values()))

def main(output):
    gate(); old=previous(); failure=failed_replay()
    result={"status":"RTNET_COVARIANCE_ARCHIVE_DIAGNOSTIC","protected_outcomes_read":False,
            "new_human_sources":False,"clean_test_images_read":False,"independent_qualified":False,
            "alphabet_synthesis_paused":True,"development_success":False,"original_replay_admitted":False,
            "exact_physical_transform_verified":False,"prior_density_sha256":OLD_SHA,
            "failed_replay_sha256":FAILURE_SHA,"prior_failed_replay":failure,"lead":LEAD,
            "controls":list(CONTROLS),"archive_comparison_only":True,"reference_replay":{},
            "new_model_fit_performed":False,"cohorts":{}}
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp); paths={}; source={}
        for name,spec in SPECS.items(): paths[name],source[name]=download(root,name,*spec)
        tr,source["train_images"]=get_mnist(root,"train-images-idx3-ubyte.gz")
        tl,source["train_labels"]=get_mnist(root,"train-labels-idx1-ubyte.gz")
        if source!=old["sources"]: raise ValueError("exact source hash mismatch")
        result["sources"]=source
        clean,labels=bank(idx_images(tr,60000),idx_labels(tl,60000))
        images,y,bases,d,s,key_map=source_images(paths)
        mat=loadmat(paths["images"])["mnist"]
        flat=np.concatenate([mat[c][0,0] for c in CONDITIONS],axis=0)
        mean,span,_=background(flat)
        visual={"deformation_exemplar":exemplar(positive(clean),labels,positive(recover(pool(images),mean,span)),True)}
        visual.update(covariance_scores(clean,labels,images,flat))
        sensory={name:{"top1_accuracy":float(np.mean(z.argmax(axis=1)==y)),
                     "class_mean_target_rank":[float((1+(z[y==k]>z[y==k,k,None]).sum(axis=1)).mean()) for k in range(8)]}
                 for name,z in visual.items()}
        a=read_choices(paths["behavior"],key_map,y,bases,d,s)
        args=(a["subject"],s[a["image"]],a["rt"],a["confidence"],a["response"]==y[a["image"]])
        cohorts=[published_sample(*args,apply_accuracy=v) for v in (False,True)]
        if np.any(cohorts[1][0]&~cohorts[0][0]): raise ValueError("cohort relationship")
        recovered={}
        for (keep,meta),n in zip(cohorts,(60,57),strict=True):
            name=meta["accuracy_policy"]; prior=old["cohorts"][name]
            if meta!=prior["inclusion"] or meta["included_readers"]!=n or int(keep.sum())!=n*960:
                raise ValueError("locked inclusion mismatch")
            sub={k:v[keep] for k,v in a.items()}
            p,f=predictions(images,y,bases,d,s,sub,visual,REFERENCE,prior)
            m=summarize(p,f,sub,y,bases,d,s)
            result["reference_replay"][name]=parity({"models":m,"folds":25,"inclusion":meta},
                                                   prior,names=REFERENCE)
            for k in REPLAY: verify_observations(m["uniform"],prior["models"][k])
            recovered[name]=(sub,meta,p,f)
        result["reference_parity_passed"]=all(v["passed"] for v in result["reference_replay"].values())
        if result["reference_parity_passed"]:
            result["new_model_fit_performed"]=True
            result["sensory_diagnostics"]=sensory
            names=tuple(k+"/factorial" for k in visual if k.startswith("cov_"))
            for name,(sub,meta,p,f) in recovered.items():
                q,g=predictions(images,y,bases,d,s,sub,visual,names)
                m=summarize({DEFORM:p[DEFORM],**q},g,sub,y,bases,d,s)
                del m[DEFORM]
                prior=old["cohorts"][name]
                archived,criteria,below,passed=evaluate_against_archive(m,prior)
                result["cohorts"][name]={"models":m,"archived_controls":archived,
                    "folds":25,"inclusion":meta,"sample_summary":sample_summary(sub,y,d,s),
                    "lead_criteria":criteria,"wrong_below_uniform":below,"diagnostic_all_checks_pass":passed,
                    "original_density_development_success":prior["development_success"]}
            result["diagnostic_all_checks_pass"]=all(v["diagnostic_all_checks_pass"] for v in result["cohorts"].values())
        else:
            result["status"]="RTNET_COVARIANCE_ARCHIVE_REFERENCE_FAILED"
            result["diagnostic_all_checks_pass"]=False
    output=Path(output)
    output.write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")
    sha=hashlib.sha256(output.read_bytes()).hexdigest()
    lines=["# RTNet covariance: exact archived-control diagnostic","",
           "Original full replay failed. No original protocol admission, independent qualification or synthesis.",
           "Historical control point metrics are taken from the pinned archive; paired intervals only against replay-verified deformation.",
           "","Result SHA256: "+sha,""]
    for k,v in result["reference_replay"].items():
        lines.append(f"Reference parity {k}: {v['passed']}; max delta {v['max_delta']:.12g}.")
    for name,c in result["cohorts"].items():
        lines.extend(["","## "+name,"","| Model | Source | Full NLL | Wrong NLL | Brier | Severe recall | Worst error | Max error |",
                      "|---|---|---:|---:|---:|---:|---:|---:|"])
        for origin,group in (("archived",c["archived_controls"]),("new",c["models"])):
            for k,m in group.items():
                lines.append(f"| {k} | {origin} | {m['full_nll']:.6f} | {m['wrong_nll']:.6f} | {m['brier']:.6f} | {m['top10_recall']:.3f} | {m['worst_observed_pair']['abs_error']:.6f} | {m['max_pair_abs_error']:.6f} |")
        lines.extend(["","All unchanged development comparisons pass: "+str(c["diagnostic_all_checks_pass"]),""])
    lines.extend(["","Reference replay passed: "+str(result["reference_parity_passed"]),
                  "Diagnostic comparisons all pass: "+str(result["diagnostic_all_checks_pass"]),
                  "Original full-replay admission: False. Independent qualification: False."])
    (output.parent/"REPORT.md").write_text("\n".join(lines)+"\n")
    print("RESULT_SHA256",sha)

if __name__=="__main__":
    import sys
    main(sys.argv[1])
