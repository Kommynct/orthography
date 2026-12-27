"""Bounded simultaneous restoration on the worst observed physical relationship."""
from itertools import combinations,product
from math import fsum

import numpy as np

from joint_competition import extend_order,initialize,objective,q,rank,transition
from terminal_reach import restore


def active(log,anchor,priority):
    # Include every passing comparison and all observed displacement combinations.
    local = [sum(log.local(k)["score"]) for k in anchor]
    pairs = {p:log.table.rows(anchor[p[0]],anchor[p[1]],2) for p in q.PAIRS}
    loads = [fsum(v-.74 for p,z in pairs.items() if i in p for v in z if v>.74)
             for i in range(len(anchor))]
    def merit(p):
        i,j = p
        return local[i]+local[j],pairs[p].max(),loads[i]+loads[j],sorted([priority[i],priority[j]])
    sites = sorted(max(q.PAIRS,key=merit),key=priority.__getitem__)
    total = fsum(loads)
    return sites,[x/total if total else 0. for x in loads]


def preference(tags,priority):
    def step(k):
        return k//4 if k<16 else 4+(k-16)//2
    return sorted((priority[i],step(k)) for i,k in enumerate(tags))


def refine(tags,slot):
    """Bisect the best interval from observed joint responses, conditional on this site."""
    steps = list(dict.fromkeys((t[slot]-16)//2-1 for t in tags if t[slot]>=16))
    assert sorted(steps)==[-1,0,1]
    return .5*(steps[0] or steps[1])


def links(tags):
    return {tuple(sorted(p)) for p in combinations(tags,2)}


def partial(log,tags,known):
    # All entries of a score vector are nonnegative. The partial key is a
    # lexicographic lower bound until every missing edge has been measured.
    parts = [log.table.rows(a,b,2 if (a,b) in known else 1) for a,b in sorted(links(tags))]
    return objective(log,tags,np.concatenate(parts))


def order_pair(edge,log,priority):
    def code(k):
        return priority[log.items[k]["record"]["identity"]]
    return log.table.rows(*edge).max(),sorted(map(code,edge))


def screen(log,anchor,groups,priority,purchases=None,completed=()):
    known = links(anchor)|set(completed)
    trial = []
    domain = [tags for tags in groups if all(len(log.items[k]["phases"])==2 for k in tags)]
    def bound(tags):
        return partial(log,tags,known),preference(tags,priority)
    # Complete at least one challenger. Thereafter re-rank partial lower bounds
    # after every additional crossing, including edges shared by many proposals.
    # Reserve completion of the first challenger even at a tight cap.
    target = min((x for x in domain if links(x)-known and
                  (purchases is None or len(links(x)-known)<=purchases)),key=bound)
    while (log.table.units+18<=log.table.limit and
           (purchases is None or len(trial)<purchases)):
        assert target is not None and links(target)-known
        edge = max(links(target)-known,key=lambda p:order_pair(p,log,priority))
        trial.append(dict(target=target,edge=edge,lower=bound(target)[0]))
        log.table.rows(*edge,2)
        known.add(edge)
        if links(trial[0]["target"])<=known:
            target = min((x for x in domain if not links(x)<=known),key=bound,default=None)
            if target is None:
                break
    tested = sorted((x for x in domain if links(x)<=known),key=bound)
    assert anchor in tested and len(tested)>=2
    return tested,trial,known


def compare_edits(state,wave,coeff,loss,pressure):
    from network_growth import grow
    if wave<2:
        return restore(state,2*wave-1,coeff,loss,pressure)
    return grow(state,wave==3,coeff,loss,pressure)


def optimize(coeff,start,log,compare=False):
    anchor,priority,initial = initialize(coeff,start,log,3)
    assert log.table.units==672 and len(initial)==256
    log.extend(anchor,1,"anchor offset")
    sites,pressure = active(log,anchor,priority)
    assert log.table.units==780
    normalized = coeff/np.max(abs(coeff),axis=0)
    domains = [[k] for k in anchor]
    order = lambda tags:preference(tags,priority)
    table = {anchor:(rank(log,anchor),order(anchor))}
    current = anchor
    for wave in range(4):
        states,edits = [],[]
        for i in sites:
            source = log.items[anchor[i]]["s"]
            damage = float(bool(log.local(anchor[i])["missing"]))
            if compare:
                trial,details = compare_edits(source,wave,normalized[i],damage,pressure[i])
            else:
                x = wave-1 if wave<3 else refine(sorted(table,key=table.get),i)
                trial,details = restore(source,x,normalized[i],damage,pressure[i])
            states.append(trial)
            edits.append(details)
        label = ("reach minus","reach plus","branch","join")[wave] if compare else "restore "+str(wave+1)
        changed = log.project(states,label,sites)
        for i,k in zip(sites,changed,strict=True):
            domains[i].append(k)
        for opt in product(*domains):
            if opt not in table:
                table[opt] = (rank(log,opt),order(opt))
        best = min(table,key=table.get)
        log.trace.append(dict(start=current,anchor=anchor,sites=sites,loads=pressure,
                         trial=changed,edits=edits,selected=best,key=table[best][0],
                         choices=len(table),**transition(log,current,best)))
        current = best
    assert log.table.units==1060 and len(table)==25
    extra = [k for k in extend_order(sorted(table,key=table.get),priority,12) if k>=16][:7]
    for i in (0,4):
        log.extend(extra[i:i+4],1,"check "+str(i//4+1))
    tested,trace,known = screen(log,anchor,table,priority)
    chosen = tested[0]
    log.trace.append(dict(start=current,anchor=anchor,selected=chosen,shifted=extra,
                     key=rank(log,chosen,2),requests=trace,tested=tested,
                     known=sorted(known),**transition(log,current,chosen)))
    assert log.budget==35 and log.table.units==1294
    return [log.items[k]["s"] for k in chosen],dict(final=chosen,measured=log.score(chosen))
