"""Retrospective incidence access in one frozen sampled model."""
from collections import Counter
from itertools import combinations
from pathlib import Path
import os
import resource
import sys
from time import perf_counter

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage

import adaptive_curve_inventory as inv
import subdivision_audit as d
from response_audit import check, read, save

ROOT = Path(__file__).parent/"results/joint-response/response-audit-20261217-12"
ABC = ROOT/"alphabet"
TOL = 1e-5
pairs = np.asarray(list(combinations(range(36),2)))


def incidence(edges):
    degree = Counter()
    roots = {}
    def root(u):
        while roots[u]!=u:
            u = roots[u]
        return u
    loops = 0
    for i,k in edges:
        degree.update((i,k))
        roots.setdefault(i,i)
        roots.setdefault(k,k)
        a,b = root(i),root(k)
        if a==b:
            loops += 1
        else:
            roots[a] = b
    return dict(branch=sum(n>=3 for n in degree.values()),cycle=loops,
                components=len(set(root(u) for u in degree)),terminals=sum(n==1 for n in degree.values()))


def condition(m,x,edges,feature):
    # Existing projection flow requires one connected support.
    nodes = sorted({u for edge in edges for u in edge})
    marks = []
    for u in nodes:
        es = [e for e,edge in zip(x,edges,strict=True) if u in edge]
        if feature=="branch":
            if len(es)>=3:
                z = m.var(integer=True)
                m.row([(e,1) for e in es]+[(z,-3)],lo=0)
                marks.append(z)
        else:
            z = m.var()
            for e in es:
                m.row([(z,1),(e,-1)],lo=0)
            m.row([(z,1)]+[(e,-1) for e in es],hi=0)
            marks.append(z)
    if feature=="branch":
        m.row([(z,1) for z in marks],lo=1)
    else:
        m.row([(e,1) for e in x]+[(z,-1) for z in marks],lo=0)


def conditional(ch,g,edges,block,feature):
    start = perf_counter()
    m = inv.Model()
    x = np.array([m.var(integer=True) for _ in edges])
    flag = m.var(integer=True)
    lengths = inv.geometry(m,x,ch,flag)
    m.lo[flag] = m.hi[flag] = float(block["flag"])
    condition(m,x,edges,feature)
    weights = lengths/lengths.sum()
    cost = np.zeros(len(m.lo))
    cost[x] = weights*(1-2*g)
    cost[flag] = 2.
    y,info = inv.incumbent(m,cost,6.)
    mid = perf_counter()
    record = dict(solver=info,seconds=mid-start,outcome="unresolved")
    if y is None:
        if info["status"]==2:
            record["outcome"] = "reported_infeasible"
        return record
    check(info["status"] in (0,1) and info["max_violation"]<=TOL,"incumbent status")
    bits = np.rint(y[x]).astype(int)
    counts = incidence([e for e,on in zip(edges,bits,strict=True) if on])
    check(counts[feature]>0 and counts["components"]==1,"conditional incidence")
    distance = float(np.average(abs(bits-g),weights=lengths))
    offset = float(weights@g)-2*block["flag"]
    check(abs(info["fun"]+offset-distance)<=TOL,"cost")
    bound = info["mip_dual_bound"]
    lower = None if bound is None else bound+offset
    check(lower is None or lower<=distance+TOL,"dual consistency")
    value = block["distance"]
    if distance < value-TOL:
        outcome = "cheaper"
    elif distance <= value+TOL:
        outcome = "tie_witness"
    elif lower is not None and lower>value+TOL:
        outcome = "cost_barrier"
    else:
        outcome = "unresolved_gap"
    record.update(outcome=outcome,incidence=counts,bits=bits,distance=distance,lower=lower,
                  verification_seconds=perf_counter()-mid)
    return record


