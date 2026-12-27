"""D7. One exposed reversible edge. No search and no imported programs."""
import os
from pathlib import Path
import resource
import sys
from time import perf_counter

import numpy as np

from feasibility_observations import a, d, extend, j, q, t
from fork_observations import guards
from joint_feasibility import PARTS
from response_audit import PAIRS, check, read, save

NAMES = ("start","end")
INCIDENT = np.array([0 in (i,k) for i,k,*_ in t.IDS])
INTRO = [
    "# D7. Bifurcate the end of a bridge", "",
    "[Protocol](../../../FORK_REPAIR.md) · [Coordinates and rows](index.json) · "
    "[Peak witnesses](measurement.json) · [Decision](summary.json)", "",
    "Both groups, including any rejection, appear in start and end order. Columns 0 to 3 "
    "show the changing fork, the centered junction, the segment and the cycle. The forward "
    "edit adds two limbs to the right tip of slot 0. All other spans stay in place.", "",
    "Ink and generating axes are separate. Raw and minimized triplets use 14, 18 and 24 px. "
    "The full placement panels follow offsets 0 to 32. Blue is transformed onto orange. "
    "The first overlays show the highest visible match per group. Pair panels repeat that "
    "comparison for each pair. Turnover panels hold one indexed comparison fixed.", ""]


def bifurcate(states):
    fork,*fixed = states
    check(fork.graph.edges==((0,1),(0,2),(0,3)), "source topology")
    for y in (7.3125,16.6875):
        fork,_ = fork.insert(q.c.line([15,12],[16.6875,y]),[1.0625]*2,(3,None))
    return (fork,*fixed)


def reverse(states):
    fork,*fixed = states
    check(fork.graph.edges==((0,1),(0,2),(0,3),(3,4),(3,5)), "endpoint topology")
    return (fork.delete([3,4]),*fixed)


def endpoint():
    fork,fan,span,loop = q.joint_empty()
    for tip in ([7.3125,7.3125],[7.3125,16.6875],[15,12]):
        fork,_ = fork.insert(q.c.line([9,12],tip),[1.0625]*2,
                             (0 if fork.graph.edges else None,None))
    for tip in ([12,5.8125],[16.875,15.5625],[7.125,15.5625]):
        fan,_ = fan.insert(q.c.line([12,12],tip),[1.]*2,(0 if fan.graph.edges else None,None))
    span,_ = span.insert(q.c.line([6.5625,12],[17.4375,12]),[1.125]*2)
    knots = np.array([[12,7.875],[16.5,12],[12,16.125],[7.5,12]])
    tangents = np.array([[2.5,0],[0,2.25],[-2.5,0],[0,-2.25]])
    for k in range(4):
        h = (k+1)%4
        p = [knots[k],knots[k]+tangents[k],knots[h]-tangents[h],knots[h]]
        loop,_ = loop.insert(p,[1.0625]*2,(k or None,0 if h==0 else None))
    return bifurcate((fork,fan,span,loop))


def payload(states):
    return t.wire(dict(state=q.serial(s),path=q.v.path(s.region(q.v.FINE_TOL))) for s in states)


def restore(data):
    import json
    t.reload_bytes(data)
    return tuple(t.f.restore(z["state"]) for z in json.loads(data))


def cases():
    target = endpoint()
    goal = payload(target)
    start = reverse(restore(goal))
    before = payload(start)
    trial = bifurcate(restore(before))
    check(payload(trial)==goal and payload(reverse(trial))==before and
          payload(target)==goal and before!=goal, "reversal or mutation")
    return dict(start=start,end=trial)


def panels(groups,out):
    names = list(groups)
    records = {}
    def add(label,**kwargs):
        records[label] = d.witness_chart(list(groups.values()),out,names,
                    phase_count=33,filename="full.npz",chart=label+".png",**kwargs)
    add("witnesses")
    for i,k in PAIRS:
        add(f"pair-{i}-{k}",pair=(i,k))
    with np.load(out/"full.npz",allow_pickle=False) as table:
        scores = table["values"].reshape(6,len(names),6535).transpose(1,0,2).reshape(len(names),-1)
    x = scores[0]
    for name,y in zip(names[1:],scores[1:],strict=True):
        suffix = "-"+name if len(names)>2 else ""
        for label,bad,clear in (("repaired",x,y),("lost",y,x)):
            field = np.flatnonzero((bad>.74)&(clear<=.74))
            if field.size:
                add(label+suffix,fixed_row=int(field[bad[field].argmax()]))
    return records


