"""D9. Replace a stem tip by the near pole of a second counter."""
from pathlib import Path
import sys

import numpy as np

from counter_observations import guards
from feasibility_observations import q
import fork_repair as edge
from response_audit import check


INTRO = [
    "# D9. Attach a second counter at the free tip", "",
    "[Protocol](../../../OPPOSED_COUNTERS.md) · [Rows](index.json) · "
    "[Winners](measurement.json) · [Decision](summary.json)", "",
    "Start then end, including rejections. Slot 0 changes from one to two closed paths. "
    "Slots 1 to 3 are the projecting loop, tapered segment and plain loop. "
    "The charts separate vector ink, generating axes, raw and minimized triplets "
    "(14, 18, 24 px). Panels use placements 0 through 32. Blue maps onto orange. "
    "Peak panels maximize the visible score. Turnover panels keep the indexed row.", ""]


def loop(s,center,rx,ry,hx,hy,radius,root=None):
    # The sign of rx and hx selects which pole starts the cycle.
    sites = np.array([[rx,0],[0,-ry],[-rx,0],[0,ry]])+center
    tangent = np.array([[0,-hy],[-hx,0],[0,hy],[hx,0]])
    current = root
    for i in range(4):
        k = (i+1)%4
        s,(a,current) = s.insert([sites[i],sites[i]+tangent[i],sites[k]-tangent[k],sites[k]],
                                  [radius]*2,(current,root if k==0 else None))
        if i==0:
            root = a
    return s


def attach(states):
    s,*fixed = states
    check(s.graph.edges==((0,1),(1,2),(2,3),(3,0),(0,4)),"one unoccupied tip")
    return (loop(s,[16.3125,12],-2.25,3.1875,-1.25,1.75,.90625,4),*fixed)


def detach(states):
    s,*fixed = states
    check(len(s.graph.edges)==9 and s.graph.edges[5:]==((4,5),(5,6),(6,7),(7,4)),"second cycle")
    return (s.delete(range(5,9)),*fixed)


def endpoint():
    s,stem,taper,plain = q.joint_empty()
    s = loop(s,[8.4375,12],2.25,3.1875,1.25,1.75,.90625)
    s,_ = s.insert(q.c.line([10.6875,12],[14.0625,12]),[.90625]*2,(0,None))
    stem = loop(stem,[9.375,12],3.,3.375,1.625,1.875,1.0625)
    stem,_ = stem.insert(q.c.line([12.375,12],[18.5625,12]),[1.0625]*2,(0,None))
    taper,_ = taper.insert(q.c.line([6.75,12],[17.25,12]),[1.25,.9375])
    plain = loop(plain,[12,12],4.6875,4.125,2.5625,2.25,1.03125)
    return attach((s,stem,taper,plain))


def cases():
    goal = edge.payload(endpoint())
    start = detach(edge.restore(goal))
    original = edge.payload(start)
    end = attach(edge.restore(original))
    check(edge.payload(end)==goal and edge.payload(detach(end))==original!=goal,"inverse")
    return dict(start=start,end=end)


if __name__=="__main__":
    check(__debug__ and len(sys.argv)==3 and sys.argv[2] in ("measure","decide"),"D9 mode")
    out = Path(sys.argv[1])
    if sys.argv[2]=="measure":
        edge.measure(out,produce=cases,inspect=guards,intro=INTRO)
    else:
        edge.decide(out,forward=attach,inverse=detach,goal=endpoint)
