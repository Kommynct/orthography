"""RTNet development acquisition gate and published-sample baseline evaluation."""
import csv
import hashlib
import json
from pathlib import Path
import tempfile
from collections import Counter
import numpy as np
from scipy.io import loadmat

from rtnet_source_audit import SPECS, HEADER, download
from rtnet_schedule_audit import CONDITIONS, condition, design_rows, linkage, hashes
from rtnet_evaluate import evaluate
from rtnet_methods_audit import Paper, get as get_paper
import re

HERE=Path(__file__).resolve().parent
SOURCE_MANIFEST=HERE/"RTNET_EVAL_SOURCE.json"

def checked_json(rel,sha):
    raw=(HERE/rel).read_bytes()
    if hashlib.sha256(raw).hexdigest()!=sha: raise ValueError("source manifest hash mismatch")
    return json.loads(raw)

def gate():
    cfg=json.loads(SOURCE_MANIFEST.read_text())
    if (cfg["status"]!="RTNET_DEVELOPMENT_ONLY_LOCKED" or cfg["protected"]!="never_read"
            or cfg["orientation"]!="F" or cfg["mnist_index"]!="test-one-based"):
        raise ValueError("RTNet evaluation not source-certified")
    docs={name:checked_json(item["path"],item["sha256"]) for name,item in cfg["manifests"].items()}
    s,g,m=docs["schedule"],docs["geometry"],docs["methods"]
    if not (s["linkage"]["exact_join_verified"] and s["linkage"]["rows"]==61440
            and s["linkage"]["readers"]==64 and s["linkage"]["distinct_base_ids"]==480
            and g["base_index_unique"] and g["orientation"]["verified"]
            and g["orientation"]["winner"]=="F" and not m["participant_outcomes_accessed"]):
        raise ValueError("source verification failed")
    if not all(doc.get("protected_outcomes_read") is False for doc in docs.values()):
        raise ValueError("protected-source boundary failure")
    if cfg["effective_inclusion"]!={"speed_mean_rt_strictly_faster":True,
           "accuracy_min_inclusive":0.55,"accuracy_max_inclusive":0.95,
           "confidence_mean_lower_inclusive":1.3,"confidence_mean_upper_inclusive":3.85,
           "primary_accuracy_policy":"published_zero_exclusions",
           "sensitivity_accuracy_policy":"literal_preregistered_thresholds",
           "expected_primary_readers":60,"expected_sensitivity_readers":57}:
        raise ValueError("unexpected published inclusion rule")
    if cfg.get("design_verified") is not True:
        raise ValueError("physical design source verification incomplete")
    if docs["design"]["status"]!="RTNET_DESIGN_SOURCE_ONLY" or docs["design"]["participant_outcomes_accessed"]:
        raise ValueError("design source verification failed")
    return cfg

def verify_noise_methods():
    raw,_=get_paper()
    paper=Paper(); paper.feed(raw.decode("utf-8",errors="replace"))
    items=[]; trims=[]
    for para in paper.paragraphs:
        for sentence in re.split(r"(?<=[.!?])\s+(?=[A-Z])",para):
            if len(sentence)<=500 and re.search(r"uniform noise|uniform distribution|normalized.{0,80}(?:image|pixel|intensity)|(?:image|pixel|intensity).{0,80}normalized",sentence,re.I):
                items.append(sentence)
            if len(sentence)<=500 and re.search(r"Tukey|interquartile|RT outlier|reaction time outlier",sentence,re.I):
                trims.append(sentence)
    if not items or not any(re.search(r"uniform noise|uniform distribution",x,re.I) for x in items):
        raise ValueError("published physical noise method not verified")
    return {"source_sha256":hashlib.sha256(raw).hexdigest(),"noise_method_inspection":list(dict.fromkeys(items))[:8],
            "rt_trim_method_inspection":list(dict.fromkeys(trims))[:4],
            "choice_analysis":"All valid selected identities retained. Untrimmed descriptive RT; no RT-likelihood or published RT-trimming reproduction."}

