"""Conservative hole lineage for the Phase103 cycle diagnostic, not a gate."""
import sys
from pathlib import Path

import numpy as np
from scipy.ndimage import gaussian_filter

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "phase103"))
import registered as previous


def correspondences(base, current, floor=.2):
    """Separate geometric fit from merge/split evidence at unequal areas."""
    overlap = np.array([[np.count_nonzero(a & b) for b in current] for a in base],
                       dtype=float).reshape(len(base), len(current))
    ba = np.array([a.sum() for a in base], dtype=float)
    ca = np.array([a.sum() for a in current], dtype=float)
    union = ba[:, None] + ca[None, :] - overlap
    iou = np.divide(overlap, union, out=np.zeros_like(overlap), where=union > 0)
    smaller = np.minimum(ba[:, None], ca[None, :])
    support = np.divide(overlap, smaller, out=np.zeros_like(overlap), where=smaller > 0)
    related = support >= floor
    unambiguous = ((related.sum(1) == 1)[:, None]
                   & (related.sum(0) == 1)[None, :])
    accepted = (iou >= floor) & related & unambiguous
    links = [(int(i), int(j)) for i, j in zip(*np.where(accepted))]
    evidence = {
        "iou": iou.tolist(),
        "overlap_coefficient": support.tolist(),
        "merges": np.flatnonzero(related.sum(0) > 1).tolist(),
        "splits": np.flatnonzero(related.sum(1) > 1).tolist(),
        "links": [list(x) for x in links],
    }
    return links, evidence


def describe(a, return_evidence=False):
    views, evidence = [], []
    a = np.pad(a, 12)
    baseholes, baseline = None, None
    for sigma in previous.SCALES:
        z = gaussian_filter(a, 2 * sigma)
        mask = z > .5
        current = previous.holes(mask)
        points, graph, _ = previous.graph(mask)
        if baseholes is None:
            baseholes, baseline = current, graph.sum() / 2
        links, lineage = correspondences(baseholes, current)
        lineage["scale"] = float(sigma)
        records = []
        original = {r["id"]: r for r in views[0]} if views else {}
        for idx, j in links:
            if sigma and idx not in original:
                continue
            cycle = previous.winding_cycle(points, graph, current[j])
            if cycle is None:
                continue
            path, length = cycle
            orig = length if sigma == 0 else original[idx]["length"]
            records.append({
                "id": idx,
                "length": length,
                "mass": min(orig, length) / max(baseline, 1e-9),
                "sig": previous.O.curve_signature(path),
                "center": current[j].nonzero(),
                "extent": float(np.sqrt(np.mean(np.sum((path - path.mean(0)) ** 2, axis=1)))),
            })
        views.append(records)
        evidence.append(lineage)
    return (views, evidence) if return_evidence else views


pair = previous.pair
