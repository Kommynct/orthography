"""D12. Restore a single straight extension of an intact asymmetric cycle."""
from pathlib import Path
import sys

import numpy as np

from counter_repair import loop
from feasibility_observations import q
import fork_repair as edge
from response_audit import check
from stem_observations import guards

INTRO = [
    "# D12. Add one stem without changing the closed path", "",
    "[Protocol](../../../PROJECTING_STEM.md) · [Rows](index.json) · "
    "[Winners](measurement.json) · [Decision](summary.json)", "",
    "Start above end, including rejection. Slot 0 gains a rightward stroke. "
    "The centered fork, twin counters and symmetric loop are fixed. "
    "Filled ink and generating axes are separate. Raw and minimized triplets are "
    "14, 18 and 24 px. Offsets 0 through 32. Blue maps onto orange. "
    "Pair overlays maximize the visible match. Turnover views fix the row.", ""]

CYCLE = ((0,1),(1,2),(2,3),(3,0))


def project(states):
    s,*fixed = states
    check(s.graph.edges==CYCLE,"unoccupied root")
    s,_ = s.insert(q.c.line([13.125,12],[18.5625,12]),[1.0625]*2,(0,None))
    return (s,*fixed)


def retract(states):
    s,*fixed = states
    check(s.graph.edges==CYCLE+((0,4),),"unique terminal span")
    return (s.delete([4]),*fixed)


def endpoint():
    s,fan,bridge,ring = q.joint_empty()
    poles = np.array([[13.125,12],[9,8.625],[6,12],[9.5625,15.375]])
    tangent = np.array([[0,-1.875],[-1.9375,0],[0,1.875],[1.9375,0]])
    for i in range(4):
        k = (i+1)%4
        p = [poles[i],poles[i]+tangent[i],poles[k]-tangent[k],poles[k]]
        s,_ = s.insert(p,[1.0625]*2,(i or None,None if k else 0))
    for tip in ([18,12],[9,6.5625],[9,17.4375]):
        fan,_ = fan.insert(q.c.line([12,12],tip),[1.09375]*2,(0 if fan.graph.edges else None,None))
    bridge = loop(bridge,[8.25,12],2.25,3.,1.25,1.625,.9375)
    bridge,_ = bridge.insert(q.c.line([10.5,12],[13.5,12]),[.9375]*2,(0,None))
    bridge = loop(bridge,[15.75,12],-2.25,3.1875,-1.25,1.75,.9375,4)
    ring = loop(ring,[12,12],4.5,4.6875,2.5,2.5625,1.)
    return project((s,fan,bridge,ring))


def cases():
    goal = edge.payload(endpoint())
    start = retract(edge.restore(goal))
    original = edge.payload(start)
    end = project(edge.restore(original))
    check(edge.payload(end)==goal and edge.payload(retract(end))==original!=goal,"inverse")
    return dict(start=start,end=end)


if __name__=="__main__":
    check(__debug__ and len(sys.argv)==3 and sys.argv[2] in ("measure","decide"),"D12 mode")
    out = Path(sys.argv[1])
    if sys.argv[2]=="measure":
        edge.measure(out,produce=cases,inspect=guards,intro=INTRO)
    else:
        edge.decide(out,forward=project,inverse=retract,goal=endpoint)
