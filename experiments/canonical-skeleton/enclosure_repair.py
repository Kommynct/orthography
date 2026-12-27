"""D8. Close a path through two tangent continuations in one immutable edit."""
from pathlib import Path
import sys

import numpy as np

import fork_repair as edge
from enclosure_observations import guards
from feasibility_observations import q
from response_audit import check

INTRO = [
    "# D8. Close the left side of a fork", "",
    "[Protocol](../../../ENCLOSURE_REPAIR.md) · [Indexed rows](index.json) · "
    "[Winners](measurement.json) · [Decision](summary.json)", "",
    "Start and end include any rejection. Slot 0 gains a closed contour with its projecting "
    "stem intact. Slots 1 to 3 show the fixed three-way junction, open arc and unrooted cycle. "
    "Ink, generating axes, raw and minimized observations are separate. Each triplet is "
    "14, 18, 24 px. The placement panels use offsets 0 to 32. Blue source maps onto orange "
    "target. Pair panels show peak visible scores. Turnover panels hold one indexed row fixed.", ""]


def close(states):
    s,*fixed = states
    check(s.graph.edges==((0,1),(0,2),(0,3)), "open fork required")
    s,_ = s.insert([[9.75,8.8125],[8.,8.8125],[6.5625,10.25],[6.5625,12]],
                   [1.,1.],(1,None))
    s,_ = s.insert([[6.5625,12],[6.5625,13.75],[8.,15.1875],[9.75,15.1875]],
                   [1.,1.],(4,2))
    return (s,*fixed)


def reopen(states):
    s,*fixed = states
    check(s.graph.edges==((0,1),(0,2),(0,3),(1,4),(4,2)), "rooted cycle required")
    return (s.delete([3,4]),*fixed)


def endpoint():
    s,hub,arc,ring = q.joint_empty()
    for sign in (-1,1):
        controls = [[12.9375,12],[12.9375,12+sign*1.75],
                    [11.5,12+sign*3.1875],[9.75,12+sign*3.1875]]
        s,_ = s.insert(controls,[1.,1.],(0 if s.graph.edges else None,None))
    s,_ = s.insert(q.c.line([12.9375,12],[18.5625,12]),[1.,1.],(0,None))
    for end in ([12,18],[6.9375,9],[17.0625,9]):
        hub,_ = hub.insert(q.c.line([12,12],end),[1.125]*2,(0 if hub.graph.edges else None,None))
    arc,_ = arc.insert([[7.3125,14.8125],[7.3125,12],[9.375,9.75],[12,9.75]],[1.,1.])
    arc,_ = arc.insert([[12,9.75],[14.625,9.75],[16.6875,12],[16.6875,14.8125]],
                       [1.,1.],(1,None))
    knots = np.array([[12,7.5],[16.3125,12],[12,16.5],[7.6875,12]])
    tangent = np.array([[2.375,0],[0,2.5],[-2.375,0],[0,-2.5]])
    for k in range(4):
        h = (k+1)%4
        ring,_ = ring.insert([knots[k],knots[k]+tangent[k],knots[h]-tangent[h],knots[h]],
                             [1.09375]*2,(k or None,0 if h==0 else None))
    return close((s,hub,arc,ring))


def cases():
    goal = edge.payload(endpoint())
    start = reopen(edge.restore(goal))
    original = edge.payload(start)
    end = close(edge.restore(original))
    check(edge.payload(end)==goal and edge.payload(reopen(end))==original!=goal,"inverse")
    return dict(start=start,end=end)


if __name__=="__main__":
    check(__debug__ and len(sys.argv)==3 and sys.argv[2] in ("measure","decide"),"D8 mode")
    out = Path(sys.argv[1])
    if sys.argv[2]=="measure":
        edge.measure(out,produce=cases,inspect=guards,intro=INTRO)
    else:
        edge.decide(out,forward=close,inverse=reopen,goal=endpoint)
