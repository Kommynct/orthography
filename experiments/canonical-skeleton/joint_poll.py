"""Joint finite polling with all rival and pass observations on development views."""
from itertools import product
from math import fsum

import numpy as np

import autonomous_free_geometry as q
from elastic_edit import motion


def status(log,group,baseline):
    local = [log.local(k) for k in group]
    v = log.score(group)
    defects = [sum(z["score"]) for z in local]
    pairs = sum(local[i]["axis"]==local[j]["axis"] for i,j in q.PAIRS)
    new = np.flatnonzero((v>.74)&(baseline<=.74))
    fixed = np.flatnonzero((v<=.74)&(baseline>.74))
    excess = np.maximum(v-.74,0.)
    key = (max(defects),sum(defects),pairs,
           float(excess.max()),float(fsum(excess)),len(new),
           float(v.max()),max(log.items[k]["physical"]["radial"] for k in group),fsum(v))
    return dict(tags=group,key=key,peak=v.max(),flags=(v>.74).sum(),new=new,repaired=fixed,
                local=defects,peaks=[log.table.rows(group[i],group[j]).max() for i,j in q.PAIRS])


def poll(log,current,probes,sites,priority,meta):
    baseline = log.score(current)
    options = []
    for bits in product((0,1),repeat=len(sites)):
        group = list(current)
        for i,bit,k in zip(sites,bits,probes,strict=True):
            if bit:
                group[i] = k
        z = status(log,tuple(group),baseline)
        z.update(bits=bits)
        options.append(z)
    def key(index):
        entry = options[index]
        # Equivariant tie break by incoming contrast, without slot numbers.
        moved = sorted(priority[i] for i,b in zip(sites,entry["bits"],strict=True) if b)
        return entry["key"],len(moved),moved
    best = min(range(len(options)),key=key)
    log.trace.append(dict(start=current,sites=sites,edits=meta,
                          options=options,chosen=best,baseline=baseline))
    winner = options[best]["tags"]
    log.table.retain(winner)
    return winner


def exposure(log,current):
    # The incidence list is recomputed even for members with no current failures.
    conflicts = [[] for _ in current]
    for i,j in q.PAIRS:
        v = log.table.rows(current[i],current[j])
        for slot in (i,j):
            conflicts[slot].extend(v.tolist())
    return [dict(defects=sum(log.local(k)["score"]),peak=max(values),
                 pressure=fsum(v-.74 for v in values if v>.74),
                 flags=sum(v>.74 for v in values))
            for k,values in zip(current,conflicts,strict=True)]


def optimize(coeff,start,log):
    priority = [tuple(z) for z in coeff]
    assert len(set(priority))==len(start)
    current = start
    for h in range(6):
        live = exposure(log,current)
        total = fsum(z["pressure"] for z in live)
        def rank(i):
            z = live[i]
            return z["defects"],z["peak"],z["pressure"],priority[i]
        order = sorted(range(len(current)),key=rank,reverse=True)
        sites = list(range(len(current))) if h<5 else order[:2]
        changes,edits = [],[]
        for i in sites:
            balance = live[i]["pressure"]/total-1./len(current) if total else 0.
            drive = coeff[i,h%coeff.shape[1]]
            z,meta = motion(log.items[current[i]]["s"],drive,h,balance)
            changes.append(z)
            edits.append(dict(before=live[i],**meta))
        tags = log.project(changes,"wave "+str(h+1),sites)
        if h==5:
            # More placements on the active edge and both incident sets.
            log.extend([current[i] for i in order[:3]],1,"current displacement")
            log.extend(tags,1,"trial displacement")
            log.extend([current[i] for i in sites]+list(tags),2,"both displacements")
        current = poll(log,current,tags,sites,priority,edits)
    assert log.budget==35 and log.table.units==1087
    return [log.items[k]["s"] for k in current],dict(final=current,measured=log.score(current))
