"""D4. Exhaust two physical edits without a proposal or selection step."""
import os
from pathlib import Path
import resource
import sys
from time import perf_counter

import numpy as np

from feasibility_observations import EDGES, NAMES, a, d, extend, guards, j, q, t
from response_audit import PAIRS, check, read, save

PARTS = dict(axis=t.LAYER==0,original=(t.LAYER>0)&(t.LAYER<=2),additional=t.LAYER>2)


def fixture():
    left,right,hub,loop = q.joint_empty()
    left,_ = left.insert(q.c.line([6.75,13],[8.25,12.25]),[1.125]*2)
    left,_ = left.insert([[8.25,12.25],[10.75,11],[13.25,11],[15.75,12.25]],
                         [1.125]*2,(1,None))
    left,_ = left.insert(q.c.line([15.75,12.25],[17.25,13]),[1.125]*2,(2,None))
    right,_ = right.insert([[7.875,15.75],[7.875,7],[16.125,7],[16.125,15.75]],
                           [1.0625,1.125])
    for tip in ([12,6.5],[16.75,14.75],[7.25,14.75]):
        hub,_ = hub.insert(q.c.line([12,12],tip),[1.125]*2,
                           (0 if hub.graph.edges else None,None))
    # Four quarter spans share exact endpoints and tangents.
    p = np.array([[0,-4.25],[2.375,-4.25],[4.25,-2.375],[4.25,0]])
    for k in range(4):
        loop,_ = loop.insert(12+p,[1.0625]*2,(k if k else None,0 if k==3 else None))
        p = p@np.array([[0,1],[-1,0]])
    return left,right,hub,loop


def intervention(state,i):
    g = state.graph
    nodes,handles = g.nodes.copy(),g.handles.copy()
    if i==0:
        nodes[:,:2] = [[8.75,16.5],[8.75,11.75],[15.25,11.75],[15.25,16.5]]
        handles[1] = a.as_handle(np.array([[8.75,11.75],[8.75,7.25],[15.25,7.25],[15.25,11.75]]))
    else:
        nodes[:,:2] = [[7,13.5],[17,13.5]]
        handles[0] = a.as_handle(np.array([[7,13.5],[9.5,10.5],[14.5,10.5],[17,13.5]]))
    return state.replace_graph(a.Graph(nodes,g.edges,handles))


def edit(states,*slots):
    check(slots and set(slots)<={0,1} and len(set(slots))==len(slots),"unknown intervention")
    return tuple(intervention(s,i) if i in slots else s for i,s in enumerate(states))


def factorial(*,start=None,change=edit):
    if start is None:
        start = fixture()
    def wire(states):
        return t.f.wire([q.serial(s) for s in states])
    source = wire(start)
    left,right = change(start,0),change(start,1)
    both = change(start,0,1)
    for middle,next_slot in ((left,1),(right,0)):
        restored = tuple(t.f.restore(q.serial(s)) for s in middle)
        check(wire(both)==wire(change(restored,next_slot)),"route endpoint mismatch")
    check(source==wire(start),"source mutation")
    return dict(zip(NAMES,(start,left,right,both),strict=True))


def gallery(groups,out,intro=None):
    intro = list(intro) if intro else ["# D4. Two changes in one four-slot state","",
        "[Protocol](../../../JOINT_FEASIBILITY.md) · [Positions, comparisons and transforms](index.json)","",
        "Rows include every rejection. 00 is unchanged. 10 deepens slot 0. 01 shallows slot 1. "
        "11 changes both. Compare 00 to 11 directly, or through either middle row.","",
        "Columns from left to right are 0, open path with straight ends, 1, single curved span, "
        "2, three rays, and 3, closed loop. These are mathematical controls. "
        "Filled panels use the exported ink. Axes are the generating curves. Raw and minimized "
        "panels use the extracted masks in 14, 18, 24 px triplets. Offset rows are numbered 0 to 32.","",
        "Witness overlays transform blue onto orange. The first set selects each group's highest "
        "visible score. Each pair panel below fixes one pair of slots across all four groups.",""]
    d.gallery(groups,out,intro)
    with (out/"GALLERY.md").open("a") as stream:
        for n in ("10","01","11"):
            stem = "lost-"+n+".png"
            if (out/stem).exists():
                stream.write(f"\n## Passing comparison lost at {n}\n\n"
                             f"![Same row across all groups]({stem})\n")
        for i,k in PAIRS:
            stem = f"pair-{i}-{k}.png"
            if (out/stem).exists():
                stream.write(f"\n## Slots {i} and {k}\n\n![Highest visible score by group]({stem})\n")


