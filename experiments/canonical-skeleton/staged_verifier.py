"""Fail-closed replay of explicitly allowed historical aggregate evidence.
Never fits models, reads raw trial payloads or qualifies an observer.
"""
import argparse
import hashlib
import json
import math
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
STAGES = ("provenance", "sensory_structure", "direct_recognition", "context_sequence",
          "learning_transfer", "independent_integration")
BASE = "experiments/canonical-skeleton/results/"
# Trusted source-specific routing. No runtime path, operation or exposure escalation.
ROUTES = {"vcs":[1,"development_exposed","sorting_binary_continuous","vcs-metric/vcs-metric-20261212-01/metrics.json","4d200e8ebb61ca5a0d81f8c5e2c9f6a4720024bf"],"rtnet":[2,"development_exposed","fixed_digit_choice","rtnet-evaluation/rtnet-evaluation-20261211-02/summary.json","c378ad3b3ece78a3c0a1de41d6cafb9281c89332"],"garrett":[2,"retired_negative","conditional_matching","garrett-held/garrett-held-20261213-01/source.json","590683e0d33a5eea720018edaf3ac4f51b44daef"],"wse":[3,"development_exposed","context_letter_report","wse-context/wse-context-20261212-01/context.json","1afc0bcb685e4d0384d81cb9c9de8890417b5d5a"],"yeaton":[3,"development_exposed","cued_letter_report","yeaton-binding/yeaton-binding-20261211-01/summary.json","f927116d767671d5b851e59aaf11187757c17ac0"],"hobj":[4,"retired_negative","binary_category_learning","hobj-learning/hobj-learning-20261212-01/results.json","7f99e2b67b91009f11068373d0bfc253931995cc"],"karami":[4,"retired_negative","four_way_conjunction_learning","karami-held/karami-held-20261213-01/source.json","ebddae0881887c0e5354df341e90f0630efdf4f6"],"phase163-structure":[1,"synthetic_control","synthetic_correspondence","phase163/fixtures.json","b63a64073f0ba3b91368226d60771931de76c3f1"],"phase152-negative":[1,"qualitative_negative_control","qualitative_specificity","phase163/negative-results.json","90f9291b5b6b4dc00bad48969de9e8695e5ff237"],"phase164-parity":[1,"synthetic_control","numerical_noise_controls","phase164/fixture-parity.json","d4ffcc544644d2015cf946df5c08d984b624f8d6"],"collins-base":[2,"development_exposed","fixed_nine_identity_choice","collins/collins-freeze-verified-20261211/report.json","b54ca4c16a6a9ef9b7b0c43091ae20d99f6ef8f5"],"collins-attraction":[2,"development_exposed","fixed_nine_identity_choice","factorized-v3/collins-geometric-attraction-20261211/results.json","62950d9d6ac2356a35917d84fca4f68f2f69bbe5"],"sable-dev-bound":[2,"development_exposed","conditional_matching_risk_bound","task-fusion-v3/fusion-v3-matched-20261211/risk-ceiling.json","d6dc98c873885b7487ad995f1ecae7eb17117538"],"sable-dev-reliability":[2,"development_exposed","conditional_matching_risk_reliability","absolute-risk-reliability/absolute-risk-reliability-20261211/results.json","596f3842d809af5cb982052521f746d18371685d"],"russian-dev":[2,"development_exposed","fixed_cyrillic_identity_choice","phase169/REPORT.md","4056cccc57a4e8e915dbf208ec0fed356546e141"],"loomis-registration":[2,"retired_negative","pooled_print_identity_choice","phase186/REPORT.md","6d02b8cad37251fc5e3f43da2fa7d11630524350"],"sloan-phase156":[2,"development_exposed","central_letter_report","phase156/REPORT.md","452b13b4d8b2aacc89c16bba46f9bdb4afc80718"],"rastle-phase156":[3,"development_exposed","spoken_sequence_report","phase156/REPORT.md","452b13b4d8b2aacc89c16bba46f9bdb4afc80718"],"rtnet-density":[2,"development_exposed","fixed_digit_choice","rtnet-density/rtnet-density-20261211-01/results.json","a2298b1469c35ddfcd61fd91bad9579ce54a96a2"],"rtnet-covariance":[2,"retired_negative","fixed_digit_choice","rtnet-covariance/rtnet-covariance-20261213-03/results.json","2d4d2fc8571040cd638c00a921fbbafd9bf66491"],"alice":[1,"retired_negative","continuous_arrangement_similarity","alice-similarity/alice-similarity-20261212-02/results.json","2bd9e95f5dbe1648c59c82dcdd2c68f7082bd070"],"greeble":[2,"retired_negative","open_key_naming","greeble-transfer/greeble-transfer-20261212-03/metrics.json","a9881d0458e031e3c848c7c09078a2b8c64f6c30"],"loaiza":[3,"retired_negative","contextual_three_choice_role","loaiza-binding/loaiza-binding-20261212-02/binding.json","23c3bb9a42befd7c9b0ad8aeb28e0d8f42da4acf"],"ngiam":[3,"retired_negative","short_term_whole_report","ngiam-binding/ngiam-binding-20261212-01/binding.json","003a5dafdf979f7e5ea1959a91a8e3fd80e7908f"],"sfu":[4,"retired_negative","prequential_four_category_learning","sfu-learning/sfu-learning-20261212-01/learning.json","6acd935a582d26f2945a421bedd5ba4927d4317e"]}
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


