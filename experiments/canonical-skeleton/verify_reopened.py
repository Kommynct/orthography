"""Reconstruct the two decisions from the saved physical comparison records."""
from itertools import combinations,product

import numpy as np

PAIRS = list(combinations(range(4),2))


def predictions(log,pivot,model,all_groups,finalists,folder):
    """Rebuild a prediction for each option from pre-render slope contributions."""
    saved = {}
    for z in log["table"]["records"]:
        a,b = tuple(z["left"]),tuple(z["right"])
        for i,key in enumerate(((a,b),(b,a))):
            saved[key] = (z["transforms"][i],z["maxima"][i])
    by_direction = {}
    for a,b,index,v,x,y in model["faces"]:
        k = tuple(a),tuple(b)
        assert a[0] in pivot and b[0] in pivot
        assert 0<=index<1200 and np.isfinite([x,y]).all()
        group = by_direction.setdefault(k,[])
        if not group:
            assert saved[k]==(index,v)
        else:
            assert group[-1][1]>=v>=max(.58,group[0][1]-.06)
            assert index not in [u[0] for u in group]
        assert len(group)<6
        group.append((index,v,x,y))
        if v<=.74:
            assert v+x+y<=.74000011
    assert len(by_direction)==300
    maximum = []
    for i in model["order"]:
        maximum.append(max(v+x+y for key,faces in by_direction.items()
                      if pivot[i] in (key[0][0],key[1][0]) for k,v,x,y in faces))
    assert abs(model["peak"]-max(0.,max(maximum)))<2.e-7
    assert np.allclose(model["incident"],np.maximum(0.,maximum),rtol=0.,atol=2.e-7)

    arrays = {}
    def compare(t,full,no):
        width = 2 if full else 1
        left,right,observed,indices,before = [],[],[],[],[]
        other,unknown,changed = [],[],[]
        for i,j in PAIRS:
            for c in range(7):
                for h,g in product(range(width if c else 1),repeat=2):
                    a,b = (pivot[i],c,h),(pivot[j],c,g)
                    r,s = (t[i],c,h),(t[j],c,g)
                    rows,prior,guess = [],[],[]
                    for u,v in ((a,b),(b,a)):
                        for k,score,x,y in by_direction[u,v]:
                            first = u[0] not in t
                            second = v[0] not in t
                            rows.append((int(u==b),k))
                            prior.append(score)
                            guess.append(score+x*first+y*second)
                    ik,iv = saved[r,s]
                    jk,jv = saved[s,r]
                    win = (0,ik) if iv>=jv else (1,jk)
                    before.append(max(prior))
                    left.append(max(guess))
                    right.append(rows[int(np.argmax(guess))])
                    observed.append(max(iv,jv))
                    indices.append(win)
                    other.append(win!=right[-1])
                    changed.append(win!=rows[int(np.argmax(prior))])
                    unknown.append(win not in rows)
        p,r,b = map(np.array,(left,observed,before))
        assert len(p)==(150 if full else 42)
        if t==pivot:
            assert np.array_equal(b,r) and np.array_equal(p,r)
        tag = ("crossed_" if full else "nominal_")+str(no)
        arrays[tag] = np.column_stack([b,p,r,right,indices,unknown])
        return dict(tags=t,forecast=p.max(),actual=r.max(),maximum_error=np.max(abs(p-r)),
                    incorrect_winner=sum(other),changed=sum(changed),outside=sum(unknown),
                    misses=int(np.count_nonzero((p<=.74)&(r>.74))),
                    alarms=int(np.count_nonzero((p>.74)&(r<=.74))),
                    new=int(np.count_nonzero((b<=.74)&(r>.74))),
                    repaired=int(np.count_nonzero((b>.74)&(r<=.74))))
    nominal = [compare(t,False,i) for i,t in enumerate(all_groups)]
    crossed = [compare(t,True,i) for i,t in enumerate(finalists)]
    np.savez_compressed(folder/"forecasts.npz",**arrays)
    return dict(witnesses=len(model["faces"]),nominal=nominal,crossed=crossed)


