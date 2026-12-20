"""Joint proposals from measured conflicts. No acceptance or stored targets."""
from itertools import combinations

import numpy as np

import autonomous_free_geometry as q
from joint_response import LIMIT, finite, require


def continuation(state):
    """Continue both terminal tangents across an open path, matching its depth."""
    g = state.graph
    if not q.a.connected(g):
        return None
    degree = np.bincount(np.asarray(g.edges).ravel(),minlength=len(g.nodes))
    if np.count_nonzero(degree==1)!=2 or degree.max()>2:
        return None
    path, = q.cc.structural_paths(g)
    start,end = path.ends
    a,b = g.nodes[[start,end],:2]
    chord = b-a
    gap = np.linalg.norm(chord)
    if gap<=1e-10:
        return None
    normal = np.array([-chord[1],chord[0]])/gap
    extrema = []
    for curve in path.controls:
        y = (curve-a)@normal
        u,v,w = np.diff(y)
        roots = np.roots([u-2*v+w,2*(v-u),u])
        for z in (0.,1.,*(float(r.real) for r in roots if np.isreal(r) and 0<r.real<1)):
            extrema.append(float(np.array([(1-z)**3,3*z*(1-z)**2,3*z*z*(1-z),z**3])@y))
    depth = max(extrema,key=abs)
    if abs(depth)<=1e-10 or (min(extrema)<-1e-10 and max(extrema)>1e-10):
        return None
    outward = np.stack([b-path.controls[-1][-2],a-path.controls[0][1]])
    slopes = outward@normal
    if np.any(slopes*np.sign(depth)>=-1e-10):
        return None
    # At the midpoint each inner control has Bernstein weight 3/8.
    handles = np.stack([b,a]) - outward*(4*depth/(3*slopes))[:,None]
    controls = np.vstack([b,handles,a])
    if not np.isfinite(controls).all():
        return None
    changed,_ = state.insert(controls,g.nodes[[end,start],2],(end,start))
    return changed,dict(gap=float(gap),depth=float(abs(depth)),relative=float(abs(depth)/gap),
                        ends=[int(end),int(start)],controls=controls.tolist())


def propose(states, measured, phase_count):
    """Orient each collision using the whole joint table before changing any slot."""
    n = len(states)
    pairs = list(combinations(range(n),2))
    require(n>=2 and phase_count>=1,"empty proposal domain")
    table = finite(measured,(len(pairs),1+6*phase_count**2))
    failed = table>LIMIT
    incident = [set() for _ in states]
    for (i,k),bad in zip(pairs,failed,strict=True):
        if bad.any():
            incident[i].add(k)
            incident[k].add(i)
    options = [continuation(s) if rivals else None for s,rivals in zip(states,incident,strict=True)]
    def priority(i):
        return (-1,0.) if options[i] is None else (len(incident[i]),options[i][1]["relative"])
    def precedes(i,k):
        a,b = priority(i),priority(k)
        return a[0]>b[0] or (a[0]==b[0] and a[1]>b[1]+1e-10)
    chosen = [i for i,x in enumerate(options) if x is not None and
              all(precedes(i,k) for k in incident[i])]
    trial = tuple(options[i][0] if i in chosen else s for i,s in enumerate(states))
    return trial,dict(changed=chosen,conflicts=[sorted(x) for x in incident],
        pairs=pairs,failures=failed.sum(axis=1).tolist(),peaks=table.max(axis=1).tolist(),
        geometry=[o[1] if o is not None else None for o in options])
