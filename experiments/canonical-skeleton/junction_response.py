"""C3. Exhaust a three-edit diagnostic and attribute the exposed T/H conflict."""
from itertools import permutations
import os
from pathlib import Path
import resource
import sys
from time import perf_counter

import numpy as np

import rival_support as r
from response_audit import check, read, save

a, b, d, j, q, sv = r.a, r.b, r.d, r.j, r.q, r.sv
C2 = sv.ROOT/"response-audit-20261218-03"
BASE = ("line", "bend", "tips", "both")
CUBE = BASE + ("fanLine", "fanBend", "fanTips", "fanBoth")
EXTRA = ("turn", "slide", "centered")
NAMES = tuple(x+u for u in "01" for x in CUBE+EXTRA)
TIPS = [0, 2, 3]


def axes(g):
    check(g.edges == ((0,1),(1,2),(1,3)) and np.max(abs(g.handles)) < 1e-12, "three rays")
    hub = g.nodes[1,:2]
    delta = g.nodes[TIPS,:2]-hub
    length = np.linalg.norm(delta,axis=1)
    check(length.min() > 0, "collapsed arm")
    return hub, length, delta/length[:,None]


def center(g):
    hub, length, unit = axes(g)
    return hub + (length**2 @ unit)/(2*length.sum())


def gaps(unit):
    angle = np.sort(np.degrees(np.arctan2(unit[:,1], unit[:,0])))
    return np.diff(np.r_[angle, angle[0]+360])


def variants(s):
    g = s.graph
    hub, length, unit = axes(g)
    check(np.linalg.norm(unit[0]+unit[1]) < 1e-10 and abs(unit[0]@unit[2]) < 1e-10,
          "expected opposite arms and perpendicular ray")

    def move(rays):
        nodes = g.nodes.copy()
        nodes[TIPS,:2] = hub+length[:,None]*rays
        return s.replace_graph(a.Graph(nodes, g.edges, g.handles.copy()))

    cs, sn = np.sqrt(3.)/2, .5
    rays = unit.copy()
    rays[:2] = cs*unit[:2]-sn*unit[2]
    fan = move(rays)
    turn = move(unit @ np.array([[cs,sn],[-sn,cs]]))
    delta = center(fan.graph)-center(g)
    return dict(tee=s, fan=fan, turn=turn, slide=q.translated(s,delta),
                centered=q.translated(fan,-delta))


def spec(name):
    key, u = name[:-1], name[-1]
    if key in EXTRA:
        return "both"+u, key
    k = CUBE.index(key)
    return BASE[k%4]+u, "tee" if k<4 else "fan"


def programs():
    source = r.programs()
    forks = variants(source["line0"][1])
    groups = {}
    for name in NAMES:
        parent, mode = spec(name)
        states = source[parent].copy()
        states[1] = forks[mode]
        groups[name] = states
    return groups


def inputs(out, groups):
    meta = read(C2/"index.json")
    check(meta["arms"] == list(r.NAMES) and meta["rows"] == d.IDS and
          np.array_equal(meta["transforms"],d.GRID) and np.array_equal(meta["phases"],j.AUDIT)
          and len(d.IDS)==2922 and len(d.GRID)==1200 and j.jr.LIMIT==.74, "C2 domain")
    for name, row in programs().items():
        canonical = [r.c.f.restore(q.serial(s)) for s in row]
        for s, z in zip(row, canonical, strict=True):
            check(s.region(.01).equals(z.region(.01)) and
                  all(b.pa.resolution(max(rad))==9 for p,rad in a.curves(z.graph)), "geometry replay")
        groups[name] = j.export(canonical, name, out)


