"""Finite one-transaction bounds on archived, mixed, eight-identity starts."""
import gzip
from itertools import combinations, product
import json
import math
import os
from pathlib import Path
import resource
import sys
from time import perf_counter

import numpy as np

import terminal_coverage as history
from response_audit import EPS, check, read, save

INF = 1000000
PREVIOUS = Path(__file__).parent/"results/joint-response/response-audit-20261217-06"


class Cap(Exception):
    pass


def costs(arrays,base):
    n = len(base)
    original = {k:a[base[k[0]],base[k[1]]] for k,a in arrays.items()}
    limit = max(float(a.max()) for a in original.values())-EPS
    costs,required,available = {},{},{}
    for (i,j),a in arrays.items():
        check(np.isfinite(a).all() and a.ndim==3 and a.shape[2]==151,"pair coverage")
        new = (a>.74) & (original[i,j]<=.74)
        allowed = a.max(2)<limit
        c = np.where(allowed,new.sum(2)*(n+1),INF)
        costs[i,j],costs[j,i] = c,c.T
        required[i,j] = new[:,:,0].astype(int)+2*new[:,:,1:].any(2)
        available[i,j] = allowed
    return costs,required,available,limit


def compatibility(counts,required,available):
    nodes = [0]
    pairs = sorted(available)
    masks = {}
    for key in pairs:
        i,j = key
        for kind in range(4):
            ok = available[key] & ((required[key]&kind)==0)
            for a,b,z in ((i,j,ok),(j,i,ok.T)):
                masks[a,b,kind] = [sum(1<<int(k) for k in np.flatnonzero(v)) for v in z]

    def solve(kind,protected):
        choice = [-1]*len(counts)
        def visit(live):
            nodes[0] += 1
            if nodes[0]>2000000:
                raise Cap("compatibility")
            if not live:
                return tuple(choice)
            i = min(live,key=lambda k:live[k].bit_count())
            options = live[i]
            while options:
                low = options & -options
                options ^= low
                u = low.bit_length()-1
                choice[i] = u
                future = {}
                for j,d in live.items():
                    if i==j:
                        continue
                    pair = (min(i,j),max(i,j))
                    allowed = d & masks[i,j,kind if pair in protected else 0][u]
                    if not allowed:
                        break
                    future[j] = allowed
                else:
                    result = visit(future)
                    if result is not None:
                        return result
            return None
        return visit({i:(1<<n)-1 for i,n in enumerate(counts)})

    witnesses = [solve(k,set(pairs)) for k in range(4)]
    core,necessity = [],[]
    if witnesses[0] is not None and witnesses[3] is None:
        core = set(pairs)
        for edge in pairs:
            if solve(3,core-{edge}) is None:
                core.remove(edge)
        check(solve(3,core) is None,"feasible obstruction")
        core = sorted(core)
        necessity = [solve(3,set(core)-{edge}) for edge in core]
        check(all(x is not None for x in necessity),"redundant edge")
    return dict(witnesses=witnesses,core=core,necessity=necessity,nodes=nodes[0])


def minimize(counts,base,cost,order,seed):
    pairs = list(combinations(range(len(base)),2))
    def total(x):
        return sum(u!=v for u,v in zip(x,base))+sum(int(cost[i,j][x[i],x[j]]) for i,j in pairs)
    bound = INF if seed is None else total(seed)
    best = seed
    cuts = []
    nodes = 0

    def visit(prefix,paid,unary):
        nonlocal nodes,best,bound
        nodes += 1
        if nodes>150000:
            raise Cap("cost")
        if paid+sum(int(v.min()) for v in unary)>=bound:
            cuts.append(prefix)
            return
        if not unary:
            best = tuple(prefix[order.index(i)] for i in range(len(base)))
            bound = paid
            cuts.append(prefix)
            return
        i = order[len(prefix)]
        for u in sorted(range(counts[i]),key=lambda u:unary[0][u]):
            child = [a+cost[i,j][u] for j,a in zip(order[len(prefix)+1:],unary[1:],strict=True)]
            visit(prefix+(u,),paid+int(unary[0][u]),child)
    visit((),0,[(np.arange(counts[i])!=base[i]).astype(np.int64) for i in order])
    return dict(order=order,cuts=cuts,optimum=bound,witness=best,nodes=nodes)


