"""Exposed receipts only. No calls to a constructor, observer or scoring routine."""
from collections import defaultdict
from itertools import combinations,product
import json
from math import fsum
from pathlib import Path
import resource
import sys
from time import perf_counter

import numpy as np

from placement_coverage import Evidence,digest,write
from shared_purchases import certify,links
from verify_shared_purchases import verify


def receipts(records):
    """Orient each archived measurement by program number."""
    seen = defaultdict(dict)
    for r in records:
        a,c,i = r["left"]
        b,d,j = r["right"]
        if a>b:
            a,b,i,j = b,a,j,i
        assert 0<=a<b<20 and a%4!=b%4 and c==d and (c,i,j) not in seen[a,b]
        assert len(r["maxima"])==2 and all(0<=x<=1.+1.e-12 for x in r["maxima"])
        seen[a,b][c,i,j] = max(r["maxima"])
    nom,whole = {},{}
    for e,rows in seen.items():
        nom[e] = tuple(rows[c,0,0] for c in range(7))
        assert len(rows) in (7,25)
        if len(rows)==25:
            whole[e] = tuple(rows[c,i,j] for c in range(7)
                             for i,j in product(range(2 if c else 1),repeat=2))
    assert len(records)==7*len(nom)+18*len(whole)
    return nom,whole


def static(items,priorities):
    local = [item["local"] for item in items]
    defects = [sum(t["score"]) for t in local]
    margin = [min(t["margins"]) for t in local]
    radial = [t["export"]["physical"]["radial"] for t in items]
    kinds = [json.dumps(t["key"],separators=(",",":"),sort_keys=True) for t in local]
    def fixed(g):
        bad = [defects[k] for k in g]
        copies = sum(kinds[a]==kinds[b] for a,b in combinations(g,2))
        return ((max(bad),sum(bad),copies),min(margin[k] for k in g),
                max(radial[k] for k in g),tuple(sorted(priorities[k] for k in g)))
    return fixed


def score_parts(fixed,rows):
    head,m,radial,tie = fixed
    peak = max(rows,default=0.)
    loss = fsum(x-.74 for x in rows if x>.74)
    return head+(max(0.,peak-.74),loss,max((peak-.74)/.74,-m),peak,-m,radial,fsum(rows)),tie


def trial(groups,pivot,scope,settled,required,nom,block,priority,constants):
    # Only the callback can release a previously hidden crossing.
    revealed = {**nom,**settled}
    def rank(g):
        return score_parts(constants[g],[x for e in links(g) for x in revealed.get(e,())])
    def pay(e):
        assert e in required and len(revealed[e])==7
        revealed[e] = block[e]
    assert pivot in groups and links(pivot)<=settled.keys()
    return certify(groups,scope,set(settled),required,rank,lambda e:max(nom[e]),pay,priority)