def fixed_rival_minimax(observed, q):
    """Exact min_{0<=r<=1} max_j |observed_j-r*q_j|, aggregate diagnostic only."""
    require(len(observed)==len(q)>0 and all(math.isfinite(x) and 0<=x<=1 for x in (*observed,*q)),
            "minimax probability domain")
    close(sum(q),1,1e-12)
    require(sum(observed)<=1+1e-12,"observed wrong mass")
    bound = 0.
    witness = None
    for j,(a,b) in enumerate(zip(observed,q,strict=True)):
        if a-b > bound:
            bound,witness = a-b,[j]
        for k,(c,d) in enumerate(zip(observed,q,strict=True)):
            if b+d:
                candidate = (a*d-c*b)/(b+d)
                if candidate > bound:
                    bound,witness = candidate,[j,k]
    lo,hi = 0.,1.
    for a,b in zip(observed,q,strict=True):
        if b:
            lo=max(lo,(a-bound)/b)
            hi=min(hi,(a+bound)/b)
        else:
            require(a<=bound+1e-12,"zero-rival constraint")
    require(lo<=hi+1e-12,"minimax bound feasibility")
    r = (lo+hi)/2
    close(max(abs(a-r*b) for a,b in zip(observed,q,strict=True)),bound,1e-12)
    return bound,witness


def aggregate_digit_diagnostic(m):
    """Eight fixed choices: aggregate row KL chain rule and risk-only lower bound."""
    labels=set(range(1,9))
    pairs={(x["target"],x["rival"]):x for x in m["pairs"]}
    require(len(m["pairs"])==56 and set(pairs)=={(i,j) for i in labels for j in labels if i!=j},
            "digit legal offer coverage")
    def kl(a,b):
        if a==0:
            return 0.
        require(b>0,"impossible archived positive response")
        return a*math.log(a/b)
    n=errors=0
    expected=ev=rv=full=0.
    original_max=corrected_max=minimum_max=0.
    original_worst=corrected_worst=bound_witness=None
    rows=[]
    for i in sorted(labels):
        rivals=sorted(labels-{i})
        ps=[pairs[i,j] for j in rivals]
        N=ps[0]["offers"]
        require(type(N) is int and N>0 and all(x["offers"]==N for x in ps),"common target opportunities")
        for x in ps:
            require(type(x["observed_count"]) is int and 0<=x["observed_count"]<=N
                    and math.isfinite(x["expected_count"]) and 0<=x["expected_count"]<=N,"pair counts")
            close(x["observed_count"]/N,x["observed_risk"],1e-12)
            close(x["expected_count"]/N,x["predicted_risk"],1e-12)
        o=[x["observed_count"]/N for x in ps]
        p=[x["expected_count"]/N for x in ps]
        e,f=sum(o),sum(p)
        require(0<=e<=1 and 0<f<1,"row error probability")
        q=[x/f for x in p]
        event=kl(e,f)+kl(1-e,1-f)
        rival=sum(kl(a,e*b) for a,b in zip(o,q,strict=True))
        direct=kl(1-e,1-f)+sum(kl(a,b) for a,b in zip(o,p,strict=True))
        close(direct,event+rival,1e-12)
        bound,witness=fixed_rival_minimax(o,q)
        for j,a,b,c in zip(rivals,o,p,q,strict=True):
            if abs(a-b)>original_max:
                original_max,original_worst=abs(a-b),[i,j]
            if abs(a-e*c)>corrected_max:
                corrected_max,corrected_worst=abs(a-e*c),[i,j]
        if bound>minimum_max:
            minimum_max=bound
            bound_witness={"target":i,"rivals":[rivals[k] for k in witness]}
        n+=N
        errors+=sum(x["observed_count"] for x in ps)
        expected+=sum(x["expected_count"] for x in ps)
        ev+=N*event
        rv+=N*rival
        full+=N*direct
        rows.append({"target":i,"opportunities":N,"observed_wrong":e,"predicted_wrong":f,
                     "event_kl":event,"weighted_rival_kl":rival,"minimum_max_pair_error_fixed_aggregate_q":bound})
    require(n==m["n"] and errors==m["errors"],"digit aggregate denominator parity")
    close(errors/n,m["observed_error"],1e-12)
    close(expected/n,m["predicted_error"],1e-12)
    close(original_max,m["max_pair_abs_error"],1e-12)
    return {"n":n,"errors":errors,"event_kl":ev/n,"weighted_rival_kl":rv/n,"full_aggregate_kl":full/n,
            "archived_max_pair_error":original_max,"perfect_aggregate_event_correction_max_pair_error":corrected_max,
            "minimum_max_pair_error_any_aggregate_target_scalar":minimum_max,"original_worst":original_worst,
            "event_corrected_worst":corrected_worst,"lower_bound_witness":bound_witness,"targets":rows}


