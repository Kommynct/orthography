"""D7. Audit the intended connections in the export and both optical skeletons."""
from fractions import Fraction
from itertools import combinations

import numpy as np

import branch_observations as branch
import feasibility_observations as base
from feasibility_observations import a, b, q, t
from response_audit import check
from rival_support import linkage

# Two interior sites in the new limbs. The old tip is their common origin.
NEW = ((16.0125, 9.1875), (16.0125, 14.8125))


def dependence(points):
    """Unordered normalized barycentric coefficients of a three-ray hub.

    The common determinant multiplier of any invertible linear map cancels.
    Distinct coefficients rule out equality even after a tip permutation.
    """
    center, *tips = [[Fraction(x), Fraction(y)] for x,y in points]
    rays = [(x-center[0], y-center[1]) for x,y in tips]
    check(len(rays)==3, "three terminal rays")
    w = [x*v-y*u for (x,y),(u,v) in combinations(rays,2)]
    check(all(w) and (w[0]>0)==(w[2]>0)!=(w[1]>0), "hub outside triangle")
    mass = sum(map(abs,w))
    return sorted(abs(z)/mass for z in w)


def facts(state, i):
    if i in (2,3):
        return branch.facts(state,i)
    g = state.graph
    inc = b.incidence(g)
    check(not g.handles.any() and inc["components"]==1 and inc["cycles"]==0, "tree")
    for p,_ in a.curves(g):
        check(np.array_equal(3*p[1:3],[2*p[0]+p[3],p[0]+2*p[3]]), "straight cubic")
    if inc["terminals"]==3:
        check(g.edges==((0,1),(0,2),(0,3)), "hub incidence")
        key = [3,*map(str,dependence(g.nodes[:,:2]))]
    else:
        check(i==0 and g.edges==((0,1),(0,2),(0,3),(3,4),(3,5)), "double fork")
        x,y = g.nodes[:,:2].T
        check(x[1]==x[2]<x[0]<x[3]<x[4]==x[5] and y[0]==y[3]
              and y[1]==y[4]<y[0]<y[2]==y[5], "ordered disjoint limbs")
        key = [4,"two degree-three sites"]
    return dict(key=key,incidence=inc)


def observe(z, i):
    if i in (2,3):
        return branch.observe(z,i)
    g = z["s"].graph
    double = len(g.edges)==5
    sites = g.nodes[[0,3] if double else [0],:2]
    expected = (4 if double else 3,list(sites))
    probes = {"hub":(sites[0],True)}
    if i==0:
        probes.update(bridge=((12.,12.),True),upper=(NEW[0],double),lower=(NEW[1],double))
    if not double:
        rays = g.nodes[1:,:2]-sites[0]
        rays /= np.linalg.norm(rays,axis=1)[:,None]
    rows = b.trace(z,"topology",expected,phases=t.PHASES)
    check(len(rows)==99, "trace count")
    for row in rows:
        row["probes"] = {}
    for label,(xy,want) in probes.items():
        trace = b.trace(z,xy,expected,phases=t.PHASES)
        for row,other in zip(rows,trace,strict=True):
            row["probes"][label] = dict(point=xy,expected=want,values=other["values"])
    kept = np.zeros((33,3,2),bool)
    for h,row in enumerate(rows):
        p,k = divmod(h,3)
        offset = t.PHASES[p]
        desc = z["phases"][p]
        check(row["size"]==q.sr.SIZES[k] and row["offset"]==offset, "view identity")
        frame = a.vc.inverse_frame(desc["ink"],row["size"])
        for mask,e in zip(desc["stages"][k],row["extraction"],strict=True):
            if double:
                e["link"] = dict(linked=linkage(mask,frame,sites+offset))
            else:
                e["link"] = t.c3.terminal_view(mask,frame,sites[0]+offset,rays)
        kept[p,k] = branch.diagnose(row,(1,0))
    return rows,kept


def guards(group):
    return base.guards(group,describe_axis=facts,observe=observe)
