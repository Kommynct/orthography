"""Matched changes to one program in the joint state. No proposal or selection."""
from functools import partial
import os
from pathlib import Path
import resource
import sys
from time import perf_counter

import numpy as np
from shapely.geometry import box

from feasibility_observations import a, q, t
import fork_repair as edge
from opportunity import turnover
import opportunity_program as p
from opportunity_observations import guards
from response_audit import check, read, save


NAMES = ("base","minus","plus","split","wide","boundary","graph","joint")


def signed(state):
    """Transfer the mean half-width along the original chord and trim the wide cap."""
    (l,y,u),(r,b,v) = state.graph.nodes
    check(y==b and l<r and v<u,"expected a tapered chord")
    w = (u+v)/2
    return q.f.State(state.graph,box(l,y-w,r,y+w),box(0,0,l-w,24),state.precision)


def clear(state):
    return q.f.State(state.graph,precision=state.precision)


def radius(state,step):
    g = state.graph
    nodes = g.nodes.copy()
    nodes[:,2] += step
    return state.replace_graph(a.Graph(nodes,g.edges,g.handles.copy()))


def cases(plan):
    spec = plan["spec"]
    check(spec["operations"]==["open"] and spec["arms"]==list(NAMES),"design")
    step = spec["radius_step"]
    goal = edge.payload(p.endpoint(plan))
    plain = p.change(plan,edge.restore(goal),0,reverse=True)
    source = signed(plain[0]),*plain[1:]
    original = edge.payload(source)
    state,*fixed = edge.restore(original)
    split,_ = t.f.replay(state,[[0,.5]])
    width = np.ptp(state.graph.nodes[:,2])/2
    cases = {"base":source,"minus":(radius(state,-step),*fixed),
             "plus":(radius(state,step),*fixed),"split":(split,*fixed),
             "wide":(radius(state,width),*fixed),"boundary":(clear(state),*fixed),
             "graph":p.change(plan,(state,*fixed),0)}
    after,*rivals = cases["graph"]
    cases["joint"] = (clear(after),*rivals)
    # Both component orders must recover the original endpoint, including after reload.
    a1 = edge.restore(edge.payload(cases["boundary"]))
    a2 = edge.restore(edge.payload(cases["graph"]))
    check(edge.payload(p.change(plan,a1,0))==edge.payload((clear(a2[0]),*a2[1:]))==
          edge.payload(cases["joint"])==goal,"order or endpoint")
    for name,trial in cases.items():
        s,*keep = edge.restore(edge.payload(trial))
        if name in ("graph","joint"):
            s = p.change(plan,(s,*keep),0,reverse=True)[0]
        if name in ("boundary","joint"):
            s = signed(s)
        if name in ("minus","plus","wide"):
            s = radius(s,{"minus":step,"plus":-step,"wide":-width}[name])
        if name=="split":
            parent = q.serial(state)
            resolved,proof = t.f.resolve(parent,dict(parent=t.f.digest(parent),steps=[[0,.5]],
                                                    presented=q.serial(s)))
            check(proof["unchanged"],"refinement changed")
            s = t.f.restore(resolved)
        check(edge.payload((s,*keep))==original,"inverse "+name)
    check(edge.payload(source)==original,"source mutation")
    return cases


def measure(out,plan):
    save(out/"draw.json",plan)
    order = ", ".join(f"{i} {slot['description']}" for i,slot in enumerate(plan["slots"]))
    intro = ["# "+plan["spec"]["experiment"]+". Signed and axis access","",
             "[Design](draw.json) · [Rows](index.json) · [Witnesses](measurement.json) · "
             "[Edges](control.json) · [Decision](summary.json)","",plan["spec"]["question"],"",
             "Columns are "+order+". Base is a tapered stroke with a fill and trim. "
             "Minus and plus change radii. Split shows direct subdivision. Wide adds half the taper. Boundary drops the "
             "signed layer alone. Graph keeps that layer and opens the chord. Joint does both. "
             "All arms include rejections. Axes exclude signed patches. The 14, 18 and 24 px "
             "triplets use positions 0 to 32. Blue maps to orange. Each turnover overlay "
             "holds the row fixed across all arms.",""]
    def observe(group):
        name = group[0]["record"]["operation"]
        op = "end" if name in ("graph","joint") else "start"
        return guards(group,p.switches(plan,op))
    edge.measure(out,produce=partial(cases,plan),inspect=observe,intro=intro,names=NAMES,reuse_fixed=True)


