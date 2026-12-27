"""Buy a batch only while it can affect a passing group or the matched winner.

The caller owns the immutable observations and a fully measured incumbent.
No access here to archived responses, pending measurements or the audit.
"""
from itertools import combinations


def links(group):
    return frozenset(combinations(sorted(group),2))


def useful(bound,incumbent):
    # First four objective coordinates are maximum and sum of local
    # defects, duplicate count and worst excess. Missing rows add zero.
    return not any(bound[0][:4]) or bound<incumbent


def certify(retained,scope,settled,required,lower,nominal,cross,priority):
    """Nominal rows are already paid. At most one 18-unit crossing per edge.

    retained is the matched subset for the optimum. scope may protect
    additional groups. Outside edges may be missing even at termination.
    Only re-evaluate groups incident on the newly observed edge.
    """
    if not retained or not set(retained)<=set(scope) or len(scope)!=len(set(scope)):
        raise ValueError("invalid decision domain")
    ready = set(settled)
    pending = set(required)
    if pending & ready or pending!=set().union(*(links(k) for k in retained))-ready:
        raise ValueError("invalid crossing block")
    remaining = {g:set(links(g))-ready for g in scope}
    if not any(not remaining[g] for g in retained):
        raise ValueError("no complete incumbent")
    incidence = {e:[g for g in scope if e in remaining[g]] for e in pending}
    levels = {e:nominal(e) for e in pending}
    canonical = {e:tuple(sorted(priority[k] for k in e)) for e in pending}
    if len(set(canonical.values()))!=len(pending):
        raise ValueError("ambiguous edge priority")
    bounds = {g:lower(g) for g in scope}
    log = []
    while True:
        best = min((g for g in retained if not remaining[g]),key=bounds.__getitem__)
        live = {g for g in scope if remaining[g] and useful(bounds[g],bounds[best])}
        demand = {e:sum(g in live for g in incidence[e]) for e in pending}
        active = [e for e,n in demand.items() if n]
        if not active:
            break
        edge = max(active,key=lambda e:(levels[e],demand[e],canonical[e]))
        log.append(dict(edge=edge,leader=best,reuse=demand[edge],peak=levels[edge]))
        cross(edge)
        pending.remove(edge)
        for group in incidence[edge]:
            remaining[group].remove(edge)
            after = lower(group)
            if after<bounds[group]:
                raise ValueError("nonmonotone measurement")
            bounds[group] = after
    return dict(steps=log,leader=best,skipped=sorted(pending),
                saved=18*len(pending),charged=18*len(log))
