"""Dense, independent replay from the old 625-row arrays, never the candidate index."""
from itertools import combinations,product
from math import fsum

import numpy as np


AT_ZERO = [0,1,5,9,13,17,21]
IDENTITY = range(4)


def validate(matrix,tags,nominal,full):
    """Each slot-pair orientation occurs in 25 groups, with all 25 cells explicit."""
    assert matrix.shape==(625,6,25) and matrix.dtype==np.float64
    assert not np.isinf(matrix).any() and set(full)<=set(nominal)
    result = {}
    for j,(i,k) in enumerate(combinations(IDENTITY,2)):
        for a,b in product(range(i,20,4),range(k,20,4)):
            e = min(a,b),max(a,b)
            expected = np.full(25,np.nan)
            if e in nominal:
                expected[AT_ZERO] = nominal[e]
            if e in full:
                assert np.array_equal(np.array(full[e])[AT_ZERO],expected[AT_ZERO])
                expected[:] = full[e]
                if a>b:
                    expected[1:] = expected[1:].reshape(6,2,2).transpose(0,2,1).copy().ravel()
            rows = np.flatnonzero((tags[:,i]==a)&(tags[:,k]==b))
            assert len(rows)==25 and np.array_equal(matrix[rows,j],
                   np.tile(expected,(25,1)),equal_nan=True)
            result[e] = (rows,j)
    return result


def rankings(values,local,ties):
    rows = np.nan_to_num(values,nan=0.).reshape(len(values),-1)
    top = rows.max(axis=1)
    loss = np.maximum(0.,rows-.74)
    active = np.logical_and((local[:,:3]==0.).all(1),top<=.74)
    # Keep exact summation in the two coordinates with cancellation risk.
    keys = [((*r[:3],max(0.,x-.74),fsum(b),max((x-.74)/.74,r[7]),x,r[7],r[8],fsum(v)),t)
            for r,x,b,v,t in zip(local,top,loss,rows,ties,strict=True)]
    return keys,active,np.isfinite(values).all(axis=(1,2))