def pair_charts(groups,out,*,include_direct=False):
    rows = {}
    for i,k in PAIRS:
        name = f"pair-{i}-{k}"
        rows[name] = d.witness_chart(list(groups.values()),out,NAMES,phase_count=33,pair=(i,k),
                                      filename="full.npz",chart=name+".png")
        check(all({z["source"],z["target"]}=={i,k} for z in rows[name]),"pair witness")
    with np.load(out/"full.npz",allow_pickle=False) as data:
        x = data["values"].reshape(6,4,6535).transpose(1,0,2).reshape(4,-1)
    for h in range(1,4 if include_direct else 3):
        mask = (x[0]<=.74)&(x[h]>.74)
        if h!=3:
            mask &= x[3]<=.74
            if include_direct:
                mask[6535:] = False
        lost = np.flatnonzero(mask)
        if lost.size:
            name = "lost-"+NAMES[h]
            selected = int(lost[x[h,lost].argmax()])
            rows[name] = d.witness_chart(list(groups.values()),out,NAMES,phase_count=33,
                                          filename="full.npz",fixed_row=selected,chart=name+".png")
    return rows


def extend_unique(group,cache):
    """Re-use only identical exported slots within this rendering call."""
    reused = 0
    for i,item in enumerate(group):
        check(i==item["record"]["identity"] and len(item["phases"])==5,"reuse slot")
        key = (i,t.snapshot([item]))
        if key not in cache:
            extend([item])
            cache[key] = item
        else:
            old = cache[key]
            left,right = [j.raster_arrays([dict(z,phases=z["phases"][:5])]) for z in (item,old)]
            check(left.keys()==right.keys() and all(left[k].dtype==right[k].dtype and
                  np.array_equal(left[k],right[k]) for k in left),"reuse initial pixels")
            check(len(old["phases"])==33,"reuse source")
            item["phases"].extend(old["phases"][5:])
            reused += 28
    return reused


def measure(out,*,produce=factorial,inspect=guards,intro=None,include_direct=False,directions=False,
            shared=False,placements=None):
    begin = perf_counter()
    check(len(t.IDS)==39210 and len(t.PHASES)==33 and len(set(t.PHASES))==33 and
          t.PHASES[:9]==j.AUDIT and j.jr.LIMIT==.74 and j.jr.EPS==1e-6 and
          q.N==a.N==4 and q.c.CFG["analysis_px"]==112 and len(d.GRID)==1200,"observer")
    save(out/"index.json",dict(arms=NAMES,moves=EDGES,rows=t.IDS,phases=t.PHASES,
                               transforms=d.GRID,layer=t.LAYER))
    groups = {}
    cache = {}
    reused = 0
    try:
        for name,states in produce().items():
            if placements is not None:
                check(shared and directions,"complete public block required")
                group,hits = placements.export(states,name,out)
                reused += hits
            else:
                group = j.export(states,name,out)
            groups[name] = group
            if placements is not None:
                check(all(len(z["phases"])==33 for z in group),"full offsets")
            elif shared:
                reused += extend_unique(group,cache)
            else:
                extend(group)
            np.savez_compressed(out/(name+"-audit-pixels.npz"),**j.raster_arrays(group))
            j.r.phase_charts(group,out,name+"-audit",range(33))
        if placements is not None:
            check(list(groups)==list(NAMES) and reused in (396,462),"complete factorial reuse")
        elif shared:
            check(list(groups)==list(NAMES) and len(cache)==6 and reused==280,"factorial reuse")
        rendered = perf_counter()
        for name,group in groups.items():
            save(out/(name+"-guards.json"),inspect(group))
        audited = perf_counter()
        full = list(groups.values())
        j.measure(full,t.PHASES,out/"full.npz",within=True,directions=directions,separate_start=shared)
        scored = perf_counter()
        peaks = d.witness_chart(full,out,NAMES,phase_count=33,filename="full.npz")
        save(out/"measurement.json",dict(work=d.work(full),winners=peaks,reused_placements=reused,
             pairs=pair_charts(groups,out,include_direct=include_direct),
             render_extract_seconds=rendered-begin,guard_seconds=audited-rendered,
             primary_seconds=scored-audited))
    finally:
        if groups:
            gallery(groups,out,intro)
    save(out/"primary-cost.json",dict(seconds=perf_counter()-begin,
         peak_KiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss))