def terminal_view(mask, frame, site, unit):
    chains, pts = sv.sk._chains(mask)
    nodes = {p:len(sv.sk._neighbors(p,pts)) for p in pts}
    ends = sorted(p for p,k in nodes.items() if k==1)
    hubs = [p for p,k in nodes.items() if k>=3]
    result = dict(linked=False, terminals=[frame(p) for p in ends], hubs=[frame(p) for p in hubs])
    if len(ends)!=3 or len(hubs)!=1 or nodes[hubs[0]]!=3 or 0 in nodes.values():
        return result
    hub = hubs[0]
    links = {frozenset((c[0],c[-1])) for c in chains}
    if (len(chains)!=3 or links!={frozenset((p,hub)) for p in ends}
            or np.linalg.norm(frame(hub)-site)>1. or sv.sk.topology(mask)!=(1,0)):
        return result
    delta = np.asarray(result["terminals"])-frame(hub)
    rays = delta/np.linalg.norm(delta,axis=1)[:,None]
    dots = rays@unit.T
    assigned = dots.argmax(axis=1)
    sorted_dot = np.sort(dots,axis=1)
    ok = (len(set(assigned))==3 and np.all(sorted_dot[:,-1]>0) and
          np.all(sorted_dot[:,-1]-sorted_dot[:,-2]>1e-10))
    result.update(linked=bool(ok), assignment=assigned, gaps=gaps(rays))
    return result


def trace(z):
    g = z["s"].graph
    site, length, unit = axes(g)
    records = b.trace(z,"area",(3,[site]))
    linked = []
    for t,(offset,desc) in enumerate(zip(j.AUDIT,z["phases"],strict=True)):
        for h,(size,stages) in enumerate(zip(sv.SIZES,desc["stages"],strict=True)):
            frame = a.vc.inverse_frame(desc["ink"],size)
            row = records[3*t+h]
            check(row["size"]==size and np.array_equal(row["offset"],offset), "offset order")
            views = [terminal_view(mask,frame,site+offset,unit) for mask in stages]
            row["connections"] = views
            linked.append([v["linked"] and e["incidence"] for v,e in
                           zip(views,row["extraction"],strict=True)])
    count = np.sum(linked,axis=0)
    check(len(records)==27 and count.shape==(2,), "junction coverage")
    maxima = [float(max(v["gaps"])) for row in records for v in row["connections"] if v["linked"]]
    return dict(site=site, lengths=length, gaps=gaps(unit), center=center(g), area=z["d"]["region"].area,
                links=count, retained=bool(np.all(count==27)), rows=records,
                widest_range=[min(maxima),max(maxima)] if maxima else None)


def same(z, rec, arrays, old, i):
    return (j.same_state(z["record"]["state"],rec["state"]) and z["record"]["path"]==rec["path"]
            and all(np.array_equal(p[i],old[k][i]) for k,p in arrays.items()))


def evidence(full, out):
    seen, traces = {}, {}
    for name, group in zip(NAMES,full,strict=True):
        parent, mode = spec(name)
        records = read(C2/(parent+".json"))
        arrays = j.raster_arrays(group)
        with np.load(C2/(parent+"-audit-pixels.npz"),allow_pickle=False) as old:
            for i in ([0,1,2,3] if mode=="tee" else [0,2,3]):
                check(same(group[i],records[i],arrays,old,i), "changed C2 column")
        z = group[1]
        if mode in seen:
            rec, ref = seen[mode]
            check(same(z,rec,arrays,ref,1), "junction drift")
        else:
            seen[mode] = z["record"], arrays
            traces[mode] = trace(z)
    check(len(traces)==5, "junction variants")
    save(out/"junctions.json", traces)
    return traces


def grids(grid):
    sx, sy = grid[:,:2].T
    ratio = np.maximum(sx/sy,sy/sx)
    return np.stack((sx==sy, ~np.isclose(ratio,ratio.max(),rtol=0,atol=1e-12),
                     np.ones(len(grid),bool)))


def remax(left, right, masks):
    check(left.shape==right.transpose(1,0,2).shape and left.shape[-1]==masks.shape[-1],
          "transform coverage")
    check(masks.all(axis=1)[-1] and masks.any(axis=1).all() and
          np.all(~masks[:-1]|masks[1:]), "transform nesting")
    both = np.maximum(left,right.transpose(1,0,2))
    return np.stack([both[:,:,m].max(axis=2).ravel() for m in masks])