def source_images(paths):
    m=loadmat(paths["images"])["mnist"]
    flat=[]; y=[]; d=[]; s=[]; labels={}; pixel_hashes={}
    keys={}
    for diff,sat,index,subject,stim,rep,base in design_rows(paths["behavior"]):
        k=(condition(diff,sat),int(index))
        v=(int(base),int(stim))
        if k in keys and keys[k]!=v: raise ValueError("inconsistent source keys")
        keys[k]=v
    bases=[]; map_keys={}
    for ci,c in enumerate(CONDITIONS):
        x=m[c][0,0]; lab=m[c+"_label"][0,0].reshape(-1)
        if x.shape!=(120,65536) or x.dtype!=np.uint8 or len(lab)!=120:
            raise ValueError("source image layout changed")
        labels[c]=lab
        pixel_hashes[c]=hashes(x)
        for i in range(120):
            k=(c,i+1)
            if keys[k][1]!=lab[i]: raise ValueError("target mismatch")
            bases.append(keys[k][0]); map_keys[k]=ci*120+i
        # Verified column-major ordering per stored image vector.
        field=x.reshape(120,256,256).transpose(0,2,1)[:,86:170,86:170]
        flat.append(field.astype(np.float64)/255.)
        y.extend(lab.astype(int)-1)
        d.extend([int(c.startswith("difficult"))]*120)
        s.extend([int("speed_focus" in c)]*120)
    l=linkage(paths["behavior"],labels,pixel_hashes)
    if not (l["exact_join_verified"] and l["rows"]==61440 and l["readers"]==64
            and l["complete_repeat_pairs"]==30720 and len(set(bases))==480):
        raise ValueError("verified schedule differs from archive")
    return np.concatenate(flat),np.asarray(y),np.asarray(bases),np.asarray(d),np.asarray(s),map_keys

def read_choices(path,key_map,y,bases,d,s):
    fields={k:[] for k in ("image","subject","response","repeat","rt","confidence","confidence_rt")}
    with path.open(encoding="utf-8-sig",newline="") as f:
        rdr=csv.DictReader(f)
        if rdr.fieldnames!=HEADER: raise ValueError("behavior schema changed")
        for i,row in enumerate(rdr,2):
            try:
                c=condition(row["difficulty"],row["sat"])
                k=key_map[c,int(row["image_index"])]
                subject=int(row["subject"]); r=int(row["response"])-1
                rep=int(row["repeat"]); stim=int(row["stim"])-1
                correct=int(row["correct"]); base=int(row["mnist_index"])
                rt=float(row["resp_rt"]); conf=int(row["confidence"]); crt=float(row["conf_rt"])
                if not (1<=subject<=64 and 0<=r<8 and rep in (0,1) and stim==y[k]
                        and base==bases[k] and correct==int(r==stim)
                        and 1<=conf<=4 and np.isfinite(rt) and rt>=0
                        and np.isfinite(crt) and crt>=0):
                    raise ValueError("invalid task field")
            except (ValueError,TypeError,KeyError,OverflowError) as exc:
                raise ValueError(f"invalid response or missing task field at CSV row {i}") from exc
            for name,value in zip(fields,(k,subject,r,rep,rt,conf,crt)):
                fields[name].append(value)
    a={k:np.asarray(v) for k,v in fields.items()}
    if len(a["image"])!=61440 or len(set(a["subject"]))!=64:
        raise ValueError("unexpected archived sample")
    if set(Counter(a["subject"]).values())!={960}:
        raise ValueError("unexpected reader trial count")
    return a