def graph(x):
    counts = (x.reshape(6,-1)>.74).sum(1)
    edges = [p for p,c in zip(PAIRS,counts,strict=True) if c]
    fixed = [p for p in edges if not set(p).intersection((0,1))]
    return dict(flags=counts,failed=edges,uncovered=fixed,cover=not fixed)


def interaction(x,y,shared):
    # Only the row with both edited operands can have a nonzero mixed difference.
    mixes = [v[3]-v[1]-v[2]+v[0] for v in (x,y)]
    check(max(abs(z[~shared]).max() for z in mixes)<=4e-12,"nonincident interaction")
    lost = [(x[0]<=.74)&(x[h]>.74)&(x[3]<=.74)&shared for h in (1,2)]
    codes = (x>.74).T@np.array([8,4,2,1])
    return dict(barriers=[np.flatnonzero(m) for m in lost],
                common=np.flatnonzero(lost[0]&lost[1]),
                peaks=[float(abs(z[shared]).max()) for z in mixes],
                patterns=np.bincount(codes[shared],minlength=16))


def classify(moves,arms,interaction,cover,directions):
    routes = {n:moves["00-"+n]["progress"] and moves[n+"-11"]["replace"]
              for n in ("10","01")}
    singles = [n for n in routes if moves["00-"+n]["replace"]]
    direct = bool(cover and moves["00-11"]["replace"])
    feasible = [n for n in NAMES if arms[n]["feasible"]]
    clean = all(v["valid"] and v["retained"] for v in arms.values())
    unresolved = any(v["unresolved"] for v in arms.values())
    exclusive = direct and feasible==["11"] and not any(routes.values()) and not unresolved
    barriers = all(len(v)>0 for v in interaction["barriers"])
    if unresolved:
        outcome = "unresolved_equivalence"
    elif "00" in feasible:
        outcome = "feasible_start"
    elif not feasible:
        outcome = "no_feasible_corner"
    elif singles:
        outcome = "single_repair"
    elif not direct:
        outcome = "endpoint_without_direct_repair"
    elif any(routes.values()):
        outcome = "sequential_repair"
    elif exclusive and clean and barriers and directions:
        outcome = "coupled_pass_conflict"
    else:
        outcome = "direct_without_coupling_proof"
    return dict(feasible=feasible,direct=direct,singles=singles,routes=routes,
                joint_only_under_rule=exclusive,all_guards_and_support=clean,outcome=outcome)


