"""Development-reader training choices only; held/transfer outcomes never indexed."""
import io
import json
import sys
import tempfile
from pathlib import Path

import numpy as np

from karami_design import (ROOT, COLS, LEVELS, ZIP_SHA, FIG_ID, FIG_SIZE, FIG_MD5,
                           acquire, source, raw_projection, require, blob, digest, geometry)
from karami_replay import load_prior, diagnostic, certify, SCENARIOS
from karami_conjunction import MODELS, target, fit, freeze

DESIGN=ROOT/"results/karami-design/karami-design-20261213-06"
REPORT_BLOB="aa6aaafc64339a1e7eb5c074725c9e330c689257"
REPORT_SHA="40a4574323571960ad17fa1ca437ad3271e9380d146e870e649203b47a5c5130"
DESIGN_BLOB="948b4b2d02349d622c7ec9fddeb8cd0c1f95517a"
DESIGN_SHA="a145472c3d07e5f6a068d638bf61c0b7c699ac64981cadc3f36989f55434bd57"
ROW_SHA="791fbbccd20f1d99fd43c78dbd6393d0b566248c08c38e3b02cf56bc109fe4ff"
SCENARIO_SHA="e2133603d85e48bf87c2d74ae824cd7257bd3747b9d813ebbcaa6a087de609fb"
DEV_COUNTS={1:39816,2:34884}
HELD_PRED_ROWS=69156
RESPONSE_AUDIT=ROOT/"results/karami-response-audit/karami-response-audit-20261213-01/source.json"
RESPONSE_AUDIT_BLOB="e59daca0df02e21704b91ed2b988cffd8c5d20e6"


def certify_accuracy_encoding():
    raw=RESPONSE_AUDIT.read_bytes()
    require(blob(raw)==RESPONSE_AUDIT_BLOB,"response audit pin")
    j=json.loads(raw)
    require(j["status"]=="KARAMI_EXPOSED_RESPONSE_AUDIT_ONLY" and j["source_design_linkage_verified"]
            and j["selected_exposed_opportunities"]==DEV_COUNTS[1] and not j["new_outcomes_read"]
            and not j["held_outcomes_read"] and not j["transfer_outcomes_read"] and not j["protected_outcomes_read"],
            "response audit scope")
    lines=j["static_accuracy_statements"]["mixedGLM_on_Choice.m"]
    require(lines["sha256"]=="c9de0808ead7bc34a68bf32779914cb29cf0efeeee5e8fa5551e001f879496c0"
            and {"BiS=de2bi2(Chc(:,2));RiS=de2bi2(Chc(:,3));","Acc=double(BiS==RiS);"}
            .issubset({v["text"] for v in lines["lines"]}),"source equality definition")
    a=j["aggregate"]["diagnostic_agreement"]["source_code"]["binary_1_correct_0_incorrect"]
    require(a=={"supported":DEV_COUNTS[1],"agree":DEV_COUNTS[1],"disagree":0,"unsupported":0},
            "exposed binary parity")
    return True


