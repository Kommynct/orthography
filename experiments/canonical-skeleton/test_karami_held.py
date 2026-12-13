"""Tests of frozen prediction replay, reader clustering and exposure isolation."""
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import numpy as np

from karami_calibration import load_certified, target
from karami_held import FIT, load_predictions, evaluation_choices, metrics, paired_bootstrap, admission, groups, standard_schedule_mask


class HeldTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.a, cls.sc, _, _ = load_certified()

    def test_frozen_archive(self):
        a, lp = load_predictions(self.a, self.sc)
        self.assertEqual(lp.shape, (3, 2, 69156, 4))
        self.assertEqual(int(groups(a)["held_transfer_pooled"].sum()), 5184)

    def test_standard_sensitivity_selection(self):
        pred, _ = load_predictions(self.a, self.sc)
        standard = standard_schedule_mask(self.a, pred)
        self.assertEqual(len(set(zip(pred[~standard, 0], pred[~standard, 2]))), 6)
        self.assertTrue(np.any(standard))

    def test_corrupt_archive(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp)
            (p / "source.json").write_bytes((FIT / "source.json").read_bytes())
            (p / "predictions.npz").write_bytes(b"corrupt")
            with self.assertRaisesRegex(ValueError, "prediction file pin"):
                load_predictions(self.a, self.sc, p)

    def test_evaluation_selector_isolation(self):
        a = np.zeros((4, 11), dtype=np.int64)
        a[:, 0] = [1, 1, 2, 2]
        a[:, 1] = [0, 2, 0, 2]
        a[:, 3] = [5, 6, 7, 8]
        a[:, 8] = [0, 1, 1, 0]
        class Guard:
            def __len__(self):
                return 3
            def __getitem__(self, idx):
                rows, cols = idx
                np.testing.assert_array_equal(rows, [0, 2])
                self_assert = (cols == slice(5, 7))
                assert self_assert
                return np.array([[0., 1.], [1., 0.]])
        cells = np.empty((1, 2), dtype=object)
        cells[0, 0] = Guard()
        cells[0, 1] = Guard()
        report = {"human_outcome_values_read": False, "attempted_experiments": [],
                  "selected_evaluation_opportunities": 0, "held_outcomes_read": False,
                  "transfer_outcomes_read": False}
        with patch("karami_held.HELD_PRED_ROWS", 4):
            bad = a.copy()
            bad[1, 8] = 0
            with self.assertRaises(ValueError):
                evaluation_choices({"MainChoiceData": cells}, bad, report)
            self.assertFalse(report["human_outcome_values_read"])
            bad = a.copy()
            bad[3, 1] = 10
            with self.assertRaises(ValueError):
                evaluation_choices({"MainChoiceData": cells}, bad, report)
            self.assertFalse(report["human_outcome_values_read"])
            y = evaluation_choices({"MainChoiceData": cells}, a, report)
        np.testing.assert_array_equal(y, [0, 1, 0, 1])
        self.assertEqual(report["selected_evaluation_opportunities"], 4)

    def test_metrics_and_bootstrap(self):
        t = np.arange(4)
        y = t ^ 1
        lp = np.log(np.full((4, 4), .25))
        m = metrics(lp, y, t, np.ones(4, dtype=int), np.full(4, 7))
        self.assertAlmostEqual(m["nll"], np.log(4))
        self.assertAlmostEqual(m["wrong_identity_brier"], .0625)
        self.assertAlmostEqual(m["feature_error_rates"]["orientation"]["actual"], 1)
        self.assertAlmostEqual(m["feature_error_rates"]["color"]["actual"], 0)
        self.assertEqual(len(m["directed_cells"]), 12)
        x = paired_bootstrap(np.full(4, -.2), np.array([1, 1, 2, 2]), np.array([1, 2, 1, 2]))
        np.testing.assert_allclose(x["ci95"], [-.2, -.2])
        self.assertEqual(x["readers_by_cohort"], {"1": 2, "2": 2})

    def test_admission_requires_every_gate(self):
        a = {"nll": 1., "mean_directed_absolute_error": .2,
             "worst_directed_absolute_error": .3, "severe_top8_hits": 4}
        b = {"nll": .9, "mean_directed_absolute_error": .1,
             "worst_directed_absolute_error": .2, "severe_top8_hits": 4}
        result = {g: {"models": {"independent": dict(a), "mixed": dict(b)},
                      "paired_reader_bootstrap": {"ci95": [-.2, -.01]}}
                  for g in ("held_transfer_pooled", "held_near", "held_far", "held_test", "held_training")}
        self.assertTrue(all(admission(result).values()))
        result["held_far"]["models"]["mixed"]["nll"] = 1.
        self.assertFalse(all(admission(result).values()))


if __name__ == "__main__":
    unittest.main()