def replay(plan,scope,retained,tags,local,ties,priority,full,places,pool):
    """Rebuild each partial table from the dense prefix and compare every action."""
    pending = set(pool)
    readings = full.copy()
    for e in pending:
        rows,j = places[e]
        readings[rows,j,1:] = np.nan
        readings[rows,j,1::4] = full[rows,j,1::4]
    for n in range(len(pool)+1):
        keys,active,complete = rankings(readings,local,ties)
        leader = min((i for i in retained if complete[i]),key=keys.__getitem__)
        live = {i for i in scope if not complete[i] and (active[i] or keys[i]<keys[leader])}
        options = []
        for e in pending:
            rows,j = places[e]
            uses = len(live.intersection(rows))
            if uses:
                peak = float(np.nanmax(readings[rows[0],j]))
                tie = sorted((priority[k%4],k//4) for k in e)
                options.append((peak,uses,tie,e))
        if not options:
            break
        level,count,_,chosen = max(options)
        assert plan["steps"][n]==dict(edge=chosen,reuse=count,peak=level,leader=tuple(tags[leader]))
        rows,j = places[chosen]
        readings[rows,j] = full[rows,j]
        pending.remove(chosen)
    assert not options and n==len(plan["steps"])
    assert plan["leader"]==tuple(tags[leader]) and sorted(pending)==plan["skipped"]
    assert plan["saved"]==18*len(pending) and plan["charged"]==18*n
    return keys,active,complete


def verify(z,journal,priority,plans,nominal,crossed,report):
    old,last = journal["events"][3:]
    groups = list(product(*(range(i,20,4) for i in IDENTITY)))
    tags = z["tags"]
    M = z["partial_scores"]
    assert np.array_equal(tags,groups) and np.array_equal(z["covered"],np.isfinite(M))
    places = validate(M,tags,nominal,crossed)
    partial = z["partial"]
    local = z["shifted_defects"]
    assert np.array_equal(partial[:,0],local[:,:4].max(axis=1))
    assert np.array_equal(partial[:,1],local[:,:4].sum(axis=1))
    assert np.array_equal(partial[:,2],local[:,4])
    ties = [sorted((priority[i],k//4) for i,k in enumerate(g)) for g in groups]
    keys,active,complete = rankings(M,partial,ties)
    assert np.array_equal(np.asarray([k[0] for k in keys]),partial)
    assert np.array_equal(active & complete,z["intact"])
    original = set(np.flatnonzero(active & complete))
    leader = min(np.flatnonzero(complete),key=keys.__getitem__)
    assert groups[leader]==tuple(last["tested"][0])
    assert [groups[i] for i in np.flatnonzero(complete)]==sorted(map(tuple,last["tested"]))
    assert tuple(last["selected"])==tuple(report["choice"]["tags"])
    old_pivot = old["selected"]
    factorial = list(product(*zip(old_pivot,last["trial"],strict=True)))
    assert len(factorial)==16 and np.array_equal(factorial,z["matched"])
    # Build the decision boundary by dropping the original final requests.
    # Count nominal and shifted components separately even for 25-unit buys.
    cutoff = old["units"]+last["paid"]
    prefix = M.copy()
    for r in last["requests"]:
        e = tuple(sorted(r["edge"]))
        rows,j = places[e]
        assert r["cost"] in (7,18,25)
        if r["cost"]==18:
            prefix[rows,j,1:] = np.nan
            prefix[rows,j,1::4] = M[rows,j,1::4]
        else:
            prefix[rows,j] = np.nan
    # The same final edge can be bought first at seven and then at eighteen.
    # Its nominal entries were absent before both purchases.
    for r in last["requests"]:
        if r["cost"]==7:
            rows,j = places[tuple(sorted(r["edge"]))]
            prefix[rows,j] = np.nan
    assert np.isfinite(prefix).sum()==25*cutoff
    assert sum(r["cost"] for r in last["requests"])==last["units"]-cutoff
    eligible = {i for i,g in enumerate(groups) if all(journal["items"][k]["phases"]==2
                and k not in last["blocked"] for k in g)}
    kept = {i for i,g in enumerate(groups) if i in eligible and g in factorial}
    assert len(kept)==2**(4-len(last["blocked"]))
    pool = {e for e,(rows,j) in places.items() if e[1]>=16 and np.isfinite(prefix[rows[0],j]).all()}
    assert len(pool)*25==last["paid"]
    base,clear,ready = rankings(prefix,partial,ties)
    assert all(ready[i] for i in kept)
    best = min(kept,key=base.__getitem__)
    assert groups[best]==tuple(last["matched"])
    passing = {i for i in kept if clear[i]}
    assert len(passing)==report["matched"]["complete"]["supported"]
    # Even with all other crossings available, an indispensable omission
    # drops the leader or leaves a potentially live group on a missing edge.
    necessary = {}
    for e in pool:
        rows,j = places[e]
        val = prefix[rows].copy()
        val[:,j,1:] = np.nan
        val[:,j,1::4] = prefix[rows,j,1::4]
        rest,live,_ = rankings(val,partial[rows],[ties[i] for i in rows])
        necessary[e] = {i for k,i in enumerate(rows)
                        if i==best or live[k] or rest[k]<base[best]}
    outcomes = {}
    for name,scope in (("matched",kept),("shifted",eligible),("all",set(range(625)))):
        plan = plans[name]
        rank,ok,done = replay(plan,scope,kept,tags,partial,ties,priority,prefix,places,pool)
        assert min((i for i in kept if done[i]),key=rank.__getitem__)==best and rank[best]==base[best]
        assert {i for i in kept if ok[i] and done[i]}==passing
        assert all(done[i] or (not ok[i] and rank[i]>=base[best]) for i in kept)
        # Compare the end ledger with exactly the old tail measurements added.
        # This evaluates shared information. It does not simulate another policy.
        reduced = M.copy()
        affected = set()
        for edge in plan["skipped"]:
            rows,j = places[edge]
            reduced[rows,j,1:] = np.nan
            reduced[rows,j,1::4] = M[rows,j,1::4]
            affected.update(rows)
        outside = sorted(i for i in affected & eligible if ok[i] or rank[i]<base[best])
        assert all(not ok[i] and rank[i]>=base[best] for i in affected & scope)
        if name=="shifted" or name=="all":
            assert not outside
        final,possible,available = rankings(reduced,partial,ties)
        remaining = set(np.flatnonzero(possible & available))
        loss = original-remaining
        if name!="matched":
            assert remaining==original and available[leader]
            assert min(np.flatnonzero(available),key=final.__getitem__)==leader
            assert available[groups.index(tuple(last["selected"]))]
        # What could be completed at the end, paying again for any omitted
        # edge needed by the target? Never fill a missing cell.
        left = 1295-last["units"]+plan["saved"]
        extra = []
        for i in eligible:
            if complete[i] or not active[i]:
                continue
            bill = int(np.isnan(reduced[i]).sum())
            if bill<=left:
                extra.append((bill,groups[i]))
        ceiling = 18*sum(not (ids & scope) for ids in necessary.values())
        assert plan["saved"]<=ceiling
        outcomes[name] = dict(upper=ceiling,matched_passes=len(passing),
            matched_complete=sum(bool(done[i]) for i in kept),tail_passes=len(original),
            tail_lost=[groups[i] for i in sorted(loss)],tail_leader_lost=not bool(available[leader]),
            submission_lost=not bool(available[groups.index(tuple(last["selected"]))]),
            outside=len(outside),outside_example=groups[outside[0]] if outside else None,
            missing_full_groups=int((complete & ~available).sum()),remaining=left,
            affordable=sorted(extra))
    return outcomes
