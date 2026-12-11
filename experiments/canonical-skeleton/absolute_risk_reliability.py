"""Nonfitting absolute-risk evidence audit; only original exposed Sable DEV."""
from __future__ import annotations
import argparse
import hashlib
import json
import math
from pathlib import Path
import numpy as np
import task_fusion_v1 as v1
from representation_complement import encode_result

HERE=Path(__file__).resolve().parent
PROTOCOL=HERE/"ABSOLUTE_RISK_RELIABILITY_PROTOCOL.md"
RESULT=HERE/"results/representation-complement/representation-complement-crossed-exportfix-20261211/results.json"
RESULT_BLOB="c29087188895154f2cc77ac166fc7d003859aae0"
MODELS=("dino","credit","spatial","energy_credit","energy_spatial","probability_credit","probability_spatial")
LEVELS=(.01,.02,.05,.1)
SEED=18605
SPLITS=1000
ALPHA=.05


def kl(x,p):
    if not 0<=x<=1 or not 0<p<1:
        raise ValueError("invalid Bernoulli KL")
    return (x*math.log(x/p) if x else 0.)+((1-x)*math.log((1-x)/(1-p)) if x<1 else 0.)


def interval(k,n,m=1,alpha=ALPHA):
    if not 0<=k<=n or n<=0 or m<1 or not 0<alpha<1:
        raise ValueError("invalid interval input")
    x=k/n
    b=math.log(2*m/alpha)/n
    if k==0:return 0.,-math.expm1(-b)
    if k==n:return math.exp(-b),1.
    a,c=0.,x
    for _ in range(60):
        mid=(a+c)/2
        if kl(x,mid)>b:a=mid
        else:c=mid
    lower=a
    a,c=x,1.
    for _ in range(60):
        mid=(a+c)/2
        if mid>=1 or kl(x,mid)>b:c=mid
        else:a=mid
    return lower,c


def required_zero_support(m,upper,alpha=ALPHA):
    if m<1 or not 0<upper<1 or not 0<alpha<1:
        raise ValueError("invalid design input")
    return math.ceil(math.log(alpha/(2*m))/math.log1p(-upper))


def counts_by_reader(e):
    n=len(e.labels)
    offered=np.zeros((e.readers,n,n),dtype=np.int64)
    observed=np.zeros_like(offered)
    seen=set()
    for ep in e.episodes:
        key=(ep.reader,ep.target)
        if key in seen or ep.responses!=1 or ep.presentations!=1:
            raise ValueError("expected one complete decision per reader-target")
        seen.add(key)
        offered[ep.reader,ep.target,list(ep.offered)]+=1
        observed[ep.reader,ep.target,list(ep.offered)]+=np.array(ep.counts)
    if len(seen)!=e.readers*n or np.any(observed>offered):
        raise ValueError("incomplete or invalid reader-target schedule")
    return offered,observed


def positive_rank(n,k,eligible):
    ix=np.flatnonzero(eligible & (k>0))
    if not len(ix):return ix
    p=k[ix]/n[ix]
    z=1.96
    lower=(p+z*z/(2*n[ix])-z*np.sqrt(p*(1-p)/n[ix]+z*z/(4*n[ix]**2)))/(1+z*z/n[ix])
    return ix[np.lexsort((ix,-p,-lower))]