def published_sample(subject,speed,rt,confidence,correct,*,apply_accuracy=True):
    """Two locked cohorts: literal thresholds or reported zero accuracy removals."""
    unique=np.unique(subject)
    rt_excluded=[]
    acc_excluded=[]
    conf_low=[]
    conf_high=[]
    for reader in unique:
        rows=subject==reader
        fast=rows&(speed==1); acc=rows&(speed==0)
        if not fast.any() or not acc.any(): raise ValueError("missing SAT condition")
        if rt[fast].mean()>=rt[acc].mean():
            rt_excluded.append(reader)
    remaining=~np.isin(subject,rt_excluded)
    for reader in unique:
        rows=(subject==reader)&remaining
        if rows.any() and not 0.55<=correct[rows].mean()<=0.95:
            acc_excluded.append(reader)
    if apply_accuracy:
        remaining &= ~np.isin(subject,acc_excluded)
    for reader in unique:
        rows=(subject==reader)&remaining
        if not rows.any(): continue
        avg=confidence[rows].mean()
        if avg<1.3: conf_low.append(reader)
        elif avg>3.85: conf_high.append(reader)
    keep=remaining&~np.isin(subject,conf_low+conf_high)
    return keep,{"archive_readers":len(unique),"speed_instruction_exclusions":len(rt_excluded),
                 "accuracy_exclusions":len(acc_excluded) if apply_accuracy else 0,
                 "literal_accuracy_violations_after_speed":len(acc_excluded),
                 "accuracy_policy":"literal_preregistered_thresholds" if apply_accuracy else "published_zero_exclusions",
                 "confidence_floor_exclusions":len(conf_low),
                 "confidence_ceiling_exclusions":len(conf_high),
                 "included_readers":int(len(np.unique(subject[keep]))),
                 "included_trials":int(keep.sum())}

def sample_summary(a,y,d,s):
    idx=a["image"]
    result={}
    for dd in (0,1):
        for ss in (0,1):
            ix=(d[idx]==dd)&(s[idx]==ss)
            result[f"noise{dd}_speed{ss}"]={"n":int(ix.sum()),
                "accuracy":float(np.mean(a["response"][ix]==y[idx[ix]])),
                "mean_response_rt_archive_units":float(a["rt"][ix].mean()),
                "mean_confidence":float(a["confidence"][ix].mean()),
                "mean_confidence_rt_archive_units":float(a["confidence_rt"][ix].mean())}
    return result

