"""Held physical intervention and scoring. No part of this module runs in the worker."""
from functools import partial
from hashlib import sha256
import os
from pathlib import Path
import shutil
import sys

import numpy as np

import recovery_screen as screen
from recovery_screen import assemble
from feasibility_observations import a, q, t
import fork_repair as edge
import mixed_access as mixed
import opportunity_observations as obs
import opportunity_program as p
from recovery_input import read_start
from response_audit import check, read, save
from recovery_task import NAMES, ROOT, bound, design, eligible, load_plan, seal


def reverse(plan,group):
    base,*fixed = p.change(plan,group,0,reverse=True)
    return mixed.signed(base),*fixed


def forward(plan,group):
    first,*fixed = group
    check(q.serial(mixed.signed(mixed.clear(first)))==q.serial(first),"unexpected layer")
    return p.change(plan,(mixed.clear(first),*fixed),0)


def problem(plan):
    goal = edge.payload(p.endpoint(plan))
    start = reverse(plan,edge.restore(goal))
    data = edge.payload(start)
    end = forward(plan,edge.restore(data))
    check(edge.payload(end)==goal and edge.payload(reverse(plan,end))==data,"round trip")
    return dict(start=start,end=end)


def begin(out,folder):
    result = out/folder
    result.mkdir()
    shutil.copyfile(out/"provenance.txt",result/"provenance.txt")
    return result


def reference(out):
    spec = bound(out)
    plan = design(spec,os.urandom(80))
    save(out/"draw.json",plan)
    check(plan==load_plan(out),"draw encoding")
    folder = begin(out,"reference")
    intro = ["# Hidden reference","",
             "[Frozen draw](../draw.json) · [Rows](index.json) · [Witnesses](measurement.json)","",
             "Top is the starting group. Bottom is the independent answer. Columns 0–3 use the "
             "archive order. All outcomes included. Blue maps to orange. Raw and minimized triplets "
             "use 14, 18 and 24 px. Offset panels use 0–32. Axes exclude signed material.",""]
    (out/"GALLERY.md").write_text("# "+spec["experiment"]+". Withheld recovery\n\n"+
            spec["question"]+"\n\n[Reference and starting failure](reference/GALLERY.md) · "
            "[Draw after unsealing](draw.json)\n")
    def observe(group):
        return obs.guards(group,p.switches(plan,group[0]["record"]["operation"]))
    edge.measure(folder,produce=partial(problem,plan),inspect=observe,intro=intro,
                 reuse_fixed=True,separate_start=True)


def decide_reference(out):
    plan = load_plan(out)
    edge.decide(out/"reference",forward=partial(forward,plan),inverse=partial(reverse,plan),
                goal=partial(p.endpoint,plan))


def isolate(out):
    """One sealed answer per policy. Repeat in a fresh interpreter before opening either."""
    plan = load_plan(out)
    if not eligible(out):
        return
    stamp = seal(out)
    save(out/"commitment.json",stamp)
    print("Verified reference commitment",sha256((out/"commitment.json").read_bytes()).hexdigest(),flush=True)
    data = read_start(out/"reference",plan["order"])
    source = screen.method(ROOT)
    save(out/"inputs.json",data)
    for policy in NAMES[1:]:
        answer,info = screen.observe(source,dict(data,policy=policy),out/policy)
        save(out/(policy+"-answer.json"),dict(answer=answer,worker=info))
    for policy in NAMES[1:]:
        answer,replay = screen.observe(source,dict(data,policy=policy),out/policy,replay=True)
        first = read(out/(policy+"-answer.json"))
        for label in ("generate","rank"):
            if label=="rank" and answer["attempt"] is None:
                continue
            for k in ("filter_checks","payload_sha256","method_sha256","payload_bytes"):
                check(first["worker"][label][k]==replay[label][k],"isolation replay")
        check(t.f.wire(answer)==t.f.wire(first["answer"]),"unstable answer")
        save(out/(policy+"-replay.json"),replay)
    check(seal(out)==stamp,"reference drift")
    print("Responses sealed",*(sha256((out/(n+"-answer.json")).read_bytes()).hexdigest()
                               for n in NAMES[1:]),flush=True)


def proposals(out):
    """Only map labels after receiving both responses. Retain even null proposals."""
    order = load_plan(out)["order"]
    data = t.wire(read(out/"reference/start.json"))
    result = {"base":edge.restore(data)}
    for name in NAMES[1:]:
        answer = read(out/(name+"-answer.json"))["answer"]
        trial = list(edge.restore(data))
        if answer["attempt"] is not None:
            i = order[answer["slot"]]
            check(answer["policy"]==name and i==0,"unexpected rank-one site")
            trial[i] = assemble(answer["attempt"],trial[i])
        result[name] = tuple(trial)
    check(edge.payload(result["base"])==data,"mutated start")
    return result


def switches(groups):
    """Declare each proposed intervention from its own extremes, before observing it."""
    result = {name:[[] for _ in group] for name,group in groups.items()}
    for name,group in list(groups.items())[1:]:
        g = group[0].graph
        if len(g.nodes)==2:
            continue
        for coord,aggregate,flag in ((1,min,True),(1,max,True),(0,None,False)):
            if aggregate is None:
                point = groups["base"][0].graph.nodes[:,:2].mean(0)
            else:
                y = g.nodes[:,coord]
                point = g.nodes[y==aggregate(y),:2].mean(0)
            result[name][0].append([point.tolist(),flag])
            result["base"][0].append([point.tolist(),not flag])
    return result


def measure(out):
    if not eligible(out):
        return
    from recovery_prediction import predict
    groups = proposals(out)
    declarations = switches(groups)
    save(out/"switches.json",declarations)
    folder = begin(out,"trials")
    with (out/"GALLERY.md").open("a") as f:
        f.write("\n[Both proposals, all offsets, overlays and rejections](trials/GALLERY.md) · "
                "[Predicted and observed](prediction.json) · [Verified decision](verification.json)\n")
        for policy in NAMES[1:]:
            if (out/policy/"GALLERY.md").exists():
                f.write(f"\n[{policy} construction screens]({policy}/GALLERY.md)\n")
    predict(out,groups)
    def inspect(group):
        return obs.guards(group,declarations[group[0]["record"]["operation"]])
    intro = ["# Solver trials","",
             "[Input](../inputs.json) · [Fixed turns](../fixed-answer.json) · [Coordinated](../coupled-answer.json) · "
             "[Rows](index.json) · [Witnesses](measurement.json) · [Transactions](control.json)","",
             "Base, fixed turns and coordinated changes in that order. Same columns as the reference, after undoing the "
             "hidden permutation. Include failures. Axis excludes signed layers. Raw and minimized "
             "triplets use 14, 18 and 24 px. Offset panels use placements 0–32. Blue maps to orange. "
             "Turnover overlays fix one row across all arms.",""]
    edge.measure(folder,produce=lambda:groups,inspect=inspect,intro=intro,names=NAMES,reuse_fixed=True,separate_start=True)


def decide(out):
    if not eligible(out):
        return
    def conclude(folder,proof,moves,arms,repairs):
        return dict(repairs=repairs,progress=[n for n,x in moves.items() if x["progress"]])
    mixed.assess(out/"trials",NAMES,proposals(out),conclude)


if __name__=="__main__":
    commands = {f.__name__:f for f in (reference,decide_reference,isolate,measure,decide)}
    check(__debug__ and len(sys.argv)==3 and sys.argv[2] in commands,"recovery mode")
    commands[sys.argv[2]](Path(sys.argv[1]))
