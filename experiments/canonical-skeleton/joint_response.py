"""Phase246. Matched minimax response and exact transaction decisions."""
import numpy as np

import whole_path_restoration as w

LIMIT = w.q.sr.LIMIT
EPS = 1e-6
PAIRS = w.q.PAIRS
ARMS = ("joint", "pair", "independent")


def require(ok, message):
    if not ok:
        raise ValueError(message)


def finite(x, shape):
    x = np.asarray(x, dtype=float)
    require(x.shape == shape and np.isfinite(x).all(), "invalid numerical coverage")
    return x


def response(table, width):
    expected = {(i, j, u, v) for i, j in PAIRS for u in range(9) for v in range(9)}
    require(set(table) == expected, "incomplete probe table")
    rows = len(PAIRS) * width
    p = np.empty(rows)
    J = np.zeros((rows, 16))
    interaction = []
    for k, (i, j) in enumerate(PAIRS):
        block = slice(k * width, (k + 1) * width)
        samples = finite([[table[i, j, u, v] for v in range(9)] for u in range(9)],
                         (9, 9, width))
        p[block] = samples[0, 0]
        for h in range(4):
            u = 2 * h + 1
            J[block, 4*i+h] = (samples[u, 0] - samples[u+1, 0]) / 2
            J[block, 4*j+h] = (samples[0, u] - samples[0, u+1]) / 2
        mixed = samples[1:, 1:] - samples[1:, :1] - samples[:1, 1:] + samples[0, 0]
        interaction.append(dict(pair=[i, j], maximum=float(abs(mixed).max()),
                                rms=float(np.sqrt(np.mean(mixed**2)))))
    return p, J, interaction


def directions(p, J):
    n = len(p)
    require(n > 0 and n % len(PAIRS) == 0, "incomplete pair blocks")
    p = finite(p, (n,))
    J = finite(J, (n, 16))
    endpoints = np.repeat(np.array(PAIRS), n // len(PAIRS), axis=0)
    trace = {}

    def solve(name, blocks, use):
        primary = p[use] - LIMIT
        matrix = J[use]
        keep = primary <= 0
        active = np.isin(np.arange(16)//4, blocks) & np.any(matrix != 0, axis=0)
        bounds = [(-1., 1.) if a else (0., 0.) for a in active]
        d, log = w.a.linear_step(primary, primary[keep], matrix, matrix[keep],
                                 np.zeros(keep.sum()), bounds, full=True)
        trace[name] = log
        require(d is not None, "minimax LP failed " + name)
        d = finite(d, (16,))
        require(abs(d).max() <= 1+1e-8 and np.all(d[~active] == 0), "box violation")
        require(np.all(primary[keep] + matrix[keep] @ d <= 1e-8), "LP guard failure")
        return d

    all_rows = np.ones(n, bool)
    joint = solve("joint", range(4), all_rows)
    pair = solve("pair", endpoints[p.argmax()], all_rows)
    independent = sum(solve(f"block-{i}", [i], (endpoints == i).any(axis=1))
                      for i in range(4))
    return dict(joint=joint, pair=pair, independent=independent), trace


def statistics(p):
    excess = np.maximum(p - LIMIT, 0.)
    return dict(rows=p.size, flags=int((excess > 0).sum()), maximum=float(p.max()),
                worst_excess=float(excess.max()), total_excess=float(excess.sum()))


def parity(x, y):
    x = finite(x, (len(x),))
    y = finite(y, x.shape)
    err = float(abs(x-y).max())
    flips = np.flatnonzero((x > LIMIT)!=(y > LIMIT))
    if err>EPS or flips.size:
        k = int(flips[0]) if flips.size else int(abs(x-y).argmax())
        raise ValueError(f"score or flag mismatch at {k}, {x[k]:.17g} vs {y[k]:.17g}, "
                         f"max error {err:.9g}, {flips.size} flips")
    return err


def change(x, y):
    x = finite(x, (len(x),))
    y = finite(y, x.shape)
    new = np.flatnonzero((x <= LIMIT) & (y > LIMIT))
    resolved = np.flatnonzero((x > LIMIT) & (y <= LIMIT))
    gain = max(float(x.max())-LIMIT, 0.) - max(float(y.max())-LIMIT, 0.)
    return dict(gain=gain, new_failures=new.tolist(), resolved=resolved.tolist(),
                protected_gain=bool(gain > EPS and not new.size))


def restoration(x, y, rx, ry, parts, *, base_ok, trial_ok, retained):
    """Check complete disjoint row families. A clean family can only be preserved."""
    require(all(isinstance(z,(bool,np.bool_)) for z in (base_ok,trial_ok,retained)),
            "missing guard result")
    require(bool(parts) and len(x)>0,"missing obligations")
    rows = np.zeros(len(x),int)
    for m in parts.values():
        require(m.shape==rows.shape and m.dtype==bool and m.any(),"family coverage")
        rows += m
    require(np.all(rows==1),"missing or repeated row")
    x,y,rx,ry = (finite(v,rows.shape) for v in (x,y,rx,ry))
    error = [parity(x,rx),parity(y,ry)]
    a,b = change(x,y),change(rx,ry)
    evidence = {}
    for key,ix in parts.items():
        p,q = change(x[ix],y[ix]),change(rx[ix],ry[ix])
        evidence[key] = dict(start=int((x[ix]>LIMIT).sum()),end=int((y[ix]>LIMIT).sum()),
            new=len(p["new_failures"]),gain=p["gain"],reference_gain=q["gain"],
            opportunity=bool(np.any(x[ix]>LIMIT)),
            improved=p["protected_gain"] and q["protected_gain"])
    preserved = not a["new_failures"] and all(
        v["gain"]>=0 and v["reference_gain"]>=0 for v in evidence.values())
    eligible = bool(trial_ok and retained)
    feasible = eligible and not np.any(y>LIMIT)
    progress = bool(base_ok and eligible and preserved and a["protected_gain"] and b["protected_gain"])
    return dict(error=error,parts=evidence,gain=a["gain"],reference_gain=b["gain"],
                new=a["new_failures"],repaired=a["resolved"],preserved=preserved,
                feasible=bool(feasible),progress=progress,replace=bool(progress and feasible))


def transaction(base, trial, predicted, moved, base_ok, trial_ok):
    """Frozen Phase246 replication test. Use restoration for new verified repairs."""
    train, extra = [change(x, y) for x, y in zip(base, trial, strict=True)]
    estimate = change(base[0], predicted)["gain"]
    passes = (base_ok and trial_ok and train["protected_gain"] and extra["protected_gain"])
    return dict(construction=train, additional=extra, predicted_gain=estimate,
                measured_over_predicted=train["gain"]/estimate if abs(estimate) > EPS else None,
                blocks_changed=moved, baseline_guards=base_ok, trial_guards=trial_ok,
                accepted=bool(passes), restored_state="trial" if passes else "baseline",
                credited_gain=train["gain"] if passes else 0.)


def advance(rows):
    require(set(rows) == set(ARMS), "missing comparison arm")
    z = rows["joint"]
    other = max(rows[k]["credited_gain"] for k in ("pair", "independent"))
    return bool(z["accepted"] and len(z["blocks_changed"]) >= 3
                and z["predicted_gain"] > 0 and z["credited_gain"] > other + EPS)