def decide(out,plan):
    check(read(out/"draw.json")==plan,"experiment drift")
    assess(out,NAMES,cases(plan),mixed_result)


def mixed_result(out,proof,moves,arms,repairs):
    def unchanged(name):
        edit = proof["edit"][name]
        return (edit["confirmed"] and edit["all_masks_unchanged"] and moves[name]["identical"]
                and arms[name]["valid"] and arms[name]["retained"])
    flat = all(unchanged(n) for n in ("minus","plus"))
    joint = moves["joint"]["replace"]
    mixed = joint and repairs==["joint"] and not arms["graph"]["valid"] and (
            arms["boundary"]["valid"] and arms["boundary"]["retained"] and
            arms["boundary"]["parts"]["axis"]["flags"]>0 and proof["edit"]["joint"]["signed_effect"])
    decision = dict(repairs=repairs,mixed=bool(mixed),flat_opportunity=bool(joint and flat))
    return decision


def assess(out,names,replay,conclude):
    """Multiple staged transactions from one state. Remeasure every output."""
    start = perf_counter()
    check(len(names)>=3 and names[0]=="base","multi-arm layout")
    proof = read(out/"restart.json")
    n = len(names)
    check(proof["verified"] and proof["rows"]==n*39210,"restart")
    save(out/"turnover.json",turnover(out,names,[(names[0],name) for name in names[1:]]))
    with np.load(out/"full.npz",allow_pickle=False) as f,np.load(out/"verified.npz",allow_pickle=False) as v:
        def stack(z):
            return z.reshape(6,n,6535).transpose(1,0,2).reshape(n,-1)
        x,y = stack(f["values"]),stack(v["dense"])
        same = {name:all(np.array_equal(z[::n],z[h::n]) for z in
                      (f["directed"],v["maxima"],f["choices"],f["tie_counts"]))
                for h,name in enumerate(names) if h}
    arms = {name:edge.describe(v,read(out/(name+"-guards.json")))
            for name,v in zip(names,x,strict=True)}
    moves = {}
    original = t.wire(read(out/"base.json"))
    check(edge.payload(replay["base"])==original,"starting bytes")
    for i,name in enumerate(names[1:],1):
        edit = proof["edit"][name]
        m = edge.transition(x[[0,i]],y[[0,i]],arms["base"],arms[name],edit["confirmed"])
        data = t.wire(read(out/(name+".json")))
        check(edge.payload(replay[name])==data,"trial bytes")
        m["checkpoint"] = t.transaction(out/("state-"+name+".json"),original,data,m["replace"])
        m.update(identical=same[name],maximum_change=np.max(abs(x[i]-x[0])),
                 changed_rows=int(np.count_nonzero(x[i]!=x[0])))
        moves[name] = m
    repairs = [k for k,v in moves.items() if v["replace"]]
    decision = conclude(out,proof,moves,arms,repairs)
    save(out/"control.json",dict(arms=arms,moves=moves,decision=decision))
    reused = read(out/"measurement.json")["reused_placements"]
    renders = 264*n-reused
    save(out/"summary.json",dict(status="DIAGNOSTIC_ONLY",request=os.environ["GITHUB_SHA"],
         source=read(Path(__file__).with_name("response-audit-request.json"))["source_commit"],
         rows=x.size,reused_placements=reused,observation_renders=renders,raw_masks=3*renders,minimized_masks=3*renders,
         decision=decision,primary=read(out/"primary-cost.json"),restart=proof,
         decision_seconds=perf_counter()-start,decision_peak_KiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss))
    path = out/"GALLERY.md"
    head,body = path.read_text().split("![controls]",1)
    lines = ["| Arm | Guards | Lost views | Failures | Progress | Replace |","|---|---|---:|---:|---|---|"]
    for name,r in arms.items():
        m = moves.get(name,{})
        lines.append(f"| [{name}]({name}-guards.json) | {r['valid']} | {len(r['misses'])} | "
                     f"{r['parts']['full']['flags']} | {m.get('progress','–')} | {m.get('replace','–')} |")
    path.write_text(head+"\n".join(lines)+"\n\n![controls]"+body)


if __name__=="__main__":
    check(__debug__ and len(sys.argv)==3 and sys.argv[2] in ("measure","decide"),"mixed mode")
    (measure if sys.argv[2]=="measure" else decide)(Path(sys.argv[1]),p.specification())
