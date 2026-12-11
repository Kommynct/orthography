"""Experimental geometric response attraction; no human/identity-specific priors.

Separate version from frozen v1 and factorized v2. Luce-style bias here is
hypothesized from visual *set-relative distinctiveness* only, not response
frequencies or letter identities. Independent validation is missing.
"""
from __future__ import annotations

import math
import numpy as np

import factorized_observer_v2 as v2


def geometric_attraction(distance: np.ndarray) -> np.ndarray:
    d=np.asarray(distance,dtype=np.float64)
    if (d.ndim!=2 or d.shape[0]<3 or d.shape[0]!=d.shape[1]
            or np.any(d<0) or not np.all(np.isfinite(d))
            or not np.allclose(d,d.T,atol=1e-10)
            or not np.allclose(np.diag(d),0,atol=1e-10)):
        raise ValueError("invalid symmetric offered-set optical distance")
    n=len(d)
    affinity=np.exp(-d)
    np.fill_diagonal(affinity,0.)
    # Each glyph has a *stimulus-independent* structural affinity to alternatives.
    # Standardization makes the bias dimensionless; a degenerate all-equal
    # offered set has zero attraction and reduces exactly to v2.
    strength=np.log(np.maximum(affinity.sum(axis=0)/(n-1),1.e-300))
    spread=float(np.std(strength))
    if spread<1.e-12:
        return np.zeros(n,dtype=np.float64)
    return (strength-strength.mean())/spread


def predict(distance: np.ndarray, *, error_intercept: float, error_slope: float,
            rival_temperature: float, wrong_guess: float=0.,
            attraction_weight: float=0.) -> dict:
    if not math.isfinite(attraction_weight):
        raise ValueError("nonfinite attraction weight")
    d=np.asarray(distance,dtype=np.float64)
    # Delegate all legacy-v2 geometry and parameter checks without changing v2.
    base=v2.predict(d,error_intercept=error_intercept,error_slope=error_slope,
                    rival_temperature=rival_temperature,wrong_guess=wrong_guess)
    if attraction_weight==0:
        return {**base,"attraction":geometric_attraction(d)}
    n=len(d)
    hub=geometric_attraction(d)
    mask=~np.eye(n,dtype=bool)
    nearest=base["nearest_distance"]
    logs=-rival_temperature*(d-nearest[:,None])+attraction_weight*hub[None,:]
    logs[~mask]=-np.inf
    maxima=np.max(logs,axis=1,keepdims=True)
    weights=np.exp(logs-maxima)
    wrong=(1-wrong_guess)*weights/weights.sum(axis=1,keepdims=True)
    wrong+=wrong_guess*mask/(n-1)
    p=base["error_probability"][:,None]*wrong
    np.fill_diagonal(p,1-base["error_probability"])
    return {**base,"probabilities":p,"conditional_wrong":wrong,"attraction":hub}