def split_summary(offers,errors,left,right):
    if set(left)&set(right) or len(set(left)|set(right))!=len(offers):
        raise ValueError("non-disjoint or incomplete split")
    na,nb=offers[left].sum(axis=0),offers[right].sum(axis=0)
    ka,kb=errors[left].sum(axis=0),errors[right].sum(axis=0)
    eligible=(na>=5)&(nb>=5)
    a,b=positive_rank(na,ka,eligible),positive_rank(nb,kb,eligible)
    row={"eligible":int(eligible.sum()),"positive_a":len(a),"positive_b":len(b),
         "eligible_errors_a":int(ka[eligible].sum()),"eligible_errors_b":int(kb[eligible].sum()),
         "top1_agree":bool(a[0]==b[0]) if len(a) and len(b) else None}
    for name,rank,k,n in (("a_to_b",a,kb,nb),("b_to_a",b,ka,na)):
        if len(rank):
            j=rank[0]
            row[name]={"pair":int(j),"opportunities":int(n[j]),"errors":int(k[j]),"risk":float(k[j]/n[j])}
        else:row[name]=None
    if len(a)>=10 and len(b)>=10:
        top_a,top_b=a[:10],b[:10]
        overlap=len(set(top_a)&set(top_b))
        row["top10"]={"intersection":overlap,"recall":overlap/10,"jaccard":overlap/(20-overlap),
                      "a_to_b_coverage":float(kb[top_a].sum()/kb[eligible].sum()),
                      "b_to_a_coverage":float(ka[top_b].sum()/ka[eligible].sum()),
                      "random_expected_intersection":100/eligible.sum()}
    else:row["top10"]=None
    return row


def describe(x):
    v=np.asarray(x,dtype=float)
    return {"n":int(len(v)),"mean":float(v.mean()),
            "q025_q50_q975":np.quantile(v,[.025,.5,.975]).tolist()} if len(v) else {"n":0,"mean":None,"q025_q50_q975":None}


