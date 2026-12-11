"""EXPOSED Collins 2024 leave-reader-out evaluation of factorized observer v2.

Never qualify an observer from same-family reader splits. Uses known published
human answers only for development fits and diagnostic evaluation. Geometry
does not depend on the human confusion table.
"""
from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path

import numpy as np
from scipy.optimize import minimize

import collins_observer as collins
import factorized_observer_v2 as factorized
import geometry_observer as legacy

EXPECTED_COUNTS_SHA256 = "fccbaff571899f0c0c1685c71db0b171299034ef50bb08421b71b4183f4117ab"
BOUNDS_ERROR = ((-10., 10.), (0., 30.))
BOUNDS_CHOICE = ((0., 30.), (0., 0.95))


def fit_fold(train: np.ndarray, d: np.ndarray) -> dict:
    """Fit only training readers, with no identity-specific probability tables."""
    if train.shape != d.shape or np.any(train < 0):
        raise ValueError("invalid fit population")
    correct = np.diag(train).astype(float)
    errors = train.sum(axis=1).astype(float) - correct
    nearest = np.min(np.where(np.eye(len(d), dtype=bool), np.inf, d), axis=1)
    total = correct + errors
    if np.any(total <= 0):
        raise ValueError("incomplete exposure")
    mean_error = float(errors.sum()/total.sum())
    pooled_logit = math.log(mean_error/(1-mean_error))

    def risk_loss(x):
        z = x[0] - x[1]*nearest
        return float(np.sum(total*np.logaddexp(0., z) - errors*z))

    fit_risk = minimize(risk_loss, [pooled_logit+2*float(nearest.mean()), 2.],
                        method="L-BFGS-B", bounds=BOUNDS_ERROR,
                        options={"maxiter":300, "ftol":1.e-12})
    if not np.all(np.isfinite(fit_risk.x)) or not math.isfinite(fit_risk.fun):
        raise ValueError("nonfinite error model fit")

    wrong_count = np.asarray(train, dtype=float).copy()
    np.fill_diagonal(wrong_count, 0)
    if wrong_count.sum() <= 0:
        raise ValueError("no observed incorrect choices")

    def wrong_loss(x):
        pred = factorized.predict(
            d, error_intercept=0., error_slope=0.,
            rival_temperature=float(x[0]), wrong_guess=float(x[1]))
        return -float(np.sum(wrong_count*np.log(
            np.maximum(pred["conditional_wrong"], 1.e-300))))

    candidates = [minimize(wrong_loss, start, method="L-BFGS-B",
                           bounds=BOUNDS_CHOICE,
                           options={"maxiter":300, "ftol":1.e-12})
                  for start in ((0., .1), (2., .05), (8., .1), (15., .5))]
    best = min(candidates, key=lambda fit: float(fit.fun))
    if not np.all(np.isfinite(best.x)) or not math.isfinite(best.fun):
        raise ValueError("nonfinite rival-choice model fit")
    return {"error_intercept":float(fit_risk.x[0]),
            "error_slope":float(fit_risk.x[1]),
            "rival_temperature":float(best.x[0]),
            "wrong_guess":float(best.x[1])}


def fold_predictions(counts: np.ndarray, d: np.ndarray) -> tuple[dict, dict]:
    """Preclude reader leakage by fitting separately without each reader."""
    if counts.shape != (len(collins.READERS),len(collins.IDS),len(collins.IDS)):
        raise ValueError("incomplete Collins reader counts")
    values={name:np.zeros(counts.shape,dtype=float) for name in
            ("v2_factorized","v2_risk_only_uniform_wrong",
             "v1_optical_response_bias","v1_optical_unbiased","uniform")}
    omission=np.zeros(len(collins.READERS))
    fits=[]
    all_counts=counts.sum(axis=0)
    for reader in range(len(collins.READERS)):
        train=all_counts-counts[reader]
        omit=(len(collins.READERS)-1)*len(collins.IDS)*collins.TRIALS_PER_TARGET-int(train.sum())
        denom=(len(collins.READERS)-1)*len(collins.IDS)*collins.TRIALS_PER_TARGET
        omission[reader]=(omit+.5)/(denom+1.)
        fitted=fit_fold(train,d)
        values["v2_factorized"][reader]=factorized.predict(d,**fitted)["probabilities"]
        values["v2_risk_only_uniform_wrong"][reader]=factorized.predict(
            d,error_intercept=fitted["error_intercept"],
            error_slope=fitted["error_slope"],rival_temperature=0.,wrong_guess=0.)["probabilities"]
        values["v1_optical_response_bias"][reader]=collins.fit_fold(train,d)[0]
        candidate=[]
        for beta in collins.GRID_BETA:
            for lapse in collins.GRID_LAPSE:
                p=legacy.choice_probabilities(d,beta,lapse)
                score=-float(np.sum(train*np.log(np.maximum(p,1.e-300))))
                candidate.append((score,p))
        values["v1_optical_unbiased"][reader]=min(candidate,key=lambda entry:entry[0])[1]
        values["uniform"][reader]=np.full(d.shape,1./len(d))
        fits.append(fitted)
    return values, {"v2_fold_parameters":fits,"omission_estimates":omission.tolist()}


