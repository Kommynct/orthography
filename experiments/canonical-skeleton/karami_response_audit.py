"""Diagnose response-code parity on the already exposed experiment-1 development rows only."""
import json
import re
import sys
import tempfile
import zipfile
from pathlib import Path

import numpy as np

from karami_design import (ROOT, LINK, ZIP_SHA, FIG_ID, FIG_SIZE, FIG_MD5,
                           acquire, source, require, blob, digest)
from karami_calibration import load_certified, development_mask, validate_source
from karami_conjunction import target

FAILED=ROOT/"results/karami-calibration/karami-calibration-20261213-01/source.json"
FAILED_BLOB="636455dfa5b4424ffa32a1b2b0809d0f28a948e9"
FAILED_SHA="4f8bd2ef8fffc2f9c361a1e539570e6915a09a021027e3f630d06d1ff43a690f"
N=39816
ACCURACY_LABELS=("0","1","2","nan","other")
CHOICE_LABELS=("0","1","2","3","nan","other")

def failed_pin():
    raw=FAILED.read_bytes()
    require(blob(raw)==FAILED_BLOB and digest(raw)==FAILED_SHA,"failed calibration pin")
    j=json.loads(raw)
    require(j["status"]=="KARAMI_CALIBRATION_PARTIAL" and j["stage"]=="development_choices"
            and j["errors"]==[{"stage":"development_choices","exception":"ValueError","check":"response accuracy parity"}]
            and j["human_outcome_values_read"] and j["source_design_linkage_verified"]
            and j["exposed_experiments"]==[1] and j["selected_development_opportunities"]==N
            and not j["held_outcomes_read"] and not j["transfer_outcomes_read"]
            and not j["protected_outcomes_read"],"failed exposure pin")
    return j

def selector(design):
    a=design[(design[:,0]==1)&development_mask(design)]
    require(len(a)==N and np.all(a[:,0]==1) and np.all(a[:,3]==6)
            and np.all(a[:,8]==0) and len(np.unique(a[:,1]))==N,"exposed selector")
    return a

def categories(v,n):
    out=np.full(len(v),n+1,dtype=np.int64)
    for k in range(n):
        out[v==k]=k
    out[np.isnan(v)]=n
    return out

def summarize(values,targets):
    require(values.shape==(len(targets),2) and np.all(np.isin(targets,[0,1,2,3])),"audit shape")
    r,acc=values.T
    ri=categories(r,4)
    ai=categories(acc,3)
    table=np.zeros((4,6,5),dtype=np.int64)
    np.add.at(table,(targets,ri,ai),1)
    require(int(table.sum())==len(targets),"audit count parity")
    # Candidate bit-order checks are diagnostics, not an authorization to
    # remap choices according to which accuracy column happens to agree.
    comparisons={}
    for name,choice in (("source_code",ri),("swap_two_bits",np.array([0,2,1,3,4,5])[ri])):
        correct=choice==targets
        valid=ri<4
        comparisons[name]={}
        for convention,c,w in (("documented_1_correct_2_incorrect",1,2),
                               ("reversed_2_correct_1_incorrect",2,1),
                               ("binary_1_correct_0_incorrect",1,0),
                               ("binary_0_correct_1_incorrect",0,1)):
            supported=valid&((ai==c)|(ai==w))
            agree=supported&((correct&(ai==c))|(~correct&(ai==w)))
            comparisons[name][convention]={"supported":int(supported.sum()),"agree":int(agree.sum()),
                    "disagree":int((supported&~agree).sum()),"unsupported":int((~supported).sum())}
    return {"rows":len(values),"target_choice_accuracy_counts":table.tolist(),
            "choice_counts":table.sum(axis=(0,2)).tolist(),"accuracy_counts":table.sum(axis=(0,1)).tolist(),
            "diagnostic_agreement":comparisons}