def inspect(base,arm,report):
    reply = base.read(arm+"/search/response.json")
    journal = reply["journal"]
    raw = journal["table"]["records"]
    items = journal["items"]
    old,last = journal["events"][3:]
    assert len(items)==20 and sum(z["phases"] for z in items)==journal["cost"]==35
    assert len(raw)==last["units"]==journal["table"]["units"]<=1295
    assert last["start"]==old["selected"] and last["trial"]==list(range(16,20))
    anchor = tuple(old["selected"])
    blocked = set(last["blocked"])
    assert blocked<=set(range(16,20))
    shifted = {k for k,z in enumerate(items) if z["phases"]==2}
    assert len(shifted)==15 and set(anchor)|set(range(16,20))<=shifted
    groups = list(product(*[(v,) if i+16 in blocked else (v,i+16) for i,v in enumerate(anchor)]))
    universe = list(product(*(range(i,20,4) for i in range(4))))
    eligible = [g for g in universe if shifted.issuperset(g) and blocked.isdisjoint(g)]
    break_at = old["units"]
    end = break_at+last["paid"]
    assert 0<=break_at<=end<=len(raw)
    start,settled = receipts(raw[:break_at])
    add,block = receipts(raw[break_at:end])
    later,crossed = receipts(raw)
    required = set().union(*map(links,groups))-set(settled)
    assert set(settled)==set(map(tuple,old["known"])) and not set(add)&set(start)
    assert set(add)==set(block)==required and last["paid"]==25*len(required)<=450
    assert set(crossed)==set(map(tuple,last["known"])) and set(block)<=set(crossed)
    assert report["work"]["before"]==break_at and report["work"]["matched"]==end-break_at
    coeff = reply["activation"]["coefficients"]
    priority = {k:(tuple(coeff[k%4]),k//4) for k in range(20)}
    assert len(set(priority.values()))==20
    constants = dict(zip(universe,map(static(items,priority),universe),strict=True))
    nom = {**start,**add}
    scenarios = {"matched":groups,"shifted":eligible,"all":universe}
    plans = {name:trial(groups,anchor,scope,settled,required,nom,block,priority,constants)
             for name,scope in scenarios.items()}
    with np.load(base.file(arm+"/crossings.npz"),allow_pickle=False) as z:
        control = verify(z,journal,coeff,plans,later,crossed,report)
    return dict(before=break_at,paid=last["paid"],after=len(raw)-end,
                tags=last["matched"],eligible=len(eligible),retained=len(groups),
                decisions=plans,controls=control),reply["input"]["order"]


def canonical(record,order):
    def tag(k):
        return 4*(k//4)+order[k%4]
    def group(g):
        return tuple(tag(g[order.index(i)]) for i in range(4))
    def edge(e):
        return tuple(sorted(map(tag,e)))
    out = {}
    for name,r in record["decisions"].items():
        out[name] = (group(r["leader"]),sorted(map(edge,r["skipped"])),
            [(edge(s["edge"]),s["peak"],s["reuse"],group(s["leader"])) for s in r["steps"]])
    return out


def main(root):
    start = perf_counter()
    req = json.loads(Path(__file__).with_name("response-audit-request.json").read_bytes())
    assert req["id"]==root.name and req["mode"]=="shared-purchases" and req["protected"]=="never_read"
    sources = json.loads(Path(__file__).with_name("purchase-sources.json").read_bytes())
    assert [s[0] for s in sources]==["response-audit-20261227-"+str(i) for i in (37,38,40,41,42,44,45)]
    pins = Path("ci/response-audit-inputs.txt").read_text().splitlines()
    runs = {}
    for label,source,request,run,manifest in sources:
        folder = root.parent/label
        assert manifest+"  "+str(folder/"SHA256SUMS") in pins
        base = Evidence(folder)
        proof,index = base.read("verification.json"),base.read("index.json")
        assert [index[k] for k in ("source","request","run")]==[source,request,run]
        assert proof["verified"] and proof["equivariant"] and all(proof["search_parity"].values())
        assert proof["rows"]==392100 and proof["directional_maxima"]==proof["confirmed_winners"]==784200
        summary = base.read("summary.json")
        records,histories = {},{}
        for arm in "ABCP":
            row,order = inspect(base,arm,summary[arm]["search"]["trace"])
            histories[arm] = canonical(row,order)
            records[arm] = row
        assert histories["A"]==histories["P"]
        runs[label] = dict(arms=records,accepted=proof["accepted"],sha256=base.checked)
    target = root/"purchases.json"
    write(target,dict(schema=1,inputs=sources,runs=runs))
    write(root/"verification.json",dict(verified=True,exposed=True,archives=len(runs),
          tables=4*len(runs),scopes=12*len(runs),permutations=len(runs),
          results=digest(target),seconds=perf_counter()-start,
          peak_KiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss))


if __name__=="__main__":
    assert __debug__ and len(sys.argv)==2
    main(Path(sys.argv[1]))
