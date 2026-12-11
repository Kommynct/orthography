"""Checked Yeaton task response adapter and crossed development evaluation."""
import csv,hashlib,json,tempfile
from pathlib import Path
from collections import Counter
import numpy as np
from yeaton_schedule_audit import (SOURCES,STRINGS,FIELDS,TASKS,ALL_TASKS,OFFSETS,integer,
    target_position,cue_consistent,stimulus_strings,audit_experiment,download)
from yeaton_binding import (IDENTITIES,R,DIAG,MODELS,CUES,response_code,design,structure,
    likelihood,fit,recovery)
from rtnet_choice import balanced_folds
from rtnet_evaluate import paired_bootstrap

EXPECTED={"1A":(99,39600),"1B":(100,40000),"2":(97,38800),"3":(99,19800)}

def read_rows(exp,path,strings):
    keys=set(); rows=[]; readers=set()
    with path.open(encoding="utf-8-sig",newline="") as f:
        rdr=csv.reader(f); header=next(rdr)
        if len(header)!=len(set(header)) or not set(FIELDS+("subjectInput",)).issubset(header):
            raise ValueError("response schema mismatch")
        ix=[header.index(k) for k in FIELDS]; ri=header.index("subjectInput")
        for row in rdr:
            if len(row)!=len(header): raise ValueError("malformed record")
            completed,reader,task,block,trial,tid,cid,cue,string,x=(row[i] for i in ix)
            if completed!="yes" or not string or (exp=="3" and tid=="101") or task not in ALL_TASKS:
                continue
            pos=target_position(exp,cue,cid); offset=OFFSETS[integer(x)]
            key=(reader,integer(block),integer(trial))
            if (not reader or task not in TASKS[exp] or string not in strings or key in keys
                    or not cue_consistent(exp,cue,pos,offset) or (task.startswith("fix") and offset)
                    or abs(offset) not in (0,2 if exp=="1A" else 4)):
                raise ValueError("response schedule mismatch")
            keys.add(key); readers.add(reader)
            rows.append(((exp,task,string,pos-1,offset),exp+"|"+reader,response_code(row[ri])))
    if (len(readers),len(rows))!=EXPECTED[exp]: raise ValueError("locked cohort mismatch")
    return rows

def metrics(p,letters,j,r,latent=None):
    n=len(r); i=np.arange(n)
    y=DIAG[letters[i,j]]
    pr=p[i,r]; py=p[i,y]; wrong=r!=y
    if not (n and np.isfinite(p).all() and np.allclose(p.sum(axis=1),1)):
        raise ValueError("invalid held probabilities")
    cat={}
    def category(name,mask):
        obs=mask[i,r].mean()
        pred=(p*mask).sum(axis=1).mean()
        cat[name]={"observed":float(obs),"predicted":float(pred),"count":int(mask[i,r].sum())}
        return mask
    correct=np.zeros((n,R),bool); correct[i,y]=True
    in_string=np.zeros((n,R),bool)
    for k in range(5): in_string[i,DIAG[letters[:,k]]]=True
    inventory=np.zeros((n,R),bool); inventory[:,DIAG]=True
    category("correct",correct)
    intr=category("wrong_in_string",in_string&~correct)
    category("absent_inventory",inventory&~in_string)
    outside=np.zeros((n,R),bool); outside[:,:26]=True
    category("outside_inventory",outside&~inventory)
    for label,k in (("nonsingle",26),("omission",27),("invalid",28)):
        mask=np.zeros((n,R),bool); mask[:,k]=True; category(label,mask)
    distances={}
    for delta in (-4,-3,-2,-1,1,2,3,4):
        valid=(j+delta>=0)&(j+delta<5)
        ii=i[valid]; rr=DIAG[letters[ii,j[valid]+delta]]
        distances[str(delta)]={"opportunities":int(valid.sum()),
             "observed_count":int((r[ii]==rr).sum()),"predicted_count":float(p[ii,rr].sum())}
    pairs=[]
    for a in DIAG:
        sel=y==a
        if not sel.any(): continue
        for b in range(26):
            if a==b: continue
            o=float(np.mean(r[sel]==b)); q=float(p[sel,b].mean())
            pairs.append({"target":chr(a+65),"response":chr(b+65),"n":int(sel.sum()),
                          "observed":o,"predicted":q,"abs_error":abs(o-q)})
    cal=[]; risk=1-py
    for lo,hi in zip((0,.05,.1,.2,.4,.6,.8),(.05,.1,.2,.4,.6,.8,1.000001)):
        sel=(risk>=lo)&(risk<hi)
        if sel.any(): cal.append({"lo":lo,"hi":hi,"n":int(sel.sum()),
                                   "observed":float(wrong[sel].mean()),"predicted":float(risk[sel].mean())})
    out={"n":n,"full_nll":float(-np.log(pr).mean()),
         "wrong_nll":float(-np.log(pr[wrong]/(1-py[wrong])).mean()) if wrong.any() else None,
         "brier":float(((p*p).sum(axis=1)-2*pr+1).mean()),
         "categories":cat,"intrusion_distances":distances,"calibration":cal,
         "max_directed_pair_error":max(v["abs_error"] for v in pairs),
         "worst_observed_pair":max(pairs,key=lambda v:v["observed"]),"directed_pairs":pairs}
    if latent is not None:
        out["modeled_off_target_source_intrusion_probability"]=float((latent*intr).sum()/n)
        out["modeled_target_source_intrusion_probability"]=float(((p-latent)*intr).sum()/n)
    return out

