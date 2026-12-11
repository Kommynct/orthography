"""Tests for bounded exposed Collins renderer sensitivity, without qualification."""
import dataclasses
import json
import tempfile
import unittest
from pathlib import Path

import numpy as np

import collins_observer as c
import collins_sensitivity as s


class CollinsSensitivityTests(unittest.TestCase):
    def test_grid_fixed_and_source_independent(self):
        self.assertEqual(len(s.CONDITIONS), 14)
        self.assertEqual(len(set(x.name for x in s.CONDITIONS)), 14)
        self.assertEqual(s.CONDITIONS[0], s.BASE)
        self.assertTrue(set(s.SKELETON_CONDITIONS).issubset(
            {x.name for x in s.CONDITIONS}))
        self.assertTrue(all(x.stroke_cm > 0 for x in s.CONDITIONS))

    def test_default_renderer_bit_identical(self):
        for label in c.IDS:
            np.testing.assert_array_equal(
                c.image_mask(label),
                c.image_mask(label, stroke_cm=c.SCHEMATIC_STROKE_CM,
                             line_shift_cm=0, magnification=1))

    def test_foreground_contrast_and_polarity_are_algebraic_only(self):
        reference = s.masks_for(s.BASE)
        cases = [
            dataclasses.replace(s.BASE, contrast=0.35),
            dataclasses.replace(s.BASE, contrast=0.65, polarity="light"),
            dataclasses.replace(s.BASE, polarity="light"),
        ]
        for item in cases:
            rendered = s.masks_for(item)
            for key in c.IDS:
                np.testing.assert_allclose(
                    reference[key], rendered[key], atol=2e-7, rtol=0)

    def test_geometric_perturbations_change_pixels(self):
        normal = s.masks_for(s.BASE)
        for item in (
                dataclasses.replace(s.BASE, stroke_cm=0.3),
                dataclasses.replace(s.BASE, offset_cm=0.35),
                dataclasses.replace(s.BASE, magnification=0.8)):
            other = s.masks_for(item)
            self.assertGreater(
                sum(np.count_nonzero(normal[k] != other[k]) for k in c.IDS),100)

    def test_invalid_geometry_rejected_without_fallback(self):
        with self.assertRaises(ValueError):
            c.image_mask("O1S1", stroke_cm=0)
        with self.assertRaises(ValueError):
            c.image_mask("O1S1", magnification=0)
        with self.assertRaises(ValueError):
            s.masks_for(dataclasses.replace(s.BASE, contrast=0))

    def test_fold_calibration_does_not_read_held_reader(self):
        counts, _ = c.load_counts()
        d = c.optical_distance(s.masks_for(s.BASE))
        fit, miss = s.training_folds(counts,d,with_bias=True)
        altered = counts.copy()
        altered[0,:,:] = 0
        new_fit, new_miss = s.training_folds(altered,d,with_bias=True)
        np.testing.assert_allclose(fit[0]["prior"],new_fit[0]["prior"])
        self.assertEqual(
            tuple(fit[0][k] for k in ("beta","lapse","bias")),
            tuple(new_fit[0][k] for k in ("beta","lapse","bias")))
        self.assertEqual(miss[0],new_miss[0])
        unbiased,_ = s.training_folds(counts,d,with_bias=False)
        self.assertTrue(all(f["bias"] == 0 for f in unbiased))

    def test_locked_probabilities_are_normalized(self):
        counts, _ = c.load_counts()
        d = c.optical_distance(s.masks_for(s.BASE))
        fitted, missing = s.training_folds(counts,d,with_bias=True)
        p = s.locked_predictions(d, fitted)
        np.testing.assert_allclose(p.sum(axis=2),np.ones((11,9)),atol=1e-12)
        m = s.compact_score(counts,p,missing)
        self.assertAlmostEqual(m["full_nll"],1.7207113528,places=5)
        self.assertEqual(m["directed_top10_recall"],0.9)

    def test_baseline_distance_matches_archived_previous_geometry(self):
        saved = c.HERE/"results/collins/collins-dev-20261211-04/report.json"
        previous=json.loads(saved.read_text())
        expected=np.asarray(previous["distance_matrices"]["anchored_optical"])
        actual=c.optical_distance(s.masks_for(s.BASE))
        np.testing.assert_allclose(actual, expected, atol=6e-7, rtol=0)


if __name__ == "__main__":
    unittest.main()
