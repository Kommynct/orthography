import unittest

import numpy as np

import structural_survival as s


class SurvivalTests(unittest.TestCase):
    def test_pair_incidence(self):
        rows = np.zeros((10, 487))
        rows[0, 0] = .8
        rows[1, -1] = .9
        rows[9, 81] = .75
        r = s.census(rows, 5)
        np.testing.assert_array_equal(r["axes"]["histogram"], [2, 3, 0, 0, 0, 0, 0])
        self.assertEqual(r["raw"]["failed_pairs"], 1)
        self.assertEqual(r["minimized"]["failed_pairs"], 1)
        self.assertEqual(r["nominal"]["failed_pairs"], 1)
        self.assertEqual(r["only_after_minimization"], 1)
        # Omit each vertex independently. Edges are 01, 02 and 34.
        np.testing.assert_array_equal(r["all"]["histogram"], [0, 1, 4, 0, 0, 0, 0])

    def test_missing_and_boundary(self):
        rows = np.full((6, 487), .74)
        self.assertEqual(s.census(rows, 4)["all"]["histogram"][0], 1)
        for x in (rows[:, :-1], rows[1:], np.full_like(rows, np.nan)):
            with self.assertRaises(ValueError):
                s.census(x, 4)

    def test_rival_loss(self):
        x = np.zeros((6, 487))
        x[0, :] = .82
        y = np.zeros_like(x)
        y[2, 82:163].reshape(9, 9)[:, 5:] = .96
        r = s.comparison(x, y, True)
        self.assertTrue(r["initial"]["guarded_gain"])
        self.assertFalse(r["all"]["guarded_gain"])
        self.assertEqual(len(r["extra"]["new_rows"]), 36)
        self.assertEqual(r["all"]["new_rows"][-1], [0, 3, "14/minimized", 8, 8])
        self.assertFalse(s.comparison(x, y*0, False)["all"]["guarded_gain"])
        self.assertFalse(s.comparison(x, x, True)["all"]["guarded_gain"])

    def test_pruning_and_incidence(self):
        raw = np.zeros((31, 31), bool)
        raw[15, 8:23] = True
        raw[13:21, 8] = raw[13:21, 22] = True
        np.testing.assert_array_equal(s.prune(raw, 1.99), raw)
        cut = s.prune(raw, 2.)
        self.assertEqual(s.incidence(raw), (1, 0, 0, 4, 2))
        self.assertEqual(s.incidence(cut), (1, 0, 0, 2, 0))
        np.testing.assert_array_equal(np.argwhere(raw ^ cut), [[13, 8], [13, 22], [14, 8], [14, 22]])

    def test_crossbar_overhangs_survive(self):
        raw = np.zeros((31, 31), bool)
        raw[15, 4:27] = True
        raw[13:21, 8] = raw[13:21, 22] = True
        self.assertEqual(s.incidence(raw), (1, 0, 0, 6, 2))
        np.testing.assert_array_equal(s.prune(raw, 1.99), raw)
        cut = s.prune(raw, 2.)
        self.assertEqual(s.incidence(cut), (1, 0, 0, 4, 2))
        np.testing.assert_array_equal(cut[15], raw[15])
        self.assertEqual(raw.sum()-cut.sum(), 4)

    def test_on_full_set(self):
        table = np.zeros((4, 4, 9, 9))
        table[3, 3, :, 5:] = .81
        table[3, 0, :, :4] = .78
        table[0, 3, :, 5:] = .99
        result = s.compare((0, 3), table)
        self.assertEqual(result["failing_total"][3, 0], 36)
        self.assertEqual(result["failing_on_full"][3, 0], 0)
        self.assertEqual(result["failing_on_full"][0, 3], 36)
        self.assertEqual(result["left_with_right_full"], {"1001": 36})
        self.assertEqual(result["right_with_left_full"], {"0001": 36})
        self.assertEqual(s.compare((0, 3), table*0)["left_with_right_full"], {})

    def test_verified_stage_order(self):
        masks = np.zeros((4, 9, 4, 64, 64), bool)
        masks[:, :, :, 10, 10:45] = True
        masks[3, 7, 1, 10:41, 22] = True
        (values, _, _, dense, saved), work = s.score(masks)
        self.assertEqual(work["unique"], 2)
        self.assertEqual(values.shape, (6, 4, 4, 9, 9))
        self.assertAlmostEqual(values[2, 0, 0, 8, 7], 1., places=5)
        self.assertLess(values[2, 0, 1, 8, 7], .99)
        for x in (dense, saved):
            np.testing.assert_allclose(values, x, atol=1e-6, rtol=0)
