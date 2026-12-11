"""Outcome-blind geometry-scale transfer between TWO EXPOSED task families.

Only the conditional wrong-choice channel is compared across families.
Correctness, omission and all behavioral measurements remain task-specific.
No protected human files, frozen prescore or generator code are touched.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
from collections import defaultdict
from pathlib import Path

import numpy as np
from scipy.optimize import minimize_scalar
from scipy.special import expit, logsumexp

import task_fusion_v1 as v1

HERE = Path(__file__).resolve().parent
PROTOCOL = HERE / "TASK_FUSION_V2_PROTOCOL.json"
V1_RESULT = HERE / "results/task-fusion-v1/exposed-comparison.json"
V1_RESULT_BLOB = "ecf49941128b62be8b73ec920229334a6e822a1f"
MODELS = (
    "raw_separate", "iqr_separate", "iqr_shared", "iqr_equal_family",
    "iqr_transfer_collins_to_sable", "iqr_transfer_sable_to_collins",
    "rank_separate", "rank_shared", "uniform_wrong",
)
SOURCE_ORDER = ("collins", "sable")
MIN_PAIR_OPPORTUNITIES = 10
BOOTSTRAPS = 2000
SEED = 18602
BETA_LIMIT = 30.


def source_scale(e: v1.Evidence) -> dict:
    """IQR units determined only by target geometry and offered alternatives."""
    seen = set()
    scales = []
    collapsed = 0
    for episode in e.episodes:
        choices = tuple(sorted(j for j in episode.offered if j != episode.target))
        key = (episode.target, choices)
        if key in seen:
            continue
        seen.add(key)
        ds = np.asarray([e.distances[episode.target, j] for j in choices])
        spread = float(np.quantile(ds, .75) - np.quantile(ds, .25))
        if not math.isfinite(spread) or spread < 0:
            raise ValueError("nonfinite geometric scale")
        if spread <= 1e-10:
            collapsed += 1
        else:
            scales.append(spread)
    if not seen or len(scales) <= len(seen)/2:
        raise ValueError("ABSTAIN: insufficient geometric rival dispersion")
    scale = float(np.median(scales))
    if scale <= 1e-10:
        raise ValueError("ABSTAIN: degenerate geometric normalization")
    return {"scale":scale,"distinct_offer_sets":len(seen),
            "collapsed_offer_sets":collapsed,"geometry_only":True}


def rival_features(e: v1.Evidence, episode: v1.Episode,
                   mode: str, source_iqr: float) -> np.ndarray:
    if mode not in ("raw", "iqr", "rank"):
        raise ValueError("unknown geometry feature")
    v = np.asarray([e.distances[episode.target, j]
                    for j in episode.offered if j != episode.target],dtype=float)
    if len(v) < 2 or not np.all(np.isfinite(v)):
        raise ValueError("insufficient offered wrong rivals")
    if mode == "raw":
        return v
    if mode == "iqr":
        if not 0 < source_iqr < math.inf:
            raise ValueError("invalid geometry-only normalization")
        return v/source_iqr
    # Midranks are determined only by the actual offered geometry, not choices.
    less = (v[None, :] < v[:, None]).sum(axis=1)
    equal = (v[None, :] == v[:, None]).sum(axis=1)
    return (less + .5*(equal-1))/(len(v)-1)


def _terms(e: v1.Evidence, rows: list[v1.Episode],mode: str,scale: float) -> tuple:
    out = []
    for item in rows:
        if item.wrong == 0:
            continue
        f = rival_features(e,item,mode,scale)
        c = np.asarray([item.counts[k] for k,j in enumerate(item.offered)
                        if j != item.target],dtype=float)
        out.append((f,c,item.wrong,float(np.dot(c,f))))
    if not out:
        raise ValueError("ABSTAIN: source has no actual wrong choices")
    return tuple(out)


def _loss(terms: tuple,beta: float) -> float:
    if not math.isfinite(beta) or beta < 0 or beta > BETA_LIMIT:
        raise ValueError("invalid conditional error temperature")
    return math.fsum(w*float(logsumexp(-beta*f))+beta*c_f
                     for f,c,w,c_f in terms)


def _minimize(function) -> float:
    fit = minimize_scalar(function,bounds=(0.,BETA_LIMIT),method="bounded",
                          options={"xatol":1e-8,"maxiter":200})
    if not fit.success or not math.isfinite(fit.fun):
        raise ValueError("conditional wrong temperature optimizer failed")
    return float(fit.x)


def fit_beta(terms: tuple) -> float:
    return _minimize(lambda b:_loss(terms,float(b)))


def shared_beta(ta: tuple,tb: tuple,*,equal_family:bool=False) -> float:
    if equal_family:
        na=sum(w for _,_,w,_ in ta)
        nb=sum(w for _,_,w,_ in tb)
        if na<=0 or nb<=0:
            raise ValueError("missing source-family errors")
        return _minimize(lambda b:_loss(ta,float(b))/na+_loss(tb,float(b))/nb)
    return _minimize(lambda b:_loss(ta,float(b))+_loss(tb,float(b)))


def conditional_predict(e: v1.Evidence, episode: v1.Episode,
                        risk: tuple[float,float],beta:float,
                        mode: str,scale:float) -> np.ndarray:
    if beta < 0 or beta > BETA_LIMIT or not math.isfinite(beta):
        raise ValueError("unfitted/invalid beta")
    p_wrong = float(expit(risk[0]-risk[1]*v1.nearest(e,episode)))
    f = rival_features(e,episode,mode,scale)
    rivals = np.exp(-beta*f-logsumexp(-beta*f))
    p = np.zeros(len(episode.offered),dtype=float)
    positions = [k for k,j in enumerate(episode.offered) if j != episode.target]
    p[positions] = p_wrong*rivals
    p[episode.offered.index(episode.target)] = 1.-p_wrong
    if not np.isclose(p.sum(),1.,atol=1e-10) or np.any(p<0):
        raise ValueError("invalid task-specific multinomial likelihood")
    return p


def omission_from_train(rows: list[v1.Episode]) -> float:
    """Beta(1/2,1/2) estimate for a distinct no-response event per task."""
    total = sum(x.presentations for x in rows)
    missing = sum(x.presentations-x.responses for x in rows)
    if not total or missing < 0:
        raise ValueError("invalid opportunity schedule")
    return (missing+.5)/(total+1.)


def _wilson(k:int,n:int) -> tuple[float,float]:
    if n<1 or not 0<=k<=n:
        raise ValueError("wrong-directed opportunities")
    z=1.96
    p=k/n
    d=1+z*z/n
    c=(p+z*z/(2*n))/d
    s=z/d*math.sqrt(p*(1-p)/n+z*z/(4*n*n))
    return max(0.,c-s),min(1.,c+s)


class Accumulator:
    """Keeps per-reader aggregates only transiently; publishes no reader records."""
    def __init__(self,e:v1.Evidence):
        self.e=e
        self.reader={}
        self.observed=defaultdict(int)
        self.expected=defaultdict(float)
        self.offers=defaultdict(int)
        self.omitted=0
        self.presentations=0

    def observe(self,item:v1.Episode,p:np.ndarray,omission:float) -> None:
        actual=np.asarray(item.counts,dtype=float)
        n=item.responses
        missing=item.presentations-n
        if not 0<omission<1 or not np.all(np.isfinite(p)):
            raise ValueError("invalid predicted omission/choice probabilities")
        q=np.maximum(p,1e-300)
        right=item.offered.index(item.target)
        wrong=np.asarray([actual[k] if k!=right else 0.
                          for k in range(len(p))],dtype=float)
        rec=self.reader.setdefault(item.reader,{"responses":0,"wrong":0,
                    "loss":0.,"wrong_loss":0.,"brier":0.,
                    "expected_wrong":0.,"presentations":0,"omission_loss":0.})
        rec["responses"]+=n
        rec["wrong"]+=item.wrong
        rec["expected_wrong"]+=n*(1.-p[right])
        rec["loss"]-=float(np.dot(actual,np.log(q)))
        rec["brier"]+=n*(1.+float(np.dot(p,p)))-2.*float(np.dot(actual,p))
        rec["presentations"]+=item.presentations
        rec["omission_loss"]-=n*math.log1p(-omission)+missing*math.log(omission)
        if item.wrong:
            rec["wrong_loss"]-=float(np.dot(wrong,np.log(q/(1.-p[right]))))
        self.presentations+=item.presentations
        self.omitted+=missing
        for j,rival in enumerate(item.offered):
            if rival==item.target:
                continue
            key=(item.target,rival)
            self.observed[key]+=int(actual[j])
            self.expected[key]+=float(n*p[j])
            self.offers[key]+=n

    def summary(self)->dict:
        if len(self.reader)!=self.e.readers:
            raise ValueError("incomplete held reader coverage")
        n=sum(v["responses"] for v in self.reader.values())
        wrong=sum(v["wrong"] for v in self.reader.values())
        if n<=0 or wrong<=0 or len(self.observed)==0:
            raise ValueError("insufficient human response evidence")
        metric={
            "responses":n,"wrong":wrong,"presentations":self.presentations,
            "omissions":self.omitted,
            "full_choice_nll":sum(v["loss"] for v in self.reader.values())/n,
            "conditional_wrong_nll":sum(v["wrong_loss"] for v in self.reader.values())/wrong,
            "multiclass_brier":sum(v["brier"] for v in self.reader.values())/n,
            "reader_wrong_rate_mae":float(np.mean([
                abs(v["wrong"]-v["expected_wrong"])/v["responses"]
                for v in self.reader.values() if v["responses"]>0])),
            "observed_wrong_rate":wrong/n,
            "predicted_wrong_rate":sum(v["expected_wrong"] for v in self.reader.values())/n,
            "omission_nll_per_presentation":sum(v["omission_loss"] for v in self.reader.values())/self.presentations,
            "directed_pair_l1_per_response":sum(abs(self.observed[k]-self.expected[k])
                                              for k in self.offers)/n,
        }
        eligible=[]
        for (i,j),opp in self.offers.items():
            if opp<MIN_PAIR_OPPORTUNITIES:
                continue
            actual=self.observed[(i,j)]
            low,high=_wilson(actual,opp)
            eligible.append(((i,j),actual,opp,self.expected[(i,j)],low,high))
        observed=sorted(eligible,key=lambda x:(-x[4],-x[1]/x[2],x[0]))
        predicted=sorted(eligible,key=lambda x:(-x[3]/x[2],x[0]))
        real_nonzero=sum(v[1]>0 for v in eligible)
        metric["tail"]={
            "min_directed_pair_opportunities":MIN_PAIR_OPPORTUNITIES,
            "supported_pairs":len(eligible),"supported_nonzero_wrong_pairs":real_nonzero,
            "top10_recall":len(set(v[0] for v in observed[:10])&
                               set(v[0] for v in predicted[:10]))/10.
                            if real_nonzero>=10 else None,
            "top10_count_coverage":(sum(self.observed[x[0]] for x in predicted[:10])/
                                    max(1,sum(self.observed[x[0]] for x in observed[:10]))
                                    if real_nonzero>=10 else None),
            "worst_observed_pair":{
                "target":self.e.labels[observed[0][0][0]],
                "chosen":self.e.labels[observed[0][0][1]],
                "count":observed[0][1],"opportunities":observed[0][2],
                "observed_risk":observed[0][1]/observed[0][2],
                "predicted_risk":observed[0][3]/observed[0][2],
                "marginal_wilson95":[observed[0][4],observed[0][5]],
                } if observed else None,
            "uncertainty_note":"Marginal Wilson bands ignore reader clustering and simultaneous pair selection; top10 descriptive, not frozen acceptance."
        }
        return metric


def reader_bootstrap(a:Accumulator,b:Accumulator,seed:int=SEED)->dict:
    """Paired whole-reader conditional-on-fits differences A minus B."""
    ids=sorted(set(a.reader)&set(b.reader))
    if len(ids)!=a.e.readers or len(ids)!=b.e.readers:
        raise ValueError("not identical held readers")
    g=np.random.default_rng(seed+(0 if a.e.name=="collins" else 1))
    idx=g.integers(0,len(ids),size=(BOOTSTRAPS,len(ids)))
    n=np.asarray([a.reader[r]["responses"] for r in ids],dtype=float)
    w=np.asarray([a.reader[r]["wrong"] for r in ids],dtype=float)
    delta_full=np.asarray([a.reader[r]["loss"]-b.reader[r]["loss"] for r in ids])
    delta_wrong=np.asarray([a.reader[r]["wrong_loss"]-b.reader[r]["wrong_loss"] for r in ids])
    if any(a.reader[r]["responses"]!=b.reader[r]["responses"] or
           a.reader[r]["wrong"]!=b.reader[r]["wrong"] for r in ids):
        raise ValueError("reader paired outcomes not matched")
    full=delta_full[idx].sum(axis=1)/n[idx].sum(axis=1)
    wrong_n=w[idx].sum(axis=1)
    wrong_loss=np.divide(delta_wrong[idx].sum(axis=1),wrong_n,
                         out=np.full(len(idx),np.nan),where=wrong_n>0)
    if not np.all(np.isfinite(wrong_loss)):
        raise ValueError("bootstrap wrong-choice support lost")
    return {
        "full_nll_delta_ci95":[float(x) for x in np.quantile(full,[.025,.975])],
        "conditional_wrong_nll_delta_ci95":[float(x) for x in np.quantile(wrong_loss,[.025,.975])],
        "interval_scope":"exposed source readers conditional on fixed folds, never new source families",
    }


def evaluate(experiments: list[v1.Evidence],protocol:dict)->dict:
    if tuple(e.name for e in experiments)!=SOURCE_ORDER:
        raise ValueError("wrong development source set")
    for e in experiments:
        e.validate()
    if tuple(protocol["models"])!=MODELS or protocol["status"]!="EXPOSED_DEVELOPMENT_ONLY":
        raise ValueError("v2 hypothesis/model list not preregistered")
    before=v1.pinned_json(V1_RESULT,V1_RESULT_BLOB)
    if before["status"]!="EXPOSED_DEVELOPMENT_ONLY_NOT_INDEPENDENT":
        raise ValueError("frozen exposed v1 result changed")
    scales={e.name:source_scale(e) for e in experiments}
    accum={name:{e.name:Accumulator(e) for e in experiments} for name in MODELS}
    fit_log=[]
    for held_fold in range(5):
        train=[v1._train(e,held_fold) for e in experiments]
        test=[v1._test(e,held_fold) for e in experiments]
        risks=[v1.fit_error(e,tr) for e,tr in zip(experiments,train)]
        omitted=[omission_from_train(tr) for tr in train]
        terms={}
        for i,e in enumerate(experiments):
            for mode in ("raw","iqr","rank"):
                terms[(e.name,mode)]=_terms(e,train[i],mode,scales[e.name]["scale"])
        raw=[fit_beta(terms[(e.name,"raw")]) for e in experiments]
        # Prove same likelihood and geometry as archived v1, not a new baseline.
        for i,e in enumerate(experiments):
            expected=v1.fit_beta(e,train[i])
            if abs(raw[i]-expected)>2e-4:
                raise ValueError("v1 raw baseline parity failure")
        iqr=[fit_beta(terms[(e.name,"iqr")]) for e in experiments]
        rank=[fit_beta(terms[(e.name,"rank")]) for e in experiments]
        pooled=shared_beta(terms[("collins","iqr")],terms[("sable","iqr")])
        balanced=shared_beta(terms[("collins","iqr")],terms[("sable","iqr")],
                             equal_family=True)
        rank_pool=shared_beta(terms[("collins","rank")],terms[("sable","rank")])
        betas={
            "raw_separate":raw,
            "iqr_separate":iqr,
            "iqr_shared":[pooled,pooled],
            "iqr_equal_family":[balanced,balanced],
            "iqr_transfer_collins_to_sable":[iqr[0],iqr[0]],
            "iqr_transfer_sable_to_collins":[iqr[1],iqr[1]],
            "rank_separate":rank,
            "rank_shared":[rank_pool,rank_pool],
            "uniform_wrong":[0.,0.]
        }
        mode=lambda name:("rank" if name.startswith("rank_") else
                          "raw" if name=="raw_separate" else "iqr")
        fit_log.append({"held_fold":held_fold,"betas":betas,
                        "task_specific_error_coefficients":risks,
                        "task_specific_omission_probs":omitted})
        for i,e in enumerate(experiments):
            if set(x.reader for x in train[i]) & set(x.reader for x in test[i]):
                raise ValueError("reader crossfit leakage")
            for item in test[i]:
                for name in MODELS:
                    p=conditional_predict(e,item,risks[i],betas[name][i],
                                          mode(name),scales[e.name]["scale"])
                    accum[name][e.name].observe(item,p,omitted[i])
    summaries={name:{e.name:accum[name][e.name].summary() for e in experiments}
               for name in MODELS}
    for name in MODELS:
        for e in experiments:
            summaries[name][e.name]["paired_vs_raw_separate"]=reader_bootstrap(
                accum[name][e.name],accum["raw_separate"][e.name])
            summaries[name][e.name]["paired_vs_iqr_separate"]=reader_bootstrap(
                accum[name][e.name],accum["iqr_separate"][e.name])
    # Check selection counts match authoritative exposed experiment totals exactly.
    expected={"collins":(15679,8732,15840,161),"sable":(3400,65,3400,0)}
    for e in experiments:
        m=summaries["raw_separate"][e.name]
        if (m["responses"],m["wrong"],m["presentations"],m["omissions"])!=expected[e.name]:
            raise ValueError("incorrect exposed source opportunities")
        v1m=before["models"]["separate"][e.name]
        if (abs(m["full_choice_nll"]-v1m["full_choice_nll"])>5e-7 or
            abs(m["conditional_wrong_nll"]-v1m["conditional_wrong_nll"])>5e-7 or
            abs(m["multiclass_brier"]-v1m["brier"])>5e-7):
            raise ValueError("v1 source-held baseline score parity failure")
    return {
        "schema":2,"status":"EXPOSED_ONLY_SHARED_PARAMETER_HYPOTHESIS",
        "protocol_sha256":hashlib.sha256(PROTOCOL.read_bytes()).hexdigest(),
        "v1_exposed_result_blob":V1_RESULT_BLOB,
        "source_geometry_normalization":scales,
        "source_lineages":{e.name:{"family":e.family,"task":e.task,"readers":e.readers,
                        "exposure":"DEVELOPMENT_ALREADY_EXPOSED"} for e in experiments},
        "comparisons":summaries,"fold_parameters":fit_log,
        "model_scope":"only conditional wrong-rival parameter crosses task families",
        "same_task_risk_for_all_models":True,
        "protected_outcomes_read":False,
        "independent_qualified":False,
        "solver_qualified":False,"alphabet_synthesis_paused":True,
        "source_family_count_for_generalization":0,
        "exclusions":["German et al. 2023 human response arrays SEALED",
                      "Sable-Meyer 75 protected HOLD participant files NOT OPENED",
                      "Phase186 reserve human outcomes",
                      "Auckland/Pelli/Ominiglot source-only does not supply wrong-identity counts",
                      "binary/pairwise/threshold measurements not converted to rivals"],
    }


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--exposed-development",action="store_true")
    parser.add_argument("--output",type=Path)
    args=parser.parse_args()
    if not args.exposed_development or args.output is None:
        parser.error("explicit --exposed-development and --output required")
    protocol=json.loads(PROTOCOL.read_text())
    result=evaluate([v1.collins_evidence(),v1.sable_evidence()],protocol)
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps(result,sort_keys=True,indent=2)+"\n")
    print(json.dumps({"status":result["status"],
                      "protocol_sha256":result["protocol_sha256"],
                      "source_scales":result["source_geometry_normalization"]},sort_keys=True))
    for name in MODELS:
        m=result["comparisons"][name]
        print(name,*[
            e+":"+str(round(m[e]["conditional_wrong_nll"],7)) for e in SOURCE_ORDER
        ])


if __name__=="__main__":
    main()
