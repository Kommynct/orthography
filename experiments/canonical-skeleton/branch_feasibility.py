"""D5. Two explicit interventions on one new control. No search, ranking or installation."""
from pathlib import Path
import sys
from time import perf_counter

import numpy as np

import joint_feasibility as joint
from branch_observations import guards
from feasibility_observations import EDGES, NAMES, a, q, t
from response_audit import PAIRS, check, read, save

INTRO = (
    "# D5. Add a branch and change a curve","",
    "[Protocol](../../../BRANCH_FEASIBILITY.md) · [All row identities, offsets and transforms](index.json)","",
    "Rows show 00 unchanged, 10 with a new upward branch, 01 with a deeper arc and "
    "11 with both changes. Compare the first and last rows and both intermediate routes. "
    "All rows remain visible, including rejections.","",
    "Slots from left to right are 0, corner or junction, 1, curved span, 2, straight span, "
    "and 3, closed oval. These are mathematical controls. Black ink shows exported regions. "
    "The separate thin curves are generating axes. Raw and minimized masks are extracted "
    "observations in 14, 18 and 24 px triplets. Offset charts run from position 0 to 32.","",
    "Blue source is transformed onto orange target. The first panel shows each group's "
    "highest visible score. Pair panels repeat this for one pair. Lost 10 and 01 panels, "
    "when present, follow a passing 0–1 comparison broken by that edit and clear in 11. "
    "Lost 11 follows the worst new failure over all pairs. Axis rows remain separate.","")


def fixture():
    corner,bow,span,oval = q.joint_empty()
    for end in ([6.75,14.75],[17.25,14.75]):
        corner,_ = corner.insert(q.c.line([12,11.75],end),[1.0625]*2,
                                 (0 if corner.graph.edges else None,None))
    bow,_ = bow.insert([[6.75,13],[10.25,11],[13.75,11],[17.25,13]],[1.,1.125])
    span,_ = span.insert(q.c.line([6.375,12],[17.625,12]),[1.1875]*2)
    knots = np.array([[12.,7.5],[16.,12.],[12.,16.5],[8.,12.]])
    tangent = np.array([[2.25,0],[0,2.5],[-2.25,0],[0,-2.5]])
    for k in range(4):
        h = (k+1)%4
        points = [knots[k],knots[k]+tangent[k],knots[h]-tangent[h],knots[h]]
        oval,_ = oval.insert(points,[1.125]*2,(k or None,0 if h==0 else None))
    return corner,bow,span,oval


def edit(states,*slots):
    check(slots and set(slots)<={0,1} and len(set(slots))==len(slots),"invalid D5 intervention")
    result = list(states)
    if 0 in slots:
        g = states[0].graph
        check(g.edges==((0,1),(0,2)),"branch source")
        result[0],_ = states[0].insert(q.c.line(g.nodes[0,:2],[12,6.125]),[1.0625]*2,(0,None))
    if 1 in slots:
        g = states[1].graph
        check(g.edges==((0,1),) and np.all(g.nodes[:,1]==13),"bend source")
        nodes = g.nodes.copy()
        nodes[:,1] = 15.25
        p = np.array([[6.75,15.25],[6.75,8.25],[17.25,8.25],[17.25,15.25]])
        result[1] = states[1].replace_graph(a.Graph(nodes,g.edges,a.as_handle(p)[None]))
    return tuple(result)


def factorial():
    return joint.factorial(start=fixture(),change=edit)


def breakdown(out):
    started = perf_counter()
    control = read(out/"control.json")
    with np.load(out/"full.npz",allow_pickle=False) as data:
        flags = data["values"].reshape(6,4,6535).transpose(1,0,2)>.74
    stages = {}
    for h,name in enumerate(NAMES):
        kept = np.asarray(read(out/(name+"-guards.json"))["kept"])
        entries = []
        for k,(i,j) in enumerate(PAIRS):
            f = flags[h,k]
            views = f[1:].reshape(3,2,33,33)
            supported = (kept[i].transpose(1,2,0)[:,:,:,None] &
                         kept[j].transpose(1,2,0)[:,:,None,:])
            entries.append(dict(pair=[i,j],axis=bool(f[0]),failed=views.sum((2,3)),
                                with_both_supported=(views&supported).sum((2,3))))
        stages[name] = entries
    single = []
    for u,v in EDGES:
        key = u+"-"+v
        move = control["moves"][key]
        changed = {s for s in (0,1) if u[s]!=v[s]}
        failed = control["arms"][u]["coverage"]["failed"]
        covered = all(changed.intersection(pair) for pair in failed)
        check(covered or not move["replace"],"replacement despite fixed conflict")
        if len(changed)==1 and move["replace"] and control["arms"][u]["retained"]:
            single.append(key)
    save(out/"breakdown.json",dict(by_pair=stages,always_failed=np.flatnonzero(
         flags.all(0).ravel()),supported_single_steps=single,seconds=perf_counter()-started))
    with (out/"GALLERY.md").open("a") as stream:
        stream.write("\n[Pair breakdown](breakdown.json) gives axis flags separately. "
                     "Each visible matrix has sizes 14, 18 and 24 down the rows, raw then "
                     "minimized across columns. Support counts only explain failures. "
                     "Every score remains binding. [Transitions](control.json).\n")


if __name__=="__main__":
    try:
        check(len(sys.argv)==3 and sys.argv[2] in ("measure","decide"),"D5 mode")
        out = Path(sys.argv[1])
        if sys.argv[2]=="measure":
            joint.measure(out,produce=factorial,inspect=guards,intro=INTRO,include_direct=True)
        else:
            joint.decide(out,change=edit,require_direction=True)
            breakdown(out)
    except Exception as exc:
        tb = exc.__traceback__
        while tb.tb_next:
            tb = tb.tb_next
        print(f"D5 {type(exc).__name__} in {tb.tb_frame.f_code.co_name} line {tb.tb_lineno}, "
              f"{' '.join(str(exc).splitlines())[:185]}",file=sys.stderr)
        sys.exit(41 if sys.argv[-1]=="measure" else 43)