def adapt_density(j):
    require(j["status"]=="RTNET_DENSITY_COMPETITION_DEVELOPMENT_ONLY"
            and j["exact_physical_transform_verified"] is False
            and j["protected_outcomes_read"] is False and j["independent_qualified"] is False,
            "RTNet density scope")
    sizes={"published_zero_exclusions":(57600,17111),"literal_preregistered_thresholds":(54720,15617)}
    require(set(j["cohorts"])==set(sizes),"density cohort coverage")
    out={}
    for cohort,(n,errors) in sizes.items():
        c=j["cohorts"][cohort]
        require(c["folds"]==25 and c["lead"]=="density_7_bias/factorial" and c["development_success"] is False
                and c["inclusion"]["included_trials"]==n and len(c["models"])==10,"density archived gate")
        models={}
        reference=None
        for name,m in c["models"].items():
            require(m["n"]==n and m["errors"]==errors and set(m["conditions"])=={"0","1","2","3"},
                    "density comparison scope")
            signature={(p["target"],p["rival"]):(p["offers"],p["observed_count"]) for p in m["pairs"]}
            if reference is None:
                reference=signature
            require(signature==reference,"density model observation parity")
            agg=aggregate_digit_diagnostic(m)
            conditions={key:aggregate_digit_diagnostic(v) for key,v in m["conditions"].items()}
            require(sum(v["n"] for v in conditions.values())==n
                    and sum(v["errors"] for v in conditions.values())==errors,"condition count parity")
            maps=[{(p["target"],p["rival"]):p for p in v["pairs"]} for v in m["conditions"].values()]
            for p in m["pairs"]:
                cells=[a[p["target"],p["rival"]] for a in maps]
                require(sum(x["offers"] for x in cells)==p["offers"]
                        and sum(x["observed_count"] for x in cells)==p["observed_count"],"condition pair parity")
                close(sum(x["expected_count"] for x in cells),p["expected_count"],1e-8)
            models[name]={"archived":compact_model(m,("full_nll","wrong_nll","brier","observed_error","predicted_error",
                           "top10_recall","max_pair_abs_error","worst_observed_pair")),
                          "aggregate":agg,"conditions":conditions,
                          "paired_vs_deformation":m.get("paired_vs_deformation")}
        out[cohort]={"lead":c["lead"],"original_lead_criteria":c["lead_criteria"],
                     "original_development_success":False,"models":models}
    return "historical_failure",{"cohorts":out,
        "scope":"Retrospective aggregate fixed-target marginal rows only. Oracle diagnostic, not trial likelihood, fit, or predictor. The minimum bound is exact only for scalar rescaling of fixed aggregate conditional rival vectors. Stimulus-specific risk reweighting can change the aggregate rival vector; not ruled out. No prospective or independent evidence."}


