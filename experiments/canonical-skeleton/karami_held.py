"""Karami held and nontraining evaluation using immutable development predictions."""
import io
import json
import sys
import tempfile
from pathlib import Path

import numpy as np
from scipy.special import logsumexp

from karami_calibration import (
    ROOT, COLS, SCENARIOS, MODELS, DESIGN_BLOB, DESIGN_SHA, HELD_PRED_ROWS,
    RESPONSE_AUDIT_BLOB, ZIP_SHA, FIG_ID, FIG_SIZE, FIG_MD5,
    load_certified, development_mask, validate_source, certify_accuracy_encoding,
    decode_selected, acquire, source, require, blob, digest, target, freeze,
)

FIT = ROOT / "results/karami-calibration/karami-calibration-20261213-02"
REPORT_BLOB = "500c8c3532add9bc652c85783319e6cd48465980"
PRED_BLOB = "54c62e35dc934ff029cfd9fa2f3f0085648611d0"
PRED_SHA = "50b478c94fcdfb6e3e14c89f253bc029953943d5d8986268bb20717c40c3a508"
LOGP_SHA = "344d579eca76572d5edee712782a329cdd508dcee8df95acae28cab14713b1de"
ROW_SHA = "d152519a4c824bd9d8b14882a8b3d85e8767ba994b70085fffabbbe90f91d84a"
SCENARIO_SHA = "19b8794b6ef4b9f3c634e49fdae4b16c080f3951c54b6f1ba7dfb16d981ce8f5"
BOOTSTRAPS = 2000
SEED = 20261213
TOP = 8
BINS = 10


def load_predictions(a, scenarios, fit=FIT):
    raw = (fit / "source.json").read_bytes()
    require(blob(raw) == REPORT_BLOB, "fit report pin")
    j = json.loads(raw)
    require(j["status"] == "KARAMI_DEVELOPMENT_FIT_HELD_PREDICTIONS_FROZEN"
            and not j["errors"] and j["human_outcome_values_read"]
            and not j["held_outcomes_read"] and not j["transfer_outcomes_read"]
            and not j["protected_outcomes_read"] and not j["independent_qualified"]
            and j["exposed_experiments"] == [1, 2]
            and j["selected_development_opportunities"] == 74700
            and j["design_blob"] == DESIGN_BLOB and j["design_sha256"] == DESIGN_SHA
            and j["response_audit_blob"] == RESPONSE_AUDIT_BLOB
            and j["source_zip_sha256"] == ZIP_SHA and j["source_design_linkage_verified"]
            and j["scenarios"] == list(SCENARIOS) and j["models"] == list(MODELS)
            and j["columns"] == list(COLS), "fit report status")
    p = j["predictions"]
    require(p["sha256"] == PRED_SHA and p["logp_sha256"] == LOGP_SHA
            and p["design_rows_sha256"] == ROW_SHA and p["scenario_sha256"] == SCENARIO_SHA
            and p["shape"] == [3, 2, HELD_PRED_ROWS, 4] and p["rows"] == HELD_PRED_ROWS,
            "prediction report pins")
    raw = (fit / "predictions.npz").read_bytes()
    require(blob(raw) == PRED_BLOB and digest(raw) == PRED_SHA, "prediction file pin")
    with np.load(io.BytesIO(raw), allow_pickle=False) as z:
        require(set(z.files) == {"design", "prior_scenarios", "logp", "parameters_independent", "parameters_mixed"},
                "prediction archive keys")
        pred, sc, lp = z["design"], z["prior_scenarios"], z["logp"]
        params = (z["parameters_independent"], z["parameters_mixed"])
    m = ~development_mask(a)
    require(pred.shape == (HELD_PRED_ROWS, 11) and pred.dtype == np.int64
            and sc.shape == (3, HELD_PRED_ROWS) and sc.dtype == np.int64
            and np.array_equal(pred, a[m]) and np.array_equal(sc, scenarios[:, m])
            and digest(pred.tobytes()) == ROW_SHA and digest(sc.tobytes()) == SCENARIO_SHA
            and not np.any(development_mask(pred)), "evaluation design parity")
    require(lp.shape == (3, 2, HELD_PRED_ROWS, 4) and lp.dtype == np.float64
            and digest(lp.tobytes()) == LOGP_SHA and np.isfinite(lp).all()
            and np.allclose(logsumexp(lp, axis=-1), 0, rtol=0, atol=1e-12), "prediction array parity")
    for b, name, size in zip(params, MODELS, (16, 28)):
        fit_info = j["fits"][name]
        require(b.shape == (size,) and b.dtype == np.float64 and np.isfinite(b).all()
                and np.all(np.abs(b) <= 12) and np.array_equal(b, np.asarray(fit_info["theta"]))
                and fit_info["success"] and fit_info["projected_gradient_inf"] <= 1e-5,
                "fitted parameter parity")
    require(np.allclose(freeze(pred, sc, params), lp, rtol=1e-13, atol=1e-12),
            "prediction numerical replay")
    counts = {str(exp): {str(ph): [int(np.sum((pred[:, 0] == exp) & (pred[:, 3] == ph) & (pred[:, 8] == h)))
                  for h in (0, 1)] for ph in (5, 6, 7, 8)} for exp in (1, 2)}
    require(counts == p["phase_partition_counts"], "frozen phase counts")
    return pred, lp