def evaluate(cells,data,ix,reader,r):
    letters,j,_,cue,context=data
    rf=balanced_folds(reader,"yeaton-reader",5)
    sf=balanced_folds(np.array([c[2] for c in cells]),"yeaton-string",5)
    counts=np.zeros((5,len(cells),R),dtype=int)
    np.add.at(counts,(rf,ix,r),1)
    total=counts.sum(axis=0)
    out={}; pred_base=None
    for model in MODELS:
        pred=np.full((5,len(cells),R),np.nan); latent=np.zeros_like(pred); diags=[]
        for a in range(5):
            for b in range(5):
                c=total-counts[a]; c[sf==b]=0
                Q,g,diag=fit(data,c,model)
                query=sf==b
                p,l=likelihood(tuple(v[query] for v in data),model,Q,g,True)
                pred[a,query]=p; latent[a,query]=l
                diags.append({"reader_fold":a,"string_fold":b,**diag})
        p=pred[rf,ix]; l=latent[rf,ix]
        m=metrics(p,letters[ix],j[ix],r,l)
        m["fold_fits"]=diags
        m["cue_metrics"]={}
        for k,name in enumerate(CUES):
            z=cue[ix]==k
            mm=metrics(p[z],letters[ix[z]],j[ix[z]],r[z],l[z])
            m["cue_metrics"][name]={v:mm[v] for v in ("n","full_nll","wrong_nll","brier","categories")}
        if model=="identity": pred_base=p
        else: m["paired_vs_identity"]=paired_bootstrap(p,pred_base,DIAG[letters[ix,j[ix]]],r,
                                                       reader,np.array([cells[k][2] for k in ix]),1000)
        out[model]=m
        print("MODEL_COMPLETE",model,m["full_nll"],flush=True)
    return out,sf,counts

def transfer(cells,data,ix,r,sf,counts):
    exp=np.array([c[0] for c in cells]); total=counts.sum(axis=0)
    letters,j,_,cue,context=data
    result={}
    for e in EXPECTED:
        selected=exp[ix]==e; mask=np.zeros(len(r),bool)
        predictions={m:np.full((len(r),R),np.nan) for m in MODELS}
        for b in range(5):
            train=(exp!=e)&(sf!=b)&(total.sum(axis=1)>0)
            query=(exp==e)&(sf==b)&np.isin(context,np.unique(context[train]))
            sel=query[ix]; mask|=sel
            if not sel.any(): continue
            c=total.copy(); c[~train]=0
            for m in MODELS:
                Q,g,_=fit(data,c,m)
                pred=likelihood(tuple(v[query] for v in data),m,Q,g)
                where=np.flatnonzero(query); lookup=np.full(len(cells),-1,dtype=int)
                lookup[where]=np.arange(len(where))
                predictions[m][sel]=pred[lookup[ix[sel]]]
        coverage=int(mask.sum())
        result[e]={"eligible":coverage,"scheduled":int(selected.sum()),"models":{}}
        if coverage:
            for m,p in predictions.items():
                v=metrics(p[mask],letters[ix[mask]],j[ix[mask]],r[mask])
                result[e]["models"][m]={k:v[k] for k in ("full_nll","wrong_nll","brier","categories")}
    return result

