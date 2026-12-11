"""Unqualified, label-independent optical distance and multiclass-choice primitives.

Distances use REGISTERED, equal-sized foreground rasters. Orientation, parity,
physical scale and absolute position are not quotiented out. These primitives
contain no human response labels or source-specific stimulus identities.
Calibration and independent source-family validation are deliberately separate.
"""
from __future__ import annotations

from collections.abc import Mapping, Sequence
import math

import numpy as np
from scipy import ndimage as ndi

EPS = 1.e-12
FROZEN_BLURS_PX = (0.85, 1.8, 3.2)


def optical_distances(images: Mapping[str, np.ndarray], *,
                      labels: Sequence[str] | None = None,
                      blur_sigmas_px: Sequence[float] = FROZEN_BLURS_PX) -> np.ndarray:
    """Multi-blur cosine distance, median-normalized over current offered set.

    Caller provides geometrically registered foreground masks; no automatic
    rotation/reflection/scale invariance and no target-conditioned rendering.
    Median normalization is set-relative, so frozen probabilities still require
    independently validated calibration on any new source family.
    """
    ordered = tuple(sorted(images)) if labels is None else tuple(labels)
    if (len(ordered) < 2 or len(set(ordered)) != len(ordered)
            or set(ordered) != set(images)):
        raise ValueError("need complete unique offered identities")
    shape = None
    collection = []
    for key in ordered:
        mask = np.asarray(images[key], dtype=np.float32)
        if (mask.ndim != 2 or min(mask.shape) < 2 or not np.all(np.isfinite(mask))
                or mask.min() < 0 or mask.max() > 1 or not mask.any()):
            raise ValueError("all source masks must be nonempty finite 2D unit foreground")
        if shape is None:
            shape = mask.shape
        if shape != mask.shape:
            raise ValueError("source images require a shared registered canvas")
        collection.append(mask)
    sigmas = tuple(float(s) for s in blur_sigmas_px)
    if not sigmas or any(not math.isfinite(s) or s < 0 for s in sigmas):
        raise ValueError("invalid optical blur schedule")
    distances = []
    for sigma in sigmas:
        vec = np.stack([ndi.gaussian_filter(mask, sigma).ravel()
                        for mask in collection])
        vec /= np.maximum(np.linalg.norm(vec, axis=1, keepdims=True), EPS)
        distances.append(np.maximum(0.0, 1.0 - vec @ vec.T))
    raw = np.asarray(np.mean(distances, axis=0), dtype=np.float64)
    raw = np.maximum(0.0, 0.5 * (raw + raw.T))
    np.fill_diagonal(raw, 0.0)
    median = float(np.median(raw[np.triu_indices(len(ordered), 1)]))
    if median < 1.e-9:
        raise ValueError("no distinguishable optical identities")
    return raw/median


def choice_probabilities(distance: np.ndarray, beta: float, lapse: float,
                         response_prior: np.ndarray | None = None,
                         bias_weight: float = 0.0) -> np.ndarray:
    """Predict chosen identities, conditional on a response, without fitting.

    beta/lapse/bias need calibration on human data; a family-specific prior must
    NOT be transplanted to new, unseen identities. Without such evidence the
    uniform prior is the only defensible default, not an accurate risk model.
    """
    d = np.asarray(distance, dtype=np.float64)
    if (d.ndim != 2 or d.shape[0] < 2 or d.shape[0] != d.shape[1]
            or np.any(d < 0) or not np.all(np.isfinite(d))):
        raise ValueError("invalid nonnegative square distance matrix")
    if (not math.isfinite(beta) or beta < 0 or
            not math.isfinite(lapse) or not 0 <= lapse <= 1 or
            not math.isfinite(bias_weight)):
        raise ValueError("invalid optical likelihood calibration")
    n = len(d)
    if response_prior is None:
        prior = np.full(n, 1/n)
    else:
        prior = np.asarray(response_prior, dtype=np.float64)
        if (prior.shape != (n,) or np.any(prior <= 0)
                or not np.all(np.isfinite(prior))
                or not np.isclose(prior.sum(), 1.0, atol=1.e-6)):
            raise ValueError("bias prior requires complete positive normalized choices")
    scores = -beta*d + bias_weight*np.log(prior*n)[None,:]
    scores -= scores.max(axis=1, keepdims=True)
    weight = np.exp(scores)
    p = (1-lapse)*weight/weight.sum(axis=1, keepdims=True) + lapse/n
    p = np.maximum(p, EPS)
    return p/p.sum(axis=1, keepdims=True)