def projection(out):
    start = perf_counter()
    old = read(ABC/"birth.json")
    meta = old["birth"]
    fields = np.asarray(meta["field_coefficients"],float)
    check(fields.shape==(36,3,49) and meta["mix_type"]==3,"frozen fields")
    basis = inv.Basis()
    latent = [inv.cc.chart(basis,q,n=121) for q in fields]
    check([len(ch.paths) for ch in latent]==meta["latent_paths"],"latent paths")
    charts,gates,trace = inv.allocate(latent)
    check(len(trace)==len(meta["relaxed_trace"])==2 and all(r["accepted_relaxed"] for r in trace),
          "allocation")
    for new,old_step in zip(trace,meta["relaxed_trace"],strict=True):
        check(old_step["accepted_relaxed"]==new["accepted_relaxed"] and
              all(abs(new[stage][key]-old_step[stage][key])<1e-8
                  for stage in ("before","after") for key in ("worst","mean")),"relaxed trace")
    graphs = read(ABC/"graphs.json")
    paths = read(ABC/"paths.json")["paths"]
    proj = old["projection"]
    rows = []
    for label,ch,g,bits,block,original,path in zip(inv.LABELS,charts,gates,proj["bits"],
            proj["blocks"],graphs,paths,strict=True):
        check(block["flag_minimum_proven"] and set(bits)<={0,1},"frozen selection")
        graph = inv.cc.graph(ch,bits)
        check(d.j.same_state(graph.serial(),original),"graph replay "+label)
        region = inv.a.region(graph,allow_disconnected=True)
        check(inv.v.path(region)==path,"path replay "+label)
        edges = [p.ends for p in ch.paths]
        selected = [e for e,on in zip(edges,bits,strict=True) if on]
        lengths = np.asarray([p.length for p in ch.paths])
        dist = float(np.average(abs(np.asarray(bits)-g),weights=lengths))
        check(abs(dist-block["distance"])<1e-8,"distance "+label)
        base = incidence(selected)
        check(base==incidence(graph.edges) and base==dict(branch=0,cycle=0,components=1,terminals=2),
              "baseline incidence")
        rows.append(dict(label=label,latent=incidence(edges),selected=base,edges=edges,
                         gates=g,lengths=lengths,below_half=(g<.5).sum(),flag=block["flag"],distance=dist))
    elapsed = perf_counter()-start
    save(out/"replay.json",dict(trace=trace,rows=rows))
    counts = {}
    for feature in ("branch","cycle"):
        for row,ch,g,block in zip(rows,charts,gates,proj["blocks"],strict=True):
            row[feature] = (conditional(ch,g,row["edges"],block,feature)
                            if row["latent"][feature] else dict(outcome="absent"))
        counts[feature] = dict(Counter(r[feature]["outcome"] for r in rows))
        save(out/"access.json",rows)
    return dict(counts=counts,replay_seconds=elapsed,
                calls=sum(v for c in counts.values() for k,v in c.items() if k!="absent"),
                gates_below_half=sum(r["below_half"] for r in rows),
                intervals=sum(len(r["edges"]) for r in rows),seconds=perf_counter()-start)


def cavities(mask):
    open_cells = np.pad(~np.asarray(mask,bool),1,constant_values=True)
    labels,n = ndimage.label(open_cells)
    todo = set(map(tuple,np.argwhere(open_cells)))
    count = 0
    while todo:
        queue = [todo.pop()]
        count += 1
        while queue:
            i,k = queue.pop()
            for p in ((i-1,k),(i+1,k),(i,k-1),(i,k+1)):
                if p in todo:
                    todo.remove(p)
                    queue.append(p)
    check(count==n and labels[0,0]!=0,"four-connected cavity verification")
    return n-1