def review(reply,folder,scores,trace,anchor,base,sites,loads,groups,row,step,rank,detail,report):
    from verify_collective_transaction import growth_proof,read
    log = reply["journal"]
    items = log["items"]
    priority = reply["activation"]["coefficients"]
    order = sorted(range(4),key=priority.__getitem__)
    def links(group):
        return set(combinations(sorted(group),2))
    nominal_cost = trace[-1]["nominal_edges"]*7
    fixed_cost = nominal_cost+6*18+(16+18)*7
    budget = min(29,(1295-fixed_cost)//18)
    allotment = max(5,budget-18)
    def complete(event,domain,supported,seed,count):
        eligible = [v for v in domain if set(v)<=supported]
        known = set(seed)
        first = None
        assert len(event["requests"])==count
        for entry in event["requests"]:
            if first is None or links(first)<=known:
                u = min((row(k,supported,known) for k in eligible if links(k)-known
                         and (first is not None or len(links(k)-known)<=count)),key=rank)
                target = u["tags"]
                if first is None:
                    first = target
            assert list(target)==entry["target"]
            assert row(target,supported,known)["key"]==entry["lower"]
            def risk(e):
                return scores.edge(*e,False).max(),sorted(
                        priority[items[k]["export"]["identity"]] for k in e)
            edge = max(links(target)-known,key=risk)
            assert list(edge)==entry["edge"]
            known.add(edge)
        assert sorted(known)==list(map(tuple,event["known"]))
        assert links(first)<=known
        records = sorted((row(k,supported,known) for k in eligible if links(k)<=known),key=rank)
        assert event["tested"]==[list(v["tags"]) for v in records]
        return records,known

    opts = [[k] for k in anchor]
    current = anchor
    scans = []
    for wave,e in enumerate(log["events"][3:5]):
        assert e["anchor"]==list(anchor) and e["sites"]==sites and e["loads"]==loads
        assert e["trial"]==[16+wave*2,17+wave*2]
        for i,k,v in zip(sites,e["trial"],e["edits"],strict=True):
            assert items[k]["export"]["identity"]==i and v["pressure"]==loads[i]
            assert v["observed_loss"]==float(bool(items[anchor[i]]["local"]["missing"]))
            if wave:
                growth_proof(items[anchor[i]]["local"]["axis"],items[k]["local"]["axis"],v,False)
            else:
                assert v["step"]==-1 and v["paths"]
            opts[i].append(k)
        first = list(product(*opts))
        assert e["choices"]==len(first)==(wave+2)**2
        records = sorted([row(k,anchor) for k in first],key=rank)
        scans.append(report(records))
        current = step(e,current,records[0])
    check1,move,check2 = log["events"][5:]
    extra = list(dict.fromkeys(v["tags"][i] for v in records for i in order if v["tags"][i]>=16))[:3]
    assert extra==check1["shifted"] and check1["anchor"]==list(anchor)
    early = set(extra)|set(anchor)
    first_full,known1 = complete(check1,first,early,links(anchor),allotment)
    pivot = step(check1,current,first_full[0])
    assert len(known1)==6+allotment and set(pivot)<=early

    model = move["model"]
    assert model["order"]==move["sites"]==order and move["trial"]==[20,21,22,23]
    assert move["choices"]==16
    domains = [[k] for k in pivot]
    for i,k,field in zip(order,move["trial"],model["fields"],strict=True):
        old,new = items[pivot[i]],items[k]
        assert new["export"]["identity"]==i
        assert old["local"]["axis"]["edges"]==new["local"]["axis"]["edges"]
        assert np.shape(field)==(len(old["local"]["axis"]["nodes"]),2)
        assert np.max(np.abs(field))<=1.25000001
        domains[i].append(k)
    second = list(product(*domains))
    partial = sorted((row(k,early) for k in second),key=rank)
    nominal_win = step(move,pivot,partial[0])
    paired = [v["tags"] for v in partial if all(v["tags"][i]==pivot[i] for i in order if i not in sites)]
    assert len(paired)==4 and list(map(tuple,check2["restricted"]))==paired
    seed = set.union(*(links(k) for k in paired))
    assert len(seed)==13 and check2["shifted"]==move["trial"] and check2["anchor"]==list(pivot)
    shifted = early|set(move["trial"])
    assert shifted=={k for k,z in enumerate(items) if z["phases"]==2}
    full,known2 = complete(check2,second,shifted,seed,budget-allotment-7)
    current = step(check2,nominal_win,full[0])
    assert len(known2)==6+budget-allotment and known1&known2==links(pivot)
    assert len(known1|known2)==6+budget and log["table"]["units"]==fixed_cost+18*budget<=1295
    assert budget==29 or log["table"]["units"]+18>1295
    assert reply["result"]["final"]==list(current)
    assert np.array_equal(reply["result"]["measured"],scores(current,True))
    assert [items[k]["export"]["state"] for k in current]==reply["final"]
    guards = read(folder/(folder.name+"-guards.json"))
    for i,k in enumerate(current):
        info = items[k]["local"]
        assert info["key"]==guards["axes"][i]["key"]
        absent = np.argwhere(~np.array(guards["kept"][i][0]))
        assert absent.tolist()==[[j,c] for h,j,c in info["missing"] if not h]

    edges = known1|known2
    groups = [*groups,*(v for v in first if v!=anchor),*(v for v in second if v!=pivot)]
    assert len(groups)==len(set(groups))==279
    fresh = {k:row(k) for k in groups}
    lower = {k:row(k,shifted,edges) for k in groups}
    winner = full[0]
    champions = [k for k in groups if links(k)<=edges]
    assert rank(winner)==min(rank(lower[k]) for k in champions)
    def pending(domain):
        rows = [lower[k] for k in domain if not links(k)<=edges]
        return dict(incomplete=len(rows),
                    could_clear=sum(1 for r in rows if not any(r["local"]) and r["peak"]<=.74),
                    could_outrank=sum(1 for r in rows if rank(r)<rank(winner)),
                    best_bound=detail(min(rows,key=rank)) if rows else None)
    def status(domain):
        return dict(nominal=report([fresh[k] for k in domain]),
                    displaced=report([row(k,shifted) for k in domain if set(k)<=shifted]),
                    complete=report([lower[k] for k in domain if k in champions]),
                    pending=pending(domain))
    choices = [r["tags"] for r in full]
    projection = predictions(log,pivot,model,second,choices,folder)
    # Keep missing rows separate from measured failures and repairs.
    # A dominated nominal choice is still shown in the full gallery.
    assert set.union(*(links(k) for k in first+second))<=scores.edges
    mask = np.repeat(np.array([[tuple(sorted(e)) in scores.edges for e in combinations(k,2)]
                               for k in groups]),7,axis=1)
    nominal = np.full(mask.shape,np.nan)
    for i,k in enumerate(groups):
        for h,(a,b) in enumerate(combinations(k,2)):
            if mask[i,7*h]:
                nominal[i,7*h:7*(h+1)] = scores.edge(a,b,False)
        if not mask[i].all():
            assert max(k)<16 and fresh[k]["key"][:2]>fresh[anchor]["key"][:2]
    assert np.array_equal(np.isfinite(nominal),mask)
    assert len(scores.edges)==trace[-1]["nominal_edges"]+34
    origin = scores([0,1,2,3])>.74
    np.savez_compressed(folder/"crossings.npz",tags=np.asarray(groups),values=nominal,
         defects=np.stack([v["local"] for v in fresh.values()]),
         observed=mask,nominal_lower=np.stack([v["key"] for v in fresh.values()]),
         partial=np.stack([v["key"] for v in lower.values()]),
         tested_edges=np.array([len(links(k)&edges) for k in groups]),
         new=(nominal>.74)&~origin,repaired=(nominal<=.74)&origin,
         finalists=np.asarray(champions),crossed=np.stack([scores(k,True) for k in champions]))
    def changes(left,right):
        a,b = scores(left,True),scores(right,True)
        fixed = [k for k,p in enumerate(PAIRS) if all(left[i]==right[i] for i in p)]
        for k in fixed:
            assert np.array_equal(a.reshape(6,25)[k],b.reshape(6,25)[k])
        return dict(fixed=fixed,new=np.flatnonzero((b>.74)&(a<=.74)),
                    repaired=np.flatnonzero((a>.74)&(b<=.74)))
    work = dict(initial=nominal_cost,nominal_skipped=int((~mask.all(1)).sum()),
                early=allotment,restricted=7,late=budget-allotment-7,displaced=budget,
                total=log["table"]["units"])
    return dict(waves=trace,sites=sites,anchor=detail(base),loads=loads,scans=scans,work=work,
                first=status(first),pivot=detail(first_full[0]),before=changes(anchor,pivot),
                restricted=status(paired),second=status(second),forecast=projection,
                finalists=[detail(r) for r in full],uncertainty=pending(groups),
                **changes(pivot,current)),scores(current)
