"""Independent reconstruction of starts, row indexing, search choices and transactions."""
from hashlib import sha256
from itertools import combinations,product
import json
import math
import os
from pathlib import Path
import sys

import numpy as np

from feasibility_observations import d,q,t
from response_audit import read,save
from verify_joint_feasibility import saved
from verify_worker_inputs import sources
from verify_transform_transfer import panel

ARMS = ["A","B","C","P","H"]
PAIRS = list(combinations(range(4),2))
IDENTITY = [0,1,2,3]
ORDER = [2,0,3,1]


def encode(x):
    return json.dumps(x,allow_nan=False,sort_keys=True,separators=(",",":")).encode()


def sealed_requests(root):
    spec = read(root/"starts.json")
    assert set(spec)=={"entropy","requests"}
    streams = [spec["entropy"][i:i+32] for i in range(0,128,32)]
    assert len(bytes.fromhex(spec["entropy"]))==64 and len(set(streams))==4
    assert list(spec["requests"])==ARMS
    manifest = read(root/"sealed.json")
    assert len(manifest)==44
    for name,digest in manifest.items():
        assert sha256((root/name).read_bytes()).hexdigest()==digest
    for k,arm in enumerate(ARMS):
        expected = dict(method="linear" if arm=="H" else "poll",basis=streams[2 if k==1 else 0],
                     initial=streams[3 if k in (1,2) else 1],order=ORDER if arm=="P" else IDENTITY)
        assert spec["requests"][arm]==expected
        if arm!="H":
            assert arm+"/search/choices.png" in manifest
        for part in ("receipt.json","response.json","pixels.npz","GALLERY.md","controls.png",
                     "generated-axes.png","raw-controls.png","minimized-controls.png"):
            assert arm+"/search/"+part in manifest
    return spec["requests"]


def initial(root,*,measured_at=None):
    requests = sealed_requests(root)
    index = read(root/"index.json")
    assert index["arms"]==ARMS
    views = ["axis"]+[f"{s}/{kind}" for s in (14,18,24) for kind in ("raw","minimized")]
    rows = [[i,j,c,x,y] for i,j in PAIRS for c in views for x,y in
            product(range(33 if c!="axis" else 1),repeat=2)]
    assert rows==index["rows"] and len(rows)==39210 and index["layers"]==t.LAYER.tolist()
    assert np.array_equal(index["phases"],t.PHASES) and np.array_equal(index["transforms"],d.GRID)
    assert len(set(t.PHASES))==33 and len(d.GRID)==1200
    request = read(Path(__file__).parent/"response-audit-request.json")
    if measured_at is None:
        assert request["mode"]=="collective-four"
        measured_at = dict(source=request["source_commit"],request=os.environ["GITHUB_SHA"],
                           run=os.environ["GITHUB_RUN_ID"])
    else:
        assert request["mode"]=="sealed-recovery"
    assert measured_at=={k:index[k] for k in ("source","request","run")}
    panel(read(root/"transfer.json"))
    return requests,rows


def table(journal):
    store = journal["table"]
    assert len(store["records"])==store["units"]<=1295
    assert store["directed_scores"]==2400*store["units"]
    assert journal["cost"]==sum(x["phases"] for x in journal["items"])<=36
    keys = set()
    values = {}
    for r in store["records"]:
        u,v = tuple(r["left"]),tuple(r["right"])
        assert u[1]==v[1] and u[0]!=v[0] and (u,v) not in values
        for key in (u,v):
            tag,c,h = key
            assert 0<=tag<len(journal["items"]) and 0<=c<7
            assert 0<=h<(journal["items"][tag]["phases"] if c else 1)
            keys.add(key)
        assert len(r["maxima"])==len(r["transforms"])==len(r["ties"])==2
        assert all(0<=n<1200 for n in r["transforms"])
        assert all(1<=a<=b<=1200 for a,b in r["ties"])
        assert all(0<=v<=1+1e-12 for v in r["maxima"])
        values[u,v] = values[v,u] = max(r["maxima"])
    assert len(keys)*1200==store["transformed_clouds"]
    def scores(tags,full=False):
        widths = [journal["items"][k]["phases"] if full else 1 for k in tags]
        return np.array([values[(tags[i],c,h),(tags[j],c,g)] for i,j in PAIRS
            for c in range(7) for h,g in product(range(widths[i] if c else 1),range(widths[j] if c else 1))])
    def edge(i,j,full):
        return np.asarray([values[(i,c,h),(j,c,g)] for c in range(7)
                           for h,g in product(range(2 if full and c else 1),repeat=2)])
    scores.edge = edge
    # Retain the audit trail of unobserved nominal edges too. All seven
    # channels of a requested edge must exist in both directions.
    scores.edges = {tuple(sorted((u[0],v[0]))) for u,v in values if u[2]==v[2]==0}
    if all(z["local"] is not None for z in journal["items"]):
        for i,j in scores.edges:
            assert edge(i,j,False).shape==(7,)
    return scores


def coupling(options,curves):
    """A lower bound from each measured edge and the joint minimum over the same choices."""
    local = [not any(x["local"]) for x in options]
    peaks = np.asarray(curves)
    assert peaks.shape==(len(local),6)
    assert np.array_equal(peaks.max(1),[x["peak"] for x in options])
    def domain(v):
        if not len(v):
            return None
        possible = v.min(0)
        whole = v.max(1).min()
        return dict(choices=len(v),edge_minima=possible,joint=whole,
                    conflict_only=bool(possible.max()<=.74<whole),
                    impossible_edges=np.flatnonzero(possible>.74))
    return dict(all=domain(peaks),screened=domain(peaks[local]))


