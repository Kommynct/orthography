import unittest

import numpy as np

import joint_response as jr
import joint_response_controls as c


class ResponseTests(unittest.TestCase):
    def test_domain(self):
        H = c.contrast()
        np.testing.assert_allclose(H.sum(axis=0), 0, atol=1e-14)
        np.testing.assert_allclose(H.T @ H, np.eye(3)*1.08**2, atol=1e-14)
        self.assertEqual(len(c.a.old.FINE), 1200)
        extra = [x for x in c.index(9) if max(x[3:]) >= 5]
        train = [x for x in c.index(9) if max(x[3:]) < 5]
        self.assertEqual(train, c.index(5))
        self.assertEqual(len(set(map(tuple, train + extra))), 2922)
        self.assertEqual((len(train), len(extra)), (906, 2016))

    def test_joint_stencil_recovers_partial_response(self):
        rng = np.random.default_rng(246)
        ref = rng.random((6, 3))
        J = np.zeros((6, 3, 16))
        table = {}
        probes = np.vstack([np.zeros(4), np.stack([np.eye(4), -np.eye(4)], 1).reshape(8, 4)])
        for k, (i, j) in enumerate(jr.PAIRS):
            x, y = rng.random((2, 3, 4))
            J[k, :, 4*i:4*i+4] = x
            J[k, :, 4*j:4*j+4] = y
            for u, a in enumerate(probes):
                for v, b in enumerate(probes):
                    table[i, j, u, v] = ref[k] + x @ a + y @ b + .03*(a @ b)
        p, observed, mixed = jr.response(table, 3)
        np.testing.assert_allclose(ref.ravel(), p)
        np.testing.assert_allclose(J.reshape(18, 16), observed, atol=1e-14)
        np.testing.assert_allclose([row["maximum"] for row in mixed], .03)
        table.popitem()
        with self.assertRaises(ValueError):
            jr.response(table, 3)

    def test_failed_start_all_blocks_necessary(self):
        p = np.full(6, .91)
        J = np.zeros((6, 16))
        for k, (i, j) in enumerate(jr.PAIRS):
            J[k, [4*i, 4*j]] = -.05
        d, _ = jr.directions(p, J)
        np.testing.assert_allclose(p + J @ d["joint"], .81)
        self.assertAlmostEqual(max(p + J @ d["pair"]), .91)
        np.testing.assert_allclose(d["joint"].reshape(4, 4)[:, 1:], 0)
        perm = np.array([2, 0, 3, 1])
        relabel = J.reshape(6, 4, 4)[:, perm].reshape(6, 16)
        order = [jr.PAIRS.index(tuple(sorted((perm[i], perm[j])))) for i, j in jr.PAIRS]
        alt, _ = jr.directions(p[order], relabel[order])
        np.testing.assert_allclose(alt["joint"], d["joint"])

    def test_stitch_can_break_a_protected_row(self):
        p = np.tile([.85, .73], 6)
        J = np.zeros((12, 16))
        for k, (i, j) in enumerate(jr.PAIRS):
            J[2*k, [4*i, 4*j]] = -.04
            J[2*k+1, [4*i, 4*j]] = .01
        moves, _ = jr.directions(p, J)
        joint = p + J @ moves["joint"]
        self.assertLessEqual(max(joint[1::2]), jr.LIMIT+1e-12)
        self.assertLess(max(joint), .85)
        self.assertEqual(len(jr.change(p, p+J @ moves["independent"])["new_failures"]), 6)

    def test_atomic_rejection_and_transfer(self):
        p = np.array([.93, .74])
        y = np.array([.82, .7])
        for trial, safe in [((y, p), True), (([.81, .74000001], y), True), ((y, y), False)]:
            t = jr.transaction((p, p), trial, y, [0, 1, 3], True, safe)
            self.assertEqual(t["restored_state"], "baseline")
            self.assertEqual(t["credited_gain"], 0.)
        self.assertTrue(jr.transaction((p, p), (y, y), y, [0, 1, 2], True, True)["accepted"])
        self.assertFalse(jr.transaction((p, p), (y, y), y, [0, 1, 2], False, True)["accepted"])

    def test_tie_or_two_blocks_cannot_advance(self):
        p, y = np.array([.93]), np.array([.8])
        d = {k: jr.transaction((p, p), (y, y), y, [0, 1, 2], True, k != "pair")
             for k in jr.ARMS}
        self.assertFalse(jr.advance(d))
        d["independent"] = d["pair"]
        self.assertTrue(jr.advance(d))
        d["joint"]["blocks_changed"] = [0, 1]
        self.assertFalse(jr.advance(d))

    def test_nonfinite_or_changed_classification(self):
        with self.assertRaises(ValueError):
            jr.directions(np.full(6, np.nan), np.zeros((6, 16)))
        with self.assertRaises(ValueError):
            jr.parity([.74], [.74000001])
        with self.assertRaises(ValueError):
            jr.parity([.7], [.7, .7])
        with self.assertRaises(ValueError):
            jr.parity([.7], [.70001])

    def test_reverse_witness_uses_target_j(self):
        from pathlib import Path
        from tempfile import TemporaryDirectory
        from unittest.mock import patch

        def fake(points):
            n = len(points)
            scores = np.broadcast_to(np.arange(n, dtype=np.float32)[:, None]/n, (n, n))
            return scores, np.arange(n*n).reshape(n, n), np.arange(n), n

        group = [dict(phases=[dict(points=dict.fromkeys(c.a.CHANNELS, None))
                              for _ in range(5)]) for _ in range(4)]
        with TemporaryDirectory() as tmp, patch.object(c.r, "directional_scores", fake):
            f = Path(tmp) / "scores.npz"
            v = c.vector(c.measure([group], c.r.PHASES, f))
            with np.load(f, allow_pickle=False) as data:
                self.assertTrue(data["reverse"].all())
                self.assertEqual(data["transform"][0, 0], 4)
                self.assertEqual(data["transform"][0, 1+2*5+3], 8*20+2)
                np.testing.assert_array_equal(v, data["values"].ravel())

    def test_exact_json_wire_round_trip_and_changed_value(self):
        import json
        from pathlib import Path
        origin = Path(c.__file__).parent / "results/joint-response/joint-response-20261215-01"
        records = json.loads((origin / "baseline.json").read_text())
        for row in records:
            saved = row["state"]
            restored = c.q.serial(c.foundation.archived.restore(saved))
            self.assertNotEqual(restored["graph"]["edges"], saved["graph"]["edges"])
            self.assertTrue(c.same_state(restored, saved))
            restored["graph"]["nodes"][0][0] += 1e-12
            self.assertFalse(c.same_state(restored, saved))
