"""Validate ROAR-MEP pseudo-Sloan trial exports without inventing human data.

Input must already be ethically de-identified. The adapter NEVER fetches
restricted records, infers incorrect responses from aggregate scores, or
supplies an independent prediction. It is not a research acceptance gate.
"""
from __future__ import annotations

from collections.abc import Mapping
import json
from pathlib import Path

SOURCE_REPOSITORY = "https://github.com/yeatmanlab/roar-mep"
SOURCE_REVISION = "34d10909676796ff14d9a55b5fa21fba45d8c889"
CHOICES = "KDPFGH"
EXPECTED_TASK = "test_response"
# Exact default pipeline at SOURCE_REVISION: corpus.js imports n2a/n2b/n4a/n4b,
# not the two published nchar-6 CSVs. index.js gates n4a/n4b after easy trials.
LOADED_LENGTHS = (2, 4)
# nchar-2 CSVs contain 12 and 8 comma-only placeholder rows, respectively.
# Papa Parse v5.3.2 dynamicTyping turns empty string cells into null;
# corpus.js transformCSV skips rows with string === null.
EASY_TRIALS = 12 + 12
CONDITIONAL_TRIALS = 8 + 8
MIN_EASY_CORRECT_FOR_CONDITIONAL = 5


def _flag(value: object, field: str) -> bool:
    if value is True or value == "true" or value == "True":
        return True
    if value is False or value == "false" or value == "False":
        return False
    raise ValueError(f"{field} must be explicit boolean")


def _integer(value: object, field: str) -> int:
    if isinstance(value, bool):
        raise ValueError(f"{field} must be integer")
    if isinstance(value, int):
        return value
    if isinstance(value, str) and value.isdecimal():
        return int(value)
    raise ValueError(f"{field} must be integer")


def decode_trial(record: Mapping, reader_token: str) -> dict:
    """Decode one pinned-revision default jsPsych test_response.

    Six-character CSVs exist upstream but are NOT imported by corpus.js
    in this revision. Do not assume the source tag matches deployed study
    versions. Caller supplies a de-identified reader token. Raw identifiers
    are not copied into returned evidence.
    """
    if not isinstance(reader_token, str) or not reader_token:
        raise ValueError("de-identified reader_token required")
    if not isinstance(record, Mapping):
        raise ValueError("trial must be a mapping")
    if record.get("task") != EXPECTED_TASK:
        raise ValueError("not a test response; practice and other tasks excluded")
    if not _flag(record.get("isPseudoSloan"), "isPseudoSloan"):
        raise ValueError("Latin task cannot be classified as pseudo-Sloan")
    if _flag(record.get("isGeneric"), "isGeneric"):
        raise ValueError("generic-dot task cannot be classified as pseudo-Sloan")
    options = record.get("choicesString")
    if options != CHOICES:
        raise ValueError("unrecognized pseudo-Sloan choice inventory or ordering")
    stimulus = record.get("stimulusString")
    if (not isinstance(stimulus, str)
            or stimulus.count("+") != 1
            or stimulus.index("+") != len(stimulus) // 2
            or len(stimulus)-1 not in LOADED_LENGTHS
            or any(ch not in CHOICES+"+" for ch in stimulus)
            or len(set(stimulus.replace("+", ""))) != len(stimulus)-1):
        raise ValueError("invalid pseudo-Sloan string geometry/labels")
    cue_index = _integer(record.get("cueLocationIdx"), "cueLocationIdx")
    target = record.get("correctResponse")
    correct_index = _integer(record.get("correctResponseIdx"),
                             "correctResponseIdx")
    response_index = _integer(record.get("response"), "response")
    trial_index = _integer(record.get("trial_index"), "trial_index")
    if (trial_index < 0 or not 0 <= cue_index < len(stimulus)
            or stimulus[cue_index] != target or target not in CHOICES):
        raise ValueError("cue and target disagree with displayed string")
    if correct_index != CHOICES.index(target):
        raise ValueError("correct-response index disagrees with offered labels")
    if not 0 <= response_index < len(CHOICES):
        raise ValueError("observed response not among offered labels")
    chosen = CHOICES[response_index]
    if "correct" in record and _flag(record["correct"], "correct") != (chosen == target):
        raise ValueError("recorded correctness conflicts with chosen response")
    return {
        "source_revision": SOURCE_REVISION,
        "reader": reader_token, "trial_id": str(trial_index),
        "stimulus_string": stimulus, "cue_index": cue_index,
        "target": target, "chosen": chosen,
        "offered": list(CHOICES), "response_index": response_index,
        "source_svg": {label:f"src/assets/svg/latinSmall{label}.svg"
                       for label in CHOICES},
        "actual_wrong_identity": chosen != target,
        "human_validated": False
    }


