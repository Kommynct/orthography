"""EXPOSED-ONLY task-aware, reader-held-out comparisons. No gate qualification."""
from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path

import numpy as np

import task_fusion_v1 as fusion

HERE = Path(__file__).resolve().parent
PROTOCOL = HERE / "TASK_FUSION_V1_PROTOCOL.json"


def score(e, rows, risk, beta, d=None):
    responses = sum(x.responses for x in rows)
    wrong = sum(x.wrong for x in rows)
    if not responses or not wrong:
        raise ValueError("no scored wrong-identity trials")
    loss = wrong_loss = brier = 0.
    observed = {}
    expected = {}
    reader_stats = {}
    for item in rows:
        p = fusion.predict(e, item, risk, beta, d)
        actual = np.asarray(item.counts)
        loss -= float(np.dot(actual, np.log(np.maximum(p, 1e-300))))
        brier += float(item.responses * (1 + np.dot(p, p)) - 2 * np.dot(actual, p))
        correct = item.offered.index(item.target)
        expected_error = item.responses * (1 - p[correct])
        r = reader_stats.setdefault(item.reader, [0., 0., 0.])
        r[0] += item.responses
        r[1] += item.wrong
        r[2] += expected_error
        for k, rival in enumerate(item.offered):
            if rival == item.target:
                continue
            key = (item.target, rival)
            expected[key] = expected.get(key, 0.) + item.responses * float(p[k])
            observed[key] = observed.get(key, 0) + int(actual[k])
            if actual[k]:
                wrong_loss -= actual[k] * math.log(max(1e-300, float(p[k]) / (1 - float(p[correct]))))
    observed_pairs = sorted(expected, key=lambda k: (-observed.get(k, 0), k))
    predicted_pairs = sorted(expected, key=lambda k: (-expected[k], k))
    k = 10 if sum(v > 0 for v in observed.values()) >= 10 else None
    return {
        "selected": responses, "wrong": wrong, "readers": len(reader_stats),
        "full_choice_nll": loss / responses,
        "conditional_wrong_nll": wrong_loss / wrong,
        "brier": brier / responses,
        "reader_wrong_rate_mae": float(np.mean([abs(v[1] - v[2]) / v[0] for v in reader_stats.values()])),
        "pair_l1_per_response": sum(abs(observed[x] - expected[x]) for x in expected) / responses,
        "top10_directed_recall": len(set(observed_pairs[:10]) & set(predicted_pairs[:10])) / 10 if k else None,
        "supported_nonzero_pairs": sum(v > 0 for v in observed.values()),
        "worst_actual_pair": {
            "target": e.labels[observed_pairs[0][0]], "chosen": e.labels[observed_pairs[0][1]],
            "count": observed[observed_pairs[0]], "predicted": expected[observed_pairs[0]]
        },
        "predicted_wrong_rate": sum(v[2] for v in reader_stats.values()) / responses,
        "observed_wrong_rate": wrong / responses
    }


def evaluate(experiments, protocol):
    if [x.name for x in experiments] != ["collins", "sable"]:
        raise ValueError("only the two registered exposed datasets may be scored")
    for e in experiments:
        e.validate()
    if len(set(x.family for x in experiments)) != 2:
        raise ValueError("source lineage collision")
    models = ("separate", "shared", "partial_sigma_1", "partial_sigma_4",
              "uniform_wrong", "shuffled_geometry")
    if tuple(protocol["comparisons"]) != models:
        raise ValueError("protocol changed")
    result = {model: {x.name: [] for x in experiments} for model in models}
    folds = []
    for fold in range(5):
        train = [fusion._train(e, fold) for e in experiments]
        test = [fusion._test(e, fold) for e in experiments]
        for tr, te in zip(train, test):
            if set(x.reader for x in tr) & set(x.reader for x in te):
                raise ValueError("reader leakage")
        risk = [fusion.fit_error(e, rows) for e, rows in zip(experiments, train)]
        separate = [fusion.fit_beta(e, rows) for e, rows in zip(experiments, train)]
        shared = fusion.fit_joint_beta(experiments[0], train[0], experiments[1], train[1], None)
        partial1 = fusion.fit_joint_beta(experiments[0], train[0], experiments[1], train[1], 1.)
        partial4 = fusion.fit_joint_beta(experiments[0], train[0], experiments[1], train[1], 4.)
        shuffled = [fusion.shuffled_geometry(e) for e in experiments]
        shuffled_fit = [fusion.fit_beta(e, rows, d) for e, rows, d in zip(experiments, train, shuffled)]
        folds.append({"fold":fold, "task_error":risk, "separate":separate, "shared":shared,
                      "partial_sigma_1":partial1,"partial_sigma_4":partial4,
                      "shuffled_geometry":shuffled_fit})
        for i, (e, te) in enumerate(zip(experiments, test)):
            variants = {"separate":(separate[i], None),
                        "shared":(shared[i], None),
                        "partial_sigma_1":(partial1[i], None),
                        "partial_sigma_4":(partial4[i], None),
                        "uniform_wrong":(0., None),
                        "shuffled_geometry":(shuffled_fit[i], shuffled[i])}
            for name,(beta,d) in variants.items():
                result[name][e.name].append(score(e,te,risk[i],beta,d))
    summary = {}
    for name, tasks in result.items():
        summary[name] = {}
        for e in experiments:
            entries = tasks[e.name]
            agg = {}
            for key in ("full_choice_nll","conditional_wrong_nll","brier",
                        "reader_wrong_rate_mae","pair_l1_per_response"):
                weight = "wrong" if key == "conditional_wrong_nll" else "selected"
                agg[key] = float(np.average([x[key] for x in entries],
                                             weights=[x[weight] for x in entries]))
            summary[name][e.name] = {**agg, "held_readers": e.readers,
                                     "held_wrong": sum(x["wrong"] for x in entries),
                                     "folds": entries}
    return {"schema": 1, "status":"EXPOSED_DEVELOPMENT_ONLY_NOT_INDEPENDENT",
            "protocol_sha256": hashlib.sha256(PROTOCOL.read_bytes()).hexdigest(),
            "family_measurements":[{"source":e.name,"family":e.family,"task":e.task,
                                    "readers":e.readers,"episodes":len(e.episodes)}
                                   for e in experiments],
            "models":summary,"parameters_by_fold":folds,
            "error_calibration":"task-specific; never shared",
            "only_shared_quantity":"conditional wrong rival distance temperature",
            "partial_prior":"sigma 1/4 sensitivity only, not identified by human data",
            "blocked_sources":["German sealed","Sable 75 HOLD readers",
                               "Phase186 independent reserve"],
            "qualified":False,"synthesis_paused":True}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--evaluate-exposed", action="store_true")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    if not args.evaluate_exposed or args.output is None:
        parser.error("explicit --evaluate-exposed and --output are required")
    protocol = json.loads(PROTOCOL.read_text())
    if protocol.get("schema") != 1 or protocol.get("status") != "EXPOSED_DEV_ONLY":
        raise ValueError("protocol is not exposed-only")
    result = evaluate([fusion.collins_evidence(), fusion.sable_evidence()], protocol)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2, sort_keys=True)+"\n")
    print(json.dumps({"status":result["status"],"output":str(args.output)},sort_keys=True))


if __name__ == "__main__":
    main()