def reuse_offsets(group,source):
    """Same public pipeline and phases within one call. Never used by the restart."""
    check(t.snapshot(group[1:])==t.snapshot(source[1:]),"changed fixed path or program")
    extend(group[:1])
    for new,old in zip(group[1:],source[1:],strict=True):
        check(len(new["phases"])==5 and len(old["phases"])==33,"reuse dimensions")
        check(new["record"]["identity"]==old["record"]["identity"],"fixed identity")
        new["phases"].extend(old["phases"][5:])
    return 3*(33-5)


def measure(out,*,produce=cases,inspect=guards,intro=INTRO,names=NAMES,reuse_fixed=False,separate_start=False):
    begin = perf_counter()
    check(len(t.IDS)==39210 and len(set(t.PHASES))==len(t.PHASES)==33 and
          t.PHASES[:9]==j.AUDIT and len(d.GRID)==1200 and q.c.CFG["analysis_px"]==112
          and a.ADV==22 and j.jr.LIMIT==.74 and j.jr.EPS==1e-6, "observer")
    check(len(names)>=2 and len(set(names))==len(names),"group names")
    moves = [(names[0],v) for v in names[1:]]
    save(out/"index.json",dict(arms=names,moves=moves,rows=t.IDS,phases=t.PHASES,
         transforms=d.GRID,layer=t.LAYER,directions=["right_to_left","left_to_right"],
         ties=["exact","gap_at_most_1e-12"]))
    groups = {}
    reused = 0
    try:
        for name,states in produce().items():
            group = j.export(states,name,out)
            groups[name] = group
            check(t.snapshot(group)==payload(states),"export changed")
            if reuse_fixed and name!=names[0]:
                reused += reuse_offsets(group,groups[names[0]])
            else:
                extend(group)
            np.savez_compressed(out/(name+"-audit-pixels.npz"),**j.raster_arrays(group))
            j.r.phase_charts(group,out,name+"-audit",range(33))
        check(tuple(groups)==tuple(names),"arm coverage or order")
        rendered = perf_counter()
        for name,group in groups.items():
            save(out/(name+"-guards.json"),inspect(group))
        audited = perf_counter()
        full = list(groups.values())
        j.measure(full,t.PHASES,out/"full.npz",within=True,directions=True,separate_start=separate_start)
        scored = perf_counter()
        save(out/"measurement.json",dict(work=d.work(full),witnesses=panels(groups,out),reused_placements=reused,
             render_extract_seconds=rendered-begin,guard_seconds=audited-rendered,
             primary_seconds=scored-audited))
    finally:
        if groups:
            d.gallery(groups,out,list(intro))
            with (out/"GALLERY.md").open("a") as stream:
                labels = [f"pair-{i}-{k}" for i,k in PAIRS]
                labels.extend(p.stem for p in sorted(out.glob("*.png"))
                              if p.stem.split("-")[0] in ("repaired","lost"))
                for label in labels:
                    if (out/(label+".png")).exists():
                        stream.write(f"\n## {label}\n\n![{label}]({label}.png)\n")
    save(out/"primary-cost.json",dict(seconds=perf_counter()-begin,
         peak_KiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss))


def describe(x,g):
    kept = np.asarray(g["kept"])
    pairs = []
    for (i,k),block in zip(PAIRS,x.reshape(6,6535),strict=True):
        visible = block[1:].reshape(3,2,33,33)
        supported = (kept[i].transpose(1,2,0)[:,:,:,None]&kept[k].transpose(1,2,0)[:,:,None,:])
        pairs.append(dict(pair=[i,k],axis=block[0],failed=(visible>.74).sum((2,3)),
            both_supported=((visible>.74)&supported).sum((2,3)),peak=block.max(),
            flags=int((block>.74).sum())))
    failed = [p["pair"] for p in pairs if p["flags"]]
    uncovered = [p for p in failed if 0 not in p]
    miss = g["misses"]
    first = None
    if miss:
        i,p,k,m = miss[0]
        first = [i,p,(14,18,24)[k],g["traces"][i][3*p+k]["extraction"][m]["loss"]]
    worst = int(x.argmax())
    return dict(valid=g["passed"],violations=g["violations"],unresolved=g["unresolved"],
                retained=not miss,misses=miss,first_loss=first,failed=failed,uncovered=uncovered,
                by_pair=pairs,feasible=bool(g["passed"] and not miss and not failed),
                worst=[worst,t.IDS[worst],x[worst]],
                parts={key:j.jr.statistics(x[mask]) for key,mask in t.CUTS.items()})


