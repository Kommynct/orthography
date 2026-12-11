"""Development-only checks for source-disjoint human chosen-identity evidence.

The real research admission gate remains frozen outside this experiment. This
module cannot establish pre-registration, physical rendering fidelity, trained
reader fluency or independence of a dataset merely from its supplied labels.
"""
from __future__ import annotations

import math
from collections import Counter, defaultdict

CHARS = "abcdefghijklmnopqrstuvwxyz0123456789"


def _check_row(row: dict) -> frozenset[str]:
    required = ("family", "reader", "target", "chosen", "predicted")
    if any(field not in row for field in required):
        raise ValueError("missing family, reader, target, chosen or predicted")
    for field in ("family", "reader", "target", "chosen"):
        if not isinstance(row[field], str) or not row[field]:
            raise ValueError(f"invalid {field}")
    probs = row["predicted"]
    if (not isinstance(probs, dict) or len(probs) < 3
            or not all(isinstance(choice, str) and choice for choice in probs)):
        raise ValueError("need an explicit multiclass choice set")
    labels = frozenset(probs)
    if row["target"] not in labels or row["chosen"] not in labels:
        raise ValueError("target or chosen identity outside trial choice set")
    if any(type(p) not in (int, float) or not math.isfinite(p) or p < 0
           for p in probs.values()):
        raise ValueError("invalid predicted probabilities")
    if not math.isclose(math.fsum(probs.values()), 1., abs_tol=1e-6, rel_tol=1e-5):
        raise ValueError("predictions must sum to one")
    return labels


def validate_unseen(dev_rows: list[dict],
                    independent_rows: list[dict]) -> None:
    """Check declared family and reader partitions; never assert true provenance."""
    if not dev_rows or not independent_rows:
        raise ValueError("development and independent human trials both required")
    by_family: dict[str, frozenset[str]] = {}
    for row in dev_rows + independent_rows:
        labels = _check_row(row)
        previous = by_family.setdefault(row["family"], labels)
        if labels != previous:
            raise ValueError("inconsistent choice set within a family")
    for field in ("family", "reader"):
        first = {row[field] for row in dev_rows}
        second = {row[field] for row in independent_rows}
        if first & second:
            raise ValueError(f"independent evidence shares development {field}")
    # Trial IDs are optional, not proof of a genuine independent source.
    ids = [row["trial_id"] for row in dev_rows + independent_rows
           if "trial_id" in row]
    if any(not isinstance(x, str) or not x for x in ids):
        raise ValueError("invalid trial id")
    if len(ids) != len(set(ids)):
        raise ValueError("repeated trial id across evidence")


def _scored_rows(rows: list[dict], top_k: int) -> dict:
    count = len(rows)
    actual_wrong: Counter[tuple[str, str, str]] = Counter()
    predicted_wrong: defaultdict[tuple[str, str, str], float] = defaultdict(float)
    opportunities: Counter[tuple[str, str]] = Counter()
    family_n: Counter[str] = Counter()
    family_wrong: Counter[str] = Counter()
    family_expected_wrong: defaultdict[str, float] = defaultdict(float)
    full_log_loss = 0.
    wrong_conditional_loss = 0.
    n_wrong = 0
    expected_error_count = 0.
    for row in rows:
        family, target, chosen = row["family"], row["target"], row["chosen"]
        probabilities = row["predicted"]
        full_log_loss -= math.log(max(1e-12, probabilities[chosen]))
        family_n[family] += 1
        opportunities[(family, target)] += 1
        wrong_mass = 1. - probabilities[target]
        expected_error_count += wrong_mass
        family_expected_wrong[family] += wrong_mass
        for rival, probability in probabilities.items():
            if rival != target:
                predicted_wrong[(family, target, rival)] += probability
        if chosen != target:
            key = (family, target, chosen)
            actual_wrong[key] += 1
            family_wrong[family] += 1
            n_wrong += 1
            wrong_conditional_loss -= math.log(max(
                1e-12, probabilities[chosen] / max(1e-12, wrong_mass)))
    observed_tail = [pair for pair, _ in actual_wrong.most_common(top_k)]
    forecast_tail = sorted(predicted_wrong, key=lambda p:(
        -predicted_wrong[p], p))[:top_k]
    actual_set = set(observed_tail)
    tail_recall = (len(actual_set & set(forecast_tail)) / len(actual_set)
                   if actual_set else None)
    # Per-pair absolute-risk calibration; normalized over exposure opportunities.
    confusion_l1 = math.fsum(
        abs(actual_wrong[key] - predicted_wrong[key])
        for key in predicted_wrong
    ) / count
    families = [{
        "family": family,
        "trials": family_n[family],
        "observed_wrong": family_wrong[family],
        "expected_wrong": round(family_expected_wrong[family], 6),
        "absolute_wrong_risk_error": round(
            abs(family_wrong[family] - family_expected_wrong[family])
            / family_n[family], 6)
    } for family in sorted(family_n)]
    return {
        "trials": count, "wrong_choices": n_wrong,
        "observed_wrong_rate": round(n_wrong/count, 7),
        "predicted_wrong_rate": round(expected_error_count/count, 7),
        "absolute_wrong_risk_error": round(
            abs(n_wrong-expected_error_count)/count, 7),
        "full_choice_logloss": round(full_log_loss/count, 7),
        "conditional_wrong_identity_logloss": (
            round(wrong_conditional_loss/n_wrong, 7) if n_wrong else None),
        "directed_offdiagonal_l1_per_trial": round(confusion_l1, 7),
        "worst_pair_recall_at_k": (
            round(tail_recall, 7) if tail_recall is not None else None),
        "k": top_k,
        "actual_wrong_pair_counts": [{
            "family": family, "target": target, "chosen": chosen,
            "count": n, "opportunities": opportunities[(family, target)]
        } for (family, target, chosen), n in actual_wrong.most_common(top_k)],
        "predicted_wrong_pair_counts": [{
            "family": family, "target": target, "chosen": chosen,
            "expected_count": round(predicted_wrong[(family,target,chosen)], 6),
            "opportunities": opportunities[(family,target)]
        } for family, target, chosen in forecast_tail],
        "source_families": families,
        "choice_set_sizes": {
            family: len(next(row["predicted"] for row in rows
                             if row["family"] == family))
            for family in sorted(family_n)
        }
    }


def wrong_identity_report(dev_rows: list[dict],
                          independent_rows: list[dict],
                          top_k: int = 10) -> dict:
    """Quantify directed wrong identities with target opportunities preserved.

    Predictions must have been frozen BEFORE independent choices were exposed.
    This function cannot verify that; output always remains diagnostic-only.
    """
    if type(top_k) is not int or top_k < 1:
        raise ValueError("top_k must be positive integer")
    validate_unseen(dev_rows, independent_rows)
    scores = _scored_rows(independent_rows, top_k)
    return {
        "status": "diagnostic_only", "human_validated": False,
        "independent_rows": len(independent_rows),
        **scores,
        "qualification_blockers": [
            "unverified rendering and source lineage",
            "unverified prediction freeze before independent scoring",
            "insufficient fully learned connected reading evidence",
            "frozen research acceptance gate not run"
        ]
    }