def main(output):
    cfg=gate()
    method_extra=verify_noise_methods()
    with tempfile.TemporaryDirectory() as temp:
        root=Path(temp); paths={}; sources={}
        for name,(ident,size,sha) in SPECS.items():
            paths[name],sources[name]=download(root,name,ident,size,sha)
        images,y,bases,d,s,key_map=source_images(paths)
        a=read_choices(paths["behavior"],key_map,y,bases,d,s)
        args=(a["subject"],s[a["image"]],a["rt"],a["confidence"],a["response"]==y[a["image"]])
        primary,summary=published_sample(*args,apply_accuracy=False)
        sensitivity,strict=published_sample(*args,apply_accuracy=True)
        print("INCLUSION_COUNTS",json.dumps({"published_rule_reconstruction":summary,
                                            "literal_threshold_sensitivity":strict}),flush=True)
        for cohort,expected_n,expected_acc in ((summary,60,0),(strict,57,3)):
            if (cohort["speed_instruction_exclusions"]!=2
                or cohort["accuracy_exclusions"]!=expected_acc
                or cohort["literal_accuracy_violations_after_speed"]!=3
                or cohort["confidence_floor_exclusions"]!=0
                or cohort["confidence_ceiling_exclusions"]!=2
                or cohort["included_readers"]!=expected_n
                or cohort["included_trials"]!=expected_n*960):
                raise ValueError("locked cohort reconstruction mismatch; no model fitting")
        if np.any(sensitivity&~primary):
            raise ValueError("sensitivity cohort not subset of primary")
        def evaluate_cohort(keep,cohort):
            sub={k:v[keep] for k,v in a.items()}
            sample=sample_summary(sub,y,d,s)
            print("SAMPLE_SUMMARY",json.dumps({"cohort":cohort["accuracy_policy"],"conditions":sample}),flush=True)
            result=evaluate(images,y,bases,d,s,sub["image"],sub["subject"],sub["response"],sub["repeat"])
            result.update({"inclusion":cohort,"sample_summary":sample,
                           "selected_identity_rows":len(sub["image"]),"omissions":0})
            return result
        out=evaluate_cohort(primary,summary)
        print("PRIMARY_COMPLETE",json.dumps(out["lead_comparison"]),flush=True)
        other=evaluate_cohort(sensitivity,strict)
        out.update({"sources":sources,"source_manifest":cfg,
                    "method_extra":method_extra,"participant_response_values_examined":True,
                    "protected_outcomes_read":False,"sensitivity":other,
                    "cohort_limitations":{
                        "published_membership_verified":False,
                        "primary":"Source-reported zero accuracy removals; reproduces counts, not certified identical reader membership.",
                        "sensitivity":"Literal preregistered accuracy thresholds, published modified confidence ceiling; not a fully original preregistered sample.",
                        "overlap_readers":int(len(np.unique(a["subject"][primary&sensitivity]))),
                        "folds":"Hash-balanced reader folds recomputed within each cohort. Cohort differences are descriptive, not paired.",
                        "selection":"No model-performance-based cohort selection."}})
    output=Path(output)
    output.write_text(json.dumps(out,indent=2,allow_nan=False)+"\n")
    digest=hashlib.sha256(output.read_bytes()).hexdigest()
    compact={"status":out["status"],"inclusion":out["inclusion"],"sample_summary":out["sample_summary"],
             "lead_comparison":out["lead_comparison"],"folds":out["folds"],"result_sha256":digest,
             "method_extra":out["method_extra"],"cohort_limitations":out["cohort_limitations"],"models":{},
             "sensitivity":{"inclusion":out["sensitivity"]["inclusion"],"sample_summary":out["sensitivity"]["sample_summary"],
                            "lead_comparison":out["sensitivity"]["lead_comparison"],"models":{}}}
    keys=("full_nll","wrong_nll","brier","observed_error","predicted_error","top10_recall",
          "top10_error_coverage","worst_observed_pair","max_pair_abs_error","pair_l1",
          "zero_observed_expected_errors","directional_asymmetry_mae","repeat",
          "reader_calibration","base_calibration","target_calibration","condition_calibration")
    for cohort,destination in ((out,compact),(out["sensitivity"],compact["sensitivity"])):
      for name,m in cohort["models"].items():
        entry={k:m[k] for k in keys}
        entry["conditions"]={c:{k:v[k] for k in keys[:12]} for c,v in m["conditions"].items()}
        if "paired_vs_conventional" in m: entry["paired_vs_conventional"]=m["paired_vs_conventional"]
        if "fold_fits" in m:
            entry["fit_diagnostics"]={"boundary_fits":sum(f["boundary"] for f in m["fold_fits"]),
                "min_fisher_eigenvalue":min(min(f["fisher_eigenvalues"]) for f in m["fold_fits"]),
                "parameter_median":np.median([f["parameters"] for f in m["fold_fits"]],axis=0).tolist()}
        destination["models"][name]=entry
    (output.parent/"summary.json").write_text(json.dumps(compact,indent=2,allow_nan=False)+"\n")
    lines=["# RTNet crossed development evaluation — nonqualifying","",f"60 readers, {out['trial_count']} actual choices, {out['folds']} crossed folds. No protected outcomes; synthesis paused.","",
           "Full results SHA256: "+digest,"","| Model | Full NLL | Wrong NLL | Brier | Top10 recall | Worst pair abs. error | Max pair error |","|---|---:|---:|---:|---:|---:|---:|"]
    for name,m in compact["models"].items():
        lines.append(f"| {name} | {m['full_nll']:.6f} | {m['wrong_nll']:.6f} | {m['brier']:.6f} | {m['top10_recall']:.3f} | {m['worst_observed_pair']['abs_error']:.6f} | {m['max_pair_abs_error']:.6f} |")
    lines.extend(["","Fixed lead success: "+str(out["lead_comparison"]["development_success"]),"",
                  "Primary membership is a published-rule reconstruction, not independently confirmed exact reader membership.",
                  "Literal accuracy-threshold sensitivity: 57 readers, 54,720 choices; no cohort chosen based on performance.","",
                  "| Sensitivity model | Full NLL | Wrong NLL | Brier | Top10 recall | Max pair error |","|---|---:|---:|---:|---:|---:|"])
    for name,m in compact["sensitivity"]["models"].items():
        lines.append(f"| {name} | {m['full_nll']:.6f} | {m['wrong_nll']:.6f} | {m['brier']:.6f} | {m['top10_recall']:.3f} | {m['max_pair_abs_error']:.6f} |")
    lines.extend(["","All fit diagnostics, directed risks and condition results in summary.json/results.json. Familiar digits; no independent qualification."])
    (output.parent/"REPORT.md").write_text("\n".join(lines)+"\n")
    print("RESULT_SHA256",digest)

if __name__=="__main__":
    import sys
    main(sys.argv[1])
