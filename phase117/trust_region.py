"""Bounded constraint exchange for one commensurate primary residual family.

Guard ceilings are supplied by the scientific caller. Numerical LP tolerances
are not empirical acceptance tolerances. No shape or observer model is defined.
"""
from dataclasses import dataclass
import numpy as np
from scipy.optimize import linprog


@dataclass(frozen=True)
class Snapshot:
    primary: dict
    guards: dict


@dataclass(frozen=True)
class Linearization:
    value: Snapshot
    primary_jac: dict
    guard_jac: dict


@dataclass(frozen=True)
class Step:
    x: np.ndarray
    radius: float
    accepted: bool
    reason: str
    trace: dict


def arrays(s, pkeys, gkeys):
    if set(s.primary) != set(pkeys) or set(s.guards) != set(gkeys):
        raise ValueError('incomplete or changed residual identities')
    p = np.array([s.primary[k] for k in pkeys], dtype=float)
    g = np.array([s.guards[k] for k in gkeys], dtype=float)
    if p.shape != (len(pkeys),) or g.shape != (len(gkeys),) or not np.isfinite(p).all() or not np.isfinite(g).all():
        raise ValueError('nonfinite or malformed residual')
    return p, g


def jacobian(d, keys, n):
    if set(d) != set(keys):
        raise ValueError('incomplete derivative identities')
    a = np.array([d[k] for k in keys], dtype=float).reshape((len(keys), n))
    if not np.isfinite(a).all():
        raise ValueError('nonfinite derivative')
    return a


def linear_step(p, g, J, K, ceilings, bounds, max_rounds=24, full=False):
    """Minimize t subject to all linearized rows and a box trust region."""
    n = J.shape[1]
    # Normalize only within the commensurate primary family, for LP numerics.
    scale = max(float(np.max(np.abs(p))), float(np.max(np.abs(J))), np.finfo(float).tiny)
    p, J = p / scale, J / scale
    # Guard scaling changes no inequality and prevents unrelated units from
    # setting numerical feasibility tolerances for one another.
    gs = np.maximum(np.maximum(np.abs(g), np.abs(ceilings)), np.max(np.abs(K), axis=1, initial=0.))
    gs = np.maximum(gs, np.finfo(float).tiny)
    g, K, b = g / gs, K / gs[:, None], ceilings / gs
    tol = 1e-8
    active = set(range(len(p))) if full else set(np.flatnonzero(p >= p.max() - tol))
    guards = set(range(len(g))) if full else set(np.flatnonzero(g >= b - tol))
    c = np.r_[np.zeros(n), 1.]
    history = []
    for _ in range(max_rounds):
        a, q = sorted(active), sorted(guards)
        A = np.concatenate((np.column_stack((J[a], -np.ones(len(a)))), np.column_stack((K[q], np.zeros(len(q))))), axis=0)
        B = np.r_[-p[a], b[q] - g[q]]
        res = linprog(c, A_ub=A, b_ub=B, bounds=[*bounds, (None, None)], method='highs', options={'primal_feasibility_tolerance': 1e-9, 'dual_feasibility_tolerance': 1e-9})
        row = {'active_primary':len(a), 'active_guards':len(q), 'status':int(res.status)}
        history.append(row)
        if not res.success or res.x is None or not np.isfinite(res.x).all():
            return None, history
        d, t = res.x[:-1], float(res.x[-1])
        pv, gv = p + J @ d - t, g + K @ d - b
        ap = set(np.flatnonzero(pv > tol)) - active
        ag = set(np.flatnonzero(gv > tol)) - guards
        row.update(added_primary=len(ap), added_guards=len(ag), max_primary_violation=float(pv.max()), max_guard_violation=float(gv.max()) if len(gv) else None, epigraph=float(t*scale))
        if not ap and not ag:
            if pv.max() > tol or (len(gv) and gv.max() > tol):
                return None, history
            if any(d[i] < lo-tol or d[i] > hi+tol for i,(lo,hi) in enumerate(bounds)):
                return None, history
            return d, history
        active.update(ap); guards.update(ag)
    return None, history


def step(x, radius, lower, upper, parameter_scale, linearize, evaluate, ceilings, *, max_rounds=24, full=False):
    """A transaction: exact evaluation of every named primary and guard row."""
    x = np.asarray(x, dtype=float).copy()
    lower, upper, s = (np.asarray(a, dtype=float) for a in (lower, upper, parameter_scale))
    if x.ndim != 1 or not len(x) or any(a.shape != x.shape for a in (lower,upper,s)) or not np.isfinite(np.r_[x,lower,upper,s,radius]).all() or np.any(s <= 0) or radius <= 0 or np.any(lower > x) or np.any(upper < x):
        raise ValueError('invalid parameter bounds')
    base = evaluate(x.copy()); pk = sorted(base.primary); gk = sorted(ceilings)
    if not pk:
        raise ValueError('empty primary family')
    p,g = arrays(base,pk,gk)
    b = np.array([ceilings[k] for k in gk], dtype=float)
    if not np.isfinite(b).all():
        raise ValueError('nonfinite guard ceilings')
    trace = {'base_worst':float(p.max()), 'primary_rows':len(pk), 'guard_rows':len(gk)}
    if np.any(g > b):
        return Step(x, radius, False, 'base_infeasible', trace)
    lin = linearize(x.copy()); lp,lg = arrays(lin.value,pk,gk)
    if not np.array_equal(lp,p) or not np.array_equal(lg,g):
        raise ValueError('base linearization and exact evaluation disagree')
    J,K = jacobian(lin.primary_jac,pk,len(x)), jacobian(lin.guard_jac,gk,len(x))
    bounds = list(zip(np.maximum(lower-x,-radius*s), np.minimum(upper-x,radius*s)))
    d, history = linear_step(p,g,J,K,b,bounds,max_rounds,full)
    trace['lp'] = history
    if d is None:
        return Step(x,radius*.5,False,'linear_subproblem_unresolved',trace)
    predicted = float(p.max() - (p+J@d).max())
    trace['predicted_gain'] = predicted
    if predicted <= 0:
        return Step(x,radius*.5,False,'no_predicted_improvement',trace)
    trial = x+d
    if np.any(trial < lower) or np.any(trial > upper):
        return Step(x,radius*.5,False,'parameter_bounds',trace)
    try:
        tp,tg = arrays(evaluate(trial.copy()),pk,gk)
    except ValueError as e:
        trace['invalid_trial'] = str(e)
        return Step(x,radius*.5,False,'invalid_exact_trial',trace)
    actual = float(p.max()-tp.max()); ratio=actual/predicted
    trace.update(actual_gain=actual,ratio=ratio,trial_worst=float(tp.max()),violated_guards=[k for k,v,c in zip(gk,tg,b) if v>c])
    if trace['violated_guards']:
        return Step(x,radius*.5,False,'exact_guard_violation',trace)
    if actual <= 0 or ratio < .1:
        return Step(x,radius*.5,False,'insufficient_exact_gain',trace)
    hit = np.max(np.abs(d)/s) >= radius*(1-1e-8)
    new_radius = radius*.5 if ratio < .25 else radius*2 if ratio > .75 and hit else radius
    return Step(trial,new_radius,True,'accepted',trace)
