"""Fail-closed replay of explicitly allowed historical aggregate evidence.
Never fits models, reads raw trial payloads or qualifies an observer.
"""
import argparse
import hashlib
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
STAGES = ("provenance", "sensory_structure", "direct_recognition", "context_sequence",
          "learning_transfer", "independent_integration")
BASE = "experiments/canonical-skeleton/results/"
# Trusted source-specific routing. No runtime path, operation or exposure escalation.
ROUTES = {"vcs":[1,"development_exposed","sorting_binary_continuous","vcs-metric/vcs-metric-20261212-01/metrics.json","4d200e8ebb61ca5a0d81f8c5e2c9f6a4720024bf"],"rtnet":[2,"development_exposed","fixed_digit_choice","rtnet-evaluation/rtnet-evaluation-20261211-02/summary.json","c378ad3b3ece78a3c0a1de41d6cafb9281c89332"],"garrett":[2,"retired_negative","conditional_matching","garrett-held/garrett-held-20261213-01/source.json","590683e0d33a5eea720018edaf3ac4f51b44daef"],"wse":[3,"development_exposed","context_letter_report","wse-context/wse-context-20261212-01/context.json","1afc0bcb685e4d0384d81cb9c9de8890417b5d5a"],"yeaton":[3,"development_exposed","cued_letter_report","yeaton-binding/yeaton-binding-20261211-01/summary.json","f927116d767671d5b851e59aaf11187757c17ac0"],"hobj":[4,"retired_negative","binary_category_learning","hobj-learning/hobj-learning-20261212-01/results.json","7f99e2b67b91009f11068373d0bfc253931995cc"],"karami":[4,"retired_negative","four_way_conjunction_learning","karami-held/karami-held-20261213-01/source.json","ebddae0881887c0e5354df341e90f0630efdf4f6"],"phase163-structure":[1,"synthetic_control","synthetic_correspondence","phase163/fixtures.json","b63a64073f0ba3b91368226d60771931de76c3f1"],"phase152-negative":[1,"qualitative_negative_control","qualitative_specificity","phase163/negative-results.json","90f9291b5b6b4dc00bad48969de9e8695e5ff237"],"phase164-parity":[1,"synthetic_control","numerical_noise_controls","phase164/fixture-parity.json","d4ffcc544644d2015cf946df5c08d984b624f8d6"]}
LEDGERS = {"history/DATA.md":"581126b09add06ee7af3efd753852e9abf094734","history/DATA-ARCHIVE-20261213-PRESCORE.md":"5fdbb2b9a4aca4433056507c3d22ab65e5b2b5bc"}
REQUIRED_BLOCKED = ["german","morgenstern","russian-reserve","sable-former-hold","hobj-highvar","garrett-dots-practice","karami-other-cells","marzouki","unseen-family-direct"]
SOURCE_COMMIT = "33fe7a504a42bd46e9e518b0112a85ad92090659"


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def strict_json(data):
    def pairs(xs):
        d = {}
        for k, v in xs:
            require(k not in d, "duplicate JSON key")
            d[k] = v
        return d
    def nonfinite(_):
        raise ValueError("nonfinite JSON")
    return json.loads(data, object_pairs_hook=pairs, parse_constant=nonfinite)


def blob(data):
    return hashlib.sha1(b"blob " + str(len(data)).encode() + b"\0" + data).hexdigest()


def checked_read(root, path, expected):
    p = root / path
    require(p.resolve() == p.absolute() and p.is_file(), "nonregular or missing input")
    data = p.read_bytes()
    require(blob(data) == expected, "artifact hash mismatch")
    return data