def decode_reader_trials(records: list[Mapping], reader_token: str) -> list[dict]:
    if not records:
        raise ValueError("no trial responses provided")
    parsed = [decode_trial(record, reader_token) for record in records]
    indices = [row["trial_id"] for row in parsed]
    if len(indices) != len(set(indices)):
        raise ValueError("duplicate trial_index for same reader")
    return sorted(parsed, key=lambda row:int(row["trial_id"]))


def pinned_default_design() -> list[dict]:
    """Return the exact imported trial sequence, excluding null CSV rows."""
    path=Path(__file__).with_name("PSEUDOSLOAN_LOADED_DESIGN.json")
    manifest=json.loads(path.read_text(encoding="utf-8"))
    trials=manifest.get("trials")
    if (manifest.get("schema")!=1 or
            manifest.get("source_commit")!=SOURCE_REVISION or
            not isinstance(trials,list) or
            len(trials)!=EASY_TRIALS+CONDITIONAL_TRIALS):
        raise ValueError("invalid pinned pseudo-Sloan trial manifest")
    if ([len(t["stimulus_string"])-1 for t in trials]
            != [2]*EASY_TRIALS+[4]*CONDITIONAL_TRIALS):
        raise ValueError("pinned design has incorrect stage lengths")
    for t in trials:
        word=t["stimulus_string"]
        if (t["cue_index"]<0 or t["cue_index"]>=len(word) or
                word[t["cue_index"]]!=t["target"]):
            raise ValueError("pinned design has inconsistent target cue")
    return trials


def audit_default_session(records: list[Mapping],
                          reader_token: str) -> dict:
    """Validate complete default pseudo-Sloan session's staged trial counts.

    No six-element trials are loaded by this source revision. Four-element
    blocks are conditional on >4 correct among 24 two-element responses.
    This checks the original imported CSV's exact stage and stimulus order,
    NOT actual deployed-version equivalence, independent reader identity,
    physical display conditions, or original collection provenance.
    """
    trials=decode_reader_trials(records,reader_token)
    sizes=[len(row["stimulus_string"])-1 for row in trials]
    two=[row for row in trials if len(row["stimulus_string"])-1==2]
    four=[row for row in trials if len(row["stimulus_string"])-1==4]
    if len(two)!=EASY_TRIALS:
        raise ValueError("incomplete or incorrect easy-stage trial count")
    if sizes != sorted(sizes):
        raise ValueError("four-character trials precede easy-stage completion")
    easy_correct=sum(not row["actual_wrong_identity"] for row in two)
    required_four=(CONDITIONAL_TRIALS if
                   easy_correct>=MIN_EASY_CORRECT_FOR_CONDITIONAL else 0)
    if len(four)!=required_four:
        raise ValueError("conditional-stage trial count contradicts published gate")
    for observed,expected in zip(trials,pinned_default_design()):
        if (observed["stimulus_string"]!=expected["stimulus_string"] or
                observed["cue_index"]!=expected["cue_index"] or
                observed["target"]!=expected["target"]):
            raise ValueError("trial differs from pinned published CSV stimulus order")
    return {
        "reader":reader_token,
        "source_revision":SOURCE_REVISION,
        "easy_trials":len(two),
        "easy_correct":easy_correct,
        "conditional_trials":len(four),
        "conditional_expected":required_four,
        "completed_test_trials":len(trials),
        "test_identity_errors":sum(row["actual_wrong_identity"] for row in trials),
        "verified_against_published_stage_counts":True,
        "matched_trial_rows_to_source_csv":True,
        "deployed_version_verified":False,
        "human_validated":False
    }
