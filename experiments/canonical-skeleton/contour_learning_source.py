"""Bounded public artificial-contour source discovery; no participant outcome values."""
import json
import sys
from pathlib import Path

from novel_choice_source import inspect

SOURCES = {
    "carvalho_goldstone_original": "s87tf",
    "carvalho_goldstone_reanalysis": "t8wzy",
    "carvalho_goldstone_delayed": "rr464",
    "carvalho_goldstone_satm": "q782h",
}


def audit(inspect_node=inspect):
    result = {
        "status": "SOURCE_SCHEMA_ONLY",
        "human_outcome_values_read": False,
        "protected_outcomes_read": False,
        "independent_qualified": False,
        "sources": {},
    }
    for name, node in SOURCES.items():
        try:
            result["sources"][name] = inspect_node(node)
        except Exception as exc:
            result["sources"][name] = {
                "root": node, "exception": type(exc).__name__,
                "outcomes_read": False,
            }
    return result


if __name__ == "__main__":
    Path(sys.argv[1]).write_text(json.dumps(audit(), indent=2, allow_nan=False) + "\n")