def audit_choices(src,design,report):
    a=selector(design)
    raw=src["MainChoiceData"][0,0]
    ids=a[:,1]
    require(np.all((ids>=0)&(ids<len(raw))),"exposed row bounds")
    report["human_outcome_values_read"]=True
    report["selected_exposed_opportunities"]=len(a)
    # Only this exact already-exposed index set is accessed. No individual
    # choice or accuracy values, reader-level outcomes, or source IDs exported.
    v=raw[ids,5:7]
    t=target(a)
    report["aggregate"]=summarize(v,t)
    report["by_training_day"]={str(day):summarize(v[a[:,4]==day],t[a[:,4]==day])
                               for day in np.unique(a[:,4])}

def static_accuracy_statements(path):
    j=json.loads(LINK.read_bytes())
    names={"mixedGLM_on_Choice.m","RLDVmodel.m","RLmodel_compare_Exps_fig_4.m","RL_MixedChannel.m"}
    result={}
    # Bounded exact source expressions only; no code execution or author fits.
    with zipfile.ZipFile(path) as z:
        byhash={digest(x.filename.encode()):x for x in z.infolist() if not x.is_dir()}
        for m in j["karami"]["members"]:
            name=m.get("source_name")
            if name not in names:
                continue
            raw=z.read(byhash[m["path_sha256"]])
            require(len(raw)==m["bytes"] and digest(raw)==m["sha256"],"static program pin")
            lines=[]
            for i,s in enumerate(raw.decode("utf-8-sig").splitlines(),1):
                s=s.strip()
                if not s or len(s)>180 or len(re.findall(r"\d+(?:\.\d+)?",s))>8:
                    continue
                if re.search(r"(?i)\b(?:acc(?:uracy)?\w*|correct\w*|reward\w*|Chc|BiS|RiS)\b|(?:CDSP|ChoiceData|CDs)\s*\([^)]*[,;]\s*(?:6|7)\b",s):
                    if re.fullmatch(r"[\w\s.,:;=+\-*/\\()\[\]{}<>&|~^!?@'%]+",s):
                        lines.append({"line":i,"text":s})
            result[name]={"sha256":m["sha256"],"lines":lines}
    require(set(result)==names,"static program membership")
    return result

def inspect(dest):
    report={"status":"KARAMI_EXPOSED_RESPONSE_AUDIT_PARTIAL","stage":"pins","errors":[],
            "failed_calibration_blob":FAILED_BLOB,"human_outcome_values_read":False,
            "new_outcomes_read":False,"held_outcomes_read":False,"transfer_outcomes_read":False,
            "protected_outcomes_read":False,"independent_qualified":False,"model_fit":False,
            "selected_exposed_opportunities":0,"accuracy_labels":list(ACCURACY_LABELS),
            "choice_labels":list(CHOICE_LABELS),"target_labels":[0,1,2,3]}
    try:
        failed_pin()
        a,_,original,grid=load_certified()
        selector(a)
        report["stage"]="source_verification"
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"source.zip"
            acquire(f"https://api.figshare.com/v2/file/download/{FIG_ID}",p,FIG_SIZE,sha256=ZIP_SHA,md5=FIG_MD5)
            src=source(p)
            validate_source(src,original,grid)
            report["source_zip_sha256"]=ZIP_SHA
            report["source_design_linkage_verified"]=True
            report["static_accuracy_statements"]=static_accuracy_statements(p)
            report["stage"]="exposed_response_audit"
            audit_choices(src,a,report)
        report["status"]="KARAMI_EXPOSED_RESPONSE_AUDIT_ONLY"
        report["stage"]="complete"
    except Exception as exc:
        known={"failed calibration pin","failed exposure pin","exposed selector","audit shape","audit count parity",
               "exposed row bounds","static program pin","static program membership"}
        report["errors"].append({"stage":report["stage"],"exception":type(exc).__name__,
            "check":str(exc) if isinstance(exc,ValueError) and str(exc) in known else None})
    (dest/"source.json").write_text(json.dumps(report,indent=2,allow_nan=False)+"\n")

if __name__=="__main__":
    inspect(Path(sys.argv[1]))
