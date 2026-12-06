"""Trace hole-lineage correctness without changing any acceptance threshold."""
import itertools
import json
import subprocess
import sys
from pathlib import Path

import numpy as np
from scipy.ndimage import gaussian_filter

import observer_registration as fixed

ROOT = fixed.ROOT
sys.path[:0] = [str(ROOT / "orthography_phase58"),
               str(ROOT / "orthography_phase85")]
import outline58
import physical85

CASES = {
    "93": "phase93/93005_vector/alphabet92.json",
    "94": "phase94/94008/alphabet94.json",
    "95": "phase95/95005/alphabet94.json",
    "99": "phase97/99001/alphabet94.json",
}


def merge_fixture():
    a = np.zeros((64, 64))
    a[8:56, 8:56] = 1
    a[15:49, 15:39] = 0
    a[24:40, 40:47] = 0
    return a


def fixtures():
    a = merge_fixture()
    old = fixed.previous.describe(a)
    new, evidence = fixed.describe(a, return_evidence=True)
    assert [len(x) for x in old] == [2, 1, 1, 1]
    assert [len(x) for x in new] == [2, 0, 0, 0]
    base = fixed.previous.holes(a > .5)
    merged = fixed.previous.holes(gaussian_filter(a, 1.2) > .5)
    links, split = fixed.correspondences(merged, base)
    assert not links and split["splits"] == [0]
    assert fixed.correspondences([], [base[0]])[0] == []
    assert fixed.correspondences(base, [])[0] == []
    assert fixed.correspondences(base, base[::-1])[0] == [(0, 1), (1, 0)]
    y, x = np.mgrid[:64, :64]
    ring = (abs(np.hypot(y - 32, x - 32) - 15) < 3).astype(float)
    spur = ring.copy()
    spur[32:35, 45:58] = 1
    stable = []
    for raster in (ring, spur):
        before = fixed.previous.describe(raster)
        after, lineage = fixed.describe(raster, True)
        assert [len(v) for v in before] == [len(v) for v in after]
        for left, right in zip(before, after):
            for u, v in zip(left, right):
                assert u["id"] == v["id"]
                assert u["length"] == v["length"]
                assert u["mass"] == v["mass"]
                np.testing.assert_array_equal(u["sig"], v["sig"])
        stable.append([len(v) for v in after])
    return {
        "fixture_base_hole_areas": [int(h.sum()) for h in base],
        "old_registered_counts": [len(v) for v in old],
        "fixed_registered_counts": [len(v) for v in new],
        "merge_lineage": evidence,
        "reverse_split_lineage": split,
        "stable_ring_and_spur_counts": stable,
        "scope": "Synthetic geometry regressions, not glyph designs or human confusion labels.",
    }


def load(path):
    data = json.loads(path.read_text())
    w, h = map(round, data["layout"])
    return np.stack([outline58.raster([np.array(q) for q in data["mapping"][c]],
                                     2 * w, 2 * h, ss=4)
                     for c in physical85.CH])


def audit():
    out = {"fixtures": fixtures(), "banks": {}, "skipped_controls": {}}
    rasters = {k: load(ROOT / path) for k, path in CASES.items()}
    for name in physical85.NAMES:
        result = subprocess.run(["fc-match", "-f", "%{family}", name],
                                capture_output=True, text=True, check=True)
        if name not in result.stdout:
            out["skipped_controls"][name] = {"actual_family": result.stdout,
                                           "reason": "Exact requested family unavailable; no substitution."}
            continue
        rasters[name] = physical85.control(name, 58)
    matrices = {}
    for name, raster in rasters.items():
        old = [fixed.previous.describe(a) for a in raster]
        result = [fixed.describe(a, True) for a in raster]
        new = [x[0] for x in result]
        removed = []
        for i, (a, b) in enumerate(zip(old, new)):
            for scale, u, v in zip(fixed.previous.SCALES, a, b):
                gone = sorted({x["id"] for x in u} - {x["id"] for x in v})
                if gone:
                    removed.append({"identity": physical85.CH[i], "scale": scale,
                                    "removed_original_hole_ids": gone})
                old_ids = {x["id"]: x for x in u}
                for x in v:
                    assert x["id"] in old_ids
                    previous = old_ids[x["id"]]
                    assert previous["mass"] == x["mass"]
                    np.testing.assert_array_equal(previous["sig"], x["sig"])
        scores = np.zeros((4, 36, 36))
        before = np.zeros_like(scores)
        max_asymmetry = 0.
        for i, j in itertools.combinations(range(36), 2):
            s, available = fixed.pair(new[i], new[j])
            reverse, reverse_available = fixed.pair(new[j], new[i])
            assert available == reverse_available
            max_asymmetry = max(max_asymmetry, float(np.max(abs(s - reverse))))
            scores[:, i, j] = scores[:, j, i] = s
            before[:, i, j] = before[:, j, i] = fixed.previous.pair(old[i], old[j])[0]
        # Rejecting ambiguous provenance only removes evidence; no new similarity.
        assert np.all(scores <= before + 1e-12)
        i, j = np.triu_indices(36, 1)
        out["banks"][name] = {
            "pairs_checked": 630,
            "old_tracks_per_scale": [sum(len(v[k]) for v in old) for k in range(4)],
            "fixed_tracks_per_scale": [sum(len(v[k]) for v in new) for k in range(4)],
            "removed_tracks": removed,
            "changed_pairs": int(np.any(abs(scores[:, i, j] - before[:, i, j]) > 1e-12, axis=0).sum()),
            "max_score_decrease": np.max(before - scores, axis=(1, 2)).tolist(),
            "max_pair_asymmetry": max_asymmetry,
        }
        matrices[name] = scores
    out["release_qualified"] = False
    out["legacy_gate_changed"] = False
    out["note"] = ("Only provenance of registered cycles changes. Physical blur similarity remains "
                   "in unchanged optical and legacy structural channels. Counts are not human false-positive rates.")
    dest = Path(__file__).parent
    (dest / "observer_validation.json").write_text(json.dumps(out, indent=2))
    np.savez_compressed(dest / "observer_matrices.npz", **matrices)
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    audit()
