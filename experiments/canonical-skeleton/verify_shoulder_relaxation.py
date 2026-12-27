"""Reconstruct the change using the endpoint-constrained normal equations."""
from itertools import combinations
import math

import numpy as np

from verify_conflict_bending import check_stress
from verify_open_sweep import check_change,same


def fit(x,report):
    d = np.hypot(*np.diff(x,axis=0).T)
    assert min(d)>0.
    length = math.fsum(d)
    time = np.array([math.fsum(d[:i])/length for i in range(len(x))])
    a,b = x[0],x[-1]
    mid = .5*(a+b)
    u = 1.-time
    k = 2.*u*time
    weights = np.r_[d,0.]+np.r_[0.,d]
    # Solve for the quadratic control itself. Its tangential displacement
    # from the midpoint may not exceed 45% of the chordwise travel.
    constant = np.outer(u**2,a)+np.outer(time**2,b)
    control = np.average((x-constant)*k[:,None],axis=0,weights=weights)
    control /= np.average(k*k,weights=weights)
    cap = .45*(b[0]-a[0])
    control[0] = max(mid[0]-cap,min(mid[0]+cap,control[0]))
    same(report["midpoint"],(control-mid)/2.)
    prediction = constant+np.outer(k,control)
    dist = np.hypot(*(x-prediction).T)
    same([report[k] for k in ("rms","peak","length")],
         [math.sqrt(np.average(dist**2,weights=weights)),max(dist),length])
    return prediction


def adjustment(points,r,amount):
    assert 0.<=amount<=1.
    same(points,r["source"])
    scale = [1.08-.16*amount,.69+.62*amount]
    blend = .78-.24*abs(amount-.5)
    same(r["scale"],scale,1.e-12)
    same(r["rate"],blend,1.e-12)
    xy = points*scale
    expected = (1.-blend)*xy+blend*fit(xy,r["initial"])
    assert np.all(np.diff(expected[:,0])>0.)
    same(expected[[0,-1]],xy[[0,-1]])
    fit(expected,r["final"])
    return expected


def verify(reply,known,scores):
    from verify_collective_transaction import graph_counts
    journal = reply["journal"]
    signal = np.asarray(reply["activation"]["coefficients"])
    signal = signal/np.max(abs(signal),axis=0)
    event = journal["events"][2]
    edits = event["edits"]
    chosen = event["start"]
    check_stress(signal,chosen,known,scores,edits)
    denom = math.fsum(x for r in edits for x in r["weights"])
    alternatives = {}
    if any("allocation" in edit for edit in edits):
        from verify_accessible_branches import verify as openings
        alternatives = openings(journal,signal,known,scores,edits)
    for i,r in enumerate(edits):
        if i in alternatives:
            continue
        source = journal["items"][4+i]["local"]
        target = journal["items"][12+i]["local"]
        assert graph_counts(source["axis"])[2]==1 and r["mode"]=="relaxed arc"
        arc = r["change"]
        pressure = math.fsum(r["weights"])/denom if denom else .25
        peak = max(max(scores.edge(chosen[j],chosen[i],False)) for j in range(4) if j!=i)
        assert arc["load"]==dict(pressure=pressure,peak=peak)
        assert arc["missing"]==sum(h==0 for h,_,_ in source["missing"])
        check_change(source["axis"],target["axis"],arc,signal[i],
                     adjust=lambda points,proof:adjustment(points,proof,r["amount"]))


def reliance(trace,items,misses,panels,density):
    """Apply only necessary exclusions to the completed screening passes."""
    from verify_collective_transaction import encode
    pairs = list(combinations(range(4),2))
    assert np.shape(density)==(2,6,2)
    failed = {k:[name for name in ("full","supplement") if panels[name]["pairs"][k]["flags"]]
              for k in range(6)}
    for k in failed:
        assert all(list(panels[m]["pairs"][k]["pair"])==list(pairs[k]) for m in panels)
        failed[k].extend(f"axis-{d}" for d,v in enumerate(density) if max(v[k])>.74)
    lost = sorted(set(i for i,*_ in misses))
    chosen = trace["choice"]["tags"]
    groups = [z["tags"] for z in trace["survival"] if z["status"]=="passed"]
    assert len(groups)==trace["all"]["complete"]["supported"]
    records = []
    for group in groups:
        fixed = {i for i,k in enumerate(group) if k==chosen[i]}
        nodes = sorted(fixed.intersection(lost))
        edges = [dict(pair=p,panels=failed[k]) for k,p in enumerate(pairs)
                 if failed[k] and set(p)<=fixed]
        records.append(dict(tags=group,fixed=sorted(fixed),support=nodes,collisions=edges,
                            submitted=list(group)==list(chosen),excluded=bool(nodes or edges)))
    slots = []
    for i in range(4):
        pool = sorted({g[i] for g in groups})
        slots.append(dict(tags=pool,states=len({encode(items[k]["export"]["state"]) for k in pool}),
                          keys=len({encode(items[k]["local"]["key"]) for k in pool})))
    return dict(slots=slots,groups=records,
                unresolved=sum(not z["submitted"] and not z["excluded"] for z in records))
