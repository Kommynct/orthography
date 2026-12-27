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
    assert spec["experiment"]=="R4" and spec["radius_step"]==2.**-28
    return spec


def block_plan(out):
    plan = read(out/"draw.json")
    check(plan==design(read_block(out),bytes.fromhex(plan["entropy"])),"draw changed")
    return plan


def block_seal(out):
    return {p:sha256((out/p).read_bytes()).hexdigest() for p in (
        "draw.json","reference/00.json","reference/10.json","reference/01.json",
        "reference/11.json","reference/verification.json",
        "response/probes.json","response/pixels.npz","response/verification.json")}


def block_ready(out):
    proof = read(out/"reference/verification.json")
    return proof["verified"] and proof["opportunity"]