def graph_counts(graph):
    """Independently recompute incidence of one connected program."""
    adjacency = [set() for _ in graph["nodes"]]
    for i,j in graph["edges"]:
        assert i!=j and j not in adjacency[i]
        adjacency[i].add(j)
        adjacency[j].add(i)
    used = {0}
    queue = [0]
    while queue:
        k = queue.pop()
        for i in adjacency[k]-used:
            used.add(i)
            queue.append(i)
    assert len(used)==len(adjacency)
    return (sum(len(a)==1 for a in adjacency),sum(len(a)>2 for a in adjacency),
            len(graph["edges"])+1-len(used))


def growth_proof(before,after,edit,join):
    tips,hubs,cycles = graph_counts(before)
    opened = int(not tips)
    n = edit["outlets"]
    assert n in (1,2) and n==(2 if tips==2 and hubs==cycles==0 else 1)
    assert edit["action"]==("join" if join else "branch") and len(edit["link"])>0
    assert edit["inserted"]==bool(opened) and .68<=edit["contraction"]<=1.
    assert graph_counts(after)==(tips+opened+(-n if join else n),
                                hubs+opened+n,cycles+(n if join else 0))


def contrast_groups(expanded):
    # Two 3 x 3 tables using identical anchor, sites, score rows and screen.
    # The remaining eight combinations mix operators across the two sites.
    reach = {v for v in expanded if all(k<20 for k in v)}
    growth = {v for v in expanded if all(k<16 or k>=20 for k in v)}
    mixed = set(expanded)-reach-growth
    assert len(reach)==len(growth)==9 and len(reach&growth)==1 and len(mixed)==8
    return dict(reach=reach,growth=growth,mixed=mixed)