def counter(out):
    data = read(ROOT/"division.json")
    with np.load(ROOT/"division.npz",allow_pickle=False) as z:
        ink,masks = z["ink"],z["masks"]
    rows = []
    check(masks.shape[:4]==(2,9,3,2) and ink.shape[:2]==(2,9),"counter domain")
    for arm,key in enumerate(("before","after")):
        for h,p in enumerate(ink[arm]):
            for k,stage in enumerate(d.optical(dict(ink=p,stages=masks[arm,h]))):
                expected = data[key][3*h+k]["values"]
                views = [p,*stage]
                solid = [m>d.q.c.CFG["threshold"] for m in views]
                original = [list(inv.sr.sk.topology(m)) for m in solid]
                check(original==expected,"topology replay")
                independent = [cavities(m) for m in solid]
                rows.append(dict(program=key,offset=h,size=(14,18,24)[k],
                                 original=[r[1] for r in original],four=independent))
    save(out/"cavities.json",rows)
    return {key:sum(r[key][3]!=r[key][4] for r in rows if r["program"]=="after")
            for key in ("original","four")}


def mask_audit(out):
    with np.load(ABC/"masks.npz",allow_pickle=False) as z:
        masks = z["masks"]
    views = read(ABC/"copies.json")
    image = Image.new("L",(610,3*155+42),255)
    draw = ImageDraw.Draw(image)
    draw.text((12,10),"Stored masks                 Raw pair                      Minimized pair",fill=0,font_size=16)
    cache = {}
    check(len(views)==3,"witness coverage")
    for n,item in enumerate(views):
        i,k = item["pair"]
        h,t = item["source_phase"],item["target_phase"]
        size = int(item["channel"].split("/")[0])
        level = (14,18,24).index(size)
        y = n*155+50
        draw.multiline_text((12,y+32),f"{inv.LABELS[i].upper()} / {inv.LABELS[k].upper()}\n{size} px\nOffsets {h}, {t}",fill=0,font_size=16)
        for j,name in enumerate(("raw","minimized")):
            reps = []
            for side,(idx,off) in enumerate(((i,h),(k,t))):
                mask = masks[idx,off,level,j]
                reps.append(d.j.foundation.math_controls.mask_orbit(mask,cache))
                tile = Image.fromarray(np.uint8(255-255*mask)).resize((112,112),Image.Resampling.NEAREST)
                image.paste(tile,(136+232*j+112*side,y))
            item[name] = d.j.foundation.orbit.witness(*reps)
        check(item["minimized"]==item["witness"],"minimized witness replay")
    image.save(out/"twins.png")
    save(out/"twins.json",views)
    nominal = np.zeros(630,bool)
    robust = np.zeros(630,bool)
    for c in range(7):
        with np.load(ABC/f"channel-{c}.npz",allow_pickle=False) as z:
            values = z["values"]
            check(np.array_equal(z["pairs"],pairs) and
                  values.shape==((630,9,9) if c else (630,1,1)),"pair coverage")
            check(np.isfinite(values).all() and all(np.max(abs(values-z[key]))<=1e-6 and
                  np.array_equal(values>.74,z[key]>.74) for key in ("dense","recorded")),"score parity")
            nominal |= values[:,0,0]>.74
            robust |= (values>.74).any(axis=(1,2))
    check(nominal.sum()==601 and robust.sum()==609,"flag totals")
    return dict(offset_only=[inv.LABELS[i]+inv.LABELS[k] for i,k in pairs[robust & ~nominal]],
                raw_matches=sum(v["raw"]["equivalent"] for v in views),minimized=len(views))


def run(out):
    start = perf_counter()
    counter_result = counter(out)
    masks = mask_audit(out)
    verify = perf_counter()-start
    result = projection(out)
    save(out/"summary.json",dict(status="DIAGNOSTIC_ONLY",request=os.environ["GITHUB_SHA"],
         source=read(Path(__file__).with_name("response-audit-request.json"))["source_commit"],
         cavities=counter_result,masks=masks,projection=result,mask_verification_seconds=verify,
         seconds=perf_counter()-start,peak_KiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss))


if __name__=="__main__":
    try:
        run(Path(sys.argv[1]))
    except Exception as exc:
        tb = exc.__traceback__
        while tb.tb_next:
            tb = tb.tb_next
        print(f"Access {type(exc).__name__} in {tb.tb_frame.f_code.co_name} line {tb.tb_lineno}, "
              f"{' '.join(str(exc).splitlines())[:180]}",file=sys.stderr)
        sys.exit(13)
