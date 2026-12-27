"""After verification only. Audit compatibility and frozen warning predictions."""
from collections import Counter
from hashlib import sha256
from itertools import combinations,product
from pathlib import Path
import sys
import resource
from time import perf_counter

from response_audit import read,save
from verify_stability import changes,edge_history,rank_passes,read_views

EXPOSED = ("response-audit-20261227-37","response-audit-20261227-38","response-audit-20261227-40")


def links(g):
    return tuple(combinations(sorted(g),2))


def propagate(domains,forbidden):
    """Cut only proved conflicts. An unmeasured edge is never forbidden by default."""
    leaves = []
    visits = 0
    def visit(left,chosen):
        nonlocal visits
        visits += 1
        if not left:
            leaves.append(tuple(chosen[i] for i in range(len(domains))))
            return
        site = min(left,key=lambda i:(len(left[i]),i))
        for tag in left[site]:
            other = {i:[k for k in pool if tuple(sorted((k,tag))) not in forbidden]
                     for i,pool in left.items() if i!=site}
            if all(other.values()):
                visit(other,{**chosen,site:tag})
    visit(dict(enumerate(domains)),{})
    return sorted(leaves),visits


def dependence(groups):
    nodes = Counter(k for g in groups for k in g)
    pairs = Counter(p for g in groups for p in links(g))
    return dict(count=len(groups),members=sorted(nodes.items()),pairs=sorted(pairs.items()),
                compulsory=[k for k,v in sorted(nodes.items()) if v==len(groups)],
                fixed_edges=[p for p,v in sorted(pairs.items()) if v==len(groups)],
                disjoint_pairs=sum(set(x).isdisjoint(y) for x,y in combinations(groups,2)))


def compatibility(journal,pairs):
    from verify_collective_transaction import graph_counts
    items = journal["items"]
    loc = [z["local"] for z in items]
    all_tags = [list(range(i,20,4)) for i in range(4)]
    complete = {e for e,r in pairs.items() if r["stress"] is not None}
    no = {k for k,v in enumerate(loc) if any(v["score"])}
    copies = {p for p in combinations(range(20),2) if loc[p[0]]["key"]==loc[p[1]]["key"]}
    nominal = {e for e,r in pairs.items() if r["nominal"]>.74}
    shifted = {e for e in complete if pairs[e]["peak"]>.74}
    remaining,work = propagate([[k for k in d if k not in no] for d in all_tags],
                             copies|nominal|shifted)
    reasons = Counter()
    valid = []
    # Independent dense accounting. A known pair veto survives even if another
    # member is missing its second image or has no eligible measurement.
    for g in product(*all_tags):
        why = [i for i in g if any(loc[i]["score"])]
        twin = [e for e in combinations(g,2) if loc[e[0]]["key"]==loc[e[1]]["key"]]
        readings = [pairs[p] for p in links(g) if p in pairs]
        if why or twin:
            reasons["member_or_copy"] += 1
        elif any(r["nominal"]>.74 for r in readings):
            reasons["nominal"] += 1
        elif any(r["peak"]>.74 for r in readings):
            reasons["displaced"] += 1
        else:
            valid.append(g)
    assert remaining==valid and len(valid)+sum(reasons.values())==625
    ready,unknown,owed = [],[],set()
    for g in valid:
        due = [p for p in links(g) if p not in complete]
        views = [k for k in g if items[k]["phases"]==1]
        if not due:
            assert not views
            ready.append(g)
        else:
            owed.update(due)
            unknown.append(dict(tags=g,views=views,due=due,units=sum(18 if p in pairs else 25 for p in due),
                           lower=max((pairs[p]["peak"] for p in links(g) if p in pairs),default=0.)))
    assert len(ready)+len(unknown)==len(valid)
    incidence = [graph_counts(v["axis"]) for v in loc]
    waves = []
    for i in range(0,20,4):
        tags = set(range(i,i+4))
        intact = [k for k in sorted(tags) if not any(loc[k]["score"])]
        known = [p for p in links(intact) if p in pairs]
        waves.append(dict(counts=incidence[i:i+4],intact=intact,known=known,
                     clear=[p for p in known if pairs[p]["nominal"]<=.74 and p not in copies],
                     complete=[p for p in known if p in complete],
                     passing=[p for p in known if p in complete and p not in copies|shifted]))
    return dict(waves=waves,visits=work,excluded=dict(reasons),uncertain=unknown,
                missing_union=sum(18 if p in pairs else 25 for p in owed),
                possible=dependence(valid),passing=dependence(ready),groups=ready,
                signatures=len({tuple(incidence[i] for i in g) for g in ready}),
                inventories=len({tuple(sorted(incidence[i] for i in g)) for g in ready}))


