"""Bounded metadata certification of Lee/DiCarlo human object learning.

The pinned upstream author code documents binary classification and learning.
No participant responses, archive members or model code are downloaded or used.
"""
import json
import sys
from pathlib import Path
from recognition_sources import audit_osf

NODE="pj6wm"
FEEDBACK_NODE="vy7jn"
AUTHOR={
    "repository":"himjl/hobj",
    "commit":"95e0136ea405cd89bca4d3b9ed99195606cb765a",
    "doi":"10.1371/journal.pcbi.1011713",
    "source_blobs":{
        "hobj/data/behavior.py":"15d68754c41d026bda01286b69c6bab55c893c5a",
        "hobj/data/download.py":"62a797e68650560b82f2ecf91b520f403232b565",
        "hobj/data/images.py":"810d0a82dc72e9aa87b6f782782f3f674a4e8425",
        "hobj/benchmarks/binary_classification/simulation.py":"39b3300caf2729ba8a6797005b378486685adff7",
        "hobj/benchmarks/generalization/simulator.py":"8b9c2ae4cccf4f2fc54d0177645af7fb91953f0a"
    },
    "documented_tasks":["highvar_binary","oneshot_binary"],
    "required_behavior_fields":["trial","assignment_id","worker_id","subtask","image_id","trial_type","stimulus_duration_msec","reaction_time_msec","timed_out","perf","timestamp_start"],
    "oneshot_additional_fields":["slot"],
    "image_manifest_fields":["image_id","sha256","relpath"],
    "chosen_action_certified":False
}

def audit(fetch=None):
    result={"status":"SOURCE_METADATA_ONLY","human_outcome_values_read":False,
            "protected_outcomes_read":False,"independent_qualified":False,
            "author_code_provenance":AUTHOR}
    try:
        result["inventory"]=audit_osf(NODE) if fetch is None else audit_osf(NODE,fetch)
    except Exception as e:
        result["status"]="FAILED_SOURCE_METADATA"
        result["exception"]=type(e).__name__
    try:
        result["orientation_feedback_inventory"]=audit_osf(FEEDBACK_NODE) if fetch is None else audit_osf(FEEDBACK_NODE,fetch)
    except Exception as e:
        result["orientation_feedback_inventory"]={"root":FEEDBACK_NODE,"exception":type(e).__name__,"outcomes_read":False}
    return result

if __name__=="__main__":
    Path(sys.argv[1]).write_text(json.dumps(audit(),indent=2,allow_nan=False)+"\n")
