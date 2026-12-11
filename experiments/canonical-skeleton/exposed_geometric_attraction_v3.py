"""Exposed Collins 2024 diagnostic of source-agnostic geometric response attraction.

Fits a single global attraction weight to 10 readers per fold. No fitted
identity-specific response priors, no Auckland human responses, no reserves.
"""
from __future__ import annotations

import hashlib
import json

import numpy as np
from scipy.optimize import minimize_scalar

import collins_observer as collins
import factorized_collins_dev as v2dev
import geometric_attraction_v3 as model


def fit_attraction(train: np.ndarray,d:np.ndarray,base:dict)->float:
    wrong=train.copy().astype(np.float64)
    np.fill_diagonal(wrong,0)
    if wrong.sum()<=0:
        raise ValueError("no actual incorrect selections")
    def loss(weight:float)->float:
        conditional=model.predict(d,attraction_weight=float(weight),
                                  **base)["conditional_wrong"]
        return -float(np.sum(wrong*np.log(np.maximum(conditional,1.e-300))))
    fit=minimize_scalar(loss,bounds=(-4.,4.),method="bounded",
                        options={"xatol":1.e-7,"maxiter":250})
    if not fit.success or not np.isfinite(fit.fun):
        raise ValueError("nonconverged bias fit")
    return float(fit.x)


def evaluate()->dict:
    counts,source=collins.load_counts()
    if hashlib.sha256(collins.DATA.read_bytes()).hexdigest()!=v2dev.EXPECTED_COUNTS_SHA256:
        raise ValueError("exposed Collins source hash mismatch")
    d=collins.optical_distance({k:collins.image_mask(k) for k in collins.IDS})
    v2predict,fits=v2dev.fold_predictions(counts,d)
    v3=np.zeros(counts.shape,dtype=float)
    params=[]
    full=counts.sum(axis=0)
    for reader in range(len(collins.READERS)):
        train=full-counts[reader]
        original=fits["v2_fold_parameters"][reader]
        weight=fit_attraction(train,d,original)
        v3[reader]=model.predict(d,attraction_weight=weight,**original)["probabilities"]
        params.append(weight)
    omission=np.asarray(fits["omission_estimates"])
    choices={
        "v1_optical_bias":v2predict["v1_optical_response_bias"],
        "v2_factorized":v2predict["v2_factorized"],
        "v3_geometric_attraction":v3
    }
    out={}
    for name,p in choices.items():
        metric=collins.scores(counts,p,omission)
        out[name]={
            "full_choice_nll":metric["full_response_nll"],
            "conditional_wrong_nll":metric["wrong_choice_conditional_nll"],
            "brier":metric["response_brier"],
            "absolute_wrong_mae_reader_target":metric["absolute_wrong_mae_reader_target"],
            "absolute_wrong_mae_target_pooled":metric["absolute_wrong_mae_target_pooled"],
            "directed_top10_recall":metric["tail"]["top10_directed_recall"],
            "top10_count_coverage":metric["tail"]["top10_observed_count_coverage"],
            "asymmetry_sign":metric["tail"]["asymmetry_sign_agreement"],
            "asymmetry_mae":metric["tail"]["asymmetry_mean_absolute_fraction"],
            "largest_observed_asymmetry":metric["tail"]["largest_actual_asymmetry"]
        }
    out["v3_geometric_attraction"]["full_nll_delta_vs_v2_reader_ci95"]=v2dev.paired_bootstrap_delta(counts,v3,choices["v2_factorized"])
    out["v3_geometric_attraction"]["wrong_nll_delta_vs_v2_reader_ci95"]=v2dev.paired_bootstrap_delta(counts,v3,choices["v2_factorized"],conditional_wrong=True)
    return {"status":"EXPOSED_SAME_FAMILY_ONLY_NOT_QUALIFIED",
            "source":"Collins 2024 11 readers, 9 line-circle symbols, hypothesized raster",
            "counts_sha256":v2dev.EXPECTED_COUNTS_SHA256,
            "attraction":"mean exp(-optical distance) to all other offered options, log standardized",
            "fit":"10 training readers per fold; 1 hub weight, base v2 parameters fixed to train-only fit",
            "attraction_weight_by_reader":params,
            "models":out,
            "no_new_human_data":True,"independent_qualified":False}


if __name__=="__main__":
    print(json.dumps(evaluate(),separators=(",",":"),sort_keys=True))
