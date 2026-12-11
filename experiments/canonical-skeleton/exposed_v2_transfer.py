"""Source-only exposed Auckland transfer using Collins-development v2 parameters.

Does not open, infer, or score Auckland human choices. Results cannot qualify.
Source raster approximations and exposed published outcomes remain limitations.
"""
from __future__ import annotations

import hashlib
import json
import math

import numpy as np

import factorized_collins_dev as collins_v2
import factorized_observer_v2 as observer
from pathlib import Path

HERE=Path(__file__).resolve().parent
SOURCE=HERE/"results/tao-exposed/tao-realvectors-20261211-03/results.json"


def compute() -> dict:
    source=json.loads(SOURCE.read_text())
    if (source.get("status")!="EXPOSED_GEOMETRY_ONLY_NONQUALIFYING"
            or source.get("human_data") is not None
            or set(source["geometry_only_by_pixel_size"])!={"64","128","256"}
            or source.get("upstream_commit")!="6ac435c63893ddb6706ec08dfdc1a6bf381a8d39"):
        raise ValueError("incompatible exposed source-only Auckland input")
    dev=collins_v2.evaluate()
    if dev["human_qualified"] or len(dev["v2_fits"])!=11:
        raise ValueError("must use exposed LOOR development parameters only")
    keys=("error_intercept","error_slope","rival_temperature","wrong_guess")
    params={name:float(np.mean([p[name] for p in dev["v2_fits"]])) for name in keys}
    measures={}
    for size in ("64","128","256"):
        entry=source["geometry_only_by_pixel_size"][size]
        matrix=np.asarray(entry["distances"],dtype=float)
        labels=entry["matrix_labels"]
        if len(labels)!=10 or matrix.shape!=(10,10):
            raise ValueError("source label/distance mismatch")
        prediction=observer.predict(matrix,**params)
        conditional=prediction["conditional_wrong"]
        mask=~np.eye(len(labels),dtype=bool)
        entropy=-np.sum(conditional*np.log(np.maximum(conditional,1.e-300)),axis=1)/math.log(9)
        rival_ids=np.argmax(conditional,axis=1)
        targets=sorted(range(len(labels)),key=lambda i:-float(conditional[i,rival_ids[i]]))
        measures[size]={
            "mean_error_probability_hypothesis":float(np.mean(prediction["error_probability"])),
            "max_conditional_wrong_share":float(np.max(conditional[mask])),
            "mean_wrong_entropy":float(np.mean(entropy)),
            "most_concentrated_targets":[
                {"target":labels[i],"rival":labels[int(rival_ids[i])],
                 "share":float(conditional[i,rival_ids[i]])} for i in targets[:3]],
            "v1_max_rival_share":entry["wrong_choice_selectivity"]["max_conditional_wrong_share"]}
    return {
        "status":"EXPOSED_SOURCE_ONLY_UNVALIDATED_TRANSFER",
        "human_auckland_outcomes":None,
        "source_run":"tao-realvectors-20261211-03",
        "original_upstream_git_commit":source["upstream_commit"],
        "tao_source_result_sha256":hashlib.sha256(SOURCE.read_bytes()).hexdigest(),
        "collins_source_sha256":dev["dataset_sha256"],
        "calibration":"arithmetic mean of 11 Collins exposed LOOR fits, zero Auckland human fits",
        "parameters":params,"by_render_px":measures,
        "claims_excluded":["human error calibration","independent qualification",
                         "exact deployed pixel parity","reader response bias transfer",
                         "superiority to existing orthographies"]}


if __name__=="__main__":
    print(json.dumps(compute(),sort_keys=True,separators=(",",":")))
