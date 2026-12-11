"""Experimental factorized multiclass observer; NOT human calibrated or qualified.

Independent parameters control absolute error hazard, geometry-based selection
among incorrect choices, and conditional guessing. No identity-specific tables.
The legacy geometry_observer.py and prescore protocol remain frozen.
"""
from __future__ import annotations

import math
import numpy as np


def predict(distance: np.ndarray, *, error_intercept: float, error_slope: float,
            rival_temperature: float, wrong_guess: float = 0.0) -> dict:
    """Return absolute choice probabilities and conditional wrong-choice rows.

    Error logit = intercept - slope * closest rival distance. Conditional wrong
    softmax excludes the correct identity. wrong_guess mixes ONLY among rivals,
    unlike a global lapse that overwhelms all errors. All parameters require
    independent calibration; numbers are not defaulted deliberately.
    """
    d = np.asarray(distance, dtype=np.float64)
    if (d.ndim != 2 or d.shape[0] < 3 or d.shape[0] != d.shape[1]
            or not np.all(np.isfinite(d)) or np.any(d < 0)
            or not np.allclose(d, d.T, atol=1e-10)
            or not np.allclose(np.diag(d), 0, atol=1e-10)):
        raise ValueError("expected symmetric, finite, nonnegative distance matrix")
    params = (error_intercept, error_slope, rival_temperature, wrong_guess)
    if (not all(math.isfinite(v) for v in params) or error_slope < 0
            or rival_temperature < 0 or not 0 <= wrong_guess <= 1):
        raise ValueError("invalid uncalibrated observer parameters")
    n = len(d)
    rival = ~np.eye(n, dtype=bool)
    nearest = np.min(np.where(rival, d, np.inf), axis=1)
    logit = error_intercept - error_slope * nearest
    error = np.exp(-np.logaddexp(0., -logit))
    logweights = -rival_temperature * (d-nearest[:, None])
    logweights[~rival] = -np.inf
    weights = np.exp(logweights)
    wrong = (1-wrong_guess)*weights/weights.sum(axis=1, keepdims=True)
    wrong += wrong_guess * rival/(n-1)
    probs = error[:, None]*wrong
    np.fill_diagonal(probs, 1-error)
    return {"probabilities": probs, "conditional_wrong": wrong,
            "error_probability": error, "nearest_distance": nearest}


def diagnostics(result: dict) -> dict:
    wrong = result["conditional_wrong"]
    n = len(wrong)
    mask = ~np.eye(n, dtype=bool)
    entropy = -np.sum(np.where(wrong > 0, wrong*np.log(
        np.maximum(wrong, 1e-300)), 0), axis=1)/math.log(n-1)
    return {"max_wrong_rival_share": float(wrong[mask].max()),
            "mean_wrong_entropy": float(entropy.mean()),
            "mean_absolute_error": float(result["error_probability"].mean())}