def paired_bootstrap_delta(counts:np.ndarray, alternative:np.ndarray,
                           reference:np.ndarray, *, conditional_wrong:bool=False)->list[float]:
    """Paired whole-reader 95% interval; source-family validation NOT implied."""
    mask=np.ones(counts.shape[1:],dtype=float)-np.eye(counts.shape[1])
    if conditional_wrong:
        obs=counts*mask[None,:,:]
        alt=alternative/(1-np.diagonal(alternative,axis1=1,axis2=2)[:,:,None])
        ref=reference/(1-np.diagonal(reference,axis1=1,axis2=2)[:,:,None])
    else:
        obs=counts
        alt=alternative
        ref=reference
    reader_loss=(obs*(np.log(np.maximum(ref,1.e-300))-
                     np.log(np.maximum(alt,1.e-300)))).sum(axis=(1,2))
    exposures=obs.sum(axis=(1,2))
    generator=np.random.default_rng(20261211)
    take=generator.integers(0,len(exposures),size=(2500,len(exposures)))
    delta=reader_loss[take].sum(axis=1)/exposures[take].sum(axis=1)
    return [float(x) for x in np.quantile(delta,[.025,.975])]


def evaluate(counts:np.ndarray|None=None)->dict:
    if hashlib.sha256(collins.DATA.read_bytes()).hexdigest()!=EXPECTED_COUNTS_SHA256:
        raise ValueError("Collins human evidence source changed")
    if counts is None:
        counts,meta=collins.load_counts()
    else:
        meta={"diagnostic":"provided count array; not new human evidence"}
    d=collins.optical_distance({key:collins.image_mask(key) for key in collins.IDS})
    predicted,fits=fold_predictions(counts,d)
    omission=np.asarray(fits["omission_estimates"])
    scored={}
    ref=predicted["v1_optical_response_bias"]
    null=predicted["v2_risk_only_uniform_wrong"]
    for name,p in predicted.items():
        result=collins.scores(counts,p,omission)
        out={"full_choice_nll":result["full_response_nll"],
             "conditional_wrong_nll":result["wrong_choice_conditional_nll"],
             "brier":result["response_brier"],
             "wrong_mae_reader_target":result["absolute_wrong_mae_reader_target"],
             "wrong_mae_target_pooled":result["absolute_wrong_mae_target_pooled"],
             "top10_directed_recall":result["tail"]["top10_directed_recall"],
             "top10_observed_count_coverage":result["tail"]["top10_observed_count_coverage"],
             "asymmetry_sign":result["tail"]["asymmetry_sign_agreement"],
             "asymmetry_mean_abs":result["tail"]["asymmetry_mean_absolute_fraction"],
             "predicted_wrong_fraction":result["mean_expected_wrong_fraction"],
             "actual_wrong_fraction":result["actual_wrong_fraction"],
             "reader_actual_wrong_sd":result["reader_wrong_sd"],
             "worst_observed_pair":result["tail"]["largest_actual_asymmetry"]}
        if name=="v2_factorized":
            out["full_nll_delta_vs_v1_bias_reader_ci95"]=paired_bootstrap_delta(counts,p,ref)
            out["wrong_nll_delta_vs_v1_bias_reader_ci95"]=paired_bootstrap_delta(
                counts,p,ref,conditional_wrong=True)
            out["wrong_nll_delta_vs_geometry_null_reader_ci95"]=paired_bootstrap_delta(
                counts,p,null,conditional_wrong=True)
        scored[name]=out
    return {"status":"EXPOSED_SAME_FAMILY_READER_HOLDOUT_NOT_INDEPENDENT",
            "dataset_sha256":EXPECTED_COUNTS_SHA256,
            "human_source":"Collins 2024 dissertation Appendix A exposed development",
            "presentations":len(collins.READERS)*len(collins.IDS)*collins.TRIALS_PER_TARGET,
            "selection_counts":int(counts.sum()),
            "source_geometry":"Collins circle/line approximate, not original raster",
            "fit":"11 leave-one-reader-out fits, 10 readers per fold; no own reader's outcomes",
            "v2_fits":fits["v2_fold_parameters"],
            "models":scored,"human_qualified":False}


if __name__=="__main__":
    print(json.dumps(evaluate(),sort_keys=True,separators=(",",":")))
