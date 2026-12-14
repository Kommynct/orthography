import copy
import json
import unittest
from pathlib import Path
import staged_verifier as v


class VerifierTests(unittest.TestCase):
    def setUp(self):
        self.reg = v.strict_json((v.HERE/"staged-verifier-registry.json").read_bytes())

    def rejected_before_read(self, edit):
        r = copy.deepcopy(self.reg)
        edit(r)
        def forbidden(*_):
            self.fail("read before manifest validation")
        with self.assertRaises(ValueError):
            v.replay(r, reader=forbidden)

    def test_registry(self):
        v.validate(self.reg)

    def test_route_swap(self):
        self.rejected_before_read(lambda r:r["sources"][0].update(path=r["sources"][1]["path"]))

    def test_hash_swap(self):
        self.rejected_before_read(lambda r:r["sources"][0].update(blob=r["sources"][1]["blob"]))

    def test_exposure_escalation(self):
        self.rejected_before_read(lambda r:r["sources"][0].update(exposure="independent"))

    def test_qualification_escalation(self):
        self.rejected_before_read(lambda r:r["sources"][0].update(qualification=True))

    def test_task_mismatch(self):
        self.rejected_before_read(lambda r:r["sources"][0].update(task="fixed_digit_choice"))

    def test_stage_mismatch(self):
        self.rejected_before_read(lambda r:r["sources"][0].update(stage=5))

    def test_forbidden_operation(self):
        self.rejected_before_read(lambda r:r["sources"][0].update(operation="fit"))

    def test_protected_payload(self):
        self.rejected_before_read(lambda r:r["blocked"][0].update(path="protected.json"))

    def test_missing_reserve(self):
        self.rejected_before_read(lambda r:r["blocked"].pop())

    def test_missing_source(self):
        self.rejected_before_read(lambda r:r["sources"].pop())

    def test_duplicate(self):
        self.rejected_before_read(lambda r:r["sources"].append(r["sources"][0]))

    def test_ledger_change(self):
        self.rejected_before_read(lambda r:r["ledgers"].update({"history/DATA.md":"0"*40}))

    def test_json(self):
        for s in ('{"x":1,"x":2}', '{"x":NaN}'):
            with self.assertRaises(ValueError):
                v.strict_json(s)

    def test_hash(self):
        with self.assertRaises(ValueError):
            v.checked_read(v.ROOT,"history/DATA.md","0"*40)

    def test_replay(self):
        paths = []
        def reader(root,path,sha):
            paths.append(path)
            return v.checked_read(root,path,sha)
        report = v.replay(self.reg, reader=reader)
        self.assertEqual(set(paths), set(v.LEDGERS) | {r["path"] for r in self.reg["sources"]})
        self.assertEqual(len(paths), 27)
        human_paths = {r["path"] for r in self.reg["sources"] if r["exposure"] not in ("synthetic_control","qualitative_negative_control")}
        self.assertEqual(report["human_archive_count"],len(human_paths))
        self.assertEqual([len(s["results"]) for s in report["stages"]], [0,5,12,5,3,0])
        self.assertEqual(report["stages"][5]["status"],"blocked_no_independent_witness")
        for flag in ("independent_qualified","synthesis_authorized","new_outcomes_read",
                     "protected_outcomes_read","fit_performed"):
            self.assertIs(report[flag],False)
        self.assertEqual(report, v.replay(self.reg))

    def test_collins_interval_scope(self):
        row = next(r for r in self.reg["sources"] if r["id"] == "collins-base")
        j = v.strict_json(v.checked_read(v.ROOT,row["path"],row["blob"]))
        _, m = v.adapt(row["id"],j)
        self.assertIsNone(m["models"]["identity_bias"]["nll_delta_vs_identity_95pct_reader_bootstrap"])
        self.assertEqual(m["models"]["identity_bias"]["interval_status"],"reference_no_self_interval")
        j["models"]["anchored_optical"].pop("nll_delta_vs_identity_95pct_reader_bootstrap")
        with self.assertRaises(ValueError):
            v.adapt(row["id"],j)

    def test_fixed_rival_minimax(self):
        b,w=v.fixed_rival_minimax([.4,.1],[.2,.8])
        self.assertAlmostEqual(b,.3)
        self.assertEqual(w,[0,1])
        self.assertAlmostEqual(v.fixed_rival_minimax([.2,.4],[0.,1.])[0],.2)
        self.assertAlmostEqual(v.fixed_rival_minimax([.2,.3],[.4,.6])[0],0.)
        for o,q in (([.8,.8],[.5,.5]),([.2,.1],[.3,.3]),([float("nan"),0],[.5,.5])):
            with self.assertRaises(ValueError):
                v.fixed_rival_minimax(o,q)

    def test_density_aggregate_oracle(self):
        row=next(r for r in self.reg["sources"] if r["id"]=="rtnet-density")
        j=v.strict_json(v.checked_read(v.ROOT,row["path"],row["blob"]))
        _,d=v.adapt(row["id"],j)
        m=d["cohorts"]["published_zero_exclusions"]["models"]["density_7_bias/factorial"]["aggregate"]
        self.assertAlmostEqual(m["event_kl"],.04481137117872705,places=12)
        self.assertAlmostEqual(m["weighted_rival_kl"],.033016886297154616,places=12)
        self.assertAlmostEqual(m["perfect_aggregate_event_correction_max_pair_error"],.09829977336604834,places=12)
        self.assertAlmostEqual(m["minimum_max_pair_error_any_aggregate_target_scalar"],.07785361618446494,places=12)
        self.assertEqual(m["lower_bound_witness"],{"target":1,"rivals":[7,8]})
        bad=copy.deepcopy(j["cohorts"]["published_zero_exclusions"]["models"]["uniform"])
        bad["pairs"][0]["rival"]=bad["pairs"][1]["rival"]
        with self.assertRaises(ValueError):
            v.aggregate_digit_diagnostic(bad)

    def test_retired_covariance_not_admitted(self):
        r=next(x for x in self.reg["sources"] if x["id"]=="rtnet-covariance")
        j=v.strict_json(v.checked_read(v.ROOT,r["path"],r["blob"]))
        _,m=v.adapt(r["id"],j)
        self.assertFalse(m["original_replay_admitted"])
        self.assertFalse(m["diagnostic_all_checks_pass"])
        j["original_replay_admitted"]=True
        with self.assertRaises(ValueError):
            v.adapt(r["id"],j)

    def test_sparse_context_not_identity_gate(self):
        r=next(x for x in self.reg["sources"] if x["id"]=="loaiza")
        j=v.strict_json(v.checked_read(v.ROOT,r["path"],r["blob"]))
        _,m=v.adapt(r["id"],j)
        self.assertFalse(m["individual_directed_pair_tail_identifiable"])
        j["individual_directed_pair_tail_identifiable"]=True
        with self.assertRaises(ValueError):
            v.adapt(r["id"],j)

    def test_sfu_stimulus_conditioned_cells(self):
        r=next(x for x in self.reg["sources"] if x["id"]=="sfu")
        j=v.strict_json(v.checked_read(v.ROOT,r["path"],r["blob"]))
        _,m=v.adapt(r["id"],j)
        for experiment in m.values():
            for partition in experiment.values():
                self.assertEqual(partition["directed_cell_count"],24)
        j["experiments"]["Feedback2"]["complete"]["models"]["joint_rule"]["pair_risks"][0]["target"]=1
        with self.assertRaises(ValueError):
            v.adapt(r["id"],j)

    def test_loss_decomposition(self):
        self.assertAlmostEqual(v.loss_components(1.2,2.,.25)["event_loss_remainder"],.7)
        for args in ((.1,2.,.5),(1.,2.,1.1),(float("nan"),1.,.1)):
            with self.assertRaises(ValueError):
                v.loss_components(*args)

    def test_direct_diagnostics(self):
        d = v.replay(self.reg)["diagnostics"]
        c = d["collins_recorded_choice_decomposition"]
        self.assertAlmostEqual(c["v2_factorized"]["event_loss_remainder"],
                               c["v3_geometric_attraction"]["event_loss_remainder"],places=12)
        self.assertLess(c["v3_geometric_attraction"]["severe_recall"],c["v2_factorized"]["severe_recall"])
        self.assertGreater(d["rtnet_choice_decomposition"]["primary"]["multiscale_kernel/factorial"]["signed_wrong_risk_bias"],0)
        self.assertGreater(d["sable_dev_bound"]["observed_to_model_bound_ratio"],15)

    def test_report_wrong_table(self):
        with self.assertRaises(ValueError):
            v.report_rows("| a | 1 |\n| a | 2 |",("a",),2)

    def test_loomis_tail_notation(self):
        row = next(r for r in self.reg["sources"] if r["id"] == "loomis-registration")
        report = v.checked_read(v.ROOT,row["path"],row["blob"]).decode("utf-8")
        status, m = v.adapt_report(row["id"],report)
        self.assertEqual(status,"historical_failure")
        self.assertEqual([(p["family"],p["pair"],p["errors"],p["offers"]) for p in m["pairs"]],
                         [("Braille","U→V",54,246),("Latin","M→U",61,246),("Latin","Q→O",65,246)])
        self.assertEqual(m["pairs"][1]["marginal"],2.55586)
        self.assertEqual(m["pairs"][2]["known"],19.05382)
        with self.assertRaises(ValueError):
            v.adapt_report(row["id"],report.replace("M→U61/246","M→U61/245"))

    def test_karami_interval_scope(self):
        row = next(r for r in self.reg["sources"] if r["id"] == "karami")
        j = v.strict_json(v.checked_read(v.ROOT, row["path"], row["blob"]))
        _, m = v.adapt("karami", j)
        for s in m["scenarios"].values():
            self.assertIsNone(s["groups"]["dev_test"]["paired_reader_bootstrap"])
            self.assertEqual(s["groups"]["dev_test"]["interval_status"], "not_reported_development")
            self.assertIsInstance(s["groups"]["held_near"]["paired_reader_bootstrap"], dict)
        j["scenarios"]["conservative"]["groups"]["held_near"].pop("paired_reader_bootstrap")
        with self.assertRaises(ValueError):
            v.adapt("karami", j)

    def test_structural_label_mismatch(self):
        row = next(r for r in self.reg["sources"] if r["id"] == "phase163-structure")
        j = v.strict_json(v.checked_read(v.ROOT,row["path"],row["blob"]))
        j["names"][0],j["names"][1] = j["names"][1],j["names"][0]
        with self.assertRaises(ValueError):
            v.adapt(row["id"],j)

    def test_qualitative_pair_mapping(self):
        row = next(r for r in self.reg["sources"] if r["id"] == "phase152-negative")
        j = v.strict_json(v.checked_read(v.ROOT,row["path"],row["blob"]))
        j["results"]["credit"]["all_pairs"][0]["family"] = True
        with self.assertRaises(ValueError):
            v.adapt(row["id"],j)

    def test_historical_failure_not_override(self):
        self.assertEqual(v.checks({"a":True,"b":False},1,2),{"a":True,"b":False})
        with self.assertRaises(ValueError):
            v.checks({"a":True,"b":True},1,2)

    def test_original_phase156_guards(self):
        from phase156.test_metrics import test as metrics
        from phase156.test_trials import test as trials
        from phase156.partition import test as partition
        metrics()
        trials()
        partition()


if __name__ == "__main__":
    unittest.main()
