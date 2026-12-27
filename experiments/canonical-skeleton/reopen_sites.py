"""Remeasure a structural change before proposing movement throughout the set."""
from itertools import product

import numpy as np

from active_pair import active,links,preference,screen
from joint_competition import extend_order,initialize,rank,transition
from network_growth import grow
from physical_response import propose
from terminal_reach import restore


def optimize(coeff,start,log):
    log.table.near = {}
    anchor,priority,initial = initialize(coeff,start,log,3,prune=True)
    nominal = log.table.units
    assert 1<=len(initial)<=256 and nominal<=672
    # Reserve 108 to displace the anchor and 112 + 126 for both full
    # nominal interventions. Each additional displaced edge costs 18.
    total = min(29,(log.table.limit-nominal-346)//18)
    assert 15<=total<=29
    early = max(5,total-18)
    late = total-early-7
    assert 5<=early<=11 and 3<=late<=11
    log.extend(anchor,1,"anchor offset")
    sites,pressure = active(log,anchor,priority)
    assert log.table.units==nominal+108
    normalized = coeff/np.max(abs(coeff),axis=0)
    def order(v):
        return rank(log,v),preference(v,priority)
    domains = [[k] for k in anchor]
    current = anchor
    for label,operator,parameter in (("reach minus",restore,-1),("branch",grow,False)):
        changes = [operator(log.items[anchor[i]]["s"],parameter,normalized[i],
                   float(bool(log.local(anchor[i])["missing"])),pressure[i]) for i in sites]
        states,edits = zip(*changes)
        tags = log.project(states,label,sites)
        for i,k in zip(sites,tags,strict=True):
            domains[i].append(k)
        options = sorted(product(*domains),key=order)
        best = options[0]
        log.trace.append(dict(start=current,anchor=anchor,sites=sites,loads=pressure,
                      trial=tags,edits=edits,selected=best,key=rank(log,best),
                      choices=len(options),**transition(log,current,best)))
        current = best
    assert log.table.units==nominal+220
    extra = [k for k in extend_order(options,priority,8) if k>=16][:3]
    log.extend(extra,1,"first check")
    tested,requests,seen = screen(log,anchor,options,priority,early)
    pivot = tested[0]
    log.trace.append(dict(start=current,anchor=anchor,selected=pivot,shifted=extra,
                     key=rank(log,pivot,2),requests=requests,tested=tested,
                     known=sorted(seen),**transition(log,current,pivot)))
    assert log.table.units==nominal+220+18*early and log.budget==27

    # Freeze the numerical predictions before materializing any new observation.
    states,forecast = propose(log,pivot,priority)
    slots = forecast["order"]
    tags = log.project(states,"transport",slots)
    domains = [[k] for k in pivot]
    for i,k in zip(slots,tags,strict=True):
        domains[i].append(k)
    options = sorted(product(*domains),key=order)
    best = options[0]
    log.trace.append(dict(start=pivot,selected=best,key=rank(log,best),
                     trial=tags,sites=slots,choices=len(options),model=forecast,
                     **transition(log,pivot,best)))
    assert log.table.units==nominal+346+18*early and len(options)==16

    # Complete the *entire* restriction to the old active pair, including
    # both single changes. This leaves at most five edges to any challenger.
    log.extend(tags,1,"second check")
    restricted = [v for v in options if all(v[i]==pivot[i] for i in slots if i not in sites)]
    known = set().union(*(links(v) for v in restricted))
    assert len(restricted)==4 and len(known)==13
    for a,b in sorted(known-links(pivot)):
        log.table.rows(a,b,2)
    tested,requests,covered = screen(log,pivot,options,priority,late,known)
    chosen = tested[0]
    log.trace.append(dict(start=best,anchor=pivot,selected=chosen,shifted=tags,
                     key=rank(log,chosen,2),requests=requests,tested=tested,
                     known=sorted(covered),restricted=restricted,
                     **transition(log,best,chosen)))
    assert log.budget==35 and log.table.units==nominal+346+18*total<=1295
    return [log.items[k]["s"] for k in chosen],dict(final=chosen,measured=log.score(chosen))
