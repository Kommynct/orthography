"""Two-coordinate recovery. The design, answer, order and tables stay outside the worker."""
from functools import partial
from hashlib import sha256
import os
from pathlib import Path
import sys

import numpy as np

from blind_recovery import begin
from feasibility_observations import q, t
import fork_repair as edge
import joint_feasibility as cube
import opportunity
import opportunity_observations as obs
import opportunity_program as program
from recovery_input import read_start
import signed_block
from recovery_screen import assemble
from recovery_task import ROOT, block_plan, block_ready, block_seal, design, read_block
from response_audit import check, read, save


def captions(label):
    return ["# "+label,"",
            "[Coverage](index.json) · [Peaks and overlays](measurement.json) · "
            "[Five transactions](control.json) · [Changed witnesses](turnover.json)","",
            "Rows 00, 10, 01, 11 include every rejection. Bits describe edits to the first "
            "two columns in archive order. Compare either order with the direct move. Ink, "
            "generating paths and observed raw and minimized masks are separate. Sizes "
            "14, 18 and 24 px. Offset rows 0 to 32. Overlays map blue to orange.",""]


def reference(out):
    spec = read_block(out)
    plan = design(spec,os.urandom(100))
    save(out/"draw.json",plan)
    check(plan==block_plan(out),"draw encoding")
    (out/"GALLERY.md").write_text("# "+spec["experiment"]+". Protected interactions\n\n"+
            spec["question"]+"\n\n[Hidden reference](reference/GALLERY.md) · "
            "[Design after unsealing](draw.json)\n")
    def inspect(group):
        return obs.guards(group,program.switches(plan,group[0]["record"]["operation"]))
    cube.measure(begin(out,"reference"),produce=partial(opportunity.cases,plan,signed_block.change),inspect=inspect,
                 intro=captions("Withheld opportunity"),include_direct=True,directions=True,shared=True)


def assess(folder,change):
    save(folder/"turnover.json",opportunity.turnover(folder))
    cube.decide(folder,change=change,require_direction=True,protect_source=True)


def decide_reference(out):
    plan = block_plan(out)
    assess(out/"reference",partial(signed_block.change,plan))
    signed_block.probes(out,plan["spec"]["radius_step"])


def isolate(out):
    if not block_ready(out):
        return
    from block_screen import observe, source_text
    stamp = block_seal(out)
    save(out/"commitment.json",stamp)
    print("Verified reference commitment",sha256((out/"commitment.json").read_bytes()).hexdigest(),flush=True)
    plan = block_plan(out)
    public = read_start(out/"reference",plan["order"],name="00",width=4,areas=True)
    save(out/"inputs.json",public)
    source = source_text(ROOT)
    answer,info = observe(source,public,out/"screen")
    save(out/"block-answer.json",dict(answer=answer,worker=info))
    other,replay = observe(source,public,out/"screen",replay=True)
    check(t.f.wire(other)==t.f.wire(read(out/"block-answer.json")["answer"]),"unstable method")
    for label in ("generate","rank"):
        if label not in info:
            check(label not in replay and answer["abstain"],"missing stage")
            continue
        for k in ("filter_checks","payload_sha256","method_sha256","payload_bytes"):
            check(info[label][k]==replay[label][k],"unstable receipt")
    save(out/"block-replay.json",replay)
    check(stamp==block_seal(out),"reference drift")
    print("Responses sealed",sha256((out/"block-answer.json").read_bytes()).hexdigest(),flush=True)


def submitted(out):
    return block_ready(out) and not read(out/"block-answer.json")["answer"]["abstain"]


def substitute(old,new,states,*indices):
    check(bool(indices) and len(set(indices))==len(indices) and set(indices)<={0,1},"invalid edit")
    result = list(states)
    for i in indices:
        check(t.f.wire(q.serial(result[i]))==t.f.wire(q.serial(old[i])),"stale application")
        result[i] = new[i]
    return tuple(result)


def build(out):
    """Restore fresh programs for each corner. Only now undo anonymous labels."""
    order = block_plan(out)["order"]
    answer = read(out/"block-answer.json")["answer"]
    initial = t.wire(read(out/"reference/00.json"))
    start = edge.restore(initial)
    target = list(start)
    slots = [order[i] for i in answer["sites"]]
    check(sorted(slots)==[0,1],"outside supported two-change verification domain")
    for i,programmed in zip(slots,answer["attempts"],strict=True):
        target[i] = assemble(programmed,start[i])
    target = edge.restore(edge.payload(target))
    change = partial(substitute,start,target)
    corners = {}
    for name in cube.NAMES:
        active = [k for k,v in enumerate(name) if v=="1"]
        state = edge.restore(initial)
        if active:
            state = change(state,*active)
            undo = substitute(target,start,edge.restore(edge.payload(state)),*active)
            check(edge.payload(undo)==initial and edge.payload(state)!=initial,"reversal")
        corners[name] = state
    check(edge.payload(target)==edge.payload(corners["11"]) and edge.payload(start)==initial,"mutation")
    return corners,change


def declarations(groups):
    """Attach probes to the actual loop extrema and the retained pole midpoint."""
    result = {n:[[] for _ in group] for n,group in groups.items()}
    for i,(src,dst) in enumerate(zip(groups["00"][:2],groups["11"][:2],strict=True)):
        opening = len(src.graph.edges)<len(src.graph.nodes)
        loop = (dst if opening else src).graph.nodes
        x,y = loop[:,0],loop[:,1]
        points = [loop[y==v,:2].mean(0) for v in (min(y),max(y))]
        points.append(loop[[x.argmin(),x.argmax()],:2].mean(0))
        for name in result:
            add = opening==(name[i]=="1")
            result[name][i] = [[v.tolist(),add if j<2 else not add] for j,v in enumerate(points)]
    return result


def measure(out):
    if not submitted(out):
        return
    from recovery_prediction import forecast_block
    groups,_ = build(out)
    probes = declarations(groups)
    save(out/"switches.json",probes)
    with (out/"GALLERY.md").open("a") as log:
        log.write("\n[Construction probes](screen/GALLERY.md) · [Sealed response](block-answer.json) · "
                  "[All trial corners](trials/GALLERY.md) · [Forecast](prediction.json) · "
                  "[Verification](verification.json)\n")
    forecast_block(out,groups)
    def inspect(group):
        return obs.guards(group,probes[group[0]["record"]["operation"]])
    cube.measure(begin(out,"trials"),produce=lambda:groups,inspect=inspect,
                 intro=captions("Submitted components, singly and together"),
                 include_direct=True,directions=True,shared=True)


def decide(out):
    if submitted(out):
        _,change = build(out)
        assess(out/"trials",change)


if __name__=="__main__":
    commands = {f.__name__:f for f in (reference,decide_reference,isolate,measure,decide)}
    check(__debug__ and len(sys.argv)==3 and sys.argv[2] in commands,"block mode")
    commands[sys.argv[2]](Path(sys.argv[1]))