def adapt_retired(name,j):
    rejected(j,"independent_qualified")
    if name=="rtnet-covariance":
        require(j["status"]=="RTNET_COVARIANCE_ARCHIVE_DIAGNOSTIC" and j["reference_parity_passed"] is True
                and j["new_model_fit_performed"] is True and j["archive_comparison_only"] is True
                and j["new_human_sources"] is False,"covariance scope")
        for key in ("original_replay_admitted","development_success","diagnostic_all_checks_pass","clean_test_images_read"):
            rejected(j,key)
        require(j["prior_density_sha256"]=="1257d1e33fb8d57fdfc2bee4eea5a0161ac43364c0a11313591857bbf3dcd78b"
                and j["failed_replay_sha256"]=="e627abc3ea5d37bc95131e993daa78b236fe56ab9d65e1819dbc9e038b87ac43","covariance lineage")
        require(j["lead"]=="cov_class_bias/factorial" and len(j["controls"])==10,"covariance fixed comparison")
        sizes={"published_zero_exclusions":(57600,17111),"literal_preregistered_thresholds":(54720,15617)}
        require(set(j["cohorts"])==set(j["reference_replay"])==set(j["prior_failed_replay"])==set(sizes),"covariance cohorts")
        out={}
        for k,(n,wrong) in sizes.items():
            c=j["cohorts"][k]; r=j["reference_replay"][k]; f=j["prior_failed_replay"][k]
            require(r["passed"] is True and r["tolerance"]==1e-7 and r["max_delta"]<=1e-7 and not r["mismatches"]
                    and f["passed"] is False and f["tolerance"]==1e-7 and len(f["mismatches"])==3,"covariance replay scope")
            require(c["folds"]==25 and c["inclusion"]["included_trials"]==n and len(c["models"])==6 and len(c["archived_controls"])==6,"covariance model coverage")
            require(c["diagnostic_all_checks_pass"] is False and c["original_density_development_success"] is False
                    and c["wrong_below_uniform"] is True and set(c["lead_criteria"])==set(j["controls"]),"covariance admission history")
            lead=c["models"][j["lead"]]
            for m in c["models"].values():
                require(m["n"]==n and m["errors"]==wrong and len(m["pairs"])==56,"covariance observation parity")
            require(lead["paired_vs_deformation"]["crossed"]["full_nll_delta_ci"][0]>0
                    and lead["paired_vs_deformation"]["crossed"]["wrong_nll_delta_ci"][0]>0,"covariance loss direction")
            keys=("n","errors","full_nll","wrong_nll","brier","observed_error","predicted_error","top10_recall",
                  "max_pair_abs_error","worst_observed_pair","pairs","conditions","paired_vs_deformation")
            out[k]={"models":{a:compact_model(m,keys) for a,m in c["models"].items()},
                    "archived_controls":c["archived_controls"],"lead_criteria":c["lead_criteria"],
                    "reference_replay":r,"prior_failed_replay":f}
        close(out["published_zero_exclusions"]["models"][j["lead"]]["max_pair_abs_error"],.1228421291980144,1e-12)
        return {"cohorts":out,"sensory_diagnostics":j["sensory_diagnostics"],"lead":j["lead"],
                "diagnostic_all_checks_pass":False,"original_replay_admitted":False}
    if name=="alice":
        require(j["status"]=="DEVELOPMENT_EXPOSED_SIMILARITY_ONLY","ALICE scope")
        d=j["design"]
        require(d["eligible_readers"]==96 and d["eligible_trials"]==576 and d["pair_opportunities"]==69120
                and d["pair_count"]==435 and d["duplicate_reader_count"]==1,"ALICE denominator")
        require(d["eligible_trials"]*120==d["pair_opportunities"],"ALICE set size")
        for k,n,folds in (("crossed",21409,9),("reader_only",69120,3)):
            c=j[k]
            require(c["readers"]==96 and c["pair_opportunities"]==n and len(c["folds"])==folds
                    and c["developmental_admission"] is False,"ALICE fold scope")
            m=c["models"]
            require(m["learned"]["mse"]>m["uniform"]["mse"] and m["uniform"]["learned_minus_model_mse_ci"][0]>0,
                    "ALICE uniform negative")
        close(j["crossed"]["models"]["learned"]["mse"],.2552774272286882,1e-12)
        return {"design":d,**{k:compact_model(j[k],("groups","readers","pair_opportunities","models","developmental_admission")) for k in ("crossed","reader_only")}}
    if name=="greeble":
        require(j["status"]=="DEVELOPMENT_EXPOSED" and j["prior_prescore_exact_match"] is True
                and j["lead_admitted"] is False and j["n"]==2520 and j["reader_groups"]==21 and len(j["folds"])==15,"Greeble scope")
        counts=dict(zip(j["classes"],j["actual_class_counts"],strict=True))
        require(len(counts)==17 and sum(counts.values())==2520 and counts["other"]==536 and counts["omission"]==0,"Greeble response categories")
        require(sum(x["passes_all"] for x in j["comparisons"].values())==1 and j["comparisons"]["shuffled"]["passes_all"] is True,"Greeble comparator gates")
        for m in j["models"].values():
            require(m["actual_wrong"]==1767 and m["actual_omitted"]==0,"Greeble wrong count")
            close(m["actual_wrong_rate"],1767/2520,1e-12)
            for tail,count in (("named_tails",286),("unique_tails",56)):
                t=m[tail]
                require(t["eligible_pairs"]==count and len(t["pairs"])==count,"Greeble tail coverage")
        close(j["models"]["learned"]["named_tails"]["max_directed_error"],.2827787414872499,1e-12)
        return {"n":2520,"readers":21,"response_counts":counts,"models":j["models"],"comparisons":j["comparisons"],"lead_admitted":False}
    if name=="loaiza":
        require(j["status"]=="LOAIZA_BINDING_DEVELOPMENT_EXPOSED" and j["retained_cohort_conditioned"] is True
                and j["individual_directed_pair_tail_identifiable"] is False and j["development_lead_admitted"] is False,"Loaiza scope")
        src=j["source"]; hist=src["pair_offer_histogram"]
        require(src["readers"]==60 and src["test_rows"]==18000 and len(j["folds"])==125
                and sum(hist.values())==34699 and max(map(int,hist))==4,"Loaiza support")
        require(sum(int(k)*v for k,v in hist.items())==36000,"Loaiza two rivals per trial")
        require(all(x["passed"] is False for x in j["lead_checks"].values()),"Loaiza admission")
        for m in j["overall"].values():
            require(m["n"]==18000,"Loaiza denominator")
            for x,y in zip(m["observed_roles"],[11825,3713,2462,0],strict=True):
                close(x,y/18000,1e-12)
        close(j["overall"]["binding"]["max_condition_role_error"],.05921438673006876,1e-12)
        require(all(j["paired_intervals"]["shuffled_binding"][k][0]<0<j["paired_intervals"]["shuffled_binding"][k][1] for k in ("full_nll","wrong_nll")),"Loaiza shuffled uncertainty")
        return compact_model(j,("source","geometry","overall","by_family","paired_intervals","lead_checks","individual_directed_pair_tail_identifiable"))
    if name=="ngiam":
        require(j["status"]=="DEVELOPMENT_EXPOSED" and j["raw_outcomes_exported"] is False and j["shape_responses"]==108000,"Ngiam scope")
        out={}
        for k in ("rank_conditioned","rank_free"):
            c=j[k]
            require(c["folds"]==20 and c["lead_admitted"] is False,"Ngiam admission")
            for m in c["models"].values():
                require(m["n"]==108000 and m["wrong"]==53685 and len(m["pairs"])==56,"Ngiam counts")
            rejected(c["comparisons"]["retrieval_shuffled_geometry"],"admitted")
            out[k]=compact_model(c,("folds","models","comparisons","lead_admitted"))
        return out
    if name=="sfu":
        require(j["status"]=="DEVELOPMENT_EXPOSED" and j["protected_access"] is False and j["raw_outcomes_exported"] is False
                and j["gaze_values_interpreted"] is False and set(j["experiments"])=={"Feedback2","Feedback3"},"SFU scope")
        out={}
        mappings={"Feedback2":(0,0,1,1,2,3,2,3),"Feedback3":(0,0,1,1,2,2,3,3)}
        for name,other,n,w,short,sw in (("Feedback2","Feedback3",17856,8008,1616,709),("Feedback3","Feedback2",12816,5127,685,376)):
            c=j["experiments"][name]; out[name]={}
            targets=mappings[name]
            legal={(i,t,r) for i,t in enumerate(targets) for r in range(4) if r!=t}
            for k,N,W in (("complete",n,w),("shorter_prefix",short,sw),("transfer_from_"+other,n,w)):
                d=c[k]; require(d["lead_admitted"] is False and len(d["models"])==8,"SFU admission")
                reference=None
                for m in d["models"].values():
                    require(m["n"]==N and m["wrong"]==W and len(m["pair_risks"])==24,"SFU counts")
                    pairs={(p["stimulus"],p["target"],p["rival"]):p for p in m["pair_risks"]}
                    require(set(pairs)==legal,"SFU stimulus-conditioned offer coverage")
                    total=errors=0
                    signature={}
                    for i,t in enumerate(targets):
                        row=[pairs[i,t,r] for r in range(4) if r!=t]
                        count=row[0]["n"]
                        require(type(count) is int and count>0 and all(p["n"]==count for p in row),"SFU stimulus denominators")
                        total+=count
                        for p in row:
                            require(0<=p["observed"]<=1 and 0<=p["predicted"]<=1,"SFU probability bounds")
                            observed=round(count*p["observed"])
                            close(count*p["observed"],observed,1e-8)
                            close(abs(p["observed"]-p["predicted"]),p["abs_error"],1e-12)
                            signature[(i,t,p["rival"])]=(count,observed)
                            errors+=observed
                        require(sum(p["observed"] for p in row)<=1+1e-12
                                and sum(p["predicted"] for p in row)<=1+1e-12,"SFU wrong mass")
                    require(total==N and errors==W,"SFU actual count parity")
                    if reference is None: reference=signature
                    require(signature==reference,"SFU observation parity across models")
                out[name][k]={**compact_model(d,("models","comparisons","lead_admitted")),
                              "directed_cell_unit":"stimulus_state × wrong_category",
                              "directed_cell_count":24}
        return out
    raise ValueError("unregistered retired adapter")


