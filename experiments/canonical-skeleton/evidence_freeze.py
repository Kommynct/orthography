"""Outcome-blind prediction freeze for independent multiclass evidence.

The SHA-256 digests make accidental mutation detectable. They do NOT prove
source ancestry, correct stimulus rendering, outcome blinding, collection
timing, human fluency, or admission against the frozen research criteria.
"""
from __future__ import annotations

import hashlib
import json
import math
import re
from collections import defaultdict

import human_evidence

SCHEMA="canonical-skeleton-evidence-freeze-v1"
HEX64=re.compile(r"[0-9a-f]{64}\Z")
PLAN_FIELDS={"observer_sha256","protocol_sha256","development_source_roots","trials"}
TRIAL_FIELDS={"packet_id","trial_id","family","source_root_sha256",
              "stimulus_sha256","target","options","predicted",
              "non_identity_choices"}
RESPONSE_FIELDS={"packet_id","trial_id","reader","chosen"}


def _digest(payload: object) -> str:
    serialized=json.dumps(payload,sort_keys=True,separators=(",",":"),
                          ensure_ascii=True,allow_nan=False).encode("ascii")
    return hashlib.sha256(serialized).hexdigest()


def _verify_sha(value: object, name: str) -> str:
    if not isinstance(value,str) or HEX64.fullmatch(value) is None:
        raise ValueError(f"{name} must be a SHA-256 hex string")
    return value


def _validate_plan(plan: dict) -> None:
    if not isinstance(plan,dict) or set(plan)!=PLAN_FIELDS:
        raise ValueError("invalid evidence plan schema")
    for k in ("observer_sha256","protocol_sha256"):
        _verify_sha(plan[k],k)
    roots=plan["development_source_roots"]
    if not isinstance(roots,list) or not roots or len(set(roots))!=len(roots):
        raise ValueError("development source roots must be distinct and nonempty")
    for root in roots:
        _verify_sha(root,"development source root")
    trials=plan["trials"]
    if not isinstance(trials,list) or not trials:
        raise ValueError("frozen packet trials must be nonempty")
    seen_trials=set()
    family_roots={}
    seen_images={}
    for trial in trials:
        if not isinstance(trial,dict) or set(trial)!=TRIAL_FIELDS:
            raise ValueError("frozen trial must contain exact prescore fields")
        for k in ("packet_id","trial_id","family","target"):
            if not isinstance(trial[k],str) or not trial[k]:
                raise ValueError(f"invalid {k}")
        key=(trial["packet_id"],trial["trial_id"])
        if key in seen_trials:
            raise ValueError("duplicate packet trial")
        seen_trials.add(key)
        source=_verify_sha(trial["source_root_sha256"],"source root")
        image=_verify_sha(trial["stimulus_sha256"],"stimulus image")
        if source in roots:
            raise ValueError("independent stimulus reuses development source root")
        other=family_roots.setdefault(trial["family"],source)
        if other!=source:
            raise ValueError("family has conflicting source lineage roots")
        previous_image=seen_images.setdefault(image,trial["family"])
        if previous_image!=trial["family"]:
            raise ValueError("same rendered stimulus appears in separate families")
        options=trial["options"]
        if (not isinstance(options,list) or len(options)!=len(set(options))
                or any(not isinstance(x,str) or not x for x in options)):
            raise ValueError("options must be unique nonempty labels")
        if trial["target"] not in options or set(options)!=set(trial["predicted"]):
            raise ValueError("frozen options and predictions must match")
        human_evidence._check_row({
            "family":trial["family"],"reader":"prescore-fixture",
            "target":trial["target"],"chosen":trial["target"],
            "predicted":trial["predicted"],
            "non_identity_choices":trial["non_identity_choices"]})
    if len(set(family_roots.values()))!=len(family_roots):
        raise ValueError("different evaluation families share source root")


def freeze_plan(plan: dict) -> dict:
    """Return a hash-locked prediction manifest with no human outcomes."""
    _validate_plan(plan)
    return {"schema":SCHEMA,"status":"prescored_not_qualified",
            "plan":plan,"plan_sha256":_digest(plan),
            "human_validated":False}


def verify_freeze(manifest: dict) -> dict:
    if (not isinstance(manifest,dict)
            or set(manifest)!={"schema","status","plan","plan_sha256","human_validated"}
            or manifest["schema"]!=SCHEMA
            or manifest["status"]!="prescored_not_qualified"
            or manifest["human_validated"] is not False):
        raise ValueError("invalid frozen evidence manifest")
    _verify_sha(manifest["plan_sha256"],"plan_sha256")
    if _digest(manifest["plan"])!=manifest["plan_sha256"]:
        raise ValueError("frozen predictions or geometry identifiers changed")
    _validate_plan(manifest["plan"])
    return manifest["plan"]


def score_complete_packet(manifest: dict, responses: list[dict],
                          development_rows: list[dict],
                          top_k: int=10,
                          min_pair_opportunities: int=1) -> dict:
    """Score only a complete prespecified packet, never incomplete peeks.

    Every response is joined to the immutable, prescored trial from its packet.
    Reader IDs and responses cannot change predicted probabilities or options.
    """
    plan=verify_freeze(manifest)
    if not isinstance(responses,list):
        raise ValueError("responses must be an explicit list")
    index={(t["packet_id"],t["trial_id"]):t for t in plan["trials"]}
    given={}
    packet_reader={}
    for response in responses:
        if not isinstance(response,dict) or set(response)!=RESPONSE_FIELDS:
            raise ValueError("responses cannot include forecast or geometry overrides")
        for k in RESPONSE_FIELDS:
            if not isinstance(response[k],str) or not response[k]:
                raise ValueError(f"invalid response {k}")
        key=(response["packet_id"],response["trial_id"])
        if key not in index:
            raise ValueError("response for trial outside frozen packet")
        if key in given:
            raise ValueError("duplicate response to frozen packet trial")
        packet=response["packet_id"]
        reader=packet_reader.setdefault(packet,response["reader"])
        if reader!=response["reader"]:
            raise ValueError("packet assigned to multiple readers")
        if response["chosen"] not in index[key]["options"]:
            raise ValueError("chosen identity was not offered")
        given[key]=response
    if given.keys()!=index.keys():
        raise ValueError("incomplete frozen packet; no optional stopping or partial peek")
    if len(set(packet_reader.values()))!=len(packet_reader):
        raise ValueError("same reader submitted multiple independent packets")
    held=[]
    for (packet,tid),trial in sorted(index.items()):
        choice=given[(packet,tid)]
        held.append({
            "family":trial["family"],"reader":choice["reader"],
            "target":trial["target"],"chosen":choice["chosen"],
            "predicted":trial["predicted"],
            "non_identity_choices":trial["non_identity_choices"],
            "trial_id":packet+"/"+tid})
    result=human_evidence.wrong_identity_report(
        development_rows,held,top_k=top_k,
        min_pair_opportunities=min_pair_opportunities)
    return {**result,"prediction_freeze_sha256":manifest["plan_sha256"],
            "complete_frozen_trials":len(index),"packet_count":len(packet_reader),
            "source_root_count":len({trial["source_root_sha256"]
                                     for trial in plan["trials"]}),
            "human_validated":False,
            "freeze_limitations":[
                "manifest digest cannot prove independent stimulus ancestry or matching image bytes",
                "Git provenance must prove freeze commit predates outcome availability",
                "display, training, participant independence and observer gates need external audit"]}
