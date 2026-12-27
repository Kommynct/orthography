"""Independent reconstruction from immutable evidence. No constructor imports."""
from itertools import combinations,product
import math

import numpy as np


SLOTS = range(4)
PAIRS = list(combinations(SLOTS,2))


def edges(tags):
    return {tuple(sorted(p)) for p in combinations(tags,2)}


def verify_wall(before,after,r):
    from verify_collective_transaction import graph_counts
    a,b,c = graph_counts(before)
    assert c==1 and a==b and a in (0,1) and graph_counts(after)==(0,2,2)
    v = list(r["vertices"])
    n = len(v)
    old = {frozenset(edge) for edge in before["edges"]}
    loop = {frozenset((v[h-1],v[h])) for h in range(n)}
    assert len(set(v))==n>=4 and loop<=old
    assert (old==loop)==(a==0)==(r["donor"]==0)
    options = r["options"]
    keys = [(w["i"],w["j"]) for w in options]
    assert len(keys)==n*(n-3)
    assert set(keys)=={(i,(i+h)%n) for i in range(n) for h in range(2,n-1)}
    for option in options:
        frame = np.array([option["along"],option["normal"]])
        assert np.max(abs(frame@frame.T-np.eye(2)))<1.e-12
        assert min(option["lengths"])>0 and min(option["clearance"])>=0
    assert max(options,key=lambda w:(w["merit"],w["i"],w["j"])) is options[0]
    assert abs(r["retained"]-sum(options[0]["lengths"]))<=1.e-12
    assert 0<r["factor"]<=1.045 and .858<=r["width"]<=.91
    assert r["height"]>min(r["room"])>1.+r["width"]
    assert 0<r["predicted_mass"]<=72. and r["predicted_peripheral"]>=0.
    m = len(after["nodes"])
    i,j = r["contacts"]
    assert i==0 and 3<=j<=m-3
    assert list(map(tuple,after["edges"]))==[(k,(k+1)%m) for k in range(m)]+[(i,j)]
    # Independently reconstruct cubic sweep cost and axis peripheral moment.
    from joint_axis_restoration import Graph,axis_quality,arc_data
    graph = Graph(np.array(after["nodes"]),tuple(map(tuple,after["edges"])),np.array(after["handles"]))
    assert abs(axis_quality(graph)["ideal_area"]-r["predicted_mass"])<=1.e-10
    p,w = arc_data(graph)
    xy = p-np.average(p,axis=0,weights=w)
    cost = np.maximum(np.hypot(xy[:,0]/9.,xy[:,1]/9.2)-.55,0.)**2
    assert abs(np.dot(w,cost)/w.sum()-r["predicted_peripheral"])<=1.e-12