def adapt(name, j):
    # Reports describe prior exposure, not access performed by this replay.
    for flag in ("independent_qualified", "protected_outcomes_read"):
        if flag in j:
            rejected(j, flag)
    if name in ("rtnet-covariance","alice","greeble","loaiza","ngiam","sfu"):
        return "historical_failure", adapt_retired(name,j)
    if name == "rtnet-density":
        return adapt_density(j)
    if name == "collins-base":
        rejected(j, "human_validated_observer")
        c = j["source_counts"]
        require(j["folds"] == len(c["readers"]) == 11 and len(c["identities"]) == 9
                and c["presentations"] == 15840 and c["recorded_responses"] == 15679
                and c["correct"] == 6947 and c["wrong_selections"] == 8732 and c["omissions"] == 161
                and c["correct"]+c["wrong_selections"] == c["recorded_responses"]
                and c["recorded_responses"]+c["omissions"] == c["presentations"], "Collins counts")
        models = {k:compact_model(m, ("full_response_nll","wrong_choice_conditional_nll",
                    "absolute_wrong_mae_reader_target","absolute_wrong_mae_target_pooled",
                    "actual_wrong_fraction","mean_expected_wrong_fraction","response_brier",
                    "tail")) for k,m in j["models"].items()}
        for k,m in j["models"].items():
            require(("nll_delta_vs_identity_95pct_reader_bootstrap" in m) == (k != "identity_bias"),
                    "Collins comparator interval scope")
            models[k]["nll_delta_vs_identity_95pct_reader_bootstrap"] = m.get("nll_delta_vs_identity_95pct_reader_bootstrap")
            models[k]["interval_status"] = "reference_no_self_interval" if k == "identity_bias" else "archived"
        close(models["anchored_optical"]["full_response_nll"],1.7207113473325493,1e-12)
        return "historical_descriptive", {"counts":{k:c[k] for k in ("presentations","recorded_responses",
               "correct","wrong_selections","omissions")},"reader_count":11,"models":models}
    if name == "collins-attraction":
        require(j["status"] == "EXPOSED_SAME_FAMILY_ONLY_NOT_QUALIFIED"
                and j["no_new_human_data"] is True and len(j["attraction_weight_by_reader"]) == 11,
                "Collins attraction scope")
        require(set(j["models"]) == {"v1_optical_bias","v2_factorized","v3_geometric_attraction"},
                "Collins attraction models")
        close(j["models"]["v3_geometric_attraction"]["directed_top10_recall"],.7)
        return "historical_failure", compact_model(j, ("models","fit","counts_sha256","attraction"))
    if name == "sable-dev-bound":
        require(j["status"] == "EXPOSED_POSTHOC_STRUCTURAL_BOUND_NOT_INDEPENDENT"
                and j["supported_pairs"] == 499 and j["supported_nonzero_wrong_pairs"] == 24,
                "Sable bound scope")
        bound = max(1/(1+math.exp(-b[0])) for b in j["coefficients"])
        close(bound,j["maximum_possible_wrong_probability"],1e-12)
        require(len(j["nonzero_supported_pairs"]) == 24, "Sable pair coverage")
        for pair in j["nonzero_supported_pairs"]:
            close(pair["observed"]/pair["opportunities"],pair["observed_rate"],1e-12)
            close(pair["opportunities"]*bound,pair["maximum_model_expected_count"],1e-12)
        close(bound,.022018368865420287,1e-12)
        return "historical_failure", {"bound":bound,"pairs":j["nonzero_supported_pairs"],
                  "supported_pairs":499,"scope":j["scope"],"uncertainty":j["uncertainty"]}
    if name == "sable-dev-reliability":
        require(j["status"] == "EXPOSED_ABSOLUTE_RISK_RELIABILITY"
                and j["support"]["readers"] == 50 and j["support"]["responses"] == 3400
                and j["support"]["wrong"] == 65 and len(j["pairs"]) == 499
                and len(j["splits"]) == 1000,"Sable reliability scope")
        require(sum(p["errors"] for p in j["pairs"]) == 63
                and sum(p["errors"] > 0 for p in j["pairs"]) == 24,"Sable support")
        close(j["split_summary"]["top1_agree"]["mean"],.349)
        require(j["split_summary"]["top10_valid_splits"] == 976,"Sable split support")
        return "historical_descriptive", compact_model(j, ("support","split_summary","split_note",
             "simultaneous_interval_note","historical_prediction_comparison","pairs"))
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


