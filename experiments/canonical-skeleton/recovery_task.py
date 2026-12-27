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
    check(len(entropy)==80 and spec["operations"]==["open"],"entropy or task")
    plan = p.design(entropy[:20].hex(),spec)
    distractors = p.design(entropy[20:40].hex(),spec)
    plan["slots"][1:] = distractors["slots"][1:]
    plan.update(entropy=entropy.hex(),order=list(list(permutations(range(4)))[
                int.from_bytes(entropy[72:],"big")%24]))
    # Vary each interior handle length independently of all start variables.
    # The dyadic rounding preserves exact cardinal tangents and exact thirds.
    draws = iter(np.frombuffer(entropy[40:72],dtype=">u2"))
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