def measure_pair(group, masks):
    def directed(target, source):
        refs = np.stack([d.fields(p,d.IDENTITY)[0] for p in target])
        return np.stack([refs@d.fields(p,d.GRID).T for p in source],axis=1)
    rows = []
    for view in d.VIEWS:
        n = 1 if view=="axis" else 9
        x,y = [[d.points(group[i],view,h) for h in range(n)] for i in (1,3)]
        rows.append(remax(directed(x,y),directed(y,x),masks))
    return np.concatenate(rows,axis=1)


def attribution(full, table, out):
    masks = grids(d.GRID)
    check(masks.sum(axis=1).tolist()==[240,1104,1200], "transform families")
    cache, stats, matrices = {}, {}, []
    for h,(name,group) in enumerate(zip(NAMES,full,strict=True)):
        parent, mode = spec(name)
        key = (mode, parent[:-1] in ("both","tips"), parent[-1])
        if key not in cache:
            cache[key] = measure_pair(group,masks)
        scores = cache[key]
        err = j.jr.parity(scores[-1],table[1,3,h,h])
        check(scores.shape==(3,487) and np.isfinite(scores).all() and
              np.all(np.diff(scores,axis=0)>=0), "restricted maxima")
        flags = scores>j.jr.LIMIT
        stats[name] = dict(counts=flags.sum(axis=1), need_unequal=np.flatnonzero(flags[2]&~flags[0]),
                           need_extreme=np.flatnonzero(flags[2]&~flags[1]), parity=err)
        matrices.append(scores)
    check(len(cache)==14, "pair coverage")
    np.savez_compressed(out/"scales.npz", scores=np.stack(matrices), masks=masks)
    save(out/"scales.json", dict(arms=stats, variants=["uniform","without_extremes","full"],
         rows=[row for row in d.IDS if row[:2]==[1,3]], directed_scores=len(cache)*487*2*len(d.GRID)))
    return {k:v["counts"] for k,v in stats.items()}


def routes(edges):
    """Reachability under the actual directed protection rule, including reversals."""
    plans = {}
    for width in (1,2,3):
        paths = {0:[0]}
        pending = [0]
        for i in pending:
            for k in range(8):
                if k not in paths and (i^k).bit_count()<=width and (i,k) in edges:
                    paths[k] = paths[i]+[k]
                    pending.append(k)
        plans[str(width)] = {CUBE[k]:[CUBE[i] for i in path] for k,path in paths.items()}
    orders = {}
    for x,y,z in permutations((1,2,4)):
        seq = (0,x,x+y,x+y+z)
        orders["-".join(CUBE[k] for k in (x,y,z))] = [(i,k) in edges for i,k in zip(seq,seq[1:])]
    return dict(paths=plans, steps=orders,
                minimum_width=next((int(w) for w,p in plans.items() if CUBE[-1] in p),None))


def transitions(scores, refs, arms, out):
    detail, panels, edge_sets = {}, {}, []
    for u in "01":
        def compare(src,dst):
            x,y = src+u,dst+u
            ok = arms[x]["guards"] and arms[y]["guards"]
            rows = r.decision(scores[x],scores[y],refs[x],refs[y],ok)
            detail[x+"-"+y] = rows
            return all(rows[t]["protected_excess"] for t in ("all","visible"))
        edges = {(i,k) for i,x in enumerate(CUBE) for k,y in enumerate(CUBE)
                 if i!=k and compare(x,y)}
        edge_sets.append(edges)
        extras = {x:{s:compare(s,x) for s in ("line","both","fanBoth")} for x in EXTRA}
        def clean(x):
            v = arms[x+u]
            return bool(v["guards"] and v["retained"] and not v["scores"]["flags"])
        panels[u] = dict(**routes(edges),direct=(0,7) in edges, clean=clean("fanBoth"),
                         endpoints=[x for x in CUBE+EXTRA if clean(x)], controls=extras)
    save(out/"contrasts.json",detail)
    return dict(panels=panels, common=routes(edge_sets[0]&edge_sets[1]),
                replicated_repair=all(p["direct"] and p["clean"] for p in panels.values()))