def validate(reg):
    require(set(reg) == {"schema", "source_commit", "ledgers", "sources", "blocked", "not_run"},
            "registry schema")
    require(reg["schema"] == 1 and reg["source_commit"] == SOURCE_COMMIT
            and reg["ledgers"] == LEDGERS, "registry provenance")
    seen = set()
    fields = {"id", "stage", "partition", "exposure", "task", "geometry", "response",
              "path", "blob", "protocol", "ledger", "lineage", "operation", "qualification", "blocker"}
    for row in reg["sources"]:
        require(set(row) == fields, "source schema")
        name = row["id"]
        require(name in ROUTES and name not in seen, "unknown or duplicate source")
        seen.add(name)
        stage, exposure, task, path, sha = ROUTES[name]
        require((row["stage"], row["exposure"], row["task"], row["path"], row["blob"])
                == (stage, exposure, task, path if path.startswith("phase") else BASE + path, sha), "source routing mismatch")
        require(row["operation"] == "archive_metrics_only" and row["qualification"] is False,
                "forbidden operation or eligibility")
        require(all(isinstance(row[k], str) and row[k].strip()
                    for k in ("partition", "geometry", "response", "protocol", "ledger", "lineage", "blocker")),
                "missing provenance")
    require(seen == set(ROUTES), "missing source")
    blocked = set()
    for row in reg["blocked"]:
        require(set(row) == {"id", "stage", "exposure", "operation", "blocker"}
                and row["operation"] == "none" and row["id"] not in blocked,
                "forbidden blocked payload")
        blocked.add(row["id"])
    require(blocked == set(REQUIRED_BLOCKED), "missing restriction")
    require({row["stage"] for row in reg["not_run"]} == {1, 2, 3, 4}
            and all(set(row) == {"stage", "sources", "blocker"} for row in reg["not_run"]),
            "missing coverage declarations")


def close(a, b, tol=1e-6):
    require(isinstance(a, (int, float)) and math.isfinite(a) and abs(a-b) <= tol,
            "historical metric parity")


def checks(d, passed, total):
    require(len(d) == total and all(type(x) is bool for x in d.values())
            and sum(d.values()) == passed, "historical gate parity")
    return d


def rejected(j, key):
    require(j[key] is False, "historical admission mismatch")


def compact_model(m, keys):
    return {k: m[k] for k in keys}


