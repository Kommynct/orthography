"""Independent proof for the live sparse block and its two spending limits."""
from itertools import combinations,product

import numpy as np

from verify_completion_order import reconstruct_purchases
from verify_shared_purchases import AT_ZERO,replay,validate


def edges(group):
    return {tuple(sorted(pair)) for pair in combinations(group,2)}


def purchases(event,groups,retained,seen,done,priority,inspect,rank,cost,scores,records):
    start = cost()
    pool = set().union(*(edges(k) for k in retained))-done
    assert pool.isdisjoint(seen) and len(pool)<=18
    proof = event["certificate"]
    def take(pair,shift):
        assert pair in pool and pair not in (done if shift else seen)
        if shift:
            assert pair in seen
            views = [(c,i,j) for c in range(1,7) for i,j in product(range(2),repeat=2) if i or j]
        else:
            views = [(c,0,0) for c in range(7)]
        segment = records[cost():cost()+len(views)]
        assert [(r["left"],r["right"]) for r in segment]==[
            ([pair[0],c,i],[pair[1],c,j]) for c,i,j in views]
        (done if shift else seen).add(pair)
    def canonical(e):
        return sorted((priority[k%4],k//4) for k in e)
    for e in sorted(pool,key=canonical):
        take(e,False)
    for r in proof["steps"]:
        take(tuple(r["edge"]),True)
    skipped = pool-done
    assert sorted(skipped)==list(map(tuple,proof["skipped"]))
    assert cost()-start==event["paid"]==25*len(pool)-18*len(skipped)

    # Supply only the observed part of the block. Unbought crossings stay
    # missing even in the final array. Recompute all 625 bounds at each step.
    tags = np.array(groups)
    table = np.full((625,6,25),np.nan)
    for i,g in enumerate(groups):
        for j,(a,b) in enumerate(combinations(g,2)):
            pair = tuple(sorted((a,b)))
            if pair in done:
                table[i,j] = scores.edge(a,b,True)
            elif pair in seen:
                table[i,j,AT_ZERO] = scores.edge(a,b,False)
    positions = validate(table,tags,{p:scores.edge(*p,False) for p in seen},
                                   {p:scores.edge(*p,True) for p in done})
    assert np.isfinite(table).sum()==25*cost()
    rows = list(map(inspect,groups))
    values = np.asarray([r["key"] for r in rows])
    ties = [r["tie"] for r in rows]
    plan = dict(proof,steps=[dict(r,edge=tuple(r["edge"]),leader=tuple(r["leader"]))
                             for r in proof["steps"]],leader=tuple(proof["leader"]),
                skipped=list(map(tuple,proof["skipped"])))
    keep = {groups.index(g) for g in retained}
    keys,possible,ready = replay(plan,set(range(625)),keep,tags,values,ties,priority,
                                 table,positions,pool)
    assert np.array_equal([k[0] for k in keys],values)
    leader = min((i for i in keep if ready[i]),key=keys.__getitem__)
    assert groups[leader]==tuple(event["matched"])==plan["leader"]
    assert all(ready[i] or (not possible[i] and keys[i]>=keys[leader]) for i in keep)
    excluded = []
    for pair in sorted(skipped):
        indices,_ = positions[pair]
        assert all(not ready[i] and not possible[i] and keys[i]>=keys[leader] for i in indices)
        best = min(indices,key=keys.__getitem__)
        excluded.append(dict(edge=pair,uses=len(indices),best=groups[best],lower=values[best]))
    assert rank(rows[leader])==min(map(rank,(rows[i] for i in keep if ready[i])))
    return dict(omissions=excluded,original=25*len(pool),saved=18*len(skipped),
                matched_passes=[groups[i] for i in sorted(keep) if ready[i] and possible[i]])


def finish(event,remaining,shifted,seen,done,priority,inspect,rank,cost,scores,records,proof):
    base = event["allowance"]
    limit = 1295-proof["saved"]
    assert limit==base["limit"] and cost()<=limit
    n = base["count"]
    assert 0<=n<=len(event["requests"])
    prefix = dict(base,requests=event["requests"][:n])
    args = remaining,shifted,seen,done,priority,inspect,rank,cost,scores
    first,old = reconstruct_purchases(prefix,*args,records[:base["units"]],limit)
    assert old[0]["tags"]==tuple(base["selected"]) and base["key"]==old[0]["key"]
    assert cost()<=limit and base["units"]==cost()
    def passes(rows):
        return [r["tags"] for r in rows if not any(r["local"]) and r["peak"]<=.74]
    # Price the newly affordable targets without granting them any result.
    possible = []
    for g in remaining:
        if not set(g)<=shifted or edges(g)<=done:
            continue
        row = inspect(g)
        if any(row["local"]) or row["peak"]>.74:
            continue
        bill = sum(18 if p in seen else 25 for p in edges(g)-done)
        assert bill>limit-cost()
        if bill<=1295-cost():
            possible.append(dict(tags=g,cost=bill))
    proof.update(leader=old[0]["tags"],before=passes(old),units=cost(),
                 requests=n,limit=limit,affordable=possible)
    second,final = reconstruct_purchases(dict(event,requests=event["requests"][n:]),*args,records)
    assert first[-1]["units"]==second[0]["units"]
    assert rank(final[0])<=rank(old[0])
    assert set(proof["before"])<=set(passes(final))
    assert all(v["edge"] not in done for v in proof["omissions"])
    prior = {r["tags"] for r in old}
    proof.update(after=passes(final),new=[r["tags"] for r in final if r["tags"] not in prior],
                 extra=cost()-base["units"],changed=old[0]["tags"]!=final[0]["tags"],
                 old_stop=first[-1])
    return first[:-1]+second,final