def inspect_competition(reply,folder,scores,compare=False,reopen=False,routing=False,*,bending=False,relaxing=False,economic=False,reserve=False):
    log = reply["journal"]
    items = log["items"]
    priority = reply["activation"]["coefficients"]
    assert log["cost"]==35
    if routing:
        assert reopen and len(items)==20 and len(log["events"])==5
    else:
        assert len(items)==24 and len(log["events"])==8
    assert all(not any(name in path for name in ("opportunity_observations",
               "feasibility_observations","branch_observations","collective_audit",
               "placement_transfer")) for path in reply["imports"])
    for k,z in enumerate(items):
        record,r = z["export"],z["local"]
        assert record["number"]==k and ((k>=16 and not routing) or record["identity"]==k%4)
        assert record["physical"]["bad"]+record["physical"]["legacy"]==r["bad"]
        assert record["state"]["graph"]==r["axis"]
        assert z["phases"] in (1,2) and z["phases"]==len(r["margins"])
        assert r["score"]==[len(r[key]) for key in ("bad","unresolved","missing")]
        assert r["key"] is not None or r["unresolved"]
        losses = set()
        for h,j,reasons in r["losses"]:
            assert 0<=h<z["phases"] and 0<=j<3 and reasons
            for stage,_ in reasons:
                for c,name in enumerate(("raw","minimized")):
                    if stage==name or stage in ("ink","filtered","normalized","threshold"):
                        losses.add((h,j,c))
        assert losses==set(map(tuple,r["missing"]))

    def row(tags,known=(),measured=(),present=None):
        data = [items[k]["local"] for k in tags]
        defects = [len(x["bad"])+len(x["unresolved"])+
                   sum(bool(k in known or h==0) for h,j,c in x["missing"])
                   for k,x in zip(tags,data,strict=True)]
        same = sum(x["key"]==y["key"] for x,y in combinations(data,2))
        margins = [min(x["margins"]) if k in known else x["margins"][0]
                   for k,x in zip(tags,data,strict=True)]
        m = min(margins)
        # Zero is a lower bound on these nonnegative scores. It is never
        # stored as a measurement. Check declared coverage in each protocol.
        parts = []
        for a,b in combinations(tags,2):
            e = tuple(sorted((a,b)))
            if e not in (scores.edges if present is None else present):
                assert reopen and (routing or max(tags)<16) and e not in measured
                parts.append(np.zeros(7))
            else:
                parts.append(scores.edge(a,b,e in measured))
        v = np.concatenate(parts)
        peak = v.max()
        over = np.maximum(0.,v-.74)
        radial = max(items[k]["export"]["physical"]["radial"] for k in tags)
        key = [max(defects),sum(defects),same,max(over),math.fsum(over),
               max((peak-.74)/.74,-m),peak,-m,radial,math.fsum(v)]
        tie = sorted((priority[i],k//4 if routing or k<16 else k//2-4) for i,k in enumerate(tags))
        return dict(tags=tags,key=key,peak=peak,flags=int((v>.74).sum()),margin=m,
                    local=defects+[same],tie=tie,edges=[p.max() for p in parts])

    def rank(v):
        return v["key"],v["tie"]

    def detail(v):
        return {k:x for k,x in v.items() if k!="tie"}

    def report(records):
        possible = [v for v in records if v["peak"]<=.74]
        clean = [v for v in possible if not any(v["local"])]
        return dict(best=detail(min(records,key=rank)),clear=len(possible),supported=len(clean),
                    bounds=coupling(records,[v["edges"] for v in records]))

    def step(event,old,best):
        assert event["start"]==list(old) and event["selected"]==list(best["tags"])
        assert event["key"]==best["key"]
        before,after = scores(old)>.74,scores(best["tags"])>.74
        assert event["new"]==np.flatnonzero(after&~before).tolist()
        assert event["repaired"]==np.flatnonzero(before&~after).tolist()
        return best["tags"]

    groups = list(product(*(range(i,16,4) for i in IDENTITY)))
    ratings = {k:row(k) for k in groups}
    current = greedy = tuple(IDENTITY)
    trace = []
    seen = set()
    required = set(PAIRS)
    for h,event in enumerate(log["events"][:3],1):
        tags = list(range(4*h,4*h+4))
        assert event["trial"]==tags and event["greedy_from"]==list(greedy)
        entries = [v for k,v in ratings.items() if max(k)<4*(h+1)]
        assert len(entries)==(h+1)**4
        count = len(entries)
        if reopen:
            # Reconstruct the least (worst, total) defect tuple without
            # using the constructor's per-slot elimination.
            first_two = min(v["key"][:2] for v in entries)
            seen.update(v["tags"] for v in entries if v["key"][:2]==first_two)
            required.update(tuple(sorted(e)) for k in seen for e in combinations(k,2))
            assert required<=scores.edges
            assert len(seen)==event["choices"]
            entries = [v for v in entries if v["tags"] in seen]
        else:
            assert event["choices"]==count
        short = [v for v in entries if all(k in (greedy[i],tags[i]) for i,k in enumerate(v["tags"]))]
        assert 1<=len(short)<=16 and (reopen or len(short)==16)
        if reopen:
            assert min(v["key"][:2] for v in short)==first_two
        first,second = min(entries,key=rank),min(short,key=rank)
        current = step(event,current,first)
        if bending and h==2:
            if relaxing:
                from verify_shoulder_relaxation import verify
            else:
                from verify_conflict_bending import verify
            assert routing and log["events"][2]["start"]==list(current)
            verify(reply,required,scores)
        greedy = second["tags"]
        assert list(greedy)==event["greedy"] and second["key"]==event["greedy_key"]
        trace.append(dict(wave=h,domain=count,nominal_edges=len(required) if reopen else None,
                     all=report(entries),retained_one=report(short),
                     new=len(event["new"]),repaired=len(event["repaired"])))
    def links(tags):
        return {tuple(sorted(pair)) for pair in combinations(tags,2)}

    def ordinal(k):
        return priority[items[k]["export"]["identity"]]

    if routing:
        from verify_routing import review
        return review(reply,folder,scores,trace,current,required,row,step,rank,detail,report,
                      economic=economic,reserve=reserve)
    anchor = current
    anchor_edges = links(anchor)
    base = row(anchor,anchor,anchor_edges)
    panel = scores(anchor,True).reshape(6,25)
    total = [math.fsum(v-.74 for p,values in zip(PAIRS,panel,strict=True) if i in p
                      for v in values if v>.74) for i in IDENTITY]
    sums = math.fsum(total)
    loads = [v/sums if sums else 0. for v in total]
    def importance(p):
        return (sum(base["local"][i] for i in p),base["edges"][PAIRS.index(p)],
                sum(total[i] for i in p),sorted(priority[i] for i in p))
    sites = sorted(max(PAIRS,key=importance),key=priority.__getitem__)
    if reopen:
        assert required=={e for e in scores.edges if max(e)<16}
        from verify_reopened import review
        return review(reply,folder,scores,trace,anchor,base,sites,loads,groups,
                      row,step,rank,detail,report)
    domains = [[k] for k in anchor]
    neighborhood = {anchor:row(anchor,anchor)}
    scans = []
    for wave,e in enumerate(log["events"][3:7]):
        assert e["anchor"]==list(anchor) and e["sites"]==sites and e["loads"]==loads
        assert e["trial"]==[16+2*wave,17+2*wave] and len(e["edits"])==2
        for slot,k,edit in zip(sites,e["trial"],e["edits"],strict=True):
            assert items[k]["export"]["identity"]==slot
            assert edit["pressure"]==loads[slot]
            loss = float(bool(items[anchor[slot]]["local"]["missing"]))
            assert edit["observed_loss"]==loss
            if compare and wave>=2:
                growth_proof(items[anchor[slot]]["local"]["axis"],items[k]["local"]["axis"],
                             edit,wave==3)
            else:
                if compare:
                    expect = 2*wave-1
                elif wave<3:
                    expect = wave-1
                else:
                    profile = [min((r for t,r in neighborhood.items() if t[slot]==label),key=rank)
                               for label in domains[slot][1:]]
                    expect = -.5 if rank(profile[0])<rank(profile[2]) else .5
                assert edit["step"]==expect and edit["paths"]
            domains[slot].append(k)
        neighborhood = {k:row(k,anchor) for k in product(*domains)}
        assert e["choices"]==len(neighborhood)==(wave+2)**2
        current = step(e,current,min(neighborhood.values(),key=rank))
        scans.append(report(list(neighborhood.values())))
    final = log["events"][-1]
    assert final["anchor"]==list(anchor)
    ordered = sorted(neighborhood.values(),key=rank)
    extra = list(dict.fromkeys(v["tags"][i] for v in ordered
            for i in sorted(IDENTITY,key=priority.__getitem__) if v["tags"][i]>=16))[:7]
    assert extra==final["shifted"] and len(extra)==7
    shifted = set(extra)|set(anchor)
    assert shifted=={k for k,z in enumerate(items) if z["phases"]==2}
    available = [k for k in neighborhood if set(k)<=shifted]
    assert len(available)==20
    edges = set(anchor_edges)
    target = None
    first = None
    assert len(final["requests"])==13
    for item in final["requests"]:
        if first is None or links(first)<=edges:
            candidates = (row(k,shifted,edges) for k in available if links(k)-edges)
            chosen = min(candidates,key=rank)
            target = chosen["tags"]
            if first is None:
                first = target
        assert list(target)==item["target"]
        proof = row(target,shifted,edges)
        assert proof["key"]==item["lower"]
        def risk(edge):
            return scores.edge(*edge,False).max(),sorted(ordinal(k) for k in edge)
        choice = max(links(target)-edges,key=risk)
        assert list(choice)==item["edge"]
        edges.add(choice)
    assert log["table"]["units"]==1294 and len(edges)==19
    assert sorted(edges)==list(map(tuple,final["known"]))
    candidates = {k:row(k,shifted,edges) for k in neighborhood}
    results = sorted((candidates[k] for k in available if links(k)<=edges),key=rank)
    choices = [list(v["tags"]) for v in results]
    assert len(choices)>=2 and choices==final["tested"] and list(first) in choices
    win = results[0]
    current = step(final,current,win)
    assert reply["result"]["final"]==list(current)
    assert np.array_equal(reply["result"]["measured"],scores(current,True))
    assert [items[k]["export"]["state"] for k in current]==reply["final"]
    guards = read(folder/(folder.name+"-guards.json"))
    for i,k in enumerate(current):
        info = items[k]["local"]
        assert info["key"]==guards["axes"][i]["key"]
        absent = np.argwhere(~np.array(guards["kept"][i][0]))
        assert absent.tolist()==[[j,c] for h,j,c in info["missing"] if not h]
    # Account even for incomplete choices. Added observations can only
    # increase a lexicographic lower bound. No missing score counts as a pass.
    expanded = list(neighborhood)
    groups.extend(k for k in expanded if k!=anchor)
    assert len(groups)==len(set(groups))==280
    nominal = np.stack([scores(k) for k in groups])
    origin = scores(IDENTITY)>.74
    lower = {k:row(k,shifted,edges) for k in groups}
    unfinished = [k for k in groups if not links(k)<=edges]
    def uncertainty(keys):
        pending = [lower[k] for k in keys]
        possible = [v for v in pending if not any(v["local"]) and v["peak"]<=.74]
        better = [v for v in pending if rank(v)<rank(win)]
        return dict(incomplete=len(pending),could_clear=len(possible),could_outrank=len(better),
                    best_bound=detail(min(pending,key=rank)) if pending else None)
    fresh = {k:row(k) for k in groups}
    np.savez_compressed(folder/"crossings.npz",tags=np.asarray(groups),values=nominal,
         defects=np.stack([v["local"] for v in fresh.values()]),
         ranking=np.stack([v["key"] for v in fresh.values()]),
         partial=np.stack([v["key"] for v in lower.values()]),
         tested_edges=np.array([len(links(k)&edges) for k in groups]),
         new=(nominal>.74)&~origin,repaired=(nominal<=.74)&origin,
         finalists=np.asarray(choices),crossed=np.stack([scores(k,True) for k in choices]))
    def changed(k):
        return [slot for slot in sites if k[slot]!=anchor[slot]]
    counts = [[fresh[k] for k in expanded if changed(k)==sel] for sel in ([],sites[:1],sites[1:],sites)]
    assert list(map(len,counts))==[1,4,4,16]
    assert np.array_equal(scores(current,True),reply["result"]["measured"])
    before = scores(anchor,True)>.74
    after = scores(current,True)>.74
    metrics = dict(waves=trace,sites=sites,loads=loads,anchor=detail(base),scans=scans,
                   nominal=[report(v) for v in counts],support=report([row(k,shifted) for k in available]),
                   finalists=[detail(v) for v in results],decision=report(results),
                   uncertainty=uncertainty(unfinished),
                   block=uncertainty([k for k in unfinished if k in neighborhood]),
                   new=np.flatnonzero(after&~before),repaired=np.flatnonzero(before&~after),
                   fixed=[i for i,p in enumerate(PAIRS) if all(current[j]==anchor[j] for j in p)])
    for i in metrics["fixed"]:
        assert np.array_equal(scores(anchor,True).reshape(6,25)[i],scores(current,True).reshape(6,25)[i])
    if compare:
        contrasts = {}
        for operator,pool in contrast_groups(expanded).items():
            keys = [k for k in expanded if k in pool]
            completed = [candidates[k] for k in keys if links(k)<=edges]
            displaced = [row(k,shifted) for k in keys if set(k)<=shifted]
            pending = [k for k in keys if k in unfinished]
            contrasts[operator] = dict(nominal=report([fresh[k] for k in keys]),
                supported_after_shift=report(displaced) if displaced else None,
                complete=report(completed) if completed else None,
                pending=uncertainty(pending))
        metrics["contrasts"] = contrasts
        # A blocked option can be individually viable. Isolate its incident
        # scores both next to the unchanged site and conditioned on any partner.
        response = []
        for k in range(16,24):
            i = items[k]["export"]["identity"]
            other, = [j for j in sites if j!=i]
            matches = [t for t in expanded if t[i]==k]
            single, = [t for t in matches if t[other]==anchor[other]]
            assert len(matches)==5
            response.append(dict(tag=k,site=i,operation=items[k]["export"].get("operation"),
                single=detail(fresh[single]),with_partner=report([fresh[t] for t in matches]),
                shifted=k in shifted,local=items[k]["local"]["score"]))
        metrics["response"] = response
    return metrics,scores(current)


def sealed_reply(folder,request):
    search = folder/"search"
    receipt = read(search/"receipt.json")
    reply = read(search/"response.json")
    assert receipt["exact"] and reply["input"]==request
    for side in ("first","second"):
        r = receipt[side]
        assert r["input_sha256"]==sha256(encode(request)).hexdigest()
        assert r["response_sha256"]==sha256(encode(reply)).hexdigest()
        assert 0<r["seconds"]<=45
    assert reply["denied"]==["checkout","directory","process","socket"]
    assert all("results/" not in s and (s.endswith((".py",".pyc")) or
            s=="experiments/canonical-skeleton/config.json") for s in reply["imports"])
    pinned = sources(reply["imports"])
    assert encode(reply["empty"])==t.f.wire([q.serial(s) for s in q.joint_empty()]).encode()
    a = reply["activation"]
    theta = np.array(a["coefficients"])
    gram = theta@theta.T
    assert a["rank"]==np.linalg.matrix_rank(theta)==3 and np.linalg.norm(theta.sum(0))<1e-12
    assert theta.shape==(4,3) and np.max(abs(gram-a["gram"]))<1e-12
    assert np.allclose(gram,(np.eye(4)-.25)*np.trace(gram)/3,rtol=0,atol=1e-12)
    log = reply["journal"]
    items = log["items"]
    assert all(z["export"]["state"]["graph"]["edges"] for z in items)
    assert all(len(z["export"]["state"]["graph"]["edges"])==4 for z in items[:4])
    assert log["frames"][0]==["collective",IDENTITY,0]
    return reply,receipt,pinned,table(log)


def inspect_trace(arm,folder,request):
    reply,receipt,pinned,scores = sealed_reply(folder,request)
    log = reply["journal"]
    items = log["items"]
    search = folder/"search"
    baseline = scores(IDENTITY)
    trace = []
    if arm=="H":
        assert not log["events"] and log["cost"]==len(items)==36 and log["table"]["units"]==1050
        r = reply["result"]
        assert np.array_equal(baseline,r["start"]) and r["selected"]=="joint"
        assert np.max(abs(baseline+np.array(r["finite"])@r["solutions"]["joint"]-r["predicted"]))<=1e-12
        # The score record contains all 16 central secants and the diagonal interactions.
        finite = np.zeros((42,16))
        for k in range(4):
            single = []
            for step in range(8):
                tags = IDENTITY.copy()
                tags[k] = 4+4*step+k
                single.append(scores(tags))
            finite[:,4*k:4*k+4] = (np.array(single[::2])-np.array(single[1::2])).T/2
        assert np.array_equal(finite,r["finite"]) and np.linalg.matrix_rank(finite)==r["rank"]
        assert np.flatnonzero(~finite.any(axis=0)).tolist()==r["flat"]
        estimate = np.asarray(r["predicted"])
        assert np.max(np.abs(r["solutions"]["joint"]))<=1+1e-8
        assert np.all(estimate[baseline<=.74]<=.74+1e-8)
        trace = dict(rank=r["rank"],flat=r["flat"],nonadditive=np.max(abs(np.array(r["diagonal_mixed"]))))
    else:
        from verify_routing import verify_optical
        for item in items:
            verify_optical(item)
        assert not any("verify_connectivity" in p or "verify_apertures" in p or
                       "verify_open_sweep" in p or "verify_turn_pixels" in p for p in reply["imports"])
        from verify_connectivity import recount
        assert not any("verify_conflict_bending" in p for p in reply["imports"])
        assert "experiments/canonical-skeleton/conflict_bending.py" in pinned
        assert not any("verify_shoulder_relaxation" in p for p in reply["imports"])
        assert "experiments/canonical-skeleton/shoulder_relaxation.py" in pinned
        assert "experiments/canonical-skeleton/completion_order.py" in pinned
        assert not any("verify_completion_order" in p or "verify_bridges" in p for p in reply["imports"])
        assert "experiments/canonical-skeleton/terminal_reserve.py" in pinned
        assert not any("verify_terminal_reserve" in p or "verify_stability" in p or
                       "stability_evidence" in p for p in reply["imports"])
        assert "experiments/canonical-skeleton/development_stability.py" in pinned
        assert "stability" in log["events"][-1]
        assert log["events"][-1]["policy"]=="contact motion"
        assert "experiments/canonical-skeleton/contact_motion.py" in pinned
        assert "experiments/canonical-skeleton/accessible_branches.py" in pinned
        assert "experiments/canonical-skeleton/filled_area.py" in pinned
        for name in ("live_purchases","shared_purchases","path_torque"):
            assert "experiments/canonical-skeleton/"+name+".py" in pinned
        assert not any("verify_live_purchases" in p or "verify_shared_purchases" in p or
                       "purchase_study" in p for p in reply["imports"])
        assert {"certificate","allowance"}<=log["events"][-1].keys()
        assert not any("verify_filled_area" in p or "verify_turn_distribution" in p
                       or "turn_evidence" in p for p in reply["imports"])
        assert not any(any(name in p for name in ("verify_path_torque","turn_distribution",
                       "live_targets","repair_study","repair_targets")) for p in reply["imports"])
        assert all("distribution" not in e for e in log["events"][-1]["edits"])
        assert all("allocation" in e for e in log["events"][2]["edits"])
        assert not any(any(name in p for name in ("verify_contact_motion",
                       "verify_accessible_branches","placement_coverage","placement_panels",
                       "dependence_cuts")) for p in reply["imports"])
        trace,estimate = inspect_competition(reply,folder,scores,reopen=True,routing=True,
                                            bending=True,relaxing=True,economic=True,reserve=True)
        from verify_filled_area import verify as check_area
        from verify_path_torque import verify as check_torque
        check_torque(log,trace)
        trace["area"] = check_area(log,trace)
        trace["recount"] = recount(search,log)
    return reply,dict(pinned=pinned,renders=log["cost"],units=log["table"]["units"],seconds=receipt["first"]["seconds"],
             replay=receipt["second"]["seconds"],initial=baseline,trace=trace,nominal_estimate=estimate)


def align(values,order):
    """Express directional scores or choices in the pre-permutation labeling."""
    assert values.shape==(6,6535,2) and sorted(order)==IDENTITY
    result = np.empty_like(values)
    for no,(i,j) in enumerate(PAIRS):
        p,r = order.index(i),order.index(j)
        v = values[PAIRS.index(tuple(sorted((p,r))))]
        if p<r:
            result[no] = v
        else:
            result[no,0] = v[0,::-1]
            result[no,1:] = v[1:].reshape(6,33,33,2).transpose(0,2,1,3)[...,::-1].reshape(-1,2)
    return result


def turnover(left,right):
    a,i = left
    b,j = right
    v,w = a.max(-1),b.max(-1)
    x,y = a.argmax(-1),b.argmax(-1)
    first = np.take_along_axis(i,x[...,None],axis=-1)[...,0]
    second = np.take_along_axis(j,y[...,None],axis=-1)[...,0]
    return dict(changed=np.flatnonzero((x!=y)|(first!=second)),
           directions=np.flatnonzero(x!=y),new=np.flatnonzero((v<=.74)&(w>.74)),
           removed=np.flatnonzero((v>.74)&(w<=.74)),increased=np.flatnonzero(w>v))


def observed(folder,stem,rows):
    with np.load(folder/(stem+".npz"),allow_pickle=False) as f:
        values,choices,reverse,win,scores = [f[k] for k in ("directed","choices","reverse","transform","values")]
    assert values.shape==choices.shape==(6,6535,2) and np.array_equal(values.max(-1),scores)
    assert np.array_equal(reverse,values.argmax(-1))
    with np.load(folder/(stem+"-verified.npz"),allow_pickle=False) as f:
        assert np.array_equal(scores>.74,f["dense"]>.74)
        for key in ("maxima","selected"):
            assert np.max(abs(values-f[key]))<=1e-12 and np.array_equal(values>.74,f[key]>.74)
    info = read(folder/"measurement.json")["panels"][stem]
    for k,item in info["witnesses"].items():
        i,j = item["source"],item["target"]
        h,u = item["phases"]
        p = sorted((i,j))
        key = p+[item["channel"]]+([h,u] if i<j else [u,h])
        loc = rows.index(key)
        pair,col = divmod(loc,6535)
        assert col>0 and reverse[pair,col]==(i<j)
        assert item["transform"]==win[pair,col] and item["score"]==scores[pair,col]
        assert item["arm"]==folder.name
        if k=="witnesses":
            assert item["score"]==scores[:,1:].max()
        else:
            assert k==f"pair-{p[0]}-{p[1]}" and item["score"]==scores[pair,1:].max()
        assert (folder/(("" if stem=="full" else "held-")+k+".png")).stat().st_size>0
    assert len(info["witnesses"])==7
    flat = scores.ravel()
    sizes = np.array([max(x,y) if ch!="axis" else -1 for i,j,ch,x,y in rows])
    masks = dict(axis=sizes==-1,first=(sizes>=0)&(sizes<5),nine=(sizes>=0)&(sizes<9),
                 additional=sizes>=9,full=sizes>=-1)
    reports = {k:dict(count=int(v.sum()),peak=float(flat[v].max()),flags=int((flat[v]>.74).sum()))
               for k,v in masks.items()}
    reports["pairs"] = [dict(pair=p,peak=z.max(),flags=(z>.74).sum(),row=rows[6535*i+z.argmax()],
                       transform=win[i,z.argmax()],reverse=reverse[i,z.argmax()])
                       for i,(p,z) in enumerate(zip(PAIRS,scores,strict=True))]
    return (values,choices),reports,flat[sizes<=0]


def transaction(folder,verdict):
    origin = (folder.parent/"empty.json").read_bytes()
    assert origin==saved([dict(state=q.serial(z),path="") for z in q.joint_empty()])
    candidate = (folder/"transaction/staged.json").read_bytes()
    result = (folder/"transaction/result.json").read_bytes()
    assert candidate==saved(read(folder/(folder.name+".json"))) and candidate!=origin
    for field,blob in (("original",origin),("staged",candidate),("result",result)):
        assert sha256(blob).hexdigest()==verdict[field]
        t.reload_bytes(blob)
    proof = read(folder/"restart.json")
    flags = [len(proof["panels"][k]["failed"]) for k in ("full","supplement")]
    assert flags==[verdict["ordinary"],verdict["held"]]
    ok = proof["guards"] and proof["support"] and proof["density"]["passed"] and not any(flags)
    assert verdict["replace"]==ok and result==(candidate if ok else origin)
    return ok


def mapped(reply):
    items = reply["journal"]["items"]
    order = reply["input"]["order"]
    def invert(tags):
        return [items[tags[order.index(i)]]["export"]["state"] for i in range(4)]
    result = [invert(IDENTITY)]
    for event in reply["journal"]["events"]:
        result.append(invert(event["selected"]))
    result.append([reply["final"][order.index(i)] for i in range(4)])
    return result


def purchase_history(event,tag,group):
    def edge(p):
        return tuple(sorted(map(tag,p)))
    proof = event["certificate"]
    base = event["allowance"]
    return (event["paid"],sorted(map(tag,event["blocked"])),proof["saved"],proof["charged"],
            group(proof["leader"]),sorted(map(edge,proof["skipped"])),
            [(edge(r["edge"]),group(r["leader"]),r["peak"],r["reuse"]) for r in proof["steps"]],
            base["count"],base["limit"],base["units"],base["key"],group(base["selected"]),
            list(map(group,base["tested"])),sorted(map(edge,base["known"])))


def search_parity(root):
    """Compare all probe states, developments and purchases after undoing labels."""
    def history(name):
        folder = root/name/"search"
        reply = read(folder/"response.json")
        journal = reply["journal"]
        order = reply["input"]["order"]
        def tag(k):
            return 4*(k//4)+order[k%4]
        def group(tags):
            return tuple(tag(tags[order.index(i)]) for i in IDENTITY)
        items = {tag(k):(z["export"]["state"],z["paths"],z["local"])
                 for k,z in enumerate(journal["items"])}
        keys = [(tag(k),h) for k,z in enumerate(journal["items"]) for h in range(z["phases"])]
        with np.load(folder/"pixels.npz",allow_pickle=False) as f:
            pixels = {k:f[k][sorted(range(len(keys)),key=keys.__getitem__)] for k in f.files}
        steps = [(group(e["selected"]),e["key"],
                  [group(v) for v in e.get("tested",[])],
                  [(group(p["target"]),sorted(map(tag,p["edge"]))) for p in e.get("requests",[])],
                  [list(map(tag,p["shifted"])) for p in e.get("batches",[])],
                  [(group(p["default"]),sorted(map(tag,p["alternative"])),p["finish_cost"])
                   for p in e.get("requests",[]) if "default" in p],
                  [(group(p["leader"]),p["lower"],p["cost"],p["bill"],p["improve"],
                    p["affordable"],p["reuse"]) for p in e.get("requests",[]) if "leader" in p])
                 for e in journal["events"]]
        edits = journal["events"][2]["edits"]
        steps.append([dict(edits[order.index(i)],**{
            k:[edits[order.index(i)][k][order.index(j)] for j in IDENTITY]
            for k in ("weights","samples")}) for i in IDENTITY])
        event = journal["events"][-1]
        if "certificate" in event:
            steps.append(purchase_history(event,tag,group))
        last = event["edits"]
        changes = []
        for i in IDENTITY:
            e = last[order.index(i)]
            if e["action"]=="terminal reserve":
                e = dict(e,source=tag(e["source"]),
                         **{k:[e[k][order.index(j)] for j in IDENTITY] for k in ("rivals","weights")})
            changes.append(e)
        # Motion contacts are stored in coefficient order, without slot labels.
        steps.append((changes,journal["events"][-1]["policy"]))
        selection = journal["events"][-1]["stability"]
        steps.append((group(selection["original"]),
                      [(group(r["tags"]),r["key"]) for r in selection["passes"]]))
        values = {}
        for r in journal["table"]["records"]:
            a,b = [(tag(k),c,h) for k,c,h in (r["left"],r["right"])]
            for n,p in enumerate(((a,b),(b,a))):
                values[p] = tuple(r[k][n] for k in ("maxima","transforms","ties","at_nominal"))
        return items,pixels,steps,values
    a,p,s,v = history("A")
    b,q0,t0,w = history("P")
    return dict(programs=a==b,steps=s==t0,directions=v==w,
           pixels=set(p)==set(q0) and all(np.array_equal(p[k],q0[k]) for k in p))


def check_submission(arm,reply,scores):
    log = reply["journal"]
    if arm=="H":
        assert not log["events"] and log["cost"]==36 and log["table"]["units"]==1050
        return None
    assert log["cost"]==35 and len(log["items"])==20
    tags = log["events"][-1]["selected"]
    assert len(tags)==4 and tags==reply["result"]["final"]
    assert all(0<=k<20 and k%4==i and log["items"][k]["phases"]==2
               for i,k in enumerate(tags))
    check_tags(arm,tags,tuple(reply["result"]["final"]))
    values = scores(tags,True)
    assert values.shape==(150,) and np.array_equal(values,reply["result"]["measured"])
    assert [log["items"][k]["export"]["state"] for k in tags]==reply["final"]
    return tags


def preflight(root):
    """Check sealed commitments before spending the independent challenge.

    Reuse exact table records only. A high score or a guard failure is a
    scientific outcome and cannot suppress or change any submission.
    """
    requests = sealed_requests(root)
    work = {}
    for arm in ARMS:
        reply,receipt,pins,scores = sealed_reply(root/arm,requests[arm])
        tags = check_submission(arm,reply,scores)
        log = reply["journal"]
        work[arm] = dict(tags=tags,projections=log["cost"],units=log["table"]["units"],
                         pinned=len(pins),digest=receipt["first"]["response_sha256"])
    checks = search_parity(root)
    result = dict(arms=work,parity=checks,starts=sha256((root/"starts.json").read_bytes()).hexdigest(),
                  seal=sha256((root/"sealed.json").read_bytes()).hexdigest())
    save(root/"preflight.json",result)
    assert all(checks.values())
    print("Preflight commitment",sha256((root/"preflight.json").read_bytes()).hexdigest(),flush=True)


def check_tags(arm,stored,reconstructed):
    """A JSON array and an in-memory product tuple preserve the same order."""
    assert arm in ARMS
    if arm=="H":
        assert stored is None and reconstructed is None
        return
    assert type(stored) is list and type(reconstructed) in (list,tuple)
    for tags in (stored,reconstructed):
        assert len(tags)==4 and all(type(k) is int and 0<=k<20 and k%4==i
                                    for i,k in enumerate(tags))
    assert stored==list(reconstructed)


def summarize(root,*,measured_at=None):
    requests,rows = initial(root,measured_at=measured_at)
    decisions = read(root/"transactions.json")
    measurements,history,groups = {},{},{}
    changes,arrays = {},{}
    accepted = []
    for arm in ARMS:
        folder = root/arm
        reply,log = inspect_trace(arm,folder,requests[arm])
        history[arm] = mapped(reply)
        order = requests[arm]["order"]
        metrics = {}
        groups[arm] = {}
        for stem in ("full","supplement"):
            (values,choices),metrics[stem],nominal = observed(folder,stem,rows)
            groups[arm][stem] = (align(values,order),align(choices,order))
            if stem=="full":
                guess = log["nominal_estimate"]
                if arm!="H":
                    assert np.max(abs(guess-nominal))<=1e-12 and np.array_equal(guess>.74,nominal>.74)
                log.update(nominal=nominal,error=np.max(abs(guess-nominal)),
                           missed=np.flatnonzero((guess<=.74)&(nominal>.74)),
                           false_alarm=np.flatnonzero((guess>.74)&(nominal<=.74)))
        if transaction(folder,decisions[arm]):
            accepted.append(arm)
        if arm!="H":
            from verify_shoulder_relaxation import reliance
            drops = read(folder/(arm+"-guards.json"))["misses"]
            density = read(folder/"restart.json")["density"]["maxima"]
            log["trace"]["reliance"] = reliance(log["trace"],reply["journal"]["items"],
                                                 drops,metrics,density)
        measurements[arm] = dict(**metrics,search=log)
    assert history["H"][0]==history["A"][0]
    assert history["A"][0]!=history["B"][0]!=history["C"][0] and history["C"][0]!=history["A"][0]
    checks = search_parity(root)
    early = read(root/"preflight.json")
    assert early["parity"]==checks and all(checks.values())
    for label in ("starts","seal"):
        name = "sealed.json" if label=="seal" else "starts.json"
        assert early[label]==sha256((root/name).read_bytes()).hexdigest()
    for arm in ARMS:
        search = measurements[arm]["search"]
        record = early["arms"][arm]
        assert record["digest"]==read(root/arm/"search"/"receipt.json")["first"]["response_sha256"]
        assert record["pinned"]==len(search["pinned"])
        assert [record["projections"],record["units"]]==[search["renders"],search["units"]]
        check_tags(arm,record["tags"],None if arm=="H" else search["trace"]["choice"]["tags"])
    equivariant = history["A"]==history["P"] and all(checks.values())
    for i,j in (("A","P"),("A","H"),("A","C"),("C","B"),("A","B")):
        fixed = [k for k in range(4) if history[i][-1][k]==history[j][-1][k]]
        for stem in ("full","supplement"):
            left,right = groups[i][stem],groups[j][stem]
            block = [n for n,(a,b) in enumerate(PAIRS) if a in fixed and b in fixed]
            u,v = left[0][block],right[0][block]
            error = float(np.max(abs(u-v),initial=0.))
            assert error<=1e-12 and np.array_equal(u>.74,v>.74)
            key = f"{i}-{j}-{stem}"
            delta = turnover(left,right)
            changes[key] = dict(fixed=block,error=error,**{c:len(z) for c,z in delta.items()})
            arrays.update({key+"-"+c:z for c,z in delta.items()})
    if equivariant:
        with (np.load(root/"A/A-audit-pixels.npz",allow_pickle=False) as a,
              np.load(root/"P/P-audit-pixels.npz",allow_pickle=False) as p):
            assert set(a)==set(p) and all(np.array_equal(a[k][ORDER],p[k]) for k in a)
        assert decisions["A"]["replace"]==decisions["P"]["replace"]
    for arm,group in groups.items():
        base = group["full"][0].max(-1)
        extra = group["supplement"][0].max(-1)
        rise = extra-base
        changes[arm] = dict(exceeded=int((rise>0).sum()),rise=float(rise.max()),row=int(rise.argmax()),
                            additional_flags=int(((extra>.74)&(base<=.74)).sum()))
        arrays[arm+"-raised"] = np.flatnonzero(rise>0)
    np.savez_compressed(root/"changes.npz",**arrays)
    save(root/"summary.json",measurements)
    save(root/"verification.json",dict(verified=True,accepted=accepted,equivariant=equivariant,search_parity=checks,
         replicated=equivariant and set(ARMS[:4])<=set(accepted),rows=39210*10,
         directional_maxima=784200,confirmed_winners=784200,changes=changes,
         status="structural diagnostic, subject to visual review"))


if __name__=="__main__":
    if not __debug__ or len(sys.argv)!=2:
        raise RuntimeError("verification requires assertions")
    summarize(Path(sys.argv[1]))
