"""Redistribute curvature on a returning ancestor before committing to a pivot."""
from math import fsum

import numpy as np

from conflict_bending import spread_load,stress
from open_sweep import redistribute


def component(points):
    """Weighted least squares in the path frame at its own chord-length knots."""
    ds = np.linalg.norm(np.diff(points,axis=0),axis=1)
    t = np.r_[0.,np.cumsum(ds)]/ds.sum()
    t[-1] = 1.
    mass = .5*(np.r_[ds,0.]+np.r_[0.,ds])
    base = points[0]+np.outer(t,points[-1]-points[0])
    basis = 4.*t*(1.-t)
    shift = ((mass*basis)@(points-base))/(mass@(basis*basis))
    # Ensure strictly positive tangential speed, including at both ends.
    cap = .225*(points[-1,0]-points[0,0])
    shift[0] = np.clip(shift[0],-cap,cap)
    fitted = base+np.outer(basis,shift)
    residual = np.linalg.norm(points-fitted,axis=1)
    proof = dict(midpoint=shift,rms=np.sqrt(np.average(residual**2,weights=mass)),
                 peak=residual.max(),length=ds.sum())
    return fitted,proof


def relax(points,amount):
    """Vary transverse reach and damp the part poorly preserved by a smooth fit."""
    push = 2.*amount-1.
    scale = np.array([1.-.08*push,1.+.31*push])
    source = points*scale
    predicted,initial = component(source)
    rate = .78-.12*abs(push)
    result = source+rate*(predicted-source)
    result[[0,-1]] = source[[0,-1]]
    _,final = component(result)
    return result,dict(source=points,scale=scale,rate=rate,initial=initial,final=final)


def plan(signal,start,current,log,*,alternatives=None):
    n = len(start)
    w,samples = stress(current,log.table)
    total = fsum(w.ravel())
    history = spread_load(signal,w)
    results = []
    # Prior choices remain eligible even where the trial takes a different path.
    for i,k in enumerate(start):
        amount = .5*(1.+history[-1,i])
        peak = max(max(log.table.rows(current[i],j)) for j in current if j!=current[i])
        load = dict(peak=peak,pressure=fsum(w[i])/total if total else 1./n)
        if alternatives and i in alternatives:
            donor,operation = alternatives[i]
            candidate,change = operation(donor,amount)
            results.append((candidate,dict(mode=change["action"],change=change,amount=amount,
                           weights=w[i],samples=samples[i],history=history[:,i])))
            continue
        missing = len(log.local(k+n)["missing"])
        candidate,change = redistribute(log.items[k+n]["s"],signal[i],load,missing,
                                      adjust=lambda xy:relax(xy,amount))
        assert "relaxation" in change
        results.append((candidate,dict(mode="relaxed arc",change=change,amount=amount,
                       weights=w[i],samples=samples[i],history=history[:,i])))
    return results
