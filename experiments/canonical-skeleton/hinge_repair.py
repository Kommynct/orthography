"""D10. One balanced hinge command against three closed rivals."""
from pathlib import Path
import sys

from counter_repair import loop
from feasibility_observations import a, q
import fork_repair as edge
from hinge_observations import guards
from response_audit import check


INTRO = [
    "# D10. Open a central hinge against three closed rivals", "",
    "[Protocol](../../../BALANCED_HINGE.md) · [Rows](index.json) · "
    "[Winners](measurement.json) · [Decision](summary.json)", "",
    "Start and end, including any rejection. The central hinge in slot 0 opens into three "
    "balanced rays. The remaining columns show a projecting loop, two linked loops and a "
    "plain loop. Filled vectors, generating axes, raw and minimized views are separate. "
    "Triplets use 14, 18, 24 px. Panels cover offsets 0 through 32. Blue maps to orange. "
    "Pair panels use the strongest visible match. Turnover panels fix the row.", ""]


def shift(s,dy):
    g = s.graph
    nodes = g.nodes.copy()
    nodes[1:3,1] += dy
    return s.replace_graph(a.Graph(nodes,g.edges,g.handles.copy()))


def spread(states):
    s,*fixed = states
    check(s.graph.edges==((0,1),(0,2)) and (s.graph.nodes[:,1]==12).all(),"closed hinge")
    s = shift(s,3.)
    s,_ = s.insert(q.c.line([12,12],[12,6]),[1.0625]*2,(0,None))
    return (s,*fixed)


def flatten(states):
    s,*fixed = states
    check(s.graph.edges==((0,1),(0,2),(0,3)) and
          (s.graph.nodes[:,1]==[12,15,15,6]).all(),"open hinge")
    return (shift(s.delete([2]),-3.),*fixed)


def endpoint():
    s,stem,bridge,plain = q.joint_empty()
    for tip in ([6.75,15],[17.25,15],[12,6]):
        s,_ = s.insert(q.c.line([12,12],tip),[1.0625]*2,(0 if s.graph.edges else None,None))
    stem = loop(stem,[9.1875,12],3.375,3.,1.875,1.625,1.03125)
    stem,_ = stem.insert(q.c.line([12.5625,12],[18.,12]),[1.03125]*2,(0,None))
    bridge = loop(bridge,[8.0625,12],2.4375,2.8125,1.3125,1.5625,.9375)
    bridge,_ = bridge.insert(q.c.line([10.5,12],[13.5,12]),[.9375]*2,(0,None))
    bridge = loop(bridge,[15.9375,12],-2.4375,2.8125,-1.3125,1.5625,.9375,4)
    plain = loop(plain,[12,12],4.125,4.3125,2.25,2.375,1.125)
    return s,stem,bridge,plain


def cases():
    goal = edge.payload(endpoint())
    start = flatten(edge.restore(goal))
    original = edge.payload(start)
    end = spread(edge.restore(original))
    check(edge.payload(end)==goal and edge.payload(flatten(end))==original!=goal,"inverse")
    return dict(start=start,end=end)


if __name__=="__main__":
    check(__debug__ and len(sys.argv)==3 and sys.argv[2] in ("measure","decide"),"D10 mode")
    out = Path(sys.argv[1])
    if sys.argv[2]=="measure":
        edge.measure(out,produce=cases,inspect=guards,intro=INTRO)
    else:
        edge.decide(out,forward=spread,inverse=flatten,goal=endpoint)
