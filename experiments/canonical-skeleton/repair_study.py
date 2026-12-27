"""Retrospective endpoint tests, using sealed development receipts only."""
from collections import Counter
from itertools import combinations,product
import json
from pathlib import Path
import resource
import sys
from time import perf_counter

import numpy as np

from placement_coverage import Evidence,digest,write
from purchase_study import receipts
from repair_targets import describe
from verify_repair_targets import verify


def panel(items,n,nominal,crossed):
    bad = {k for k,z in enumerate(items[:n]) if any(z["local"]["score"])}
    keys = [v["local"]["key"] for v in items[:n]]
    shifted = {k for k,v in enumerate(items[:n]) if v["phases"]==2}
    assert len(shifted)==n-5 and set(crossed)<=set(nominal)
    assert all(max(e)<n for e in nominal)
    return {g:describe(g,bad,keys,shifted,nominal,crossed)
            for g in product(*(range(i,n,4) for i in range(4)))}


def canonical(rows,order):
    """Reindex every endpoint and set, including unobserved cells, after search."""
    assert sorted(order)==list(range(4))
    def tag(k):
        return k-k%4+order[k%4]
    def group(g):
        return tuple(tag(g[order.index(i)]) for i in range(4))
    result = {}
    for g,r in rows.items():
        key = group(g)
        v = dict(tags=key,units=r["units"])
        for name in ("local","views"):
            v[name] = sorted(map(tag,r[name]))
        for name in ("copies","collisions","missing","optimistic","certified"):
            v[name] = sorted(tuple(sorted(map(tag,e))) for e in r[name])
        result[key] = v
    assert len(result)==len(rows)
    return result


def depth(row,key):
    return len(row[key][0]) if row[key] else 3


def tally(rows):
    # 3 denotes no solution at radius two, never a claim of sufficiency at three.
    bins = [[0]*4 for _ in range(4)]
    for v in rows.values():
        a,b = depth(v,"optimistic"),depth(v,"certified")
        assert a<=b
        bins[a][b] += 1
    return bins


def clean(row):
    return not any(row[k] for k in ("local","copies","views","missing"))


def sites(pairs):
    return {tuple(sorted((a%4,b%4))) for a,b in pairs}


def transfer(pivot,after,source):
    """Classify observed substitutions without guessing any missing crossing."""
    start,end = pivot["tags"],after["tags"]
    changed = tuple(sorted(a for a,b in zip(start,end,strict=True) if a!=b))
    exact = all(source[k%4]==k for k in changed)
    same = sites(pivot["collisions"]) & sites(after["collisions"])
    new = sites(after["collisions"]) - sites(pivot["collisions"])
    if after["local"] or after["copies"]:
        result = "local"
    elif same and new:
        result = "both"
    elif same:
        result = "same"
    elif new:
        result = "moved"
    elif after["missing"] or after["views"]:
        result = "unknown"
    else:
        result = "pass"
    assert (result=="pass")==(after["certified"]==[()])
    return dict(tags=end,removed=changed,direct=exact,minimum=changed in pivot["certified"],
                same=sorted(same),new=sorted(new),result=result)


def targets(early,final,pivot,source):
    r = early[pivot]
    assert not r["views"] and not r["missing"]
    trials = [transfer(r,final[g],source)
              for g in product(*zip(pivot,range(16,20),strict=True))]
    failed = [v for v in early.values() if clean(v) and v["collisions"]]
    options = []
    for v in sorted(failed,key=lambda z:z["tags"]):
        for cut in v["certified"]:
            alternate = tuple(16+k%4 if k in cut else k for k in v["tags"])
            row = transfer(v,final[alternate],source)
            assert row["minimum"]
            options.append(dict(start=v["tags"],**row))
    direct = [v for v in trials if v["direct"] and v["minimum"]]
    passing = [v for v in trials if v["result"]=="pass"]
    eligible = clean(r) and bool(r["collisions"]) and not passing
    hits = [v for v in direct if v["result"] in ("same","both")]
    return dict(pivot=r,sources=source,clean=clean(r),failed=len(failed),options=options,
                trials=trials,stranded=eligible,reached=bool(direct),persistent=bool(hits),
                counts=dict(Counter(v["result"] for v in direct)),passes=len(passing),
                lost=[v["tags"] for v in passing if not v["minimum"]])


