"""Small-domain control of shared failures. Downstream of every decision."""
from itertools import combinations
from math import comb


def smallest(groups):
    """Fewest distinct programs whose loss would destroy all measured passes.

    Construct a hitting set by branching on an uncovered group. Check every
    smaller cardinality independently using a bit for each observed group.
    """
    groups = sorted({tuple(sorted(set(g))) for g in groups})
    if not groups:
        return dict(count=0,example=[],visits=0,checks=0)
    keys = sorted({x for g in groups for x in g})
    assert len(keys)<=20 and all(1<=len(g)<=4 for g in groups)
    best = keys
    visits = 0
    def visit(path,left):
        nonlocal best,visits
        visits += 1
        assert visits<=1365
        if not left:
            best = min(best,sorted(path),key=lambda row:(len(row),row))
        elif len(path)<min(len(best),5):
            for k in left[0]:
                visit(path+[k],[g for g in left if k not in g])
    visit([],groups)
    assert len(best)<=5 and all(set(best).intersection(g) for g in groups)
    bits = {k:sum(1<<i for i,g in enumerate(groups) if k in g) for k in keys}
    checks = 0
    for size in range(len(best)):
        for subset in combinations(keys,size):
            covered = 0
            for k in subset:
                covered |= bits[k]
            assert covered!=(1<<len(groups))-1
            checks += 1
    assert checks==sum(comb(len(keys),i) for i in range(len(best)))<=6196
    return dict(count=len(best),example=best,visits=visits,checks=checks)


def report(items,domain,facts,trace,pairs):
    from verify_collective_transaction import encode,graph_counts
    ids = {}
    representative = [ids.setdefault(encode(z["export"]["state"]),i) for i,z in enumerate(items)]
    incidence = [graph_counts(z["local"]["axis"]) for z in items]
    def inventory(g):
        return tuple(sorted(incidence[i] for i in g))
    groups = domain["groups"]
    def summarize(pool):
        counts = {}
        for g in pool:
            key = inventory(g)
            counts[key] = counts.get(key,0)+1
        return dict(groups=len(pool),inventories=sorted(counts.items()),
                    programs=smallest([tuple(representative[i] for i in g) for g in pool]))
    result = dict(representative=representative,all=summarize(groups),
                  remaining=summarize([g for g in groups if not facts[g]["excluded"]]))
    if "purchases" in trace:
        receipt = trace["purchases"]
        control = set(map(tuple,receipt["before"]))
        assert control<=set(groups)==set(map(tuple,receipt["after"]))
        new = set(groups)-control
        targets = {tuple(r["tags"]) for r in receipt["affordable"]}
        resolved = targets.intersection(map(tuple,receipt["new"]))
        assert new<=resolved
        result["purchases"] = dict(baseline=summarize(sorted(control)),added=summarize(sorted(new)),
                                   resolved=sorted(resolved),passes=sorted(new),
                                   novel=sorted(set(map(inventory,new))-set(map(inventory,control))))
    families = dict(trace["expansion"])
    for kind in ("distribution","torque"):
        if kind in trace:
            families[kind] = trace[kind]
    for key,data in families.items():
        changed = set(data["tags"])
        base = [g for g in groups if changed.isdisjoint(g)]
        used = [g for g in groups if not changed.isdisjoint(g)]
        for arm,part in (("without",base),("included",used)):
            assert len(part)==(data[arm]["complete"] or {}).get("supported",0)
        old = set(map(inventory,base))
        result[key] = dict(tags=sorted(changed),without=summarize(base),included=summarize(used),
                           new=[g for g in used if inventory(g) not in old])
    # Every observed comparison to the same rival before and after expansion.
    changes = []
    for tag in result["direct"]["tags"]:
        source = tag-4
        def status(k):
            return items[k]["local"]["score"]
        rivals = []
        for j in range(20):
            if j%4==tag%4:
                continue
            prior,fresh = [pairs.get(tuple(sorted((k,j)))) for k in (source,tag)]
            def peaks(r):
                return None if r is None else [r["nominal"],r["peak"] if r["stress"] is not None else None]
            rivals.append(dict(tag=j,local=status(j),before=peaks(prior),after=peaks(fresh)))
        changes.append(dict(tag=tag,source=source,local=status(tag),rivals=rivals))
    result["changes"] = changes
    return result