def transition(x,y,start,end,confirmed):
    risk = np.flatnonzero(INCIDENT & (x[0]<=.74))
    initial = np.flatnonzero(INCIDENT & (x[0]>.74))
    fixed = max(j.jr.parity(z[0,~INCIDENT],z[1,~INCIDENT]) for z in (x,y))
    check(fixed<=1e-12, "fixed score drift")
    eligible = bool(start["valid"] and start["retained"] and confirmed and risk.size and initial.size)
    move = j.jr.restoration(*x,*y,PARTS,base_ok=eligible,trial_ok=end["valid"],retained=end["retained"])
    check(not move["replace"] or not start["uncovered"], "uncovered repair")
    move.update(fixed_error=fixed,at_risk=risk.size,incident_failures=initial.size,
                edit_confirmed=confirmed,covered=not start["uncovered"])
    return move


def decide(out,*,forward=bifurcate,inverse=reverse,goal=endpoint):
    begin = perf_counter()
    proof = read(out/"restart.json")
    check(proof["verified"] and proof["rows"]==78420, "restart required")
    with np.load(out/"full.npz",allow_pickle=False) as f,np.load(out/"verified.npz",allow_pickle=False) as v:
        def align(z):
            return z.reshape(6,2,6535).transpose(1,0,2).reshape(2,-1)
        x,y = align(f["values"]),align(v["dense"])
        dirs,wins = align(f["reverse"]),align(f["transform"])
        ties = f["tie_counts"]
        witness = dict(winner_changes=np.flatnonzero((dirs[0]!=dirs[1])|(wins[0]!=wins[1])),
                       direction_changes=int((dirs[0]!=dirs[1]).sum()),
                       directional_ties=(ties>1).sum(axis=(0,1,2)),
                       direction_gap_ties=int((np.abs(np.diff(f["directed"],axis=-1))<=1e-12).sum()))
    arms = {n:describe(z,read(out/(n+"-guards.json"))) for n,z in zip(NAMES,x,strict=True)}
    move = transition(x,y,*arms.values(),proof["edit"]["confirmed"])
    data = [t.wire(read(out/(n+".json"))) for n in NAMES]
    check(payload(forward(restore(data[0])))==data[1]==payload(goal()) and
          payload(inverse(restore(data[1])))==data[0], "checkpoint round trip")
    move["checkpoint"] = t.transaction(out/"state.json",*data,move["replace"])
    save(out/"control.json",dict(arms=arms,move=move,witness=witness))
    decision = dict(start_feasible=arms["start"]["feasible"],end_feasible=arms["end"]["feasible"],
                    progress=move["progress"],replace=move["replace"])
    reuse = read(out/"measurement.json").get("reused_placements",0)
    save(out/"summary.json",dict(status="DIAGNOSTIC_ONLY",request=os.environ["GITHUB_SHA"],
         source=read(Path(__file__).with_name("response-audit-request.json"))["source_commit"],
         rows=x.size,reused_placements=reuse,observation_renders=528-reuse,
         raw_masks=3*(528-reuse),minimized_masks=3*(528-reuse),
         decision=decision,primary=read(out/"primary-cost.json"),restart=proof,
         decision_seconds=perf_counter()-begin,
         decision_peak_KiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss))
    path = out/"GALLERY.md"
    head,body = path.read_text().split("![controls]",1)
    table = ["| State | Guards | Lost views | Score failures | Feasible |","|---|---|---:|---:|---|"]
    for name,item in arms.items():
        table.append(f"| [{name}]({name}-guards.json) | {item['valid']} | {len(item['misses'])} | "
                     f"{item['parts']['full']['flags']} | {item['feasible']} |")
    path.write_text(head+"\n".join(table)+"\n\n[Transition and rollback](control.json)\n\n![controls]"+body)


if __name__=="__main__":
    check(__debug__ and len(sys.argv)==3 and sys.argv[2] in ("measure","decide"),"D7 mode")
    (measure if sys.argv[2]=="measure" else decide)(Path(sys.argv[1]))
