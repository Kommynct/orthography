"""Evidence-only multiclass wrong-identity preflight for the isolated experiment.

This cannot certify provenance, a pre-outcome prediction freeze, observer
generalization, a human learning criterion, or research gate admission.
"""
from __future__ import annotations

import math
from collections import Counter, defaultdict

CHARS = "abcdefghijklmnopqrstuvwxyz0123456789"


def _check_row(row: dict) -> tuple[frozenset[str], frozenset[str]]:
    required=("family","reader","target","chosen","predicted")
    if not isinstance(row,dict) or any(field not in row for field in required):
        raise ValueError("missing family, reader, target, chosen or predicted")
    for field in ("family","reader","target","chosen"):
        if not isinstance(row[field],str) or not row[field]:
            raise ValueError(f"invalid {field}")
    probs=row["predicted"]
    if not isinstance(probs,dict) or len(probs)<3:
        raise ValueError("need explicit multiclass choice probabilities")
    if any(not isinstance(key,str) or not key for key in probs):
        raise ValueError("invalid choice labels")
    meta=row.get("non_identity_choices",[])
    if not isinstance(meta,list) or any(not isinstance(x,str) or not x for x in meta):
        raise ValueError("non_identity_choices must be a list of labels")
    excluded=frozenset(meta)
    labels=frozenset(probs)
    if not excluded.issubset(labels) or row["target"] in excluded:
        raise ValueError("invalid nonidentity response categories")
    if len(labels-excluded)<3:
        raise ValueError("at least three actual identity choices required")
    if row["target"] not in labels or row["chosen"] not in labels:
        raise ValueError("target or chosen identity outside offered choice set")
    if any(type(p) not in (int,float) or not math.isfinite(p) or p<0
           for p in probs.values()):
        raise ValueError("invalid prediction probabilities")
    if not math.isclose(math.fsum(probs.values()),1.,abs_tol=1e-6,rel_tol=1e-5):
        raise ValueError("predictions must sum to one")
    if "trial_id" in row and (not isinstance(row["trial_id"],str)
                             or not row["trial_id"]):
        raise ValueError("invalid trial ID")
    return labels,excluded


def validate_unseen(dev_rows: list[dict], independent_rows: list[dict]) -> None:
    """Audit declared splits; distinct family names cannot prove source independence."""
    if not dev_rows or not independent_rows:
        raise ValueError("development and independent human trials both required")
    seen=set()
    for row in dev_rows+independent_rows:
        _check_row(row)
        if "trial_id" in row:
            # The same trial *design* must be repeated across independent
            # readers. Only a duplicate response within one reader is invalid.
            key=(row["family"],row["reader"],row["trial_id"])
            if key in seen:
                raise ValueError("duplicate reader/trial presentation")
            seen.add(key)
    for field in ("family","reader"):
        development={row[field] for row in dev_rows}
        independent={row[field] for row in independent_rows}
        if development & independent:
            raise ValueError(f"independent evidence shares development {field}")


def _wilson_bounds(successes: int, trials: int, z: float=1.96) -> tuple[float,float]:
    if trials<=0 or not 0<=successes<=trials:
        raise ValueError("invalid binomial opportunities")
    p=successes/trials
    zz=z*z
    denominator=1+zz/trials
    center=(p+zz/(2*trials))/denominator
    spread=(z/denominator)*math.sqrt(p*(1-p)/trials+zz/(4*trials*trials))
    return max(0.,center-spread),min(1.,center+spread)