def adapt(name, j):
    # Reports describe prior exposure, not access performed by this replay.
    for flag in ("independent_qualified", "protected_outcomes_read"):
        if flag in j:
            rejected(j, flag)
    if name == "phase163-structure":
        names = ["elbow", "rotated_elbow", "disconnected", "relocated_component", "counter",
                 "junction_faint", "translated_disconnected", "offset_counter", "faded_component",
                 "exchanged_components"]
        require(j["names"] == names, "structural label/order mismatch")
        old, gated = j["baseStructural"], j["structural"]
        require(len(old) == len(gated) == 10, "structural matrix dimension")
        for i in range(10):
            require(len(old[i]) == len(gated[i]) == 10, "structural row dimension")
            for k in range(10):
                require(len(gated[i][k]) == 3 and all(math.isfinite(x) for x in [old[i][k], *gated[i][k]]),
                        "invalid structural values")
            close(old[i][i], 0, 1e-12)
            for x in gated[i][i]:
                close(x, 0, 1e-12)
        pairs = {}
        for label, i, k in (("relocated",2,3),("exchanged",2,9),("whole_translation",2,6),
                             ("offset_counter",4,7),("faded",2,8)):
            pairs[label] = {"original":old[i][k], "spatial":gated[i][k][0],
                            "context":gated[i][k][1], "joint":gated[i][k][2]}
        for label in ("relocated","exchanged"):
            close(pairs[label]["original"],0,1e-12)
            require(all(pairs[label][k] > 0 for k in ("spatial","context","joint")),
                    "structural collision not recovered")
        for x in pairs["whole_translation"].values():
            close(x,0,1e-12)
        close(pairs["exchanged"]["joint"],5.750523)
        return "historical_control_verified_not_human_pass", {"fixture_count":10,"pairs":pairs,
                "note":"Structural-only loss; native term kept separate in original artifact."}
    if name == "phase152-negative":
        require(len(j["mapping"]) == len(j["area"]) == 36
                and len(set(j["mapping"])) == 36, "negative fixture identity coverage")
        close(j["max_area_error"],0,1e-10)
        require(j["provenance"]["selected_blob"] == "866636109cbd80dab1290cccb1760726aa4d6ff9"
                and j["provenance"]["archive_blob"] == "759bf2ade2171ecf410e5f445dd2117f5d5d4299",
                "negative fixture provenance")
        out = {}
        reference = None
        require(set(j["results"]) == {"cost","credit","no_rarity","no_relative","spatial_credit",
                                      "context_credit","joint_credit"}, "negative fixture model coverage")
        for model, r in j["results"].items():
            pairs = r["all_pairs"]
            require(len(pairs) == 630 and len({p["pair"] for p in pairs}) == 630
                    and all(type(p["family"]) is bool and math.isfinite(p["margin"]) for p in pairs),
                    "negative fixture pair coverage")
            labels = {p["pair"]:p["family"] for p in pairs}
            if reference is None:
                reference = labels
            require(reference == labels, "qualitative family mapping mismatch")
            inside = [p["margin"] for p in pairs if p["family"]]
            outside = [p["margin"] for p in pairs if not p["family"]]
            require(len(inside) == r["inside"] == 60 and len(outside) == r["outside"] == 570,
                    "negative fixture family counts")
            auc = sum(1 if a < b else .5 if a == b else 0 for a in inside for b in outside)/(60*570)
            close(auc,r["family_rank_auc"],1e-12)
            close(min(p["margin"] for p in pairs),r["minimum"],1e-12)
            require(pairs[:20] == r["closest"] and pairs[0]["pair"] == "57"
                    and all(a["margin"] <= b["margin"] for a,b in zip(pairs,pairs[1:])),
                    "negative fixture pair ordering")
            out[model] = {"family_rank_auc":auc,"minimum":r["minimum"],"closest":r["closest"],
                          "pair_count":630}
        return "historical_negative_preserved", {"models":out,"provenance":j["provenance"],
                "note":"Qualitative family AUC is not an actual human choice probability or acceptance gate."}
    if name == "phase164-parity":
        require(j["source"] == "a642ae66dc3835e514da25eede1995ef9f46a701"
                and j["noise"] == "a44fd38223648af375273d4a6b32ab893899e772", "noise source provenance")
        samples = j["parity"]["samples"]
        require(len(samples) == 21, "parity coverage")
        maximum = [0.,0.]
        for s in samples:
            for a,b in zip(s["extracted"],s["original"],strict=True):
                for i,(x,y) in enumerate(zip(a,b,strict=True)):
                    maximum[i] = max(maximum[i], abs(x-y))
        for x,y in zip(maximum,j["parity"]["max"],strict=True):
            close(x,y,1e-12)
            require(x < 1e-12, "extraction parity")
        noise = j["noise_tests"]
        for model in ("euclidean","exact_match"):
            for p in noise[model]["probs"]:
                require(len(p) == 6 and all(math.isfinite(x) and 0 <= x <= 1 for x in p),
                        "noise probability bounds")
                close(sum(p),1,1e-12)
        require(noise["non_euclidean"]["distortion"] > 0, "non-Euclidean negative lost")
        return "historical_control_verified_not_human_pass", {"max_parity_error":maximum,
                "noise_tests":noise,"note":"Projection distortion and synthetic normalization do not validate human noise."}
    if name == "vcs":
        require(j["status"] == "DEVELOPMENT_EXPOSED" and j["folds"] == 12, "VCS status")
        out = {}
        for task, n in (("sorting", 17010), ("discrimination", 36085), ("memory", 6000)):
            t = j["tasks"][task]
            require(t["n"] == n and t["omissions"] == 0 and t["lead_passes"] is False, "VCS parity")
            out[task] = t
        close(out["discrimination"]["models"]["learned"]["max_directed_error"], .278179)
        return "historical_failure", out
    if name == "rtnet":
        require(j["status"] == "RTNET_DEVELOPMENT_ONLY" and j["folds"] == 25, "RTNet status")
        out = {}
        for key, t, n, readers in (("primary", j, 57600, 60), ("sensitivity", j["sensitivity"], 54720, 57)):
            require(t["inclusion"]["included_trials"] == n and t["inclusion"]["included_readers"] == readers,
                    "RTNet denominator")
            rejected(t["lead_comparison"], "development_success")
            out[key] = {"inclusion": t["inclusion"], "lead_comparison": t["lead_comparison"],
                        "models": {k: compact_model(m, ("full_nll", "wrong_nll", "brier", "observed_error",
                          "predicted_error", "top10_recall", "worst_observed_pair", "max_pair_abs_error",
                          "directional_asymmetry_mae")) for k, m in t["models"].items()}}
        close(out["primary"]["models"]["multiscale_kernel/factorial"]["max_pair_abs_error"], .250199)
        return "historical_failure", out
    if name == "garrett":
        require(j["status"] == "GARRETT_HELD_EVALUATED_AUXILIARY_ONLY"
                and j["authorized_splits"] == [2,3,4] and not j["errors"]
                and j["source_files_verified"] == j["source_files_expected"] == 35, "Garrett status")
        rejected(j, "auxiliary_mechanism_admitted")
        gates = checks(j["admission_checks"], 2, 14)
        out = {}
        for split, n, omissions in (("2",15203,7), ("3",10523,7), ("4",15206,2)):
            t = j["splits"][split]
            require(t["valid_choices"] == n and t["omissions"] == omissions
                    and t["opportunities"] == n+omissions, "Garrett denominator")
            out[split] = {"opportunities": t["opportunities"], "valid_choices": n, "omissions": omissions,
                          "readers": t["readers"], "paired_reader_bootstrap": t["paired_reader_bootstrap"],
                          "models": {k: compact_model(m, ("nll", "wrong_identity_brier", "predicted_wrong_risk",
                              "observed_wrong_risk", "mean_directed_absolute_error", "worst_directed_absolute_error",
                              "severe_top8_hits", "actual_top8", "predicted_top8")) for k,m in t["models"].items()}}
        close(out["3"]["models"]["correlated_gaussian"]["observed_wrong_risk"], .381165)
        close(out["3"]["models"]["correlated_gaussian"]["predicted_wrong_risk"], .266752)
        return "historical_failure", {"splits": out, "original_checks": gates}
    if name == "wse":
        require(j["status"] == "WSE_CONTEXTUAL_DEVELOPMENT_EXPOSED" and len(j["folds"]) == 25
                and j["response_counts"] == {"letter":5278}, "WSE status")
        rejected(j, "development_lead_admitted")
        require(all(x["passed"] is False for x in j["lead_checks"].values()), "WSE gates")
        close(j["overall"]["adjacent_lexical"]["full_nll"], 1.150780)
        return "historical_failure", compact_model(j, ("response_counts", "conditioned_on_recorded_opportunities",
                 "overall", "by_condition", "crossed_intervals", "lead_checks"))
    if name == "yeaton":
        require(j["status"] == "YEATON_CONTEXTUAL_DEVELOPMENT_ONLY" and j["sample"]["n"] == 138200
                and j["sample"]["readers"] == 395, "Yeaton status")
        for m in j["models"].values():
            require(sum(c["count"] for c in m["categories"].values()) == 138200, "Yeaton category denominator")
            close(sum(c["predicted"] for c in m["categories"].values()), 1)
        close(j["models"]["joint"]["max_directed_pair_error"], .051442)
        return "historical_descriptive", compact_model(j, ("sample", "models", "recovery"))
    if name == "hobj":
        require(j["status"] == "DEVELOPMENT_EXPOSED" and len(j["folds"]) == 4, "HOBJ status")
        rejected(j, "highvar_outcomes_read")
        rejected(j, "developmental_admission")
        r = j["result"]
        rejected(r, "developmental_admission")
        lead = r["lead"]
        require(lead == "dinov2_all_prior_mean_margin" and r["models"][lead]["all"]["opportunities"] == 50940,
                "HOBJ denominator or lead")
        close(r["models"][lead]["generalization"]["full_nll"], .489945)
        return "historical_failure", compact_model(r, ("lead", "models", "paired_intervals", "checks"))
    if name == "karami":
        require(j["status"] == "KARAMI_HELD_EVALUATED_AUXILIARY_ONLY"
                and j["selected_evaluation_opportunities"] == 69156 and not j["errors"]
                and j["prediction_replay_verified"] is True, "Karami status")
        rejected(j, "auxiliary_mechanism_admitted")
        rejected(j, "model_fit")
        require(set(j["scenarios"]) == {"conservative","through_day4","all_scheduled"}, "Karami scenarios")
        out = {}
        for scenario, s in j["scenarios"].items():
            rejected(s, "all_checks_pass")
            gates = checks(s["admission_checks"], 5, 9)
            groups = {}
            expected = {"held_transfer_pooled":5184, "held_near":2592, "held_far":2592,
                        "held_test":5184, "held_training":37188, "dev_test":10800,
                        "dev_near":5616, "dev_far":5184}
            require(set(s["groups"]) == set(expected), "Karami group coverage")
            for k, v in s["groups"].items():
                require(v["opportunities"] == v["valid_choices"] == expected[k]
                        and v["omissions"] == 0, "Karami group denominator")
                held = k.startswith("held_")
                require(("paired_reader_bootstrap" in v) == held, "Karami interval provenance")
                groups[k] = compact_model(v, ("opportunities", "valid_choices", "omissions",
                                                "readers", "valid_readers", "risk_conditioning", "models"))
                groups[k]["paired_reader_bootstrap"] = v["paired_reader_bootstrap"] if held else None
                groups[k]["interval_status"] = "archived" if held else "not_reported_development"
            out[scenario] = {"checks": gates, "groups": groups}
        return "historical_failure", {"scenarios":out}
    raise ValueError("unknown adapter")


