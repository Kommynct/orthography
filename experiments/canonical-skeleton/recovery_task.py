"""Challenge design and binding. Never sent to the numerical method."""
from hashlib import sha256
from itertools import permutations
from pathlib import Path

import numpy as np

import opportunity_program as p
from response_audit import check, read

NAMES = ("base","fixed","coupled")
ROOT = Path(__file__).parent


def design(spec,entropy):
    """Independent nuisance geometry, unseen turn controls and anonymous labels."""
    count = len(spec["operations"])
    check(spec["operations"] in (["open"],["open","divide"]) and len(entropy)==20*(count+3),
          "entropy or task")
    tapes = [p.design(entropy[h:h+20].hex(),spec) for h in range(0,20*(count+1),20)]
    plan = tapes[0]
    # Independent blocks even when the two interventions share physical constraints.
    # No partition or aperture from a second edit can condition any fixed member.
    for i in range(1,len(plan["slots"])):
        plan["slots"][i] = tapes[min(i,count)]["slots"][i]
    plan.update(entropy=entropy.hex(),order=list(list(permutations(range(4)))[
                int.from_bytes(entropy[-8:],"big")%24]))
    # Vary each interior handle length independently of all start variables.
    # The dyadic rounding preserves exact cardinal tangents and exact thirds.
    draws = iter(np.frombuffer(entropy[-40:-8],dtype=">u2"))
    for cmd in plan["slots"][0]["after"]:
        if "turn_radius" in cmd:
            handles = []
            for anchor,handle in zip(cmd["ends"],cmd["handles"],strict=True):
                factor = 1.-(int(next(draws))+.5)/2**20
                h = np.asarray(anchor)+factor*(np.asarray(handle)-anchor)
                handles.append((3*np.rint(h*2**30/3)/2**30).tolist())
            cmd["handles"] = handles
    return plan


def bound(out):
    spec = read(ROOT/"opportunity_spec.json")
    request = read(ROOT/"response-audit-request.json")
    assert request["mode"]==spec["mode"]=="blind-recovery" and request["id"]==spec["id"]==out.name
    assert spec["revision"]==3 and list(NAMES)==spec["arms"]
    return spec


def load_plan(out):
    plan = read(out/"draw.json")
    check(plan==design(bound(out),bytes.fromhex(plan["entropy"])),"changed draw")
    return plan


def seal(out):
    return {name:sha256((out/name).read_bytes()).hexdigest() for name in
            ("draw.json","reference/start.json","reference/end.json","reference/verification.json")}


def eligible(out):
    verified = read(out/"reference/verification.json")
    return verified["verified"] and verified["decision"]["replace"]


def read_block(out):
    spec = read(ROOT/"opportunity_spec.json")
    request = read(ROOT/"response-audit-request.json")
    assert request["id"]==spec["id"]==out.name and spec["revision"]==3
    assert spec["operations"]==["open","divide"] and spec["arms"]==["00","10","01","11"]
    assert request["mode"]==spec["mode"]=="blind-block" and request["protected"]=="never_read"
    assert spec["experiment"]=="R6" and spec["cross"]==[2,2] and spec["radius_step"]==2.**-28
    return spec


def hidden_batch(spec,entropy):
    """One source, independent unseen edits. Vary only variables absent at start."""
    check(len(entropy)==136,"batch entropy")
    result = {}
    for a in range(2):
        for b in range(2):
            part = bytearray(entropy[:100])
            if a:
                part[60:92] = entropy[100:132]
            if b:
                part[22:26] = entropy[132:136]
            trial = design(spec,bytes(part))
            if spec.get("experiment")=="R6":
                from physical_cross import displace
                trial = displace(trial,a,b)
            result[a,b] = trial
    base = result[0,0]
    for (a,b),plan in result.items():
        check(plan["order"]==base["order"] and plan["slots"][2:]==base["slots"][2:] and
              all(z["before"]==v["before"] for z,v in zip(base["slots"],plan["slots"],strict=True)),
              "hidden effect at source")
        check(plan["slots"][0]==result[a,0]["slots"][0] and plan["slots"][1]==result[0,b]["slots"][1],
              "interaction in inputs")
    return result


def block_plan(out):
    plan = read(out/"draw.json")
    spec = read_block(out)
    seed = bytes.fromhex(read(out/"batch/entropy.json")["bytes"])
    selected = tuple(read(out/"batch/measurement.json")["selected"])
    check(plan==hidden_batch(spec,seed)[selected],"draw changed")
    return plan


def block_seal(out):
    return {p:sha256((out/p).read_bytes()).hexdigest() for p in (
        "batch/entropy.json","batch/batch.json","batch/measurement.json","batch/verification.json",
        "batch/batch-audit-pixels.npz","batch/full.npz","batch/verified.npz",
        "draw.json","reference/00.json","reference/10.json","reference/01.json",
        "reference/11.json","reference/verification.json",
        "response/probes.json","response/pixels.npz","response/verification.json")}


def block_ready(out):
    proof = read(out/"reference/verification.json")
    return proof["verified"] and proof["opportunity"]
