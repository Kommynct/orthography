"""Exact protected reachability on an exposed Phase233 table. No proposals."""
from collections import Counter, defaultdict, deque
import gzip
from itertools import combinations, product
import json
import os
from pathlib import Path
import resource
import sys
from time import perf_counter

import numpy as np

from response_audit import PAIRS, VIEWS, EPS, check, read, save

ROOT = Path(__file__).parent / "results/measured-joint-feedback/measured-joint-feedback-20261215-01"
COUNTS = (24, 19, 25, 22)
PHASES = [[0,0],[.05,0],[-.05,0],[0,.05],[0,-.05]]
LIMIT = .74
START = (0,)*4


def valid(record):
    p = record["physical"]
    v = record["quality"]["vector_topology"]
    t = record["phase_topology"]
    check(len(t["rows"])==5 and all(set(r)==set(VIEWS[1:]) for r in t["rows"]), "local views")
    errors = sum(value!=v for row in t["rows"] for value in row.values())
    check(t["tested"]==30 and t["mismatches"]==errors, "local topology")
    return p["generated_axis_present"] and not (p["bad"] or p["legacy"] or errors)


def blocks(parent, record):
    result = []
    for i,n in enumerate(COUNTS):
        base = dict(operation="parent", state=parent["states"][i], path=parent["paths"][i],
                    quality=parent["geometry"][i], physical=parent["physical"][i],
                    phase_topology=parent["phase_topology"][i])
        opts = [base]+[z for z in record["proposals"] if z["identity"]==i and "phase_topology" in z]
        first = record["first_stage_option_counts"][i]
        check(len(opts)==n and all(o["operation"].startswith("feedback_")==(k>=first)
                                   for k,o in enumerate(opts)), "option coverage")
        result.append(opts)
    return result


def parity(x,y):
    x,y = np.asarray(x,float),np.asarray(y,float)
    check(x.shape==y.shape and np.isfinite(x).all() and np.isfinite(y).all(), "score coverage")
    error = float(np.max(abs(x-y)))
    check(error<=EPS and np.array_equal(x>LIMIT,y>LIMIT), "score parity")
    return error


def tables():
    keys = [[i,j,u,v] for i,j in PAIRS for u,v in product(range(COUNTS[i]),range(COUNTS[j]))]
    with np.load(ROOT/"phase-pairs-3.npz",allow_pickle=False) as z:
        check(z["keys"].tolist()==keys and z["phases"].tolist()==PHASES and
              z["channels"].tolist()==VIEWS[1:], "tensor index")
        scores = z["scores"]
    check(scores.shape==(len(keys),6,5,5) and scores.dtype==np.float32, "tensor format")
    scores = scores.astype(float)
    with gzip.open(ROOT/"pair-tables-3.json.gz","rt",encoding="utf-8") as stream:
        data = json.load(stream)

    def rows(name,channels):
        check([r["key"] for r in data[name]]==keys, name+" keys")
        for key,entry in zip(keys,data[name]):
            by_name = {z["channel"]:z for z in entry["rows"]}
            check(len(entry["rows"])==len(channels) and set(by_name)==set(channels) and
                  all(z["pair"]==key[:2] for z in entry["rows"]), name+" channels")
            yield [by_name[c] for c in channels]

    nominal = np.array([[r["similarity"] for r in rr] for rr in rows("nominal",VIEWS)],float)
    robust = list(rows("robust",VIEWS[1:]))
    err0 = parity(nominal[:,1:],scores[:,:,0,0])
    err1 = parity([[r["similarity"] for r in rr] for rr in robust],scores.max((2,3)))
    check(all(r["comparisons"]==25 for rr in robust for r in rr) and
          np.array_equal([[r["flags"] for r in rr] for rr in robust],(scores>LIMIT).sum((2,3))),
          "independent phases")
    flat = np.column_stack((nominal[:,0],scores.reshape(len(keys),150)))
    check(np.isfinite(flat).all(), "finite rows")
    pair = []
    cursor = 0
    for i,j in PAIRS:
        end = cursor+COUNTS[i]*COUNTS[j]
        pair.append(flat[cursor:end].reshape(COUNTS[i],COUNTS[j],151))
        cursor = end
    check(cursor==len(keys), "pair count")
    return pair,dict(zip(map(tuple,keys),flat)),max(err0,err1)


def gather(table,x):
    return np.stack([table[i,j,x[i],x[j]] for i,j in PAIRS])


def verify_group(table,opts,x,group):
    check(all(opts[i][k]["path"]==group["paths"][i] and opts[i][k]["state"]==group["states"][i]
              for i,k in enumerate(x)), "trial identity")
    phase = group["independent_phase"]
    ax = group["channels"]["axis"]
    check(phase["tested"]==900 and phase["pairs"]==list(map(list,PAIRS)) and
          phase["channels"]==VIEWS[1:] and phase["phases"]==PHASES and ax["tested"]==6, "group index")
    axes = {tuple(r["pair"]):r["similarity"] for r in ax["pairs"]}
    recorded = np.column_stack(([axes[k] for k in PAIRS],np.array(phase["scores"]).reshape(6,150)))
    current = gather(table,x)
    error = parity(recorded,current)
    check([(current[:,0]>LIMIT).sum(), (current[:,1:]>LIMIT).sum()]==[ax["flags"],phase["flags"]],
          "trial flag counts")
    return error