def _scored_rows(rows: list[dict],top_k: int,min_pair_opportunities: int) -> dict:
    count=len(rows)
    actual: Counter[tuple[str,str,str]]=Counter()
    expected: defaultdict[tuple[str,str,str],float]=defaultdict(float)
    opportunities: Counter[tuple[str,str,str]]=Counter()
    target_offers: Counter[tuple[str,str]]=Counter()
    family_n: Counter[str]=Counter()
    family_wrong: Counter[str]=Counter()
    family_abstain: Counter[str]=Counter()
    family_predicted_wrong: defaultdict[str,float]=defaultdict(float)
    family_predicted_abstain: defaultdict[str,float]=defaultdict(float)
    choice_sizes: defaultdict[str,set[int]]=defaultdict(set)
    full_nll=0.
    wrong_nll=0.
    uniform_full_nll=0.
    uniform_wrong_nll=0.
    n_wrong=n_abstain=0
    predicted_wrong=predicted_abstain=0.
    for row in rows:
        family,target,chosen=row["family"],row["target"],row["chosen"]
        probabilities=row["predicted"]
        _,excluded=_check_row(row)
        family_n[family]+=1
        target_offers[(family,target)]+=1
        choice_sizes[family].add(len(probabilities)-len(excluded))
        full_nll-=math.log(max(1e-12,probabilities[chosen]))
        uniform_full_nll+=math.log(len(probabilities))
        wrong_mass=math.fsum(probabilities[choice] for choice in probabilities
                            if choice!=target and choice not in excluded)
        abstain_mass=math.fsum(probabilities[choice] for choice in excluded)
        predicted_wrong+=wrong_mass
        predicted_abstain+=abstain_mass
        family_predicted_wrong[family]+=wrong_mass
        family_predicted_abstain[family]+=abstain_mass
        for rival,probability in probabilities.items():
            if rival==target or rival in excluded:
                continue
            key=family,target,rival
            opportunities[key]+=1
            expected[key]+=probability
        if chosen in excluded:
            n_abstain+=1
            family_abstain[family]+=1
        elif chosen!=target:
            actual[(family,target,chosen)]+=1
            family_wrong[family]+=1
            n_wrong+=1
            wrong_nll-=math.log(max(1e-12,
                                   probabilities[chosen]/max(1e-12,wrong_mass)))
            uniform_wrong_nll+=math.log(len(probabilities)-len(excluded)-1)
    eligible=[]
    for key,n in opportunities.items():
        if n<min_pair_opportunities:
            continue
        wrong=actual[key]
        lo,hi=_wilson_bounds(wrong,n)
        eligible.append((key,wrong,n,expected[key],lo,hi))
    actual_sorted=sorted((row for row in eligible if row[1]>0),
                         key=lambda x:(-x[4],-x[1]/x[2],-x[1],x[0]))
    predicted_sorted=sorted(eligible,key=lambda x:(-x[3]/x[2],x[0]))
    actual_head=actual_sorted[:top_k]
    predicted_head=predicted_sorted[:top_k]
    # With fewer observed erroneous pairs than k, the empirical top-k is
    # underidentified. Reporting 100% recall on one observed error is invalid.
    sufficient_tail=len(actual_sorted)>=top_k
    recall=(len({row[0] for row in actual_head}
                &{row[0] for row in predicted_head})/top_k
            if sufficient_tail else None)
    outside={row[0] for row in actual_head}
    max_outside_upper=max((row[5] for row in eligible if row[0] not in outside),
                          default=0.)
    tail_separated=(min(row[4] for row in actual_head)>max_outside_upper
                    if sufficient_tail else None)
    def record(item):
        (family,target,rival),wrong,n,predicted,low,high=item
        return {"family":family,"target":target,"chosen":rival,
                "count":wrong,"opportunities":n,
                "observed_risk":round(wrong/n,7),
                "predicted_risk":round(predicted/n,7),
                "expected_count":round(predicted,7),
                "wilson95_lower":round(low,7),
                "wilson95_upper":round(high,7)}
    l1=math.fsum(abs(actual[key]-expected[key])
                 for key in opportunities)/count
    families=[{
        "family":family,"trials":family_n[family],
        "wrong_identity_choices":family_wrong[family],
        "abstentions":family_abstain[family],
        "expected_wrong":round(family_predicted_wrong[family],7),
        "expected_abstentions":round(family_predicted_abstain[family],7),
        "absolute_wrong_risk_error":round(
            abs(family_wrong[family]-family_predicted_wrong[family])/family_n[family],7)
    } for family in sorted(family_n)]
    return {
        "trials":count,"wrong_choices":n_wrong,"abstentions":n_abstain,
        "observed_wrong_rate":round(n_wrong/count,7),
        "predicted_wrong_rate":round(predicted_wrong/count,7),
        "observed_abstention_rate":round(n_abstain/count,7),
        "predicted_abstention_rate":round(predicted_abstain/count,7),
        "absolute_wrong_risk_error":round(abs(n_wrong-predicted_wrong)/count,7),
        "full_choice_logloss":round(full_nll/count,7),
        "uniform_full_choice_logloss":round(uniform_full_nll/count,7),
        "full_choice_logloss_gain_vs_uniform":round((uniform_full_nll-full_nll)/count,7),
        "conditional_wrong_identity_logloss":(
            round(wrong_nll/n_wrong,7) if n_wrong else None),
        "uniform_conditional_wrong_identity_logloss":(
            round(uniform_wrong_nll/n_wrong,7) if n_wrong else None),
        "conditional_wrong_logloss_gain_vs_uniform":(
            round((uniform_wrong_nll-wrong_nll)/n_wrong,7) if n_wrong else None),
        "directed_offdiagonal_l1_per_trial":round(l1,7),
        "worst_pair_recall_at_k":round(recall,7) if recall is not None else None,
        "ranking_method":"observed Wilson 95% lower bound of directed wrong-identity risk versus predicted risk per offered rival",
        "ranked_pair_count":len(eligible),
        "pairs_below_minimum_opportunities":len(opportunities)-len(eligible),
        "min_pair_opportunities":min_pair_opportunities,
        "observed_nonzero_ranked_pairs":len(actual_sorted),
        "ranking_sparsity_warning":(
            "No observed wrong-identity pairs" if not actual_sorted else
            "Fewer observed wrong-identity pairs than requested top_k"
            if len(actual_sorted)<top_k else None),
        "tail_separated_at_marginal_95":tail_separated,
        "k":top_k,
        "actual_wrong_pair_counts":[record(row) for row in actual_head],
        "predicted_wrong_pair_counts":[record(row) for row in predicted_head],
        "source_families":families,
        "choice_set_sizes":{
            family:(next(iter(sizes)) if len(sizes)==1 else sorted(sizes))
            for family,sizes in sorted(choice_sizes.items())},
        "uncertainty_note":"Marginal Wilson bounds ignore reader clustering, family dependence, choice-set competition, and multiple comparisons; not qualification bounds."
    }


def wrong_identity_report(dev_rows: list[dict],independent_rows: list[dict],
                          top_k: int=10,min_pair_opportunities: int=1) -> dict:
    """Report directed wrong-identity risk per actual offered choice.

    True source ancestry and outcome-blind prediction freeze require an external
    immutable provenance protocol, not a synthetic family string or this API.
    """
    if type(top_k) is not int or top_k<1:
        raise ValueError("top_k must be positive integer")
    if type(min_pair_opportunities) is not int or min_pair_opportunities<1:
        raise ValueError("min_pair_opportunities must be positive integer")
    validate_unseen(dev_rows,independent_rows)
    score=_scored_rows(independent_rows,top_k,min_pair_opportunities)
    return {
        "status":"diagnostic_only","human_validated":False,
        "independent_rows":len(independent_rows),
        **score,
        "qualification_blockers":[
            "source ancestry and rendered stimulus geometry unverified",
            "pre-outcome prediction freeze unverified",
            "fully learned reading outcomes unmeasured",
            "frozen independent research acceptance gate not run"
        ]
    }
