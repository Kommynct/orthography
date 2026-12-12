"""Public metadata only: new visual-learning/memory archive routes."""
import json, sys
from pathlib import Path
from recognition_sources import audit_osf, audit_github

ROOTS = {
    "diel_greeble_training": "zsnkr",
    "nomt_object_memory": "yaqs8",
    "liu_orientation_learning": "vy7jn",
}

def main(out):
    result = {"status": "SOURCE_METADATA_ONLY", "human_outcomes_read": False,
              "protected_outcomes_read": False, "independent_qualified": False}
    for name, root in ROOTS.items():
        try:
            result[name] = audit_osf(root)
        except Exception as exc:
            result[name] = {"exception": type(exc).__name__, "outcomes_read": False}
    try:
        result["benami_software"] = audit_github("mit-quest/prakAI-pebbles")
    except Exception as exc:
        result["benami_software"] = {"exception": type(exc).__name__, "outcomes_read": False}
    Path(out).write_text(json.dumps(result, indent=2, allow_nan=False) + "\n")

if __name__ == "__main__":
    main(sys.argv[1])