def replay(reg, root=ROOT, reader=checked_read):
    validate(reg)  # Entire registry validated before any evidence access.
    for path, sha in LEDGERS.items():
        reader(root, path, sha)
    stages = [{"stage": i, "name": name, "status": "not_qualified", "results": [],
               "blocked": [], "not_run": []} for i,name in enumerate(STAGES)]
    stages[0]["status"] = "archive_provenance_verified_only"
    for row in sorted(reg["sources"], key=lambda r:(r["stage"],r["id"])):
        data = reader(root, row["path"], row["blob"])
        status, metrics = adapt(row["id"], strict_json(data))
        stages[row["stage"]]["results"].append({**row, "status": status,
            "sha256": hashlib.sha256(data).hexdigest(), "metrics":metrics})
    for row in reg["blocked"]:
        stages[row["stage"]]["blocked"].append(row)
    for row in reg["not_run"]:
        stages[row["stage"]]["not_run"].append(row)
    for stage in stages[1:5]:
        stage["status"] = "historical_failures_and_incomplete_coverage"
    stages[5]["status"] = "blocked_no_independent_witness"
    return {"schema":1, "mode":"pinned_aggregate_archive_replay", "source_commit":SOURCE_COMMIT,
            "execution":"complete", "source_count":len(reg["sources"]), "human_source_count":7, "nonhuman_control_count":3, "ledgers":LEDGERS,
            "independent_qualified":False, "synthesis_authorized":False, "new_outcomes_read":False,
            "protected_outcomes_read":False, "fit_performed":False, "stages":stages,
            "first_actionable_blocker":{"stage":1,"kind":"scientific_and_coverage",
              "decision":"Compare existing structural diagnostics with exposed direct-risk and directed-tail failures before selecting a falsifiable development mechanism.",
              "reason":"Phase163 numerical controls pass but do not establish human discrimination; VCS gates fail and qualitative rejected fixture persists."},
            "highest_impact_qualification_blocker":{"stage":5,"kind":"data_and_science",
              "reason":"No admitted independent unseen-family complete actual-choice witness; direct risk and severe-rival failures remain."},
            "unresolved_downstream":["exact physical geometry and independent lineage/reader certification",
                "absolute direct recognition risk and severe directed rivals","joint contextual sequence likelihood",
                "fully learned identity transfer","frozen independent integration","solver gates",
                "fully learned human reading validation"]}


def main():
    p = argparse.ArgumentParser()
    p.add_argument("output", type=Path)
    args = p.parse_args()
    result = replay(strict_json((HERE/"staged-verifier-registry.json").read_bytes()))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2, allow_nan=False)+"\n")
    for s in result["stages"]:
        print(s["stage"], s["name"], s["status"], len(s["results"]), len(s["blocked"]), len(s["not_run"]))
    print("REPLAY COMPLETE; SCIENTIFIC QUALIFICATION HOLD")


if __name__ == "__main__":
    main()