def diagonal(path, key):
    with np.load(path,allow_pickle=False) as data:
        return {(i,k,h,h):v for (i,k,h,t),v in zip(data["keys"],data[key],strict=True) if h==t}


def evaluate(full, guards, table, out):
    traces = evidence(full,out)
    verified = diagonal(out/"verified.npz","dense")
    archived = diagonal(C2/"nine.npz","values")
    old = read(C2/"summary.json")["arms"]
    scores, refs, arms = {}, {}, {}
    for h,name in enumerate(NAMES):
        parent, mode = spec(name)
        prior = old[parent]
        def vector(t,index):
            return np.concatenate([t[i,k,index,index] for i,k in d.PAIRS])
        x,y = vector(table,h),vector(verified,h)
        scores[name], refs[name] = x,y
        trace_row = traces[mode]
        other = prior["other_probes"]
        retained = (prior["links"][0]==prior["links"][3]==27 and other[0] and other[2]
                    and trace_row["retained"])
        arm = dict(guards=guards[h]["passed"], scores=j.describe(x,d.IDS), retained=bool(retained),
                   verification_error=j.jr.parity(x,y), parent=parent, mode=mode,
                   junction=trace_row["links"], rails=prior["links"])
        if mode=="tee":
            arm["c2_error"] = j.jr.parity(x,vector(archived,r.NAMES.index(parent)))
            check(arm["guards"]==prior["guards"] and arm["scores"]["flags"]==prior["scores"]["flags"],
                  "C2 decision")
        arms[name] = arm
    result = transitions(scores, refs, arms, out)
    counts = attribution(full, table, out)
    for u,n in zip("01",(25,21),strict=True):
        check(counts["both"+u][-1]==n, "C2 focal flags")
    return dict(arms=arms, scales=counts, **result)


def run(out, groups):
    start = perf_counter()
    inputs(out,groups)
    full, guards, table, overlap, verification, peaks, first, restarted, scored = d.measure_panel(
        groups,out,expected_groups=len(NAMES))
    report = evaluate(full,guards,table,out)
    save(out/"summary.json",dict(status="DIAGNOSTIC_ONLY", request=os.environ["GITHUB_SHA"],
        source=read(Path(__file__).with_name("response-audit-request.json"))["source_commit"],
        **report, cube=CUBE, shifts=r.SHIFTS, verification=verification,
        winners=peaks, overlap_error=overlap, work=[d.work(list(groups.values())), d.work(full)],
        observation_renders=56*len(full), raw_masks=168*len(full), minimized_masks=168*len(full),
        initial_seconds=first-start, restart_and_guards_seconds=restarted-first, full_seconds=scored-restarted,
        seconds=perf_counter()-start, peak_KiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss))


if __name__=="__main__":
    out = Path(sys.argv[1])
    groups = {}
    try:
        try:
            run(out,groups)
        finally:
            if groups:
                d.gallery(groups,out,["# C3. Junction spacing and protected routes","",
                    "Two placements of the H. Each block shows the eight combinations followed by "
                    "rotation, translation and recentering. All rejections included. "
                    "Triplets show 14, 18 and 24 px. Generating axes omit the filled bridge. "
                    "Witnesses overlay blue source and orange target.","",
                    "[Protocol](../../../JUNCTION_RESPONSE.md) · [Results](summary.json) · "
                    "[Branch checks](junctions.json) · [Transform checks](scales.json) · "
                    "[Changes](contrasts.json)",""])
    except Exception as exc:
        tb = exc.__traceback__
        while tb.tb_next:
            tb = tb.tb_next
        print(f"Junction {type(exc).__name__} in {tb.tb_frame.f_code.co_name} line {tb.tb_lineno}, "
              f"{' '.join(str(exc).splitlines())[:180]}",file=sys.stderr)
        sys.exit(18)