def decide(out,*,change=edit,require_direction=False,protect_source=False):
    begin = perf_counter()
    proof = read(out/"restart.json")
    direct = t.wire(read(out/"11.json"))
    for name,next_slot in (("10",1),("01",0)):
        states = tuple(t.f.restore(r["state"]) for r in read(out/(name+".json")))
        final = change(states,next_slot)
        check(t.wire(dict(state=q.serial(s),path=q.v.path(s.region(q.v.FINE_TOL))) for s in final)
              ==direct,"sequential export differs")
    check(proof["verified"] and proof["rows"]==156840,"independent restart")
    xs = t.c3.diagonal(out/"full.npz","values")
    ys = t.c3.diagonal(out/"verified.npz","dense")
    x,y = [np.stack([t.vector(a,h) for h in range(4)]) for a in (xs,ys)]
    check(j.jr.parity(x.ravel(),y.ravel())<=1e-12,"reference mismatch")
    payload,arms,moves = {},{},{}
    for h,name in enumerate(NAMES):
        payload[name] = t.wire(read(out/(name+".json")))
        guard = read(out/(name+"-guards.json"))
        retained = not guard["misses"]
        valid = guard["passed"]
        fail = np.flatnonzero(x[h]>.74)
        worst = int(x[h].argmax())
        reasons = list(guard["violations"])
        if guard["unresolved"]:
            reasons.append(["unresolved",guard["unresolved"]])
        if not retained:
            i,p,s,k = guard["misses"][0]
            trace = guard["traces"][i][3*p+s]
            loss = trace["extraction"][k].get("loss") or trace["first_loss"] or "incidence or landmark"
            reasons.append(["support",i,p,trace["size"],k,loss])
        if fail.size:
            reasons.append(["comparison",worst,t.IDS[worst],float(x[h,worst])])
        arms[name] = dict(valid=valid,retained=retained,misses=guard["misses"],
            unresolved=guard["unresolved"],coverage=graph(x[h]),obstructions=reasons,
            feasible=bool(valid and retained and not fail.size),worst=worst,
            parts={key:j.jr.statistics(x[h,mask]) for key,mask in t.CUTS.items()})
    shared = np.array([(i,k)==(0,1) for i,k,*_ in t.IDS])
    cross = interaction(x,y,shared)
    for u,v in EDGES:
        i,h = NAMES.index(u),NAMES.index(v)
        changed = {p for p in (0,1) if u[p]!=v[p]}
        fixed = np.array([not changed.intersection((l,r)) for l,r,*_ in t.IDS])
        verified = not require_direction or all(proof["edits"][NAMES[s+1]]["direction_confirmed"]
                                                for s in changed)
        at_risk = int(np.count_nonzero((x[i]<=.74)&~fixed))
        incident = int((~fixed).sum())-at_risk
        source = arms[u]["valid"] and verified
        if protect_source:
            source = source and arms[u]["retained"] and min(at_risk,incident)>0
        row = j.jr.restoration(x[i],x[h],y[i],y[h],PARTS,base_ok=source,
                               trial_ok=arms[v]["valid"],retained=arms[v]["retained"])
        if require_direction:
            row["edits_verified"] = verified
        row["fixed_error"] = max(j.jr.parity(z[i,fixed],z[h,fixed]) for z in (x,y))
        check(row["fixed_error"]<=1e-12,"unchanged score drift")
        row["at_risk"] = at_risk
        if protect_source:
            row["incident_failures"] = incident
        # Every edge is a separate file. The two order comparisons never mutate 00.
        key = u+"-"+v
        row["checkpoint"] = t.transaction(out/(key+"-state.json"),payload[u],payload[v],row["replace"])
        moves[key] = row
    directions = all(z["direction_confirmed"] for z in proof["edits"].values())
    decision = classify(moves,arms,cross,arms["00"]["coverage"]["cover"],directions)
    save(out/"control.json",dict(arms=arms,moves=moves,interaction=cross,decision=decision))
    path = out/"GALLERY.md"
    intro,body = path.read_text().split("![controls]",1)
    table = ["| Group | Failed rows | Guard pass | Support misses | Feasible |",
             "|---|---:|---|---:|---|"]
    for name,v in arms.items():
        table.append(f"| [{name}]({name}-guards.json) | {v['parts']['full']['flags']} | "
                     f"{v['valid']} | {len(v['misses'])} | {v['feasible']} |")
    path.write_text(intro+"\n".join(table)+"\n\n![controls]"+body)
    count = 1056-read(out/"measurement.json").get("reused_placements",0)
    save(out/"summary.json",dict(status="DIAGNOSTIC_ONLY",request=os.environ["GITHUB_SHA"],
        source=read(Path(__file__).with_name("response-audit-request.json"))["source_commit"],
        decision=decision,rows=x.size,observation_renders=count,raw_masks=3*count,minimized_masks=3*count,
        primary=read(out/"primary-cost.json"),restart=proof,decision_seconds=perf_counter()-begin,
        decision_peak_KiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss))


if __name__=="__main__":
    try:
        check(len(sys.argv)==3 and sys.argv[2] in ("measure","decide"),"mode")
        (measure if sys.argv[2]=="measure" else decide)(Path(sys.argv[1]))
    except Exception as exc:
        tb = exc.__traceback__
        while tb.tb_next:
            tb = tb.tb_next
        print(f"D4 {type(exc).__name__} in {tb.tb_frame.f_code.co_name} line {tb.tb_lineno}, "
              f"{' '.join(str(exc).splitlines())[:185]}",file=sys.stderr)
        sys.exit(31 if sys.argv[-1]=="measure" else 33)