def load_certified():
    raw=(DESIGN/"source.json").read_bytes()
    require(blob(raw)==REPORT_BLOB and digest(raw)==REPORT_SHA,"certification report pin")
    j=json.loads(raw)
    require(j["status"]=="KARAMI_DESIGN_ONLY" and not j["errors"] and
            not j["human_outcome_values_read"] and not j["protected_outcomes_read"] and
            not j["response_columns_selected"] and j["columns"]==list(COLS) and
            j["schedule_scenarios"]==list(SCENARIOS),"certification status")
    raw=(DESIGN/"design.npz").read_bytes()
    require(blob(raw)==DESIGN_BLOB and digest(raw)==DESIGN_SHA and j["design"]["sha256"]==DESIGN_SHA,"certified design pin")
    with np.load(io.BytesIO(raw),allow_pickle=False) as z:
        require(set(z.files)=={"design","levels","stimulus_grid","prior_scenarios"},"certified keys")
        a=z["design"]; sc=z["prior_scenarios"]; grid=z["stimulus_grid"]
        require(np.array_equal(z["levels"],LEVELS),"level parity")
    require(a.shape==(143856,11) and a.dtype==np.int64 and digest(a.tobytes())==ROW_SHA and
            sc.shape==(3,len(a)) and sc.dtype==np.int64 and digest(sc.tobytes())==SCENARIO_SHA,
            "certified row/scenario pin")
    require(np.array_equal(a[:,9],sc[0]) and np.all(sc[:,a[:,3]==6]==sc[0,a[:,3]==6]),"training scenario parity")
    original,original_grid=load_prior()
    require(np.array_equal(grid,original_grid),"certified grid parity")
    coords=geometry(grid)
    for exp in (1,2):
        q=a[:,0]==exp
        eligible,_=diagnostic(original[original[:,0]==exp],coords)
        aa,ss,meta=certify(eligible,coords)
        require(np.array_equal(a[q],aa) and np.array_equal(sc[:,q],ss) and j["experiments"][exp-1]==meta,
                "certification replay parity")
        require(int(np.sum(q&development_mask(a)))==DEV_COUNTS[exp],"development count")
    require(int((~development_mask(a)).sum())==HELD_PRED_ROWS,"prediction row count")
    return a,sc,original,grid

def development_mask(a):
    return (a[:,3]==6)&(a[:,8]==0)

def validate_source(a,original,grid):
    require(np.array_equal(a["STIM"],grid),"source grid parity")
    # Reproduce all archived design rows, including source-excluded and psychometric
    # design columns, before indexing ANY response or accuracy value.
    for exp in (1,2):
        i=exp-1
        raw=a["MainChoiceData"][0,i]
        design=raw_projection(exp,raw,a["ExcludedSubjects"][0,i],a["TrainingBlock_IX"][0,i])
        require(np.array_equal(design,original[original[:,0]==exp]),"source row linkage")
    j=json.loads((ROOT/"results/karami-design/karami-design-20261213-03/source.json").read_bytes())
    require(a["source_statements"]==j["source_statements"],"source response mapping statements")
    return True

def decode_selected(values,targets):
    require(values.shape==(len(targets),2),"selected shape")
    r,acc=values.T
    valid=np.isin(r,[0,1,2,3])
    # Original source code uses the same target/response bit decoder. The
    # exposed auxiliary accuracy field is 1/0, not the README 1/2. Keep
    # the selected identity unchanged; fail closed on any other convention.
    missing=np.isnan(r)&np.isnan(acc)
    require(np.all(valid|missing),"unrecognized response or omission")
    require(np.array_equal(acc[valid],(r[valid]==targets[valid]).astype(float)),"response accuracy parity")
    choices=np.full(len(r),-1,dtype=np.int64)
    choices[valid]=r[valid].astype(np.int64)
    return choices

def development_choices(source_data,design,report):
    mask=development_mask(design)
    out=np.full(int(mask.sum()),-1,dtype=np.int64)
    dev=design[mask]
    for exp in (1,2):
        m=dev[:,0]==exp
        rows=dev[m]
        require(len(rows)==DEV_COUNTS[exp] and np.all(rows[:,3]==6) and np.all(rows[:,8]==0),"development-only selector")
        raw=source_data["MainChoiceData"][0,exp-1]
        ids=rows[:,1]
        require(np.all((ids>=0)&(ids<len(raw))) and len(np.unique(ids))==len(ids),"source row selector")
        # Record exposure before selecting values; never export trial choices.
        report["human_outcome_values_read"]=True
        report["exposed_experiments"].append(exp)
        report["selected_development_opportunities"]+=len(rows)
        out[m]=decode_selected(raw[ids,5:7],target(rows))
    return out