def verify(arrays,base,counts,proof,compat):
    # Derive every primitive cost again directly from the unaggregated scores.
    n = len(base)
    order = proof["order"]
    check(sorted(order)==list(range(n)) and sorted(arrays)==list(combinations(range(n),2)),"pair index")
    def rows(x):
        return np.stack([a[x[i],x[j]] for (i,j),a in arrays.items()])
    ref = rows(base)
    limit = ref.max()-EPS
    price = {}
    for t,((i,j),a) in enumerate(arrays.items()):
        check(a.shape==(counts[i],counts[j],151),"pair shape")
        for u,v in product(range(counts[i]),range(counts[j])):
            s = a[u,v]
            value = INF if np.any(s>=limit) else (n+1)*int(np.count_nonzero(s[ref[t]<=.74]>.74))
            price[i,u,j,v] = price[j,v,i,u] = value

    expected = proof["optimum"]
    cuts = set(map(tuple,proof["cuts"]))
    check(len(cuts)==len(proof["cuts"]),"repeated leaf")
    def inspect(prefix):
        if prefix in cuts:
            cuts.remove(prefix)
            fixed = list(zip(order,prefix))
            lower = sum(u!=base[i] for i,u in fixed)
            lower += sum(price[i,u,j,v] for (i,u),(j,v) in combinations(fixed,2))
            for i in order[len(prefix):]:
                lower += min(int(u!=base[i])+sum(price[i,u,j,v] for j,v in fixed) for u in range(counts[i]))
            check(lower>=expected,"invalid lower bound")
            return math.prod(counts[i] for i in order[len(prefix):])
        check(len(prefix)<n,"missing prefix")
        return sum(inspect(prefix+(k,)) for k in range(counts[order[len(prefix)]]))
    covered = inspect(())
    check(not cuts and covered==math.prod(counts),"non-partition")
    def confirm(x,kind,edges):
        y = rows(x)
        check(y.max()<limit,"peak witness")
        bad = (y>.74)&(ref<=.74)
        for t,edge in enumerate(arrays):
            if edge in edges:
                check(not ((kind&1 and bad[t,0]) or (kind&2 and bad[t,1:].any())),"violated witness")
    for k,x in enumerate(compat["witnesses"]):
        if x is not None:
            confirm(x,k,set(arrays))
    for edge,x in zip(compat["core"],compat["necessity"],strict=True):
        confirm(x,3,set(map(tuple,compat["core"]))-{tuple(edge)})
    check((compat["witnesses"][0] is None)==(expected==INF) and
          (compat["witnesses"][3] is not None)==(expected<=n),"independent decisions")
    report = dict(domain=covered,source_peak=ref.max(),source_flags=(ref>.74).sum())
    x = proof["witness"]
    if x is None:
        check(expected==INF,"missing upper bound")
        return report
    row = rows(x)
    check(row.max()<limit,"non-improvement")
    new = (row>.74)&(ref<=.74)
    width = sum(u!=v for u,v in zip(base,x))
    check(expected==(n+1)*int(new.sum())+width,"upper bound")
    report.update(new=new.sum(),new_axes=new[:,0].sum(),width=width,peak=row.max(),
                  repaired=((row<=.74)&(ref>.74)).sum(),remaining=(row>.74).sum())
    return report

