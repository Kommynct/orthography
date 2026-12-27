"""One exposed problem, all corners. No scorer in the generator."""
from functools import partial
from pathlib import Path
import sys

import numpy as np

import fork_repair as edge
import joint_feasibility as cube
import opportunity_program as program
from opportunity_observations import guards
from response_audit import check, read, save


def cases(plan):
    end = program.endpoint(plan)
    target = edge.payload(end)
    active = range(len(plan["spec"]["operations"]))
    start = program.change(plan,edge.restore(target),*active,reverse=True)
    before = edge.payload(start)
    names = edge.NAMES if len(active)==1 else cube.NAMES
    groups = {}
    for name in names:
        bits = {"start":"0","end":"1"}.get(name,name)
        edit = [i for i in active if bits[i]=="1"]
        trial = program.change(plan,edge.restore(before),*edit) if edit else start
        data = edge.payload(trial)
        if edit:
            inverse = program.change(plan,edge.restore(data),*edit,reverse=True)
            check(edge.payload(inverse)==before!=data,"inverse")
        groups[name] = trial
    check(edge.payload(trial)==target==edge.payload(end) and edge.payload(start)==before,
          "endpoint or mutation")
    if len(active)==2:
        for name,i in (("10",1),("01",0)):
            reloaded = edge.restore(edge.payload(groups[name]))
            check(edge.payload(program.change(plan,reloaded,i))==target,"order")
    return groups


def measure(out,plan):
    def inspect(group):
        name = group[0]["record"]["operation"]
        return guards(group,program.switches(plan,name))
    spec = plan["spec"]
    save(out/"draw.json",plan)
    one = len(spec["operations"])==1
    order = ", ".join(str(i)+" "+s["description"] for i,s in enumerate(plan["slots"]))
    intro = ["# "+spec["experiment"]+". Generated physical opportunity","",spec["question"],"",
             "[Common protocol](../../../GENERATED_OPPORTUNITIES.md) · [Frozen design and draw](draw.json) · "
             "[Index](index.json) · [Witnesses](measurement.json) · [Decision](summary.json)","",
             "Column order is "+order+". "+
             ("Start above end." if one else "00, 10, 01, 11. Bits control the first two columns.")+
             " Include every rejection. Divide redistributes one cavity into two. "
             "Open expands a whole chord. Extend and balance label fixed relationships.","",
             "Ink, generating axes, raw and minimized views are separate. 14, 18 and 24 px, "
             "offsets 0 to 32. Blue maps to orange. Pair panels select the visible peak. "
             "Turnover panels keep the indexed comparison fixed.",""]
    options = dict(produce=partial(cases,plan),inspect=inspect,intro=intro)
    if one:
        edge.measure(out,**options)
    else:
        cube.measure(out,**options,include_direct=True,directions=True)


def turnover(out,names=cube.NAMES,moves=cube.EDGES):
    with np.load(out/"full.npz",allow_pickle=False) as f:
        def align(z):
            return z.reshape(6,len(names),6535).transpose(1,0,2).reshape(len(names),-1)
        rev,wins = align(f["reverse"]),align(f["transform"])
        changes = {}
        for a,b in moves:
            u,v = names.index(a),names.index(b)
            flip = rev[u]!=rev[v]
            changes[a+"-"+b] = dict(winner_changes=np.flatnonzero(flip|(wins[u]!=wins[v])),
                                    direction_changes=flip.sum())
        return dict(changes=changes,directional_ties=(f["tie_counts"]>1).sum(axis=(0,1,2)),
                    direction_gap_ties=(np.abs(np.diff(f["directed"],axis=-1))<=1e-12).sum())


def decide(out,plan):
    check(read(out/"draw.json")==plan,"changed draw")
    move = partial(program.change,plan)
    if len(plan["spec"]["operations"])==1:
        edge.decide(out,forward=lambda z:move(z,0),inverse=lambda z:move(z,0,reverse=True),
                    goal=partial(program.endpoint,plan))
    else:
        save(out/"turnover.json",turnover(out))
        cube.decide(out,change=move,require_direction=True,protect_source=True)


if __name__=="__main__":
    check(__debug__ and len(sys.argv)==3 and sys.argv[2] in ("measure","decide"),"opportunity mode")
    (measure if sys.argv[2]=="measure" else decide)(Path(sys.argv[1]),program.specification())