def inspect(dest):
    report={"status":"KARAMI_CALIBRATION_PARTIAL","stage":"certified_design","errors":[],
            "human_outcome_values_read":False,"held_outcomes_read":False,"transfer_outcomes_read":False,
            "protected_outcomes_read":False,"independent_qualified":False,"exposed_experiments":[],
            "selected_development_opportunities":0,"design_blob":DESIGN_BLOB,"design_sha256":DESIGN_SHA,
            "scenarios":list(SCENARIOS),"models":list(MODELS),"columns":list(COLS),
            "choice_order":"color MSB, orientation LSB; codes 0,1,2,3"}
    try:
        certify_accuracy_encoding()
        report["response_audit_blob"]=RESPONSE_AUDIT_BLOB
        report["accuracy_check"]="binary target-response equality; original selected identity unchanged"
        a,sc,original,grid=load_certified()
        report["stage"]="source_verification"
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"source.zip"
            acquire(f"https://api.figshare.com/v2/file/download/{FIG_ID}",p,FIG_SIZE,sha256=ZIP_SHA,md5=FIG_MD5)
            src=source(p)
            validate_source(src,original,grid)
            report["source_zip_sha256"]=ZIP_SHA
            report["source_design_linkage_verified"]=True
            report["stage"]="development_choices"
            y=development_choices(src,a,report)
            del src
        mask=development_mask(a)
        dev=a[mask]
        ok=y>=0
        report["development"]=[{"experiment":exp,"opportunities":int(np.sum(dev[:,0]==exp)),
            "valid":int(np.sum((dev[:,0]==exp)&ok)),"omissions":int(np.sum((dev[:,0]==exp)&~ok))}
            for exp in (1,2)]
        require(all(x["valid"]>0 for x in report["development"]),"development valid support")
        report["stage"]="fit"
        train=dev[ok]; yy=y[ok]
        b0,m0=fit(train,train[:,9],yy,False)
        b1,m1=fit(train,train[:,9],yy,True,np.r_[b0,np.zeros(12)])
        require(m1["objective"]<=m0["objective"]+1e-10,"nested objective parity")
        report["fits"]={MODELS[0]:m0,MODELS[1]:m1}
        report["stage"]="prediction_freeze"
        pred=a[~mask]; priors=sc[:,~mask]
        lp=freeze(pred,priors,(b0,b1))
        require(np.all(lp[:,:,pred[:,3]==6]==lp[0:1,:,pred[:,3]==6]) or
                np.allclose(lp[:,:,pred[:,3]==6],lp[0:1,:,pred[:,3]==6],rtol=0,atol=1e-12),
                "held training scenario prediction parity")
        path=dest/"predictions.npz"
        np.savez_compressed(path,design=pred,prior_scenarios=priors,logp=lp,parameters_independent=b0,parameters_mixed=b1)
        report["predictions"]={"sha256":digest(path.read_bytes()),"shape":list(lp.shape),
            "logp_sha256":digest(lp.tobytes()),"design_rows_sha256":digest(pred.tobytes()),
            "scenario_sha256":digest(priors.tobytes()),"rows":len(pred),
            "phase_partition_counts":{str(exp):{str(ph):[int(np.sum((pred[:,0]==exp)&(pred[:,3]==ph)&(pred[:,8]==h)))
                 for h in (0,1)] for ph in (5,6,7,8)} for exp in (1,2)}}
        report["status"]="KARAMI_DEVELOPMENT_FIT_HELD_PREDICTIONS_FROZEN"
        report["stage"]="complete"
    except Exception as exc:
        # Error labels are fixed in our checks; never print mixed-source values.
        known={"response audit pin","response audit scope","source equality definition","exposed binary parity","certification report pin","certification status","certified design pin","certified keys","level parity",
               "certified row/scenario pin","training scenario parity","certified grid parity","certification replay parity",
               "development count","prediction row count","source grid parity","source row linkage","source response mapping statements",
               "development-only selector","source row selector","selected shape","unrecognized response or omission","response accuracy parity",
               "development valid support","optimizer convergence","nested objective parity","held training scenario prediction parity",
               "feature shape","feature support","fit choice support","freeze shape","prediction normalization"}
        report["errors"].append({"stage":report["stage"],"exception":type(exc).__name__,
                                  "check":str(exc) if isinstance(exc,ValueError) and str(exc) in known else None})
    (dest/"source.json").write_text(json.dumps(report,indent=2,allow_nan=False)+"\n")

if __name__=="__main__":
    inspect(Path(sys.argv[1]))