def evaluation_choices(src, pred, report):
    # Validate the complete selector before interpreting any response.
    require(len(pred) == HELD_PRED_ROWS and not np.any(development_mask(pred))
            and np.all(np.isin(pred[:, 0], [1, 2]))
            and np.all(np.isin(pred[:, 3], [5, 6, 7, 8]))
            and np.all(np.isin(pred[:, 8], [0, 1])), "evaluation-only selector")
    selections = []
    for exp in (1, 2):
        m = pred[:, 0] == exp
        rows = pred[m]
        ids = rows[:, 1]
        raw = src["MainChoiceData"][0, exp - 1]
        require(len(ids) > 0 and np.all((ids >= 0) & (ids < len(raw)))
                and len(np.unique(ids)) == len(ids), "evaluation source selector")
        selections.append((exp, m, rows, ids, raw))
    y = np.full(len(pred), -2, dtype=np.int64)
    for exp, m, rows, ids, raw in selections:
        report["human_outcome_values_read"] = True
        report["attempted_experiments"].append(exp)
        report["selected_evaluation_opportunities"] += len(ids)
        report["held_outcomes_read"] |= bool(np.any(rows[:, 8] == 1))
        report["transfer_outcomes_read"] |= bool(np.any(np.isin(rows[:, 3], [7, 8])))
        y[m] = decode_selected(raw[ids, 5:7], target(rows))
    require(np.all(np.isin(y, [-1, 0, 1, 2, 3])), "evaluation coverage")
    return y


def metrics(lp, y, t, exp, phase):
    n = len(y)
    require(n > 0 and lp.shape == (n, 4) and np.all(np.isin(y, range(4))), "metric support")
    p = np.exp(lp)
    wrong = (y != t).astype(float)
    risk = 1 - p[np.arange(n), t]
    bins = np.minimum((np.clip(risk, 0., 1.) * BINS).astype(int), BINS - 1)
    calibration = []
    ece = 0.
    for k in range(BINS):
        m = bins == k
        if np.any(m):
            obs, pred = float(wrong[m].mean()), float(risk[m].mean())
            calibration.append({"bin": k, "n": int(m.sum()), "actual": obs, "predicted": pred})
            ece += float(m.mean()) * abs(obs - pred)

    # Keep experiment and phase separate even in pooled summaries.
    labels, observed, predicted, opportunities = [], [], [], []
    for e, ph in sorted(set(zip(exp.tolist(), phase.tolist()))):
        for i in range(4):
            m = (exp == e) & (phase == ph) & (t == i)
            require(np.any(m), "directed cell support")
            actual = np.bincount(y[m], minlength=4) / m.sum()
            probs = p[m].mean(axis=0)
            for rival in range(4):
                if rival != i:
                    labels.append((e, ph, i, rival))
                    observed.append(float(actual[rival]))
                    predicted.append(float(probs[rival]))
                    opportunities.append(int(m.sum()))
    obs = np.asarray(observed)
    pred = np.asarray(predicted)
    error = np.abs(obs - pred)
    actual_top = sorted(range(len(labels)), key=lambda i: (-obs[i], labels[i]))[:TOP]
    predicted_top = sorted(range(len(labels)), key=lambda i: (-pred[i], labels[i]))[:TOP]
    by_cell = {lab: i for i, lab in enumerate(labels)}
    asym = []
    for i, (e, ph, t0, rival) in enumerate(labels):
        if t0 < rival:
            j = by_cell[e, ph, rival, t0]
            asym.append(abs((obs[i]-obs[j])-(pred[i]-pred[j])))

    # Bitwise error marginals and double-error rate under the exact source code.
    xor = y ^ t
    alternatives = np.arange(4)[None, :] ^ t[:, None]
    feature_rates = {}
    for name, actual, selector in (
        ("orientation", (xor & 1) != 0, (alternatives & 1) != 0),
        ("color", (xor & 2) != 0, (alternatives & 2) != 0),
        ("double", xor == 3, alternatives == 3),
    ):
        feature_rates[name] = {"actual": float(actual.mean()),
                               "predicted": float(np.sum(p * selector, axis=1).mean())}
    return {"nll": -float(lp[np.arange(n), y].mean()),
            "wrong_identity_brier": float(np.mean((risk - wrong)**2)),
            "wrong_identity_ece": ece, "calibration": calibration,
            "actual_wrong_risk": float(wrong.mean()), "predicted_wrong_risk": float(risk.mean()),
            "mean_directed_absolute_error": float(error.mean()),
            "worst_directed_absolute_error": float(error.max()),
            "mean_absolute_asymmetry_error": float(np.mean(asym)),
            "severe_top8_hits": len(set(actual_top) & set(predicted_top)),
            "actual_top8": [{"cell": labels[i], "risk": observed[i]} for i in actual_top],
            "predicted_top8": [{"cell": labels[i], "risk": predicted[i]} for i in predicted_top],
            "directed_cells": [{"cell": lab, "opportunities": den, "actual": o, "predicted": p0}
                               for lab, den, o, p0 in zip(labels, opportunities, observed, predicted)],
            "feature_error_rates": feature_rates}