def main_run():
    e=v1.sable_evidence()
    if len(e.episodes)!=3400 or e.readers!=50 or len(e.labels)!=68 or sum(x.wrong for x in e.episodes)!=65:
        raise ValueError("unexpected exposed inventory")
    old=v1.pinned_json(v1.ROOT/"phase164/results.json",v1.RESULTS_164_BLOB)
    result=v1.pinned_json(RESULT,RESULT_BLOB)
    if result["protected_outcomes_read"] or result["independent_qualified"] or result["strong_lead"] or result["labels"]!=list(e.labels):
        raise ValueError("unexpected archived result")
    off,obs=counts_by_reader(e)
    n=off.sum(axis=0);k=obs.sum(axis=0)
    if {str(i):int(v) for i,v in enumerate(n.ravel()) if v}!=old["offers"] or {str(i):int(v) for i,v in enumerate(k.ravel()) if v}!=old["observed"]:
        raise ValueError("archive count parity failed")
    for a in (off,obs):
        for i in range(68):a[:,i,i]=0
    off=off.reshape(50,-1);obs=obs.reshape(50,-1)
    n=off.sum(axis=0);k=obs.sum(axis=0)
    if n.sum()!=17000 or k.sum()!=65 or n.max()>50:
        raise ValueError("wrong-rival opportunity parity failed")
    eligible=np.flatnonzero(n>=10);m=len(eligible)
    if m!=499:raise ValueError("supported pair parity failed")
    source=result["results"]["crossed"]["metrics"]
    predictions={}
    for name in MODELS:
        pred={}
        for i,j,count,actual,expected in source[name]["pair_table"]:
            ix=i*68+j
            if count!=n[ix] or actual!=k[ix] or not 0<=expected<=count:
                raise ValueError("archived prediction opportunity parity failed")
            pred[ix]=expected/count
        if set(pred)!=set(np.flatnonzero(n)):
            raise ValueError("incomplete archived pair predictions")
        predictions[name]=pred
    pairs=[]
    for j in eligible:
        lo,hi=interval(int(k[j]),int(n[j]),m)
        pairs.append({"target":int(j//68),"rival":int(j%68),"offers":int(n[j]),"errors":int(k[j]),
                      "observed":float(k[j]/n[j]),"simultaneous95":[lo,hi],
                      "zero_error_marginal_upper95":-math.expm1(math.log(.05)/int(n[j])) if k[j]==0 else None,
                      "predictions":{name:p[j] for name,p in predictions.items()}})
    zeros=[r for r in pairs if r["errors"]==0]
    comparison={}
    for name in MODELS:
        lower=[r for r in pairs if r["predictions"][name]<r["simultaneous95"][0]]
        upper=[r for r in pairs if r["predictions"][name]>r["simultaneous95"][1]]
        comparison[name]={"below_interval":len(lower),"above_interval":len(upper),
                          "below_pairs":[[r["target"],r["rival"]] for r in lower],
                          "above_pairs":[[r["target"],r["rival"]] for r in upper]}
    rng=np.random.default_rng(SEED)
    rows=[];fixed={"16_to_8":[],"8_to_16":[]}
    for _ in range(SPLITS):
        p=rng.permutation(50);left,right=p[:25],p[25:]
        rows.append(split_summary(off,obs,left,right))
        for name,j in (("16_to_8",16*68+8),("8_to_16",8*68+16)):
            na,nb=int(off[left,j].sum()),int(off[right,j].sum())
            ka,kb=int(obs[left,j].sum()),int(obs[right,j].sum())
            fixed[name].append([na,ka,nb,kb])
    top10=[r["top10"] for r in rows if r["top10"] is not None]
    fixed_summary={}
    for name,v in fixed.items():
        x=np.asarray(v)
        ix=(x[:,0]>=5)&(x[:,2]>=5)
        a=x[ix,1]/x[ix,0];b=x[ix,3]/x[ix,2]
        fixed_summary[name]={"splits_supported_both":int(ix.sum()),"a_risk":describe(a),"b_risk":describe(b),
                             "absolute_difference":describe(abs(a-b)),"both_nonzero_fraction":float(np.mean((a>0)&(b>0))) if len(a) else None}
    summary={k:describe([r[k] for r in rows if r[k] is not None]) for k in ("eligible","positive_a","positive_b","eligible_errors_a","eligible_errors_b","top1_agree")}
    summary["top10_valid_splits"]=len(top10)
    summary["top10"]={k:describe([r[k] for r in top10]) for k in ("intersection","recall","jaccard","a_to_b_coverage","b_to_a_coverage","random_expected_intersection")}
    summary["selected_top1_other_half_risk"]={name:describe([r[name]["risk"] for r in rows if r[name] is not None]) for name in ("a_to_b","b_to_a")}
    return {"status":"EXPOSED_ABSOLUTE_RISK_RELIABILITY","protocol_sha256":hashlib.sha256(PROTOCOL.read_bytes()).hexdigest(),
            "phase164_blob":v1.RESULTS_164_BLOB,"representation_blob":RESULT_BLOB,
            "support":{"readers":50,"responses":3400,"wrong":65,"wrong_offers":17000,
                       "offered_pairs":int((n>0).sum()),"support_ge10":m,"nonzero_supported":m-len(zeros),
                       "errors_covered":int(k[eligible].sum()),"opportunity_quantiles":describe(n[eligible]),
                       "zero_pairs":len(zeros),"zero_upper_above":{str(level):sum(r["simultaneous95"][1]>level for r in zeros) for level in LEVELS}},
            "simultaneous_interval_note":"Bernoulli KL Chernoff inversion with union bound across fixed supported pair set, conditional independent readers, actual offers; no iid trial or pair independence assumption. Not a model p-value.",
            "support_design":{str(m0):{str(l):required_zero_support(m0,l) for l in LEVELS} for m0 in (1,499,1260)},
            "historical_prediction_comparison":comparison,"pairs":pairs,"split_seed":SEED,"splits":rows,"split_summary":summary,
            "fixed_historical_pairs":fixed_summary,"fixed_pair_split_columns":["offers_a","errors_a","offers_b","errors_b"],"fixed_pair_splits":fixed,
            "split_note":"Repeated disjoint within-split readers; splits overlap across iterations. Quantiles descriptive, not independent source inference.",
            "protected_outcomes_read":False,"independent_qualified":False,"solver_qualified":False,"alphabet_synthesis_paused":True}

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--exposed-development",action="store_true")
    parser.add_argument("--output",type=Path,required=True)
    args=parser.parse_args()
    if not args.exposed_development:parser.error("explicit exposed-only request required")
    d=main_run()
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(encode_result(d))
