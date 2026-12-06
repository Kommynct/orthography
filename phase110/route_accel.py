"""Certified shortcuts for continuous polyline route witnesses.

Piecewise-linear arc correspondence preserves vertex order. Coarse paths are
used only with a measured error enclosure, never as replacement geometry.
An exhausted exact decision returns None rather than a negative match.
"""
import numpy as np


def arclength(p):
    return np.r_[0.,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))]


def synchronous(p,q):
    a,b=arclength(p),arclength(q)
    a/=a[-1];b/=b[-1]
    t=np.unique(np.r_[a,b]);x=np.column_stack([np.interp(t,a,p[:,j]) for j in range(2)]);y=np.column_stack([np.interp(t,b,q[:,j]) for j in range(2)])
    return float(np.linalg.norm(x-y,axis=1).max())


def simplify(p,budget):
    """Bound Frechet error by the original arc-synchronous linear map."""
    s=arclength(p);keep={0,len(p)-1};stack=[(0,len(p)-1)];error=0.
    while stack:
        a,b=stack.pop()
        if b-a<=1:continue
        t=(s[a:b+1]-s[a])/(s[b]-s[a]);q=p[a]+t[:,None]*(p[b]-p[a]);d=np.linalg.norm(p[a:b+1]-q,axis=1);k=int(d.argmax());v=float(d[k])
        # A closed path can have coincident endpoints; do not collapse it to a
        # degenerate segment even when all of its ink is small.
        if v>budget or np.array_equal(p[a],p[b]):
            k=a+max(1,min(b-a-1,k));keep.add(k);stack.extend(((a,k),(k,b)))
        else:error=max(error,v)
    q=p[sorted(keep)]
    if np.any(np.linalg.norm(np.diff(q,axis=0),axis=1)<=0):raise ValueError('degenerate simplified route')
    return q,error


def decide(p,q,eps,exact,max_cells=20000):
    """Return True, False, or None; count actual free-space cells."""
    if eps<0:raise ValueError('negative tolerance')
    slack=1e-11*max(1.,float(np.abs(p).max()),float(np.abs(q).max()),eps)
    if max(np.linalg.norm(p[0]-q[0]),np.linalg.norm(p[-1]-q[-1]))>eps+slack:return False,0,'endpoint'
    if synchronous(p,q)<=eps-slack:return True,0,'synchronous'
    a,ea=simplify(p,eps/16);b,eb=simplify(q,eps/16);err=ea+eb+slack
    count=(len(a)-1)*(len(b)-1);used=0
    if count<=max_cells:
        if eps>=err:
            used+=count
            if exact(a,b,eps-err):return True,used,'coarse-inner'
        if used+count<=max_cells:
            used+=count
            if not exact(a,b,eps+err):return False,used,'coarse-outer'
    count=(len(p)-1)*(len(q)-1)
    if used+count<=max_cells:return bool(exact(p,q,eps)),used+count,'exact'
    return None,used,'bounded-unknown'
