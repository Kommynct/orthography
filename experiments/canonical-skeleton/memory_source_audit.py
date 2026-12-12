"""Public metadata only: new visual-learning/memory archive routes."""
import json, sys
from pathlib import Path
from recognition_sources import audit_osf, audit_github

ROOTS = {
    "li_vcs": "d9gyf",
    "saito_memory": "5v7sg",
    "saito_supplement": "79kbm",
    "ngiam_whole_report": "wjr7u",
    "roberts_symbols": "8jtgp",
    "acha_orthography": "5h3q7",
    "miao_gist": "t7sc8",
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
        result["vinci_code"] = audit_github("svincibo/VinciBooher-James-James_2020")
    except Exception as exc:
        result["vinci_code"] = {"exception": type(exc).__name__, "outcomes_read": False}
    Path(out).write_text(json.dumps(result, indent=2, allow_nan=False) + "\n")

if __name__ == "__main__":
    main(sys.argv[1])