def verify_optical(item):
    from support_kernel import STAGES
    local = item["local"]
    holes = local["cavities"]
    expected = list(product(range(item["phases"]),(14,18,24)))
    assert [(z["phase"],z["size"]) for z in local["optical"]]==expected
    lost = {(h,j,s,v) for h,j,reasons in local["losses"] for s,v in reasons}
    for i,z in enumerate(local["optical"]):
        assert len(z["spaces"])==len(holes) and len(z["topology"])==len(STAGES)
        for k,values in enumerate(z["spaces"]):
            for stage,filled in zip(STAGES,values,strict=True):
                assert filled==((i//3,i%3,stage,f"space{k}") in lost)
        for k,stage in enumerate(STAGES[-2:]):
            assert z["linked"][k]!=((i//3,i%3,stage,"link") in lost)
            if not z["incidence"][k]:
                assert (i//3,i%3,stage,"incidence") in lost


def partition(keys,tags):
    withheld = [k for k in keys if not tags.intersection(k)]
    applied = [k for k in keys if tags.intersection(k)]
    assert len(withheld)+len(applied)==len(keys)
    return withheld,applied


def intervention(before,after,record):
    from verify_collective_transaction import graph_counts
    a,b,c = graph_counts(before)
    assert graph_counts(after)==(max(0,a-1),b+1+int(a==0),c+1)
    assert record["action"]=="path allocation" and .64<=record["factor"]<=1.10
    assert .858<=record["width"]<=.941 and record["gap"]>0
    assert record["predicted_mass"]>0 and record["predicted_peripheral"]>=0
    assert min(record["span"])>record["width"]+1.
    options = record["options"]
    assert len(options)==(a or len(before["nodes"]))
    assert max(options,key=lambda r:(r["merit"],r["end"]))==options[0]
    assert record["donor"]==options[0]["length"]
    for x in options:
        assert abs(np.linalg.norm(x["direction"])-1.)<=1.e-12
        assert x["clearance"]>=0 and bool(x["edges"])==bool(a)
        assert set(x["edges"])<=set(range(len(before["edges"])))
        assert 0<=x["root"]<len(before["nodes"]) and 0<=x["end"]<len(before["nodes"])
    assert len(set(x["end"] for x in options))==len(options)


def live_intervention(before,after,record):
    """The live policy chooses from incidence, never from the worker's label."""
    from verify_collective_transaction import graph_counts
    _,_,cycles = graph_counts(before)
    if cycles:
        assert record["action"]=="share wall" and "vertices" in record
        return verify_wall(before,after,record)
    return intervention(before,after,record)


def review(reply,folder,scores,trace,anchor,required,row,step,rank,detail,report,*,economic=False,reserve=False):
    from verify_collective_transaction import read
    journal = reply["journal"]
    items = journal["items"]
    priority = reply["activation"]["coefficients"]
    order = sorted(SLOTS,key=priority.__getitem__)
    old,last = journal["events"][3:]
    groups = list(product(*(range(i,20,4) for i in SLOTS)))
    original = [v for v in groups if max(v)<16]
    assert len(groups)==625 and len(original)==256
    seen = set(required)
    initial = len(seen)*7
    assert seen<=scores.edges and initial==trace[-1]["nominal_edges"]*7<=672
    shifted,done = set(),set()
    def inspect(k):
        return row(k,shifted,done,seen)
    for event in old["batches"]:
        assert len(shifted)<11
        winner = min((inspect(k) for k in original if set(k)-shifted),key=rank)
        tags = winner["tags"]
        extend = [tags[i] for i in order if tags[i] not in shifted][:11-len(shifted)]
        assert event==dict(target=list(tags),lower=winner["key"],shifted=extend)
        shifted.update(extend)
    assert set(anchor)<=shifted and len(shifted)==11
    stop = max(initial+150,(1295-450+initial)//2)
    assert old["stop"]==stop<=845

    def cost():
        return 7*len(seen)+18*len(done)
    def ordered(keys):
        return sorted((inspect(k) for k in keys),key=rank)
    def reconstruct(event,keys,limit,before):
        available = [k for k in keys if set(k)<=shifted]
        target = None
        locked = None
        moves = event["requests"]
        n = 0
        while True:
            def affordable(k):
                return [p for p in edges(k)-done if 25-7*(p in seen)<=limit-cost()]
            pending = [k for k in available if affordable(k)]
            if not pending:
                break
            if not done:
                locked = ordered(pending)[0]["tags"]
            candidates = ordered(pending)
            default = candidates[0]["tags"]
            target = locked if locked and edges(locked)-done else default
            urgent = None
            if event is last:
                # Derive which nominal passes can be finished from the
                # actually present entries of the independent table.
                clean = [r for r in candidates if not any(r["local"]) and r["peak"]<=.74
                         and edges(r["tags"])<=seen
                         and 18*len(edges(r["tags"])-done)<=limit-cost()]
                if clean:
                    target = min(clean,key=lambda r:len(edges(r["tags"])-done))["tags"]
                    urgent = 18*len(edges(target)-done)
            def risk(edge):
                known = edge in seen
                peak = max(scores.edge(*edge,False)) if known else 0.
                return (not known,peak,sorted(priority[i%4] for i in edge))
            pair = max(affordable(target),key=risk)
            price = 25-7*(pair in seen)
            assert cost()+price<=limit
            assert n<len(moves)
            receipt = dict(target=list(target),edge=list(pair),cost=price,lower=inspect(target)["key"])
            if event is last:
                receipt.update(default=list(default),alternative=list(max(affordable(default),key=risk)),
                               finish_cost=urgent)
            assert moves[n]==receipt
            n += 1
            seen.add(pair)
            done.add(pair)
        assert locked is None or not edges(locked)-done
        assert n==len(moves) and event["units"]==cost()<=limit
        assert sorted(done)==list(map(tuple,event["known"]))
        tested = ordered(k for k in available if not edges(k)-done)
        assert tested and [r["tags"] for r in tested]==list(map(tuple,event["tested"]))
        return step(event,before,tested[0]),tested

    pivot,control = reconstruct(old,original,stop,anchor)
    before = cost()
    values = scores(pivot,True).reshape(6,25)
    weights = [math.fsum(float(z)**12 for z in row0) for row0 in values]
    total = math.fsum(weights)
    assert last["trial"]==[16,17,18,19] and len(last["edits"])==len(last["loads"])==4
    changed = set()
    if reserve:
        from verify_terminal_reserve import verify
        changed,readings = verify(folder,items,pivot,last["edits"],weights)
    motion = set()
    if last.get("policy")=="contact motion":
        from verify_contact_motion import verify as verify_motion
        motion = verify_motion(folder,journal,pivot,priority,changed)
        assert not changed.intersection(motion)
    for i,r in enumerate(last["edits"]):
        which = [k for k,p in enumerate(PAIRS) if i in p]
        fraction = math.fsum(weights[k] for k in which)/(2*total) if total else .25
        load = dict(pressure=fraction,peak=values[which].max())
        assert last["loads"][i]==r["load"]==load
        if i+16 in changed or i+16 in motion:
            continue
        src,dst = items[pivot[i]],items[i+16]
        assert r["missing"]==len(src["local"]["missing"])
        from verify_open_sweep import check_change
        signal = np.asarray(priority[i])/np.max(np.abs(priority),axis=0)
        check_change(src["local"]["axis"],dst["local"]["axis"],r,signal)
    shifted.update(range(16,20))
    assert shifted=={k for k,z in enumerate(items) if z["phases"]==2}
    matched = [v for v in groups if all(v[i] in (pivot[i],16+i) for i in SLOTS)]
    blocked = set()
    if not any(inspect(pivot)["local"]):
        for k in range(16,20):
            local = items[k]["local"]
            if local["bad"] or local["unresolved"] or local["missing"]:
                blocked.add(k)
    assert last["blocked"]==sorted(blocked)
    for v in groups:
        if blocked.intersection(v):
            assert inspect(v)["key"][0]>inspect(pivot)["key"][0]
    retained = [v for v in matched if blocked.isdisjoint(v)]
    savings = None
    if "certificate" in last:
        assert economic
        from verify_live_purchases import purchases,finish
        savings = purchases(last,groups,retained,seen,done,priority,inspect,rank,cost,
                            scores,journal["table"]["records"])
    else:
        for v in retained:
            done.update(edges(v))
        seen.update(done)
    paid = cost()-before
    active = 4-len(blocked)
    assert len(matched)==16 and len(retained)==2**active and pivot in retained
    assert last["paid"]==paid
    assert paid+(savings or {}).get("saved",0)==25*(3*active+active*(active-1)//2)
    assert list(ordered(v for v in retained if edges(v)<=done)[0]["tags"])==last["matched"]
    remaining = [v for v in groups if blocked.isdisjoint(v)]
    paid_nominal,paid_full = seen.copy(),done.copy()
    progress = None
    if economic:
        from verify_completion_order import reconstruct_purchases
        args = last,remaining,shifted,seen,done,priority,inspect,rank,cost,scores,journal["table"]["records"]
        if savings is None:
            progress,finalists = reconstruct_purchases(*args)
        else:
            progress,finalists = finish(*args,savings)
        winner = finalists[0]
        if "stability" in last:
            from verify_stability import decision
            winner,evidence = decision(folder,journal,finalists)
        chosen = step(last,pivot,winner)
    else:
        chosen,finalists = reconstruct(last,remaining,1295,pivot)
    assert all(blocked.isdisjoint(pair) for pair in seen)
    assert seen==scores.edges and cost()==journal["table"]["units"]
    assert all(len(scores.edge(*p,True))==25 for p in done)
    assert reply["result"]["final"]==list(chosen)
    assert np.array_equal(scores(chosen,True),reply["result"]["measured"])
    assert [items[k]["export"]["state"] for k in chosen]==reply["final"]
    guards = read(folder/(folder.name+"-guards.json"))
    for i,k in enumerate(chosen):
        info = items[k]["local"]
        assert info["key"]==guards["axes"][i]["key"]
        absent = np.argwhere(~np.array(guards["kept"][i][0]))
        assert absent.tolist()==[[j,c] for h,j,c in info["missing"] if not h]

    # Analyze other domains only after verifying the submitted decision.
    fresh = {k:row(k) for k in groups}
    displaced = {k:row(k,shifted) for k in groups}
    bound = {k:inspect(k) for k in groups}
    measured = {k for k in groups if edges(k)<=done}
    nominal = {k for k in groups if edges(k)<=seen}
    moved = {k for k in nominal if set(k)<=shifted}
    assert measured=={r["tags"] for r in finalists} and measured<=moved
    # Keep the old optimum and its optimistic bounds intact. Only the final
    # submission may change, after the entire purchase history is verified.
    incumbent = finalists[0]["tags"]
    assert min(measured,key=lambda k:rank(bound[k]))==incumbent
    assert not any(rank(bound[k])<rank(bound[incumbent]) for k in measured)
    if "stability" not in last or "policy" in last:
        assert chosen==incumbent
    def viable(r):
        return r["peak"]<=.74 and not any(r["local"])
    def pending(keys):
        missing = [bound[k] for k in keys if k not in measured]
        return dict(incomplete=len(missing),could_clear=sum(map(viable,missing)),
                    could_outrank=sum(rank(v)<rank(bound[incumbent]) for v in missing),
                    best_bound=detail(min(missing,key=rank)) if missing else None)
    def describe(keys):
        full = [bound[k] for k in keys if k in measured]
        nom = [fresh[k] for k in keys if k in nominal]
        screened = [displaced[k] for k in keys if k in moved]
        return dict(size=len(keys),nominal=report(nom) if nom else None,
                    support=report(screened) if screened else None,
                    complete=report(full) if full else None,pending=pending(keys),
                    lost_local=sum(viable(fresh[k]) and not viable(displaced[k])
                                   for k in keys if k in moved),
                    lost_cross=sum(viable(displaced[k]) and not viable(bound[k])
                                   for k in keys if k in measured))
    def pair_access(keys):
        # A pair on its own need not extend to a supported quartet. Even
        # incomplete groups contribute every measured edge to this result.
        pools = [set((k[i],k[j]) for k in keys) for i,j in PAIRS]
        def valid(p,shift):
            x,y = [items[k]["local"] for k in p]
            return x["key"]!=y["key"] and all(not z["bad"] and not z["unresolved"]
                and not any(shift or h==0 for h,j,c in z["missing"]) for z in (x,y))
        def limits(pool,shift):
            known = done if shift else seen
            entries = [p for p in pool if tuple(sorted(p)) in known]
            got = [(float(max(scores.edge(*p,shift))),p) for p in entries]
            eligible = [x for x in got if valid(x[1],shift)]
            possible = [p for p in pool if p not in entries and valid(p,shift)]
            return dict(measured=len(entries),intact=len(eligible),raw=min(got,default=None),
                        best=min(eligible,default=None),unresolved=len(possible))
        return [dict(pair=p,total=len(pool),nominal=limits(pool,False),crossed=limits(pool,True))
                for p,pool in zip(PAIRS,pools,strict=True)]

    # Finite comparison under exactly the same observations. The common
    # control occurs once in the plate even when reused in many contrasts.
    matched_rows = [dict(tags=k,complete=k in measured,blocked=sorted(blocked.intersection(k)),
                         observation=detail(bound[k]) if k in measured else None) for k in matched]
    for entry in matched_rows:
        k = entry["tags"]
        if not entry["complete"] and not entry["blocked"]:
            assert savings is not None and not viable(bound[k])
            assert rank(bound[k])>=rank(bound[tuple(last["matched"])])
            entry["omitted"] = sorted(edges(k)-done)
            assert entry["omitted"] and set(entry["omitted"])<=set(map(tuple,last["certificate"]["skipped"]))
            entry["lower"] = detail(bound[k])
        else:
            assert entry["complete"]==bool(not entry["blocked"])
    def stage(k):
        if k not in moved:
            return "missing displacement"
        if not viable(displaced[k]):
            return "lost support"
        if k not in measured:
            return "failed known edge" if not viable(bound[k]) else "missing crossing"
        return "passed" if viable(bound[k]) else "lost crossing"
    survival = [dict(tags=k,status=stage(k),nominal=fresh[k]["peak"],
               missing_edges=sorted(edges(k)-done),lower=detail(bound[k]))
               for k in groups if k in nominal and viable(fresh[k])]
    new = [v for v in groups if max(v)>=16]
    kept = [v for v in original if v in measured]
    assert rank(bound[min(kept,key=lambda k:rank(bound[k]))])<=rank(bound[pivot])
    by_tag = []
    for k,z in enumerate(items):
        ids = [v for v in groups if k in v and v in measured]
        local = z["local"]
        by_tag.append(dict(tag=k,shifted=k in shifted,local=local["score"],
                       first=local["losses"][:1],complete=len(ids),
                       feasible=sum(viable(bound[v]) for v in ids),
                       peak=min((bound[v]["peak"] for v in ids if not any(bound[v]["local"])),
                                default=None)))
    matrix = np.full((625,6,25),np.nan)
    nominal_mask = np.array([0,1,5,9,13,17,21])
    for i,group in enumerate(groups):
        for j,(a,b) in enumerate(combinations(group,2)):
            edge = tuple(sorted((a,b)))
            if edge in done:
                matrix[i,j] = scores.edge(a,b,True)
                assert np.array_equal(matrix[i,j,nominal_mask],scores.edge(a,b,False))
            elif edge in seen:
                matrix[i,j,nominal_mask] = scores.edge(a,b,False)
    actual = matrix[:,:,nominal_mask].reshape(625,42)
    mask = np.isfinite(actual)
    assert np.array_equal(mask.all(1),[k in nominal for k in groups])
    assert np.array_equal(np.isfinite(matrix).all(axis=(1,2)),[k in measured for k in groups])
    origin = scores((0,1,2,3))>.74
    np.savez_compressed(folder/"crossings.npz",tags=np.asarray(groups),values=actual,
         observed=mask,defects=np.stack([v["local"] for v in fresh.values()]),
         shifted_defects=np.stack([v["local"] for v in displaced.values()]),
         nominal_lower=np.stack([v["key"] for v in fresh.values()]),
         partial=np.stack([v["key"] for v in bound.values()]),
         partial_scores=matrix,covered=np.isfinite(matrix),
         new=(actual>.74)&~origin,repaired=(actual<=.74)&origin,
         finalists=np.asarray([v["tags"] for v in finalists]),
         crossed=np.stack([scores(v["tags"],True) for v in finalists]),
         matched=np.asarray(matched),intact=np.array([viable(bound[k]) and k in measured for k in groups]))
    prior = scores(pivot,True)
    after = scores(chosen,True)
    fixed = [k for k,p in enumerate(PAIRS) if all(chosen[i]==pivot[i] for i in p)]
    for k in fixed:
        assert np.array_equal(prior.reshape(6,25)[k],after.reshape(6,25)[k])
    shared = {16+i for i,e in enumerate(last["edits"]) if e["action"]=="open sweep"}
    off,on = partition(matched,shared)
    excluded,included = partition(groups,shared)
    assert len(off)==2**(4-len(shared)) and pivot in off
    assert len(excluded)==4**len(shared)*5**(4-len(shared))
    # The treatment-free comparison preserves every other edit and uses
    # identical immutable measurements. No imputation for missing edges.
    flow = dict(tags=sorted(shared),withheld=describe(off),applied=describe(on),
                without=describe(excluded),with_flow=describe(included),
                matched_pairs=pair_access(off),pairs=pair_access(excluded))
    # Withhold direct access to the third wave. For the larger comparison,
    # hold the later intervention fixed even if it was informed by that wave.
    changes = set(range(12,16))
    earlier,third = partition(original,changes)
    without,with_changes = partition(groups,changes)
    assert (len(earlier),len(third),len(without),len(with_changes))==(81,175,256,369)
    bend = dict(earlier=describe(earlier),third=describe(third),earlier_pairs=pair_access(earlier),
                without=describe(without),changed=describe(with_changes),pairs=pair_access(without))

    # Replay the old purchase ordering to its first unobserved edge. The
    # private sets below start immediately after the common factorial.
    def replay(finish=False):
        nominal,complete = set(paid_nominal),set(paid_full)
        ready = [k for k in remaining if set(k)<=shifted]
        if savings and savings["saved"]:
            # Earlier orders require every originally retained crossing
            # before their own queue. Halt in that block on its first gap.
            pool = sorted(set.union(*(edges(k) for k in retained))-edges(pivot))
            missed = next(i for i,p in enumerate(pool) if p not in paid_full)
            assert pool[missed] not in done
            return dict(requests=[],stopped=dict(stage="simultaneous",edge=pool[missed],cost=25),
                        units=before+25*missed,complete=None)
        purchases = []
        unknown = None
        def view(k):
            return row(k,shifted,complete,nominal)
        def expense():
            return 18*len(complete)+7*len(nominal)
        def price(p):
            return 18 if p in nominal else 25
        def eligible(k):
            return [p for p in edges(k)-complete if expense()+price(p)<=1295]
        def order_by_edge(p):
            peak = max(scores.edge(*p,False)) if p in nominal else 0.
            return p not in nominal,peak,sorted(priority[i%4] for i in p)
        while any(eligible(k) for k in ready):
            candidates = sorted((view(k) for k in ready if eligible(k)),key=rank)
            group = candidates[0]["tags"]
            if finish:
                short = [v for v in candidates if viable(v) and edges(v["tags"])<=nominal
                         and expense()+18*len(edges(v["tags"])-complete)<=1295]
                if short:
                    group = min(short,key=lambda v:len(edges(v["tags"])-complete))["tags"]
            p = max(eligible(group),key=order_by_edge)
            record = dict(target=group,edge=p,cost=price(p))
            if p not in done:
                unknown = record
                break
            purchases.append(record)
            nominal.add(p)
            complete.add(p)
        full = [view(k) for k in ready if edges(k)<=complete]
        assert full and len(full)<=len(finalists)
        return dict(requests=purchases,stopped=unknown,units=expense(),complete=report(full))
    previous = replay()
    extra = dict(progress=progress,earlier_order=replay(True)) if economic else {}
    if savings is not None:
        extra["purchases"] = savings
    if "stability" in last:
        from response_audit import save
        save(folder/"stability.json",evidence)
        extra["stability"] = last["stability"]
    def withhold(tags):
        # One convention for every intervention on the final four trials.
        baseline,edits = partition(matched,tags)
        absent,present = partition(groups,tags)
        assert len(baseline)==2**(4-len(tags)) and pivot in baseline
        assert len(absent)==4**len(tags)*5**(4-len(tags))
        return dict(tags=sorted(tags),withheld=describe(baseline),applied=describe(edits),
                    without=describe(absent),included=describe(present),
                    matched_pairs=pair_access(baseline),pairs=pair_access(absent))
    if last.get("policy")=="contact motion":
        extra["motion"] = withhold(motion)
        if "certificate" in last:
            rotated = {16+i for i,r in enumerate(last["edits"])
                       if r.get("torque",{}).get("applied")}
            assert rotated<=motion|changed
            extra["torque"] = withhold(rotated)
        if "certificate" in last or any("distribution" in r for r in last["edits"]):
            turns = {16+i for i,r in enumerate(last["edits"])
                     if r.get("distribution",{}).get("applied")}
            assert turns<=motion
            extra["distribution"] = withhold(turns)
    if reserve:
        extra["reserve"] = dict(withhold(changed),readings=readings)
    if any("allocation" in e for e in journal["events"][2]["edits"]):
        # Removing an earlier proposal from a fixed ledger does not unwind
        # the later purchasing decisions. Also report its material descendants.
        direct = {12+i for i,r in enumerate(journal["events"][2]["edits"])
                  if r["mode"]=="terminal expansion"}
        family = direct | {16+i for i,r in enumerate(last["edits"])
                           if (r["source"] if r["action"]=="terminal reserve" else pivot[i]) in direct}
        def availability(tags):
            absent,present = partition(groups,tags)
            return dict(tags=sorted(tags),without=describe(absent),included=describe(present),
                        pairs=pair_access(absent))
        extra["expansion"] = dict(direct=availability(direct),family=availability(family))
    return dict(**extra,bend=bend,previous=previous,flow=flow,survival=survival,blocked=sorted(blocked),waves=trace,
           work=dict(initial=initial,before=before,matched=paid,saved=450-paid,
           extra=cost()-before-paid,units=cost(),edges=len(seen),crossed=len(done)),
           pivot=detail(control[0]),choice=detail(bound[chosen]),matched_rows=matched_rows,
           matched=describe(matched),prior=describe(original),added=describe(new),
           all=describe(groups),tags=by_tag,prior_pairs=pair_access(original),
           matched_pairs=pair_access(matched),pairs=pair_access(groups),fixed=fixed,
           repaired=np.flatnonzero((prior>.74)&(after<=.74)),
           new=np.flatnonzero((prior<=.74)&(after>.74))),scores(chosen)