def evaluate(pair,choices):
    n = len(choices)
    peak = np.full(n,-np.inf)
    flags = np.zeros(n,np.int16)
    new = np.zeros_like(flags)
    axis = np.zeros_like(flags)
    for (i,j),t in zip(PAIRS,pair,strict=True):
        keys = choices[:,i],choices[:,j]
        bad = t>LIMIT
        peak = np.maximum(peak,t.max(2)[keys])
        flags += bad.sum(2,dtype=np.int16)[keys]
        new += (bad & ~bad[0,0]).sum(2,dtype=np.int16)[keys]
        axis += bad[:,:,0][keys]
    return peak,flags,new,axis

def allowed(before,after,plateau):
    p,old = before
    q,new = after
    return bool(old) and not (new & ~old) and (q<p-EPS or (plateau and q<=p and new!=old))


def distance(x,y):
    return sum(a!=b for a,b in zip(x,y,strict=True))


def reachable(states,order,width,plateau):
    # A projection of size 4-width agrees iff at most width coordinates need changing.
    keep = list(combinations(range(4),4-width))
    buckets = [defaultdict(list) for _ in keep]
    prev = {START:None}
    for x in order:
        values = [tuple(x[i] for i in cols) for cols in keep]
        if x!=START:
            src = next((y for b,k in zip(buckets,values) for y in b.get(k,())
                        if allowed(states[y],states[x],plateau)),None)
            if src is None:
                continue
            prev[x] = src
        if states[x][1]:
            for b,k in zip(buckets,values):
                b[k].append(x)
    return prev


def sequential(states,counts,plateau):
    # Traverse actual one-coordinate neighbors, independent of the sorted graph.
    seen = {START}
    q = deque(seen)
    while q:
        x = q.popleft()
        p,f = states[x]
        if f==0:
            continue
        for i,n in enumerate(counts):
            for k in range(n):
                y = x[:i]+(k,)+x[i+1:]
                if y in seen or y not in states:
                    continue
                r,g = states[y]
                if g | f != f:
                    continue
                if r<p-EPS or (plateau and r<=p and g.bit_count()<f.bit_count()):
                    q.append(y)
                    seen.add(y)
    return seen


def paths(states,counts,plateau):
    order = sorted(states,key=lambda x:(-states[x][0],-states[x][1].bit_count(),x))
    check(order[0]==START and states[START][1], "graph source")
    endpoints = [x for x in order if not states[x][1]]
    cert = {}
    reached = set()
    by_width = []
    for width in range(1,5):
        prev = reachable(states,order,width,plateau)
        check(reached<=prev.keys(), "width monotonicity")
        if width==1:
            check(prev.keys()==sequential(states,counts,plateau), "one-block cross-check")
        reached = set(prev)
        for x in endpoints:
            if x not in prev or x in cert:
                continue
            chain = [x]
            while chain[-1]!=START:
                y = prev[chain[-1]]
                check(y is not None and 1<=distance(y,chain[-1])<=width and
                      allowed(states[y],states[chain[-1]],plateau), "invalid transition")
                chain.append(y)
            check(width<=distance(START,x) and allowed(states[START],states[x],plateau), "direct bound")
            cert[x] = dict(width=width,path=chain[::-1],peaks=[states[k][0] for k in chain[::-1]],
                           failures=[states[k][1].bit_count() for k in chain[::-1]])
        by_width.append(dict(width=width,reachable=len(prev),passes=len(cert)))
    check(len(cert)==len(endpoints), "direct reachability")
    return by_width,cert


def inspect(table,choices,eligible,peak,flags,new,axis):
    base = gather(table,START)>LIMIT
    states = {}
    for k in np.flatnonzero(eligible):
        x = tuple(map(int,choices[k]))
        rows = gather(table,x)
        bad = rows>LIMIT
        check(rows.max()==peak[k] and bad.sum()==flags[k] and bad[:,0].sum()==axis[k] and
              (bad & ~base).sum()==new[k], "direct parity")
        if new[k]==0 and peak[k]<=peak[0]:
            states[x] = float(peak[k]),int.from_bytes(np.packbits(bad).tobytes(),"little")
    return states