def paired_bootstrap(loss_difference, exp, reader):
    # Resample reader clusters within each feedback cohort; retain all rows per reader.
    rng = np.random.default_rng(SEED)
    numerator = np.zeros(BOOTSTRAPS)
    denominator = np.zeros(BOOTSTRAPS, dtype=np.int64)
    sizes = {}
    for e in sorted(set(exp.tolist())):
        m = exp == e
        groups, inv = np.unique(reader[m], return_inverse=True)
        require(len(groups) >= 2, "bootstrap reader support")
        n = np.bincount(inv)
        sums = np.bincount(inv, weights=loss_difference[m])
        draws = rng.integers(0, len(groups), size=(BOOTSTRAPS, len(groups)))
        numerator += sums[draws].sum(axis=1)
        denominator += n[draws].sum(axis=1)
        sizes[str(e)] = len(groups)
    require(np.all(denominator > 0), "bootstrap denominator")
    return {"mixed_minus_independent": float(loss_difference.mean()),
            "ci95": [float(v) for v in np.quantile(numerator / denominator, [.025, .975])],
            "readers_by_cohort": sizes, "draws": BOOTSTRAPS, "seed": SEED}


def evaluate_group(lp, y, a, bootstrap=True):
    valid = y >= 0
    require(len(y) > 0 and np.any(valid) and np.all(np.isin(y, [-1, 0, 1, 2, 3])), "group response support")
    v = a[valid]
    z = y[valid]
    t = target(v)
    l = lp[:, valid]
    out = {"opportunities": len(y), "valid_choices": int(valid.sum()), "omissions": int((~valid).sum()),
           "risk_conditioning": "valid selected identities; omissions separate",
           "readers": len(set(zip(a[:, 0].tolist(), a[:, 2].tolist()))),
           "valid_readers": len(set(zip(v[:, 0].tolist(), v[:, 2].tolist()))),
           "models": {name: metrics(l[i], z, t, v[:, 0], v[:, 3]) for i, name in enumerate(MODELS)}}
    if bootstrap:
        loss = -l[:, np.arange(len(z)), z]
        out["paired_reader_bootstrap"] = paired_bootstrap(loss[1] - loss[0], v[:, 0], v[:, 2])
    return out


def groups(a):
    held = a[:, 8] == 1
    ph = a[:, 3]
    return {"held_transfer_pooled": held & np.isin(ph, [7, 8]),
            "held_near": held & (ph == 7), "held_far": held & (ph == 8),
            "held_test": held & (ph == 5), "held_training": held & (ph == 6),
            "dev_test": (~held) & (ph == 5), "dev_near": (~held) & (ph == 7),
            "dev_far": (~held) & (ph == 8)}


def admission(results):
    def compare(group, key, strict):
        m = results[group]["models"]
        return m["mixed"][key] < m["independent"][key] if strict else m["mixed"][key] <= m["independent"][key]
    checks = {g + "_nll": compare(g, "nll", True)
              for g in ("held_transfer_pooled", "held_near", "held_far")}
    p = results["held_transfer_pooled"]
    checks["pooled_reader_ci_upper_below_zero"] = p["paired_reader_bootstrap"]["ci95"][1] < 0
    for k in ("mean_directed_absolute_error", "worst_directed_absolute_error"):
        checks["pooled_" + k] = compare("held_transfer_pooled", k, True)
    checks["pooled_severe_top8_noninferior"] = (
        p["models"]["mixed"]["severe_top8_hits"] >= p["models"]["independent"]["severe_top8_hits"])
    for g in ("held_test", "held_training"):
        checks[g + "_nll_nonregression"] = compare(g, "nll", False)
    return checks


