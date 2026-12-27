"""Choose across all prior edits and one set of path reallocations.

One immutable edge ledger spans both decisions. Missing scores are lower
bounds only. A submission must own all six complete edges.
"""
from itertools import combinations, product
from math import fsum

import numpy as np

from joint_competition import initialize, objective, preference, transition
from open_sweep import redistribute as allocate


def domain(n):
    return list(product(*(range(i,4*n,4) for i in range(4))))


def links(group):
    return set(combinations(sorted(group),2))


def demands(panel):
    """Soft load even on clear edges. All measured crossings contribute."""
    peaks = [max(row) for row in panel]
    stress = [fsum(float(x)**12 for x in row) for row in panel]
    total = 2*fsum(stress)
    pairs = list(combinations(range(4),2))
    return [dict(peak=max(v for p,v in zip(pairs,peaks) if i in p),
            pressure=fsum(v for p,v in zip(pairs,stress) if i in p)/total if total else .25)
            for i in range(4)]


class Ledger:
    def __init__(self,log,priority):
        self.log = log
        self.priority = priority
        self.order = sorted(range(4),key=priority.__getitem__)
        self.known = {}
        self.full = set()
        self.shifted = set()
        for u,v in log.table.forward:
            edge = tuple(sorted((u[0],v[0])))
            if edge not in self.known:
                self.known[edge] = log.table.rows(*edge)

    def lower(self,tags):
        # Zero adds no mass or excess. It is not an observation.
        values = np.concatenate([self.known.get(p,[0.]) for p in sorted(links(tags))])
        return objective(self.log,tags,values),preference(tags,self.priority)

    def support(self,groups,count):
        """Reconsider the whole table after each batch of local observations."""
        records = []
        while count:
            choices = (k for k in groups if set(k)-self.shifted)
            best = min(choices,key=self.lower)
            extra = [best[i] for i in self.order if best[i] not in self.shifted][:count]
            records.append(dict(target=best,lower=self.lower(best)[0],shifted=extra))
            self.log.extend(extra,1,"recheck "+str(len(records)))
            self.shifted.update(extra)
            for k in extra:
                self.log.local(k)
            count -= len(extra)
        return records

    def complete(self,edge):
        assert set(edge)<=self.shifted and edge not in self.full
        self.known[edge] = self.log.table.rows(*edge,2)
        self.full.add(edge)

    def choose(self,groups,stop,*,finish=False):
        """Secure the first group. Then reconsider purchases after every edge."""
        log = self.log
        eligible = [k for k in groups if set(k)<=self.shifted]
        def risk(p):
            return (p not in self.known,max(self.known.get(p,[0.])),
                    sorted(self.priority[k%4] for k in p))
        requests = []
        first = None if self.full else min(eligible,key=self.lower)
        while True:
            remain = stop-log.table.units
            if remain<18:
                break
            def missing(k):
                edges = links(k)-self.full
                return edges if remain>=25 else edges.intersection(self.known)
            open_groups = [k for k in eligible if missing(k)]
            if not open_groups:
                break
            estimates = {k:self.lower(k) for k in open_groups}
            default = min(open_groups,key=estimates.get)
            target = first if first and links(first)-self.full else default
            due = []
            if finish:
                # A measured local veto or an already failing edge always
                # disqualifies a rush to completion. Never impute an outcome.
                for k,(key,tie) in estimates.items():
                    pending = links(k)-self.full
                    if (not any(key[:4]) and pending<=self.known.keys()
                            and 18*len(pending)<=remain):
                        due.append((len(pending),key,tie,k))
                if due:
                    target = min(due)[-1]
            edge = max(missing(target),key=risk)
            cost = 18 if edge in self.known else 25
            assert cost<=remain
            before = log.table.units
            requests.append(dict(target=target,edge=edge,lower=self.lower(target)[0],cost=cost))
            if finish:
                requests[-1].update(default=default,alternative=max(missing(default),key=risk),
                                    finish_cost=18*min(due)[0] if due else None)
            self.complete(edge)
            assert log.table.units-before==cost
        tested = sorted((k for k in eligible if links(k)<=self.full),key=self.lower)
        assert tested and (not first or first in tested)
        return tested[0],dict(tested=tested,requests=requests,known=sorted(self.full),
                              key=self.lower(tested[0])[0],units=log.table.units)


def optimize(coeff,start,log,*,planner=None,completion=None,reallocate=None,block=None):
    anchor,priority,_ = initialize(coeff,start,log,3,prune=True,planner=planner)
    n = log.table.units
    assert n<=672 and log.budget==16
    book = Ledger(log,priority)
    old = domain(4)
    masks = book.support(old,11)
    assert set(anchor)<=book.shifted
    # Reserve all 18 new edges in the 2 x 2 x 2 x 2 table. The first
    # eligible old group costs at most six completely unknown edges.
    stop = n+max(150,(log.table.limit-450-n)//2)
    pivot,control = book.choose(old,stop)
    assert log.table.units<=stop<=log.table.limit-450 and log.budget==27
    log.trace.append(dict(start=anchor,selected=pivot,batches=masks,stop=stop,
                     **control,**transition(log,anchor,pivot)))

    panel = log.score(pivot).reshape(6,25)
    loads = demands(panel)
    normalized = coeff/np.max(abs(coeff),axis=0)
    # All interventions are computed before seeing any new outcome.
    if reallocate is None:
        edits = [allocate(log.items[k]["s"],normalized[i],loads[i],
                          len(log.local(k)["missing"])) for i,k in enumerate(pivot)]
    else:
        edits = reallocate(log,pivot,panel,normalized,loads)
    states,details = zip(*edits,strict=True)
    added = log.project(states,"redistribute")
    assert added==(16,17,18,19)
    log.extend(added,1,"redistribute check")
    book.shifted.update(added)
    for k in added:
        log.local(k)
    matched = list(product(*zip(pivot,added,strict=True)))
    # With a clean pivot, any local defect loses on the first key, whatever
    # subsequent measurements would show. Leave those crossings explicitly open.
    clean = not any(book.lower(pivot)[0][:3])
    blocked = {k for k in added if clean and any(log.local(k)["score"])}
    retained = [k for k in matched if blocked.isdisjoint(k)]
    required = set.union(*(links(k) for k in retained))
    assert len(retained)==2**(4-len(blocked)) and required&book.full==links(pivot)
    scope = domain(5)
    remaining = [k for k in scope if blocked.isdisjoint(k)]
    if block is not None:
        paired,paid,chosen,final = block(book,retained,scope,required,remaining,completion)
    else:
        for edge in sorted(required-book.full):
            book.complete(edge)
        paid = log.table.units-control["units"]
        assert paid==25*(len(required)-6)<=450
        paired = min(retained,key=book.lower)
        if completion is None:
            chosen,final = book.choose(remaining,log.table.limit,finish=True)
        else:
            chosen,final = completion(book,remaining,log.table.limit)
    assert log.budget==35 and log.table.units<=1295
    log.trace.append(dict(start=pivot,trial=added,edits=details,loads=loads,
                     matched=paired,blocked=sorted(blocked),paid=paid,selected=chosen,**final,**transition(log,pivot,chosen)))
    return [log.items[k]["s"] for k in chosen],dict(final=chosen,measured=log.score(chosen))
