"""D14. Open one side of a tapered interval, preserving the extension."""
from pathlib import Path
import sys

import numpy as np

from chord_observations import guards
from counter_repair import loop
from feasibility_observations import a, q
import fork_repair as edge
from response_audit import check

INTRO = [
    "# D14. Open the chord into two curved paths", "",
    "[Protocol](../../../OPEN_CHORD.md) · [Index](index.json) · "
    "[Winners](measurement.json) · [Decision](summary.json)", "",
    "Start above end, rejections included. Slot 0 keeps the right extension. "
    "The fixed columns show the fork, linked cycles and symmetric oval. "
    "Vectors, generating axes, raw and minimized triplets at 14, 18 and 24 px "
    "appear separately. Offsets 0 through 32. Blue maps to orange. Pair overlays "
    "maximize the visible score. Turnover views keep the indexed row.", ""]


def close(states):
    s,*fixed = states
    g = s.graph
    check(g.edges==((0,1),(1,2),(2,3),(3,0),(0,4)),"expanded chord")
    handles = np.stack([np.zeros((2,2)),g.handles[4]])
    return (s.replace_graph(a.Graph(g.nodes[[0,2,4]],((0,1),(0,2)),handles)),*fixed)


def expand(states):
    s,*fixed = states
    g = s.graph
    check(g.edges==((0,1),(0,2)) and not g.handles.any(),"straight chord and extension")
    nodes = np.stack([g.nodes[0],[9.1875,8.625,1.125],g.nodes[1],[9.5625,15.375,1.125],g.nodes[2]])
    tangent = np.array([[0,-1.875],[-1.9375,0],[0,1.875],[1.9375,0]])
    handles = []
    for i in range(4):
        k = (i+1)%4
        p,r = nodes[[i,k],:2]
        handles.append(a.as_handle(np.array([p,p+tangent[i],r-tangent[k],r])))
    edges = ((0,1),(1,2),(2,3),(3,0),(0,4))
    return (s.replace_graph(a.Graph(nodes,edges,np.stack([*handles,g.handles[1]]))),*fixed)


def endpoint():
    s,fan,linked,ring = q.joint_empty()
    s,_ = s.insert(q.c.line([12.9375,12],[6,12]),[1.0625,1.1875])
    s,_ = s.insert(q.c.line([12.9375,12],[18.1875,12]),[1.0625,.96875],(0,None))
    for tip in ([12,5.625],[6.5625,15.1875],[17.4375,15.1875]):
        fan,_ = fan.insert(q.c.line([12,12],tip),[1.125]*2,(0 if fan.graph.edges else None,None))
    linked = loop(linked,[8.15625,12],2.4375,2.90625,1.34375,1.625,.90625)
    linked,_ = linked.insert(q.c.line([10.59375,12],[13.40625,12]),[.90625]*2,(0,None))
    linked = loop(linked,[15.84375,12],-2.4375,2.90625,-1.34375,1.625,.90625,4)
    ring = loop(ring,[12,12],4.125,4.6875,2.3125,2.5625,1.03125)
    return expand((s,fan,linked,ring))


def cases():
    goal = edge.payload(endpoint())
    start = close(edge.restore(goal))
    original = edge.payload(start)
    end = expand(edge.restore(original))
    check(edge.payload(end)==goal and edge.payload(close(end))==original!=goal,"inverse")
    return dict(start=start,end=end)


if __name__=="__main__":
    check(__debug__ and len(sys.argv)==3 and sys.argv[2] in ("measure","decide"),"D14 mode")
    out = Path(sys.argv[1])
    if sys.argv[2]=="measure":
        edge.measure(out,produce=cases,inspect=guards,intro=INTRO)
    else:
        edge.decide(out,forward=expand,inverse=close,goal=endpoint)