def report_rows(text, names, width):
    rows = {}
    for line in text.splitlines():
        if not line.startswith("|"):
            continue
        parts = [v.strip() for v in line.strip("|").split("|")]
        if parts[0] in names:
            require(parts[0] not in rows and len(parts) == width, "report table structure")
            rows[parts[0]] = parts[1:]
    require(set(rows) == set(names), "report row coverage")
    return rows


def adapt_report(name, text):
    # Pinned aggregate reports only. Their decimal precision and uncertainty limits remain explicit.
    if name == "russian-dev":
        require("7,117 DEV-FIT / 3,799 exposed DEV-EVAL trials, 1,073 wrong, 23 omissions" in text
                and "neither reserve's outcomes accessed" in text, "Russian partition scope")
        names = ("Courier crowded","Courier uncrowded","Georgia crowded","Georgia uncrowded")
        rows = report_rows(text,names,6)
        models = ("credit","displacement","visibility","combined_ownership","shared")
        scores = {k:{m:dict(zip(("rank","conditional_wrong_nll"),map(float,v.split("/")),strict=True))
                    for m,v in zip(models,row,strict=True)} for k,row in rows.items()}
        tail = re.search(r"Absolute severe directed residuals remain: (.*?)\. Worst-target ranks",text)
        require(tail is not None, "Russian tail missing")
        pairs = []
        for cell in tail[1].split("; "):
            m = re.fullmatch(r"(Georgia|Courier) (uncrowded|crowded) (.+?) (\d+)/(\d+) vs credit ([\d.]+)/displacement ([\d.]+)",cell)
            require(m is not None,"Russian tail schema")
            f,c,p,e,n,credit,disp = m.groups()
            pairs.append({"condition":f+" "+c,"pair":p,"errors":int(e),"offers":int(n),
                          "credit_expected":float(credit),"displacement_expected":float(disp)})
        require(len(pairs)==4,"Russian pair coverage")
        require("[-.0628,-.0298]" in text and "[-.0857,-.0144]" in text,"Russian CI scope")
        return "historical_failure",{"dev_fit":7117,"dev_eval":3799,"wrong":1073,"omissions":23,
                "scores":scores,"pairs":pairs,"displacement_wrong_nll_delta_reader_ci":[-.0628,-.0298],
                "displacement_wrong_nll_delta_family_ci":[-.0857,-.0144],
                "precision":"rounded aggregate report, not original trial-level recomputation"}
    if name == "loomis-registration":
        require("46 valid rows/11316 trials/4313 errors, six shared readers" in text
                and "Close pooled Loomis nuisance branch" in text,"Loomis scope")
        names = tuple(f"{rep} {state}" for rep in ("pixel","DINO") for state in ("intact","mismatch","marginal","known"))
        rows = report_rows(text,names,3)
        keys = ("full_nll","conditional_wrong_nll","rank","absolute_wrong_l1","orientation_nll")
        scores = {k:{direction:dict(zip(keys,map(float,v.split("/")),strict=True))
                for direction,v in zip(("latin_fit_braille","braille_fit_latin"),row,strict=True)}
                for k,row in rows.items()}
        # Phase186 prose uses explicit state labels only for the first pair;
        # the second pair supplies its denominator, the third inherits the
        # verified 246-per-row design. Verify the exact three records.
        tail = re.search(r"Braille U→V54/246, expected intact.*?\. Pixel U→V/Q→O",text)
        require(tail is not None,"Loomis tail paragraph")
        num = r"(\d+(?:\.\d+)?)"
        patterns = (
            ("Braille","U→V",54, r"Braille U→V54/246, expected intact"+num+r"/mismatch"+num+r"/marginal"+num+r"/known"+num),
            ("Latin","M→U",61, r"Latin M→U61/246, expected"+num+r"/"+num+r"/"+num+r"/"+num),
            ("Latin","Q→O",65, r"Q→O65 expected"+num+r"/"+num+r"/"+num+r"/"+num),
        )
        pairs = []
        for family,pair,errors,pattern in patterns:
            matches = re.findall(pattern,tail[0])
            require(len(matches)==1,"Loomis tail coverage: "+pair)
            values = tuple(map(float,matches[0]))
            require(len(values)==4 and all(math.isfinite(v) and 0<=v<=246 for v in values),"Loomis expected counts")
            pairs.append({"family":family,"pair":pair,"errors":errors,"offers":246,
                "denominator_provenance":"Phase181 246 per valid row; Phase186 same 46 rows",
                **dict(zip(("intact","mismatch","marginal","known"),values,strict=True))})
        return "historical_failure", {"trials":11316,"errors":4313,"shared_readers":6,"scores":scores,
                "pairs":pairs,"precision":"rounded aggregate report; shared readers; no new fits"}
    if name == "sloan-phase156":
        names = ("Sloan 5deg","Sloan 10deg")
        rows = report_rows(text,names,7)
        keys = ("frozen_micro_rank","frozen_macro_rank","frozen_worst_target",
                "frozen_wrong_nll","uniform_wrong_nll","nested_combined_wrong_nll")
        require("observed 194, conditional predicted count 18.59" in text
                and ".9798/.9800 Sloan5/10 correct versus observed .7077/.6852" in text,"Sloan risk evidence")
        return "historical_failure", {"conditions":{k:dict(zip(keys,map(float,v),strict=True))
                for k,v in rows.items()},"frozen_correct":[.9798,.9800],"observed_correct":[.7077,.6852],
                "directed_pair":{"pair":"S→R","condition":"5deg","observed_errors":194,
                                 "expected_conditional_errors":18.59},
                "precision":"rounded aggregate report; conditional expected count, not absolute pair risk"}
    if name == "rastle-phase156":
        rows = report_rows(text,("G","H"),6)
        keys = ("factorized_full_nll","joint_full_nll","observed_triple_errors",
                "factorized_expected_triple_errors","joint_expected_triple_errors")
        require("Same 24 readers across G/H (not 48 independent readers)" in text
                and "NO_RESPONSE/OTHER (G 1125, H 1150)" in text,"Rastle scope")
        return "historical_descriptive", {"shared_readers":24,
            "scripts":{k:dict(zip(keys,map(float,v),strict=True)) for k,v in rows.items()},
            "valid_cvc":{"G":18842,"H":18818},"no_response_or_other":{"G":1125,"H":1150},
            "note":"Empirical joint-pattern reference, not visual observer; phonological confounding."}
    raise ValueError("unregistered aggregate report")


