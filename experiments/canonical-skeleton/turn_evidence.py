"""Read sealed masks only. A short path through one corner is not a branch."""
import numpy as np

import skeleton_geometry as sk
from verify_turn_pixels import inspect


def backtrack(mask):
    """Number of coordinate steps against endpoint progress, or unknown."""
    chains,points = sk._chains(mask)
    good = (len(chains)==1 and chains[0][0]!=chains[0][-1]
            and len(chains[0])==len(points)==len(set(chains[0])))
    status = inspect(mask)
    if not good:
        return None
    assert len(status["tips"])==2 and not status["junctions"] and not status["isolated"]
    v = np.diff(chains[0],axis=0)
    cost = int(np.minimum(np.maximum(v,0).sum(0),np.maximum(-v,0).sum(0)).sum())
    # Count the same coordinate crossings on the unordered foreground.
    # A diagonal is present only if neither adjacent orthogonal pixel is.
    y,x = np.nonzero(mask)
    p = np.pad(mask.astype(bool),1)
    up = p[y,x+1]
    left = p[y+1,x]
    vertical = int(up.sum())
    horizontal = int(left.sum())
    diagonal = int((p[y,x] & ~up & ~left).sum()+
                   (p[y,x+2] & ~up & ~p[y+1,x+2]).sum())
    assert horizontal+vertical+diagonal==len(y)-1
    a,b = status["tips"]
    assert horizontal+vertical+2*diagonal-sum(abs(u-v) for u,v in zip(a,b))==2*cost
    return cost


def rows(path,keys):
    with np.load(path,allow_pickle=False) as data:
        masks = {s:data[f"masks_{s}"] for s in (14,18,24)}
    assert all(len(z)==len(keys) for z in masks.values())
    readings = {}
    for i,(k,h) in enumerate(keys):
        readings.setdefault(k,[]).extend(
            dict(phase=h,size=s,raw=backtrack(z[i,0]),minimized=backtrack(z[i,1]))
            for s,z in masks.items())
    return readings


def report(folder,journal,trace,pairs):
    from response_audit import read
    from verify_collective_transaction import graph_counts
    items = journal["items"]
    event = journal["events"][-1]
    applied = {16+i for i,r in enumerate(event["edits"])
               if r.get("distribution",{}).get("applied")}
    contrast = trace.get("distribution")
    assert sorted(applied)==(contrast["tags"] if contrast else [])
    keys = [(k,h) for k,z in enumerate(items) for h in range(z["phases"])]
    assert len(keys)==35
    measurements = rows(folder/"search"/"pixels.npz",keys)
    controls = []
    for k in sorted(applied):
        old = event["start"][k%4]
        assert len(measurements[k])==len(measurements[old])==6
        def edge(tag,j):
            p = pairs.get(tuple(sorted((tag,j))))
            if p is None:
                return None
            return [p["nominal"],p["peak"] if p["stress"] is not None else None]
        def score(t):
            return items[t]["local"]["score"]
        rivals = [dict(tag=j,local=score(j),before=edge(old,j),after=edge(k,j))
                  for j in range(20) if j%4!=k%4]
        controls.append(dict(tag=k,source=old,local=score(k),prior=score(old),rivals=rivals,
                        incidence=graph_counts(items[k]["local"]["axis"])))
    # The audit arrays use separate slot and phase dimensions.
    chosen = event["selected"]
    audit = {}
    with np.load(folder/(folder.name+"-audit-pixels.npz"),allow_pickle=False) as data:
        for s in (14,18,24):
            masks = data[f"masks_{s}"]
            assert masks.shape[:3]==(4,33,2)
            for i,k in enumerate(chosen):
                if graph_counts(items[k]["local"]["axis"])!=(2,0,0):
                    continue
                for h,(raw,mini) in enumerate(masks[i]):
                    audit[i,h,s] = [backtrack(raw),backtrack(mini)]
    fits = read(folder/"turns.json")["rows"]
    assert len(fits)==len(audit)
    outcomes = []
    for r in fits:
        i,h,s = r["slot"],r["phase"],r["size"]
        raw,mini = audit.pop((i,h,s))
        if r["new"]:
            assert mini is None
        outcomes.append(dict(tag=chosen[i],phase=h,size=s,raw=raw,minimized=mini,
                        new=r["new"],fallback=r["fallback"],
                        turns=[p["turns"] for p in r["primitives"]]))
    assert not audit
    return dict(applied=controls,views=measurements,audit=outcomes)
