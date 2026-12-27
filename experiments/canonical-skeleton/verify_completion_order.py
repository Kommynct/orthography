"""Reconstruct every final payment from the immutable table in record order."""
from itertools import combinations,product


def reconstruct_purchases(event,remaining,shifted,seen,done,priority,inspect,rank,cost,scores,records,limit=1295):
    eligible = [k for k in remaining if all(i in shifted for i in k)]
    pairs = {k:tuple(tuple(sorted(p)) for p in combinations(k,2)) for k in eligible}
    history = []
    while True:
        rows = sorted(map(inspect,eligible),key=rank)
        completed = [v for v in rows if all(p in done for p in pairs[v["tags"]])]
        leader = completed[0]
        bills,feasible,better = {},[],[]
        overlap = {}
        for row in rows:
            k = row["tags"]
            pending = [p for p in pairs[k] if p not in done]
            if not pending:
                continue
            if rank(row)<rank(leader):
                better.append(k)
            elif not any(row["local"]) and row["peak"]<=.74:
                feasible.append(k)
            else:
                continue
            bills[k] = sum(18 if p in seen else 25 for p in pending)
            for p in pending:
                overlap[p] = overlap.get(p,0)+1
        left = limit-cost()
        history.append(dict(leader=leader["tags"],units=cost(),complete=len(completed),
                       passes=sum(not any(v["local"]) and v["peak"]<=.74 for v in completed),
                       better=len(better),other=len(feasible),minimum=min(bills.values(),default=None)))
        # Compare the four classes in order. Lists already have the rank
        # tie break, including the permutation-equivariant activation order.
        target = None
        for affordable in (True,False):
            for candidates in (better,feasible):
                possible = [k for k in candidates if (bills[k]<=left)==affordable and
                            any(p not in done and (18 if p in seen else 7)<=left for p in pairs[k])]
                if possible:
                    target = min(possible,key=bills.get)
                    break
            if target is not None:
                break
        if target is None:
            break
        unseen = [p for p in pairs[target] if p not in seen]
        options = unseen or [p for p in pairs[target] if p not in done]
        def control(p):
            level = 0. if unseen else max(scores.edge(*p,False))
            return overlap[p],level,sorted(priority[v%4] for v in p)
        edge = max(options,key=control)
        amount = 7 if unseen else 18
        n = len(history)-1
        assert n<len(event["requests"])
        info = event["requests"][n]
        assert info==dict(edge=list(edge),target=list(target),cost=amount,lower=inspect(target)["key"],
                          reuse=overlap[edge],bill=bills[target],affordable=bills[target]<=left,
                          improve=target in better,leader=list(leader["tags"]))
        # The seven first rows precede the eighteen displaced rows even
        # for an edge whose nominal values were previously unknown.
        expected = ([(c,0,0) for c in range(7)] if unseen else
                    [(c,i,j) for c in range(1,7) for i,j in product(range(2),repeat=2) if i or j])
        start = cost()
        segment = records[start:start+amount]
        assert [(r["left"],r["right"]) for r in segment]==[
            ([edge[0],c,i],[edge[1],c,j]) for c,i,j in expected]
        (seen if unseen else done).add(edge)
        assert cost()==start+amount<=limit
        result = max(max(r["maxima"]) for r in segment)
        after = inspect(target)
        assert rank(after)>=rank(next(v for v in rows if v["tags"]==target))
        history[-1].update(peak=result,above=result>.74,
                           behind=rank(after)>=rank(leader),finished=all(p in done for p in pairs[target]))
    assert len(history)==1+len(event["requests"])
    assert cost()==event["units"]==len(records)
    assert sorted(done)==list(map(tuple,event["known"]))
    assert [v["tags"] for v in completed]==list(map(tuple,event["tested"]))
    assert not any(bill<=limit-cost() for bill in bills.values())
    return history,completed
