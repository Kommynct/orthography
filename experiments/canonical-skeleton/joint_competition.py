"""Reversible finite edits and exact joint selection on measured pair tables."""
from itertools import product
from math import fsum

import numpy as np

import autonomous_free_geometry as q
from joint_poll import exposure
from tangent_transport import displace


def preference(tags,priority):
    # Comparable through a relabeling, even when all measurements tie.
    return sorted((priority[i],int(k)//len(tags)) for i,k in enumerate(tags))


def rank(log,tags,width=1):
    """Full local trace on available positions. Use only requested score crossings."""
    values = np.concatenate([log.table.rows(tags[i],tags[j],width) for i,j in q.PAIRS])
    return objective(log,tags,values)


def objective(log,tags,values):
    local = [log.local(k) for k in tags]
    counts = [sum(x["score"]) for x in local]
    copies = sum(local[i]["key"]==local[j]["key"] for i,j in q.PAIRS)
    margin = min(min(x["margins"]) for x in local)
    peak = values.max()
    excess = np.maximum(values-.74,0.)
    return (max(counts),sum(counts),copies,float(excess.max()),fsum(excess),
            -min((.74-peak)/.74,margin),peak,-margin,
            max(log.items[k]["physical"]["radial"] for k in tags),fsum(values))


def extend_order(ordered,priority,capacity):
    seen = {}
    for tags in ordered:
        for i in sorted(range(len(tags)),key=lambda i:priority[i]):
            seen.setdefault(tags[i],None)
    return list(seen)[:capacity]


def shortlist(ordered,pairs,budget):
    # One new edge consumes six observed channels at three new crossings.
    covered = set()
    for tags in ordered:
        edges = {tuple(sorted((tags[i],tags[j]))) for i,j in pairs}
        if 18*len(covered|edges)<=budget:
            covered.update(edges)
            yield tags


def transition(log,before,after):
    # All nominal changes are provisional within an initialization.
    def values(group):
        return np.concatenate([log.table.rows(group[i],group[j]) for i,j in q.PAIRS])
    left,right = values(before),values(after)
    return dict(new=np.flatnonzero((left<=.74)&(right>.74)),
                repaired=np.flatnonzero((left>.74)&(right<=.74)))


def initialize(coeff,start,log,waves,*,prune=False,planner=None):
    n = len(start)
    assert n==4 and start==tuple(range(n))
    priority = [tuple(row) for row in coeff]
    assert len(set(priority))==n
    normalized = coeff/np.max(abs(coeff),axis=0)
    order = lambda tags:preference(tags,priority)
    domains = [[k] for k in start]
    current = greedy = start
    table = {}
    for wave in range(1,waves+1):
        live = exposure(log,current)
        load = fsum(z["pressure"] for z in live)
        states,edits = [],[]
        planned = planner(normalized,start,current,log) if planner and wave==3 else None
        for i in range(n):
            force = live[i]["pressure"]/load-1./n if load else 0.
            if planned is None:
                state,edit = displace(log.items[start[i]]["s"],wave,normalized[i],force)
            else:
                state,edit = planned[i]
            states.append(state)
            edits.append(dict(before=live[i],**edit))
        tags = log.project(states,"change "+str(wave))
        for domain,k in zip(domains,tags,strict=True):
            domain.append(k)
        eligible = domains
        if prune:
            # Replacing a worse local count by the slot minimum cannot
            # increase the first key and strictly decreases the second.
            counts = {k:sum(log.local(k)["score"]) for d in domains for k in d}
            minima = [min(map(counts.get,d)) for d in domains]
            eligible = [[k for k in d if counts[k]==m] for d,m in zip(domains,minima,strict=True)]
        for opt in product(*eligible):
            if opt not in table:
                table[opt] = (rank(log,opt),order(opt))
        best = min(table,key=table.get)
        previous = greedy
        choices = product(*zip(greedy,tags,strict=True))
        greedy = min((u for u in choices if u in table),key=table.get)
        log.trace.append(dict(start=current,edits=edits,trial=tags,
                         selected=best,key=table[best][0],choices=len(table),
                         greedy_from=previous,greedy=greedy,greedy_key=table[greedy][0],
                         **transition(log,current,best)))
        current = best
    return current,priority,table


def optimize(coeff,start,log):
    current,priority,table = initialize(coeff,start,log,4)
    order = lambda tags:preference(tags,priority)
    assert log.table.units==1050 and len(table)==625
    ordered = sorted(table,key=table.get)
    extra = extend_order(ordered,priority,15)
    for j in range(0,len(extra),4):
        log.extend(extra[j:j+4],1,"offset "+str(j//4+1))
    eligible = [v for v in ordered if set(v)<=set(extra)]
    # Rerank with displaced support first. Do not query any held comparison.
    eligible.sort(key=lambda v:(rank(log,v),order(v)))
    tested = list(shortlist(eligible,q.PAIRS,1295-log.table.units))
    robust = {tags:(rank(log,tags,2),order(tags)) for tags in tested}
    chosen = min(robust,key=robust.get)
    log.trace.append(dict(start=current,selected=chosen,key=robust[chosen][0],
                     shifted=extra,available=len(eligible),after_support=eligible[0],
                     tested=tested,**transition(log,current,chosen)))
    assert log.budget==35 and log.table.units<=1295
    return [log.items[k]["s"] for k in chosen],dict(final=chosen,measured=log.score(chosen))
