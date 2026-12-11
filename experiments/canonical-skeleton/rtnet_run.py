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
           "confidence_mean_upper_inclusive":3.85,"expected_speed_removed":2,
           "expected_confidence_removed":2,"expected_readers":60,"expected_trials":57600}:
        raise ValueError("unexpected published inclusion rule")
    if cfg.get("design_verified") is not True:
        raise ValueError("physical design source verification incomplete")
    return cfg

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

def published_sample(subject,speed,rt,confidence):
    """Published effective exclusion, not threshold selected to fit outcomes."""
    unique=np.unique(subject)
    rt_excluded=[]
    conf_excluded=[]
    for reader in unique:
        rows=subject==reader
        fast=rows&(speed==1); acc=rows&(speed==0)
        if not fast.any() or not acc.any(): raise ValueError("missing SAT condition")
        if rt[fast].mean()>=rt[acc].mean():
            rt_excluded.append(reader)
    remaining=~np.isin(subject,rt_excluded)
    # Paper reports zero accuracy floor/ceiling exclusions. Original
    # preregistration source is tracked separately; no invented cutoff.
    for reader in unique:
        rows=(subject==reader)&remaining
        if rows.any() and confidence[rows].mean()>3.85:
            conf_excluded.append(reader)
    keep=remaining&~np.isin(subject,conf_excluded)
    return keep,{"archive_readers":len(unique),"speed_instruction_exclusions":len(rt_excluded),
                 "accuracy_exclusions_published":0,
                 "confidence_exclusions":len(conf_excluded),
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
    with tempfile.TemporaryDirectory() as temp:
        root=Path(temp); paths={}; sources={}
        for name,(ident,size,sha) in SPECS.items():
            paths[name],sources[name]=download(root,name,ident,size,sha)
        images,y,bases,d,s,key_map=source_images(paths)
        a=read_choices(paths["behavior"],key_map,y,bases,d,s)
        keep,summary=published_sample(a["subject"],s[a["image"]],a["rt"],a["confidence"])
        print("INCLUSION_COUNTS",json.dumps(summary),flush=True)
        if (summary["speed_instruction_exclusions"]!=2 or summary["confidence_exclusions"]!=2
                or summary["included_readers"]!=60 or summary["included_trials"]!=57600):
            raise ValueError("published inclusion count mismatch; no model fitting")
        a={k:v[keep] for k,v in a.items()}
        sample=sample_summary(a,y,d,s)
        out=evaluate(images,y,bases,d,s,a["image"],a["subject"],a["response"],a["repeat"])
        out.update({"sources":sources,"source_manifest":cfg,"inclusion":summary,
                    "sample_summary":sample,"selected_identity_rows":len(a["image"]),
                    "omissions":0,"participant_response_values_examined":True,
                    "protected_outcomes_read":False})
    Path(output).write_text(json.dumps(out,indent=2,allow_nan=False)+"\n")
    print("RESULT_SHA256",hashlib.sha256(Path(output).read_bytes()).hexdigest())

if __name__=="__main__":
    import sys
    main(sys.argv[1])