def solve(arrays,base,counts):
    start = perf_counter()
    n = len(base)
    check(len(counts)==n and all(0<=k<count for k,count in zip(base,counts)) and
          sorted(arrays)==list(combinations(range(n),2)),"coverage")
    cost,required,available,limit = costs(arrays,base)
    compat = compatibility(counts,required,available)
    leading = max(arrays,key=lambda pair:arrays[pair][base[pair[0]],base[pair[1]]].max())
    order = sorted(range(n),key=lambda i:(i not in leading,counts[i],i))
    seed = compat["witnesses"][3] or compat["witnesses"][0]
    proof = minimize(counts,base,cost,order,seed)
    split = perf_counter()
    report = verify(arrays,base,counts,proof,compat)
    report.update(status="VERIFIED",limit=limit,counts=counts,core=compat["core"],
                  possible=[v is not None for v in compat["witnesses"]],
                  nodes=proof["nodes"],compatibility_nodes=compat["nodes"],cuts=len(proof["cuts"]),
                  solve_seconds=split-start,verify_seconds=perf_counter()-split)
    return report,dict(base=base,proof=proof,compatibility=compat)


def run(out):
    start = perf_counter()
    cases = {}
    for label,n,root in history.COHORTS:
        groups = {}
        old = read(PREVIOUS/f"attempts-{label}.json")["rounds"]
        pairs = list(combinations(range(n),2))
        for step in range(5):
            r = read(root/f"round-{step}.json")
            groups.update({z["id"]:z["group"] for z in r["affine_trials"] if "group" in z})
            if not step or (label==233 and step!=3):
                continue
            name = f"{label}-{step}"
            opts = history.options(groups[r["parent"]],r,n)
            ids = [[k for k,z in enumerate(block) if history.m.valid(z)] for block in opts]
            start_record = old[step-1]
            slot, = [v for v in r["feedback"] if v["operation"]==history.OP]
            check(start_record["source_valid"] and slot["source_choice"]==start_record["choice"],"source")
            raw = [0]*n if n==4 else slot["source_choice"]
            base = [ids[i].index(k) for i,k in enumerate(raw)]
            tab = history.load_table(root,step,r["option_counts"],pairs)
            arrays = {(i,j):np.array([[tab[i,j,u,v] for v in ids[j]] for u in ids[i]]) for i,j in pairs}
            del tab
            try:
                result,cert = solve(arrays,base,list(map(len,ids)))
            except Cap as exc:
                cases[name] = dict(status="UNRESOLVED",reason=str(exc))
                continue
            if n==4:
                check(result["source_flags"]==199 and result["new"]==0 and result["width"]==1,"mixed control")
            else:
                check(result["source_flags"]==start_record["failures"] and
                      result["source_peak"]==start_record["peak"],"archived baseline")
            cert["option_ids"] = ids
            with gzip.open(out/(name+".json.gz"),"wt",encoding="utf8") as f:
                json.dump(cert,f,separators=(",",":"),allow_nan=False)
            with gzip.open(out/(name+".json.gz"),"rt") as f:
                replay = json.load(f)
            check(replay["base"]==base and replay["option_ids"]==ids,"serialized option map")
            verified = verify(arrays,base,list(map(len,ids)),replay["proof"],replay["compatibility"])
            check(all(result[k]==v for k,v in verified.items()),"serialized proof")
            cases[name] = result
    check(len(cases)==9 and cases["233-3"]["status"]=="VERIFIED","positive required")
    save(out/"summary.json",dict(status="DIAGNOSTIC_ONLY",request=os.environ["GITHUB_SHA"],
        source=read(Path(__file__).with_name("response-audit-request.json"))["source_commit"],
        cases=cases,seconds=perf_counter()-start,peak_KiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
        renders=0,extractions=0,transform_scores=0))


if __name__=="__main__":
    try:
        run(Path(sys.argv[1]))
    except Exception as exc:
        tb = exc.__traceback__
        while tb.tb_next:
            tb = tb.tb_next
        print(f"Joint bound {type(exc).__name__} in {tb.tb_frame.f_code.co_name} line {tb.tb_lineno}, "
              f"{' '.join(str(exc).splitlines())[:240]}",file=sys.stderr)
        sys.exit(7)