def measures(opts,choices,peak,flags,new,axis):
    def all_options(pred):
        return np.logical_and.reduce([np.array([pred(o,z[0]) for o in z])[choices[:,i]]
                                      for i,z in enumerate(opts)])
    ok = all_options(lambda o,_: valid(o))
    eq = all_options(lambda o,b: o["quality"]["vector_topology"]==b["quality"]["vector_topology"])
    first = all_options(lambda o,_: not o["operation"].startswith("feedback_"))
    direct = all_options(lambda o,_: o["operation"]!="portfolio_exchange")
    no_fresh = all_options(lambda o,_: o["operation"]!="fresh_replacement")
    gain = peak<peak[0]-EPS
    changes = (choices!=0).sum(1)

    def count(scope):
        m = ok & scope
        return dict(options=scope.sum(),local=m.sum(),passes=(m & (flags==0)).sum(),
                    visible_only_passes=(m & (axis==flags) & (axis>0)).sum(),
                    axis_only_passes=(m & (axis==0) & (flags>0)).sum(),
                    safe_gains=(m & gain & (new==0)).sum(),unsafe_gains=(m & gain & (new>0)).sum(),
                    safe_plateaus=(m & (peak==peak[0]) & (flags<flags[0]) & (new==0)).sum(),
                    best=float(peak[m].min()) if m.any() else None)

    groups = dict(all=changes>=0,first_stage=first,no_exchange=direct,no_fresh=no_fresh,
                  no_exchange_or_fresh=direct & no_fresh,original_edits=first & direct & no_fresh,
                  same_counts=eq)
    groups.update({f"changes_{k}":changes==k for k in range(5)})
    report = {key:count(mask) for key,mask in groups.items()}
    support = []
    wins = choices[ok & (flags==0)]
    for i,block in enumerate(opts):
        uses = Counter(int(x) for x in wins[:,i])
        support.append([dict(index=k,operation=block[k]["operation"],uses=n,
                             topology=block[k]["quality"]["vector_topology"])
                        for k,n in sorted(uses.items())])
    distinct = len({tuple(opts[i][k]["path"] for i,k in enumerate(x)) for x in wins})
    return ok,report,support,distinct

def run(out):
    start = perf_counter()
    r = read(ROOT/"round-3.json")
    old = read(ROOT/"round-2.json")
    original = read(ROOT/"summary.json")
    check(r["parent"]==11 and r["option_counts"]==list(COUNTS) and
          r["first_stage_option_counts"]==[21,18,22,19] and r["joint_combinations"]==250800,
          "input case")
    parent, = [v["group"] for v in old["affine_trials"] if v["id"]==11]
    trials = {v["id"]:v for v in r["affine_trials"]}
    check(set(trials)=={13,14,15,16}, "trial coverage")
    opts = blocks(parent,r)
    pair,table,table_error = tables()
    errors = {11:verify_group(table,opts,START,parent)}
    for identity,t in trials.items():
        errors[identity] = verify_group(table,opts,t["choice"],t["group"])
    audit = {a["id"]:a["flags"] for a in original["portfolio_audits"]}
    check(audit[11]==647 and audit[13]==0, "nine-offset anchors")
    loaded = perf_counter()
    choices = np.indices(COUNTS,dtype=np.int16).reshape(4,-1).T
    peak,flags,new,axis = evaluate(pair,choices)
    ok,groups,support,distinct = measures(opts,choices,peak,flags,new,axis)
    check(ok[0] and axis[0]==2 and flags[0]==199 and abs(peak[0]-.7995375394821167)<=EPS,
          "parent control")
    check(r["simultaneously_feasible_before_affine"]==groups["all"]["passes"]==33, "pass total")
    controls = {}
    for identity,(af,vf) in zip((13,14,15,16),((0,0),(1,0),(1,1),(0,10)),strict=True):
        x = tuple(trials[identity]["choice"])
        k = np.ravel_multi_index(x,COUNTS)
        check(ok[k] and axis[k]==af and flags[k]==af+vf, "trial controls")
        controls[identity] = dict(peak=peak[k],axis=axis[k],visible=flags[k]-axis[k],new=new[k])
    measured = perf_counter()
    states = inspect(table,choices,ok,peak,flags,new,axis)
    verified = perf_counter()
    reach = {}
    for name,plateau in (("strict",False),("allow_count",True)):
        widths,cert = paths(states,COUNTS,plateau)
        check(len(cert)==33,"pass endpoints")
        reach[name] = dict(widths=widths,known=cert[tuple(trials[13]["choice"])])
        save(out/(name+".json"),[cert[x] for x in sorted(cert)])
    np.savez_compressed(out/"population.npz",choices=choices,peak=peak,flags=flags,
                        new=new,axis=axis,local=ok)
    save(out/"summary.json",dict(status="DIAGNOSTIC_ONLY",request=os.environ["GITHUB_SHA"],
        source=read(Path(__file__).with_name("response-audit-request.json"))["source_commit"],
        rows=906,stored_pairs=len(table),table_error=table_error,trial_errors=errors,
        baseline=dict(peak=peak[0],axis=axis[0],flags=flags[0]),controls=controls,
        groups=groups,distinct_pass_paths=distinct,option_support=support,
        graph_states=len(states),reachability=reach,renderings=0,extractions=0,transform_scores=0,
        load_seconds=loaded-start,enumerate_seconds=measured-loaded,verify_seconds=verified-measured,
        total_seconds=perf_counter()-start,peak_KiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss))


if __name__=="__main__":
    try:
        run(Path(sys.argv[1]))
    except Exception as exc:
        tb = exc.__traceback__
        while tb.tb_next:
            tb = tb.tb_next
        print(f"Mixed control {type(exc).__name__} line {tb.tb_lineno}, {' '.join(str(exc).splitlines())[:240]}",
              file=sys.stderr)
        sys.exit(4)