def standard_schedule_mask(a, pred):
    uncertain = set(zip(a[a[:, 4] == 5, 0].tolist(), a[a[:, 4] == 5, 2].tolist()))
    require(len(uncertain) == 6, "uncertain schedule reader count")
    return np.array([(e, r) not in uncertain for e, r in zip(pred[:, 0], pred[:, 2])], dtype=bool)


def standard_sensitivity(lp, y, pred, standard):
    # A descriptive sensitivity only; never change the full-sample admission gates.
    require(np.allclose(lp[:, :, standard], lp[0:1, :, standard], rtol=0, atol=1e-12),
            "standard schedule scenario parity")
    out = {}
    for name, mask in groups(pred).items():
        m = mask & standard
        valid = m & (y >= 0)
        v = pred[m]
        n = int(valid.sum())
        out[name] = {"opportunities": int(m.sum()), "valid_choices": n,
                     "omissions": int(m.sum()) - n,
                     "readers": len(set(zip(v[:, 0].tolist(), v[:, 2].tolist()))),
                     "nll": {model: -float(lp[0, i, valid][np.arange(n), y[valid]].mean()) if n else None
                             for i, model in enumerate(MODELS)}}
    return out


def inspect(dest):
    report = {"status": "KARAMI_HELD_EVALUATION_PARTIAL", "stage": "frozen_prediction_verification",
              "fit_report_blob": REPORT_BLOB, "prediction_blob": PRED_BLOB, "prediction_sha256": PRED_SHA,
              "human_outcome_values_read": False, "held_outcomes_read": False, "transfer_outcomes_read": False,
              "protected_outcomes_read": False, "independent_qualified": False, "model_fit": False,
              "attempted_experiments": [], "selected_evaluation_opportunities": 0, "errors": []}
    try:
        certify_accuracy_encoding()
        a, sc, original, grid = load_certified()
        pred, lp = load_predictions(a, sc)
        report["prediction_replay_verified"] = True
        report["stage"] = "source_preflight"
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "source.zip"
            acquire(f"https://api.figshare.com/v2/file/download/{FIG_ID}", p, FIG_SIZE, sha256=ZIP_SHA, md5=FIG_MD5)
            src = source(p)
            validate_source(src, original, grid)
            report["source_zip_sha256"] = ZIP_SHA
            report["source_design_linkage_verified"] = True
            report["stage"] = "evaluation_choices"
            y = evaluation_choices(src, pred, report)
        report["stage"] = "metrics"
        masks = groups(pred)
        require(int(masks["held_transfer_pooled"].sum()) == 5184
                and int(masks["held_near"].sum()) == 2592 and int(masks["held_far"].sum()) == 2592,
                "primary phase support")
        partition = [m for k, m in masks.items() if k != "held_transfer_pooled"]
        require(np.all(np.sum(partition, axis=0) == 1), "evaluation partition parity")
        scenarios = {}
        for i, name in enumerate(SCENARIOS):
            result = {k: evaluate_group(lp[i][:, m], y[m], pred[m], bootstrap=k.startswith("held"))
                      for k, m in masks.items()}
            checks = admission(result)
            scenarios[name] = {"groups": result, "admission_checks": checks,
                               "all_checks_pass": all(checks.values())}
        report["scenarios"] = scenarios
        standard = standard_schedule_mask(a, pred)
        report["standard_schedule_sensitivity_descriptive_only"] = standard_sensitivity(lp, y, pred, standard)
        report["auxiliary_mechanism_admitted"] = all(v["all_checks_pass"] for v in scenarios.values())
        report["status"] = "KARAMI_HELD_EVALUATED_AUXILIARY_ONLY"
        report["stage"] = "complete"
    except Exception as exc:
        known = {"fit report pin", "fit report status", "prediction report pins", "prediction file pin",
                 "prediction archive keys", "evaluation design parity", "prediction array parity",
                 "fitted parameter parity", "prediction numerical replay", "frozen phase counts",
                 "evaluation-only selector", "evaluation source selector", "evaluation coverage",
                 "unrecognized response or omission", "response accuracy parity", "metric support",
                 "directed cell support", "bootstrap reader support", "bootstrap denominator",
                 "group response support", "primary phase support", "evaluation partition parity",
                 "uncertain schedule reader count", "standard schedule scenario parity"}
        report["errors"].append({"stage": report["stage"], "exception": type(exc).__name__,
                                 "check": str(exc) if isinstance(exc, ValueError) and str(exc) in known else None})
    (Path(dest) / "source.json").write_text(json.dumps(report, indent=2, allow_nan=False) + "\n")


if __name__ == "__main__":
    inspect(Path(sys.argv[1]))
