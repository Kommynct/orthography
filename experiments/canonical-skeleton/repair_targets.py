"""Bounded endpoint covers for one joint program, independent of the observer.

A cover can identify where a change is necessary. It cannot establish that
a successful change is available. All edges incident on edits become unknown.
"""
from itertools import combinations


def minimum(members,edges,limit=2):
    """Return all smallest covers up to limit. No solution in range is [].

    A missing measurement is handled by the caller, never by a default
    score here. Singleton constraints are compulsory. Each branch of a
    binary constraint removes all edges it hits. Only a bounded depth is
    explored, even on larger joint states.
    """
    assert type(limit) is int and 0<=limit<=12
    pending = set()
    for x,y in edges:
        assert x!=y
        pending.add((min(x,y),max(x,y)))
    chosen = frozenset(members)
    best = limit
    solutions = set()
    visits = 0

    def branch(path,left):
        nonlocal best,visits
        visits += 1
        if len(path)>best:
            return
        if not left:
            if len(path)<best:
                best = len(path)
                solutions.clear()
            solutions.add(tuple(sorted(path)))
            return
        if len(path)==best:
            return
        for item in min(left):
            branch(path|{item},[e for e in left if item not in e])

    branch(chosen,[e for e in pending if chosen.isdisjoint(e)])
    assert visits<=(1<<(limit+1))-1
    return sorted(solutions),visits


def describe(group,bad,keys,shifted,nominal,crossed):
    """Use only known member verdicts and the given ledger prefix."""
    assert len(group)==len(set(group))
    pairs = list(combinations(sorted(group),2))
    local = sorted(set(group)&bad)
    copies = [e for e in pairs if keys[e[0]]==keys[e[1]]]
    collisions = []
    missing = []
    for e in pairs:
        if e in crossed:
            assert e in nominal and shifted.issuperset(e)
            values = crossed[e]
        else:
            missing.append(e)
            values = nominal.get(e,())
        if any(v>.74 for v in values):
            collisions.append(e)
    views = sorted(set(group)-shifted)
    optimistic,n = minimum(local,copies+collisions)
    certified,m = minimum(local+views,copies+collisions+missing)
    return dict(tags=tuple(group),local=local,copies=copies,collisions=collisions,
                views=views,missing=missing,units=sum(18 if p in nominal else 25 for p in missing),
                optimistic=optimistic,certified=certified,visits=[n,m])
