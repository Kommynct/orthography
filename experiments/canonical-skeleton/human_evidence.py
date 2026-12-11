"""Evidence-only confusion validation for the isolated development experiment.

No private research reserves are read. This module has no authority to admit an
observer: frozen independent evaluation and human reading require external gates.
"""
from __future__ import annotations

import math
from collections import Counter

CHARS = "abcdefghijklmnopqrstuvwxyz0123456789"


def _check_row(row: dict) -> None:
    needed=("family","reader","target","chosen","predicted")
    if any(field not in row for field in needed):
        raise ValueError("trial lacks independent family, reader or chosen response")
    if row["target"] not in CHARS or row["chosen"] not in CHARS:
        raise ValueError("invalid target or chosen identity")
    probs=row["predicted"]
    if set(probs)!=set(CHARS):
        raise ValueError("prediction must cover all 36 identities")
    if any(not isinstance(x,(float,int)) or not math.isfinite(x) or x<0
           for x in probs.values()):
        raise ValueError("nonfinite or negative prediction")
    if not math.isclose(math.fsum(probs.values()),1.,rel_tol=1e-5,abs_tol=1e-6):
        raise ValueError("prediction is not a normalized 36-way distribution")


def validate_unseen(dev_rows: list[dict], independent_rows: list[dict]) -> None:
    if not dev_rows or not independent_rows:
        raise ValueError("both development and independent human trials required")
    for row in dev_rows+independent_rows:
        _check_row(row)
    for field in ("family","reader"):
        before={row[field] for row in dev_rows}
        after={row[field] for row in independent_rows}
        if before & after:
            raise ValueError(f"independent evidence shares development {field}")


def wrong_identity_report(dev_rows: list[dict],
                          independent_rows: list[dict]) -> dict:
    """Score actual 36-way chosen identities on source- and reader-disjoint data.

    Always diagnostic; a frozen external contract determines qualification.
    """
    validate_unseen(dev_rows,independent_rows)
    logloss=0.
    confusion=Counter()
    predicted_tail=Counter()
    incorrect=0
    for row in independent_rows:
        chosen=row["chosen"]
        probabilities=row["predicted"]
        logloss-=math.log(max(1.e-12,probabilities[chosen]))
        if chosen!=row["target"]:
            confusion[(row["target"],chosen)]+=1
            incorrect+=1
        # Predictions among wrong identity choices, no diagonal credit.
        candidates=sorted((p for p in CHARS if p!=row["target"]),
                          key=lambda p:(-probabilities[p],p))
        for rival in candidates[:3]:
            predicted_tail[(row["target"],rival)]+=1
    actual={k for k,_ in confusion.most_common(10)}
    guessed={k for k,_ in predicted_tail.most_common(10)}
    return {"status":"diagnostic_only","human_validated":False,
            "independent_rows":len(independent_rows),
            "wrong_choices":incorrect,
            "marginal_wrong_logloss":round(logloss/len(independent_rows),7),
            "worst_pair_recall_at_10":round(len(actual & guessed)/max(1,len(actual)),6),
            "actual_wrong_pair_counts":[{"target":a,"chosen":b,"count":n}
                                        for (a,b),n in confusion.most_common(10)],
            "not_qualified_because":["frozen independent acceptance external",
                                    "fully learned connected reading not measured"]}
