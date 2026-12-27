"""D13. Split an opening by replacing its two rails, retaining both ends."""
from pathlib import Path
import sys

import numpy as np

from counter_repair import loop
from divide_observations import guards
from feasibility_observations import a, q
import fork_repair as edge
from response_audit import check

INTRO = [
    "# D13. Divide one opening into two", "",
    "[Protocol](../../../DIVIDE_OPENING.md) · [Rows](index.json) · "
    "[Winners](measurement.json) · [Decision](summary.json)", "",
    "Slot 0 keeps its two outer arcs. The upper and lower rails become two inward "
    "returns and a central bridge. Fixed rivals are a fork, a projecting cycle and "
    "a plain oval. Start above end, including rejection. Separate panels show ink, "
    "generating axes, raw and minimized triplets at 14, 18 and 24 px, offsets 0–32. "
    "Blue maps to orange. Peak comparisons maximize visible scores. Turnover panels "
    "hold the indexed row fixed.", ""]


def join(states):
    s,*fixed = states
    check(len(s.graph.edges)==9 and s.graph.edges[4]==(0,4),"two cavities")
    s = s.delete([0,3,4,5,8])
    for i in (0,2):
        s,_ = s.insert(q.c.line(*s.graph.nodes[[i,i+3],:2]),[.90625]*2,(i,i+3))
    return (s,*fixed)


def divide(states):
    s,*fixed = states
    check(len(s.graph.edges)==6 and s.graph.edges[4:]==((0,3),(2,5)),"two rails")
    s = s.delete([4,5])
    for i,x,dx in ((0,10.5,1.3125),(3,13.5,-1.3125)):
        root = np.array([x,12.])
        top,bottom = s.graph.nodes[[i,i+2],:2]
        s,(u,_) = s.insert([root,root-[0,1.75],top+[dx,0],top],[.90625]*2,(None,i))
        s,_ = s.insert([bottom,bottom+[dx,0],root+[0,1.75],root],[.90625]*2,(i+2,u))
    s,_ = s.insert(q.c.line([10.5,12],[13.5,12]),[.90625]*2,(6,7))
    # Express the same graph in the pole order of the two-cycle certificate.
    g = s.graph
    nodes = [6,0,1,2,7,3,4,5]
    order = [4,0,1,5,8,6,2,3,7]
    edges = tuple(tuple(nodes.index(j) for j in g.edges[k]) for k in order)
    return (s.replace_graph(a.Graph(g.nodes[nodes],edges,g.handles[order])),*fixed)


def endpoint():
    s,fan,stem,oval = q.joint_empty()
    s = loop(s,[8.15625,12],2.34375,3.1875,1.3125,1.75,.90625)
    s,_ = s.insert(q.c.line([10.5,12],[13.5,12]),[.90625]*2,(0,None))
    s = loop(s,[15.84375,12],-2.34375,3.1875,-1.3125,1.75,.90625,4)
    for tip in ([18.375,12],[8.8125,6.5625],[8.8125,17.4375]):
        fan,_ = fan.insert(q.c.line([12,12],tip),[1.03125]*2,(0 if fan.graph.edges else None,None))
    stem = loop(stem,[9,12],3.1875,3.375,1.75,1.875,1.0625)
    stem,_ = stem.insert(q.c.line([12.1875,12],[18.375,12]),[1.0625]*2,(0,None))
    oval = loop(oval,[12,12],4.3125,4.5,2.375,2.5,1.0625)
    return s,fan,stem,oval


def cases():
    goal = edge.payload(endpoint())
    start = join(edge.restore(goal))
    original = edge.payload(start)
    end = divide(edge.restore(original))
    check(edge.payload(end)==goal and edge.payload(join(end))==original!=goal,"inverse")
    return dict(start=start,end=end)


if __name__=="__main__":
    check(__debug__ and len(sys.argv)==3 and sys.argv[2] in ("measure","decide"),"D13 mode")
    out = Path(sys.argv[1])
    if sys.argv[2]=="measure":
        edge.measure(out,produce=cases,inspect=guards,intro=INTRO)
    else:
        edge.decide(out,forward=divide,inverse=join,goal=endpoint)