def arm(folder,name,trace):
    reply = folder.read(name+"/search/response.json")
    journal = reply["journal"]
    order = reply["input"]["order"]
    items = journal["items"]
    old,last = journal["events"][3:]
    history = journal["table"]["records"]
    assert len(items)==20 and len(history)==last["units"]==journal["table"]["units"]<=1295
    assert all(v["phases"] in (1,2) for v in items) and sum(v["phases"] for v in items)==35
    assert old["selected"]==last["start"] and last["trial"]==list(range(16,20))
    assert trace["choice"]["tags"]==last["selected"] and trace["work"]["before"]==old["units"]
    nom0,full0 = receipts(history[:old["units"]])
    nom1,full1 = receipts(history)
    assert set(full0)==set(map(tuple,old["known"])) and set(full1)==set(map(tuple,last["known"]))
    early,final = panel(items,16,nom0,full0),panel(items,20,nom1,full1)
    assert set(map(tuple,old["tested"]))=={g for g,v in early.items() if not v["missing"]}
    with np.load(folder.file(name+"/crossings.npz"),allow_pickle=False) as data:
        control = verify(data,journal,nom1,full1,early,final)
    expected = trace["all"]["complete"]["supported"]
    if control["intact"]!=expected:
        passing = [g for g,r in final.items() if r["certified"]==[()]]
        raise AssertionError(("supported groups",name,expected,control["intact"],passing))
    start = last["start"]
    pivot = tuple(start[order.index(i)]//4*4+i for i in range(4))
    sources,methods = [],[]
    for i in range(4):
        site = order.index(i)
        edit = last["edits"][site]
        methods.append(edit["action"])
        k = edit["source"] if edit["action"]=="terminal reserve" else start[site]
        assert k%4==site and 0<=k<16
        sources.append(k//4*4+i)
    before,after = canonical(early,order),canonical(final,order)
    record = targets(before,after,pivot,sources)
    record.update(actions=methods,early=tally(before),final=tally(after),control=control)
    audit = dict(order=order,early=list(early.values()),final=list(final.values()))
    return record,audit,(before,after)


def decision(records):
    # Controls P are checked separately and are never pooled with the starts.
    panel = [(k,a,v) for k,run in records.items() for a,v in run["arms"].items() if a!="P"]
    places = [(k,a) for k,a,v in panel if v["stranded"]]
    hit = [(k,a) for k,a,v in panel if v["stranded"] and v["persistent"]]
    miss = [(k,a) for k,a,v in panel if v["stranded"] and not v["reached"]]
    lost = [(k,a) for k,a,v in panel if v["clean"] and v["pivot"]["collisions"] and v["lost"]]
    if not places:
        route = "inconclusive"
    elif 2*len(hit)>=len(places):
        route = "motion"
    elif 2*len(miss)>len(places):
        route = "targeting"
    else:
        route = "mixed"
    return dict(stranded=places,persistent=hit,untargeted=miss,lost=lost,route=route)


def main(root):
    begin = perf_counter()
    req = json.loads(Path(__file__).with_name("response-audit-request.json").read_bytes())
    assert req["id"]==root.name and req["mode"]=="repair-targets" and req["protected"]=="never_read"
    sources = json.loads(Path(__file__).with_name("repair-sources.json").read_bytes())
    assert [s[0] for s in sources]==["response-audit-20261227-"+str(i) for i in
                                      (37,38,40,41,42,44,45,47,48,49)]
    pins = Path("ci/response-audit-inputs.txt").read_text().splitlines()
    records = {}
    for label,_,_,_,manifest in sources:
        assert manifest+"  "+str(root.parent/label/"SHA256SUMS") in pins
    recovery,src,rq,run,_ = sources[-1]
    extra = Evidence(root.parent/recovery)
    origin = extra.file("provenance.txt").read_text().splitlines()
    assert origin[:2]==[rq,src] and origin[3]==run
    for label,src,rq,run,manifest in sources[:-1]:
        folder = Evidence(root.parent/label)
        index = folder.read("index.json")
        assert [index[k] for k in ("source","request","run")]==[src,rq,run]
        report = folder
        if label==sources[-2][0]:
            report = extra
            seal = report.read("recovery.json")
            assert seal["origin"]["id"]==label and seal["manifest"]==manifest
            assert all(seal["derived"][p]==report.listed[p] for p in ("summary.json","verification.json"))
        proof = report.read("verification.json")
        assert proof["verified"] and proof["equivariant"] and all(proof["search_parity"].values())
        assert proof["rows"]==392100 and proof["directional_maxima"]==proof["confirmed_winners"]==784200
        summary = report.read("summary.json")
        arms,hashes = {},{}
        for name in "ABCP":
            try:
                record,groups,reindexed = arm(folder,name,summary[name]["search"]["trace"])
            except Exception as exc:
                exc.add_note(f"Evidence {label}, arm {name}")
                raise
            if name=="A":
                baseline = reindexed
            if name=="P":
                assert baseline==reindexed and arms["A"]==record
            path = root/(label[-2:]+"-"+name+".json")
            write(path,groups)
            hashes[name] = digest(path)
            arms[name] = record
        records[label] = dict(arms=arms,sha256=folder.checked,groups=hashes)
    target = root/"targets.json"
    write(target,dict(schema=1,inputs=sources,recovery=extra.checked,runs=records,decision=decision(records)))
    write(root/"verification.json",dict(verified=True,exposed=True,archives=len(records),
          tables=4*len(records),permutations=len(records),groups=4*len(records)*881,
          subsets=4*len(records)*881*32,results=digest(target),seconds=perf_counter()-begin,
          peak_KiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss))


if __name__=="__main__":
    assert __debug__ and len(sys.argv)==2
    main(Path(sys.argv[1]))