def main(output):
    result={"status":"YEATON_CONTEXTUAL_DEVELOPMENT_ONLY","participant_response_values_examined":True,
            "demographics_examined":False,"protected_outcomes_read":False,
            "alphabet_synthesis_paused":True,"independent_qualified":False,
            "published_membership_verified":False,"sources":{}}
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp); paths={}; allrows=[]
        st,result["sources"]["strings"]=download(root,"strings",*STRINGS)
        strings=stimulus_strings(st)
        for exp,spec in SOURCES.items():
            paths[exp],result["sources"][exp]=download(root,"exp"+exp,*spec)
            audit,_=audit_experiment(exp,paths[exp],strings)
            if not audit["exact_design_verified"] or (audit["readers"],audit["counts"]["valid_design_rows"])!=EXPECTED[exp]:
                raise ValueError("schedule gate failed")
        # From this point outcome values are development-exposed.
        for exp,path in paths.items(): allrows.extend(read_rows(exp,path,strings))
        cells=sorted(set(v[0] for v in allrows)); index={v:i for i,v in enumerate(cells)}
        ix=np.array([index[v[0]] for v in allrows]); reader=np.array([v[1] for v in allrows])
        r=np.array([v[2] for v in allrows])
        if len(r)!=138200 or len(set(reader))!=395: raise ValueError("total cohort mismatch")
        data=design(cells)
        result["sample"]={"n":len(r),"readers":len(set(reader)),"strings":len(strings),"design_cells":len(cells),
                          "response_categories":{str(i):int(n) for i,n in sorted(Counter(r.tolist()).items())}}
        result["recovery"]=recovery(data)
        result["models"],sf,counts=evaluate(cells,data,ix,reader,r)
        result["transfer"]=transfer(cells,data,ix,r,sf,counts)
        total=counts.sum(axis=0)
        result["simple_gate_profile"]=[]
        for g in (0,.05,.1,.2,.35,.5,.7):
            _,_,diag=fit(data,total,"simple",fixed_g=g)
            result["simple_gate_profile"].append({"fixed_gate":g,**diag})
    output=Path(output); output.write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")
    sha=hashlib.sha256(output.read_bytes()).hexdigest()
    compact={k:v for k,v in result.items() if k!="models"}
    compact["models"]={}
    lines=["# Yeaton contextual binding — development only","",
           "Verified schedule cohort; 395 experiment-local readers, 138200 opportunities, 100 strings.",
           "No exact published cohort or deployed font reconstruction. No protected outcomes; no qualification.","",
           "Full result SHA256: "+sha,"",
           "| Model | Full NLL | Wrong NLL | Brier | Intrusion obs | Intrusion pred | Max directed error |",
           "|---|---:|---:|---:|---:|---:|---:|"]
    for name,m in result["models"].items():
        compact["models"][name]={k:v for k,v in m.items() if k not in ("directed_pairs","fold_fits")}
        compact["models"][name]["capped_folds"]=sum(not f["converged"] for f in m["fold_fits"])
        compact["models"][name]["mean_gate_by_context"]=np.mean([f["gates"] for f in m["fold_fits"]],axis=0).tolist()
        lines.append(f"| {name} | {m['full_nll']:.6f} | {m['wrong_nll']:.6f} | {m['brier']:.6f} | {m['categories']['wrong_in_string']['observed']:.6f} | {m['categories']['wrong_in_string']['predicted']:.6f} | {m['max_directed_pair_error']:.6f} |")
    lines.extend(["","See results.json for directed risks, folds, fitted parameters, profiles and conditional transfer.",
                  "Intrusions are response categories, not proven latent position errors."])
    compact["result_sha256"]=sha
    (output.parent/"summary.json").write_text(json.dumps(compact,indent=2,allow_nan=False)+"\n")
    (output.parent/"REPORT.md").write_text("\n".join(lines)+"\n")
    print("RESULT_SHA256",sha)

if __name__=="__main__":
    import sys
    main(sys.argv[1])