def slot_values(tags,pairs):
    """Same 150 endpoints as the matched table, even when tag order reverses."""
    values = []
    for i,j in combinations(tags,2):
        edge = pairs[tuple(sorted((i,j)))]
        assert edge["stress"] is not None
        values.append(edge["axis"])
        for view in edge["channels"]:
            a,b,c,d = view["scores"]
            values.extend((a,b,c,d) if i<j else (a,c,b,d))
    assert len(values)==150
    return values


def switches(trace,pairs):
    """All strict subset comparisons, without changing the other slots."""
    pivot = trace["pivot"]["tags"]
    rows = trace["matched_rows"]
    readings = {}
    for n,r in enumerate(rows):
        if r["complete"]:
            v = r["observation"]
            values = slot_values(r["tags"],pairs)
            assert v["peak"]==max(values) and v["flags"]==sum(x>.74 for x in values)
            readings[n] = values
        else:
            assert r["observation"] is None
            if not r["blocked"]:
                missing = {e for e in links(r["tags"]) if e not in pairs or pairs[e]["stress"] is None}
                assert missing and missing==set(map(tuple,r["omitted"]))
                assert any(r["lower"]["local"]) or r["lower"]["peak"]>.74
    def changed(r):
        return {b for a,b in zip(pivot,r["tags"],strict=True) if a!=b}
    comparisons = []
    for i,j in product(readings,repeat=2):
        off,on = changed(rows[i]),changed(rows[j])
        if not off<on:
            continue
        before,after = readings[i],readings[j]
        repaired = [k for k,(a,b) in enumerate(zip(before,after)) if b<=.74<a]
        new = [k for k,(a,b) in enumerate(zip(before,after)) if a<=.74<b]
        intact = all(not any(rows[n]["observation"]["local"]) for n in (i,j))
        gain = max(before)-max(after)
        comparisons.append(dict(before=i,after=j,added=sorted(on-off),intact=intact,
                             gain=gain,repaired=repaired,new=new,
                             improves=intact and not new and gain>1.e-6))
    return comparisons


