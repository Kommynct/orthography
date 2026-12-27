"""Decode all hidden variants again before any solver access."""
import resource
from time import perf_counter

import numpy as np

from feasibility_observations import d
import opportunity_observations as obs
from recovery_task import design, read_block
from response_audit import PAIRS, read, save
from verify_fork_repair import compare
import verify_opportunity as audit


def variants(out):
    spec = read_block(out)
    seed = bytes.fromhex(read(out/"batch/entropy.json")["bytes"])
    assert len(seed)==136
    plans = []
    for i,handles in enumerate((seed[60:92],seed[100:132])):
        for j,divide in enumerate((seed[22:26],seed[132:136])):
            plan = design(spec,seed[:22]+divide+seed[26:60]+handles+seed[92:100])
            if spec.get("experiment")=="R6":
                from physical_cross import displace
                plan = displace(plan,i,j)
            plans.append(plan)
    for i,p in enumerate(plans):
        assert p["slots"][0]==plans[i//2*2]["slots"][0]
        assert p["slots"][1]==plans[i%2]["slots"][1]
        assert p["slots"][2:]==plans[0]["slots"][2:] and p["order"]==plans[0]["order"]
        for a,b in zip(p["slots"],plans[0]["slots"],strict=True):
            assert a["before"]==b["before"]
    return plans


def selection(table,choice,guard=None):
    pairs = [(0,2),(0,3),(1,2),(1,3)]
    assert [z["pair"] for z in choice["options"]]==list(map(list,pairs))
    maxima = []
    for pair,item in zip(pairs,choice["options"],strict=True):
        x = table[PAIRS.index(pair)]
        assert len(x)==6535 and item["worst"]==x.argmax()
        assert item["peak"]==x.max() and item["flags"]==sum(x>.74)
        for label,n in (("nine",9),("seventeen",17)):
            assert item[label]==max(x[0],x[1:].reshape(6,33,33)[:,:n,:n].max())
        maxima.append(float(x.max()))
    qualified = [True]*4
    if guard is not None:
        qualified = []
        for i in range(4):
            info = guard["axes"][i]
            exp = guard["export"][i]
            target = [1,info["key"][1]]
            qualified.append(not info["uncertified"] and guard["nine"]["local"][i]["passed"]
                       and guard["topology"][i]["mismatches"]==0 and
                       exp["fine_topology"]==exp["topology"]==target and
                       not any(t[0]==i for t in guard["misses"]))
    assert choice["eligible_sites"]==qualified
    keep = [h for h,(i,k) in enumerate(pairs) if qualified[i] and qualified[k]]
    index = min(keep or range(len(pairs)),key=maxima.__getitem__)
    assert choice["selected"]==list(divmod(index,2))
    return index


def confirm(out,plan):
    begin = perf_counter()
    base,folder = out/"reference",out/"batch"
    index = read(folder/"index.json")
    src = read(base/"index.json")
    assert all(src[k]==index[k] for k in ("rows","phases","transforms","layer"))
    assert index["members"]==["A0","A1","B0","B1"]
    plans = variants(out)
    def inspect(group):
        switches = []
        for k,z in enumerate(group):
            site = k//2
            item = plans[(0,2,0,1)[k]]["slots"][site]
            audit.prescribed(z["s"],item["after"],True)
            switches.append([[list(12.+np.array(p)),bool(v)] for p,v in item["switches"]])
        return obs.guards(group,switches)
    records,group,guards,render = audit.prior.rebuild(folder,"batch",inspect)
    valid,kept = audit.inspect(guards)
    measurement = read(folder/"measurement.json")
    reused = 132-33*len({(k//2,audit.prior.saved([z])) for k,z in enumerate(records)})
    assert reused==measurement["reused_placements"]
    proof = d.verify([group],folder,expected_groups=1,within=True,phase_count=33,filename="full.npz")
    work = measurement["work"]
    assert proof["requests"]==work["point_requests"]==796 and proof["hits"]==work["cache_hits"]
    assert proof["transforms"]==work["directed_transform_scores"]
    with (np.load(folder/"full.npz",allow_pickle=False) as x,
          np.load(folder/"verified.npz",allow_pickle=False) as y,
          np.load(base/"full.npz",allow_pickle=False) as full):
        assert x["values"].shape==(6,6535)
        for a,b in (("values","dense"),("values","winner"),("directed","maxima"),("directed","selected")):
            compare(x[a],y[b])
        ties = x["tie_counts"]
        assert ties.shape==(6,6535,2,2) and 1<=ties.min()<=ties.max()<=1200
        assert np.all(ties[...,0]<=ties[...,1])
        chosen = selection(x["values"],measurement,guards)
        assert plan==plans[chosen]
        i,k = divmod(chosen,2)
        row = PAIRS.index((i,k+2))
        assert full["keys"][3].tolist()==[0,1,3,3]
        error = compare(x["directed"][row],full["directed"][3])
        names = [PAIRS.index((a,b)) for a in range(2) for b in range(2,4)]
        flips = {}
        for a,b in ((0,1),(0,2),(2,3),(1,3),(0,3)):
            u,v = names[a],names[b]
            reverse = x["reverse"][u]!=x["reverse"][v]
            change = reverse|(x["transform"][u]!=x["transform"][v])
            flips[f"{a}-{b}"] = dict(winners=np.flatnonzero(change),directions=reverse.sum())
        for no,(l,r) in enumerate(PAIRS):
            key = f"pair-{l}-{r}"
            w = measurement["panels"][key]
            a,b = w["source"],w["target"]
            h,g = w["phases"]
            assert sorted((a,b))==[l,r] and w["channel"]!="axis"
            row_id = [l,r,w["channel"],h,g] if a==l else [l,r,w["channel"],g,h]
            j = index["rows"].index(row_id)-6535*no
            assert x["values"][no,j]==w["score"]==x["values"][no,1:].max()
            assert x["transform"][no,j]==w["transform"] and x["reverse"][no,j]==(a==l)
            assert (folder/(key+".png")).stat().st_size
        tie_counts = (ties>1).sum((0,1,2))
        close = (abs(np.diff(x["directed"],axis=-1))<=1e-12).sum()
    target = read(base/"11.json")[:2]
    assert audit.prior.saved([records[i],records[k+2]])==audit.prior.saved(target)
    with (np.load(base/"11-audit-pixels.npz",allow_pickle=False) as a,
          np.load(folder/"batch-audit-pixels.npz",allow_pickle=False) as b):
        assert set(a)==set(b)
        response = {}
        for key in a:
            pixels = b[key]
            assert a[key][:2].tobytes()==pixels[[i,k+2]].tobytes()
            delta = np.count_nonzero(pixels[::2]!=pixels[1::2],axis=(-2,-1))
            assert delta.shape==((2,33) if key=="ink" else (2,33,2))
            response[key] = dict(positions=np.count_nonzero(delta,axis=1),
                                 changed_pixels=delta.sum(axis=1))
    save(folder/"verification.json",dict(verified=True,rows=39210,selected=chosen,
         directional_maxima=78420,confirmed_winners=78420,independent=proof,
         endpoint_discrepancy=error,response=response,retained=kept,whole_batch_eligible=valid,
         changes=flips,directional_ties=tie_counts,direction_gap_ties=close,
         render_seconds=render,seconds=perf_counter()-begin,
         peak_KiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss))