def loss_components(full, wrong_nll, wrong_fraction):
    require(all(math.isfinite(x) for x in (full,wrong_nll,wrong_fraction))
            and full >= 0 and wrong_nll >= 0 and 0 <= wrong_fraction <= 1,"loss component input")
    conditional_contribution = wrong_fraction*wrong_nll
    residual = full-conditional_contribution
    require(residual >= -1e-10,"negative loss remainder")
    return {"full_nll":full,"conditional_wrong_nll":wrong_nll,"wrong_fraction":wrong_fraction,
            "weighted_wrong_nll":conditional_contribution,"event_loss_remainder":residual}


def diagnose(stages):
    by = {r["id"]:r["metrics"] for s in stages for r in s["results"]}
    c = by["collins-base"]["counts"]
    q = c["wrong_selections"]/c["recorded_responses"]
    cm = by["collins-attraction"]["models"]
    c_loss = {k:{**loss_components(m["full_choice_nll"],m["conditional_wrong_nll"],q),
                "severe_recall":m["directed_top10_recall"],
                "wrong_risk_mae_per_presentation":m["absolute_wrong_mae_reader_target"]}
              for k,m in cm.items()}
    close(c_loss["v2_factorized"]["event_loss_remainder"],c_loss["v3_geometric_attraction"]["event_loss_remainder"],1e-12)
    rt = {}
    for cohort in ("primary","sensitivity"):
        rt[cohort] = {k:{**loss_components(m["full_nll"],m["wrong_nll"],m["observed_error"]),
                   "observed_wrong":m["observed_error"],"predicted_wrong":m["predicted_error"],
                   "signed_wrong_risk_bias":m["predicted_error"]-m["observed_error"],
                   "severe_recall":m["top10_recall"],"max_pair_error":m["max_pair_abs_error"]}
                   for k,m in by["rtnet"][cohort]["models"].items()}
    bound = by["sable-dev-bound"]["bound"]
    reliability = by["sable-dev-reliability"]
    strongest = max(by["sable-dev-bound"]["pairs"],key=lambda p:p["observed_rate"])
    pairs = {(p["target"],p["rival"]):p for p in reliability["pairs"]}
    pair = pairs[(strongest["target"],strongest["rival"])]
    require(pair["offers"] == strongest["opportunities"] and pair["errors"] == strongest["observed"],
            "Sable cross-archive pair parity")
    close(pair["observed"],strongest["observed_rate"],1e-12)
    # Retain separate source-specific evidence and units: no weighted global score or model admission.
    cov=by["rtnet-covariance"]
    for cohort,c in cov["cohorts"].items():
        density=by["rtnet-density"]["cohorts"][cohort]["models"]
        for k,m in c["archived_controls"].items():
            for metric in ("full_nll","wrong_nll","brier","top10_recall","max_pair_abs_error","observed_error","predicted_error"):
                close(m[metric],density[k]["archived"][metric],1e-12)
    cross_task={
        "digit_covariance":{k:{"full_delta_ci":v["models"][cov["lead"]]["paired_vs_deformation"]["crossed"]["full_nll_delta_ci"],
            "wrong_delta_ci":v["models"][cov["lead"]]["paired_vs_deformation"]["crossed"]["wrong_nll_delta_ci"]}
            for k,v in cov["cohorts"].items()},
        "arrangement_mse_delta_vs_shuffled":by["alice"]["crossed"]["models"]["shuffled"]["learned_minus_model_mse_ci"],
        "naming_learned_vs_optical":by["greeble"]["comparisons"]["optical"],
        "context_binding_vs_shuffled":by["loaiza"]["paired_intervals"]["shuffled_binding"],
        "whole_report_vs_shuffled_geometry":{k:v["comparisons"]["retrieval_shuffled_geometry"] for k,v in by["ngiam"].items()},
        "learning_lead_vs_naive_bayes":{k:v["complete"]["comparisons"]["naive_bayes"] for k,v in by["sfu"].items()},
        "interpretation":"Real structure sometimes beats a shuffled or weak control, but neither this nor average loss establishes severe-rival specificity. Distinct tasks, supports and populations; no pooled estimates or shared parameter claim."
    }
    return {"collins_recorded_choice_decomposition":c_loss,"rtnet_choice_decomposition":rt,
            "rtnet_density_aggregate_diagnostic":by["rtnet-density"],
            "cross_task_specificity_negative_controls":cross_task,
            "nll_note":"Full loss minus empirical wrong fraction times conditional wrong loss; exact chain rule for positive normalized distributions, reported loss remainder may reflect archived numerical clipping. Collins conditional on recorded choices; RTNet reconstructed cohort. No omission NLL inferred.",
            "sable_dev_bound":{"frozen_model_max_rival_probability":bound,"strongest_pair":strongest,
                "simultaneous_interval":pair["simultaneous95"],"historical_predictions":pair["predictions"],
                "observed_to_model_bound_ratio":strongest["observed_rate"]/bound,
                "lower_interval_above_bound":pair["simultaneous95"][0]>bound,
                "top1_reader_half_agreement":reliability["split_summary"]["top1_agree"]["mean"],
                "note":"Same exposed 50 DEV readers in both archives. Not a new independent test."},
            "failure_classes":{
                "structural":"synthetic attachment collision corrected; human specificity not established",
                "risk":"global error-head bound can exclude observed severe risks; RTNet digit probability miscalibrated",
                "rivals":"Collins attraction improves conditional mean NLL with lower severe recall; Russian/Loomis directional tails persist",
                "context":"Rastle empirical joint errors not predicted by independent positions; phonology not isolated",
                "uncertainty":"Sable sparse pairs and overlapping repeated reader splits limit tail inference",
                "eligibility":"no newly admitted independent source; never tune retired or held outcomes"},
            "next_development_decision":"Close covariance and repeated exposed-fold tuning. Audit existing source inventory for a concrete eligible learned multiway direct-choice partition with actual alternatives and exact stimulus linkage; no protected access or broad search. If none, document specific missing geometry/choice provenance before new mechanism. Context and learning negatives do not substitute for direct choices."}