def examine(folder,trace,accepted,live):
    journal = read(folder/"search"/"response.json")["journal"]
    event = journal["events"][-1]
    pairs = edge_history(journal["table"]["records"],live)
    domain = compatibility(journal,pairs)
    passes = set(domain["groups"])
    order = [tuple(g) for g in event["tested"] if tuple(g) in passes]
    assert len(order)==len(passes)==trace["all"]["complete"]["supported"]
    assert len(domain["uncertain"])==trace["all"]["pending"]["could_clear"]
    if live:
        report = read(folder/"stability.json")
        assert report["pairs"]==read_pairs(pairs)
        evidence = report["members"]
    else:
        evidence = [changes(rows) for rows in read_views(folder,journal,False).values()]
    rankings = rank_passes(order,evidence,pairs)
    old = event["tested"][0]
    proposed = min(rankings,key=lambda r:r["key"])["tags"] if order else old
    if live:
        assert event["stability"]==dict(original=old,passes=rankings)
    motion = live and event.get("policy")=="contact motion"
    assert event["selected"]==trace["choice"]["tags"]==(proposed if live and not motion else old)
    if motion:
        tags = set(trace["motion"]["tags"])
        base = [g for g in domain["groups"] if tags.isdisjoint(g)]
        assert len(base)==(trace["motion"]["without"]["complete"] or {}).get("supported",0)
        domain["without_motion"] = dependence(base)
        domain["switches"] = switches(trace,pairs)
        # Identical opponents only. Reuse both exact ledger rows, including
        # failures and unsupported options. Never fill an absent crossing.
        changes_by_tag = []
        for new in sorted(tags):
            old_tag = event["start"][new%4]
            common = []
            for j in range(20):
                if j%4==new%4:
                    continue
                left,right = [pairs.get(tuple(sorted((x,j)))) for x in (old_tag,new)]
                if any(v is None or v["stress"] is None for v in (left,right)):
                    continue
                common.append(dict(rival=j,pivot=j in event["start"],
                    peaks=[left["peak"],right["peak"]],nominal=[left["nominal"],right["nominal"]],
                    intact=all(not any(journal["items"][x]["local"]["score"]) for x in (old_tag,new,j))))
            changes_by_tag.append(dict(source=old_tag,trial=new,comparisons=common))
        domain["motion"] = changes_by_tag
        if "distribution" in trace:
            from turn_evidence import report as measure_turns
            domain["distribution"] = measure_turns(folder,journal,trace,pairs)
    facts = {tuple(g["tags"]):g for g in trace["reliance"]["groups"]}
    assert set(facts)==passes
    if "expansion" in trace:
        from dependence_cuts import report as cut_report
        domain["cuts"] = cut_report(journal["items"],domain,facts,trace,pairs)
    def status(g):
        if tuple(g) not in passes:
            return "development veto"
        v = facts[tuple(g)]
        if v["submitted"]:
            return "accepted" if accepted else "rejected"
        return "excluded by shared veto" if v["excluded"] else "unknown"
    choices = []
    for r in rankings:
        g = r["tags"]
        choices.append(dict(**r,status=status(g),warned=[i for i in g if evidence[i]["alerts"]],
                     rivals=[p for p in links(g) if pairs[p]["stress"]>.74],
                     peak=max(pairs[p]["peak"] for p in links(g))))
    sealed = event["selected"]
    audit = {}
    if order:
        fact = facts[tuple(sealed)]
        assert fact["submitted"]
        losses = [sealed[i] for i in fact["support"]]
        rivals = [tuple(sorted(sealed[i] for i in z["pair"])) for z in fact["collisions"]]
        audit = dict(members=[dict(tag=k,warning=evidence[k]["alerts"],failed=k in losses) for k in sealed],
                  edges=[dict(tags=p,warning=pairs[p]["stress"]>.74,stress=pairs[p]["stress"],
                     peak=pairs[p]["peak"],failed=p in rivals) for p in links(sealed)])
    return dict(original=old,original_status=status(old),proposed=proposed,proposed_status=status(proposed),
             changed=old!=proposed,choices=choices,checks=audit,compatibility=domain)


def read_pairs(pairs):
    return [dict(z,tags=list(z["tags"])) for z in pairs.values()]


def run(root,exposed=EXPOSED):
    start = perf_counter()
    records = {}
    # Reuse only these exposed development archives and their known decisions.
    # The pinned input manifests have already been checked by the job.
    for folder in [root]+[root.parent/p for p in exposed]:
        live = folder==root
        names = "ABCP" if live else "ABC"
        inputs = ["summary.json","verification.json"]+[arm+"/search/"+file
                   for arm in names for file in ("response.json","pixels.npz")]
        verified = {}
        if not live:
            manifest = {line[66:]:line[:64] for line in (folder/"SHA256SUMS").read_text().splitlines()}
            for name in inputs:
                digest = sha256((folder/name).read_bytes()).hexdigest()
                assert manifest[name]==digest
                verified[name] = digest
        check = read(folder/"verification.json")
        assert check["verified"] and check["equivariant"] and all(check["search_parity"].values())
        source = read(folder/"summary.json")
        records[folder.name] = dict(verified=verified,arms={arm:examine(folder/arm,
                 source[arm]["search"]["trace"],arm in check["accepted"],live) for arm in names})
        records[folder.name].update(elapsed=perf_counter()-start,
            peak_KiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
        save(root/"dependence.json",records)


if __name__=="__main__":
    assert __debug__ and len(sys.argv)==2
    run(Path(sys.argv[1]),exposed=())
