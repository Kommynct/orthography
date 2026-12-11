"""Validate ROAR-MEP pseudo-Sloan trial exports without inventing human data.

Input must already be ethically de-identified. The adapter NEVER fetches
restricted records, infers incorrect responses from aggregate scores, or
supplies an independent prediction. It is not a research acceptance gate.
"""
from __future__ import annotations

from collections.abc import Mapping

SOURCE_REPOSITORY = "https://github.com/yeatmanlab/roar-mep"
SOURCE_REVISION = "34d10909676796ff14d9a55b5fa21fba45d8c889"
CHOICES = "KDPFGH"
EXPECTED_TASK = "test_response"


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
    """Decode one actual jsPsych test_response into directed identity choices.

    The caller supplies an independently generated de-identified reader token.
    Raw pid/school/class fields are never copied to returned evidence.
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
            or len(stimulus)-1 not in (2, 4, 6)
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