def replay(reg, root=ROOT, reader=checked_read):
    validate(reg)  # Entire registry validated before any evidence access.
    for path, sha in LEDGERS.items():
        reader(root, path, sha)
    stages = [{"stage": i, "name": name, "status": "not_qualified", "results": [],
               "blocked": [], "not_run": []} for i,name in enumerate(STAGES)]
    stages[0]["status"] = "archive_provenance_verified_only"
    for row in sorted(reg["sources"], key=lambda r:(r["stage"],r["id"])):
        data = reader(root, row["path"], row["blob"])
        status, metrics = (adapt(row["id"], strict_json(data)) if row["path"].endswith(".json")
                           else adapt_report(row["id"], data.decode("utf-8")))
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
            "execution":"complete", "source_count":len(reg["sources"]), "human_source_count":18,
            "human_adapter_count":22, "human_archive_count":21, "nonhuman_control_count":3, "ledgers":LEDGERS,
            "diagnostics":diagnose(stages),
            "independent_qualified":False, "synthesis_authorized":False, "new_outcomes_read":False,
            "protected_outcomes_read":False, "fit_performed":False, "stages":stages,
            "first_actionable_blocker":{"stage":2,"kind":"scientific_and_identifiability",
              "decision":"Stop covariance refitting. Establish a distinct eligible direct-choice development partition before another mechanism comparison; use existing evidence ledger for targeted geometry and actual-choice certification.",
              "reason":"Risk calibration, conditional directed ranks and severe tails fail separately. Numerical structural repair and average NLL cannot compensate. Stage1 coverage remains incomplete."},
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
