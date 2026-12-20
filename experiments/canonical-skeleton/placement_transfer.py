"""D1. Independent placement challenges for two exposed repairs. No proposals."""
from hashlib import sha256
from itertools import combinations, product
import json
import os
from pathlib import Path
import resource
import sys
from time import perf_counter

import numpy as np

import junction_response as c3
import terminal_placement as terminal
from response_audit import PAIRS, VIEWS, check, read, save

a, b, d, j, q, r, sv = c3.a, c3.b, c3.d, c3.j, c3.q, c3.r, c3.sv
f = b.f
C3 = sv.ROOT/"response-audit-20261218-04"
EARLY = sv.archive(5)
FAMILY = ("line", "fanLine", "fanTips", "fanBoth")
NAMES = tuple(x+u for u in "01" for x in FAMILY) + terminal.ARMS
MOVES = tuple((x+u, y+u) for u in "01" for x,y in combinations(FAMILY,2)) + (
    ("S0","T0"), ("S1","T1"), ("S0","S1"), ("T0","T1"))
MID = tuple(i*(24/112)/8 for i in (-3,-1,1,3))
PHASES = terminal.PHASES + tuple(product((-.10,.10),repeat=2)) + tuple(product(MID,repeat=2))
IDS = j.index(len(PHASES))
PARTS = ("axis","first","diagonal","outer","corners","crossed","fresh")
PROFILE = ((1,0,0,2,0),(1,1,0,0,0),(1,0,0,3,1),(1,0,0,2,0))


def layer(ch, x, y):
    if ch == "axis":
        return 0
    if max(x,y) >= 17:
        return 6 if min(x,y) >= 17 else 5
    return 1 + sum(max(x,y) >= k for k in (5,9,13))


LAYER = np.array([layer(ch,x,y) for i,k,ch,x,y in IDS])
CUTS = {key:LAYER==h for h,key in enumerate(PARTS)}
CUTS.update(nine=LAYER<=2, thirteen=LAYER<=3, seventeen=LAYER<=4,
            fresh_axes=(LAYER==0)|(LAYER==6), full=LAYER>=0)


def vector(table, h):
    return np.concatenate([table[i,k,h,h] for i,k in PAIRS])


def fixtures(out, groups):
    check(len(set(PHASES))==len(PHASES)==33 and PHASES[14]==(-.10,.10)
          and len(set(MOVES))==len(MOVES)==16 and len(IDS)==39210
          and np.bincount(LAYER).tolist()==[6,900,2016,3168,4320,19584,9216]
          and len(d.GRID)==1200 and j.jr.LIMIT==.74 and q.c.CFG["analysis_px"]==112
          and list(a.CHANNELS)==VIEWS and list(j.jr.PAIRS)==PAIRS, "D1 domain")
    prior = {}
    for root, names, count, request, source in (
            (C3, c3.NAMES, 9, "e6f4f394cad2e81acb5694265ea1efe61ad95b26",
             "e1f5f3e1ba20d2e78ae0bca567aff41cf3b713dc"),
            (EARLY, terminal.ARMS, 13, "c656c9866eeee34b84d053983687424bd8bd4ea7",
             "00d073585913d09eb8e4491a8e9c226a9e8f9ca3")):
        meta, summary = read(root/"index.json"), read(root/"summary.json")
        check(summary["source"]==source and summary["request"]==request and
              summary["status"]=="DIAGNOSTIC_ONLY" and meta["arms"]==list(names) and
              np.array_equal(meta["transforms"],d.GRID) and np.array_equal(meta["phases"],PHASES[:count])
              and meta["rows"]==j.index(count), "archive identity or grid")
        old = c3.diagonal(root/("nine.npz" if count==9 else "full.npz"),"values")
        check(len(old)==6*len(names),"archived pair keys")
        for name in NAMES:
            if name not in names:
                continue
            rec = read(root/(name+".json"))
            check([z["identity"] for z in rec]==list(range(4)), "slot order")
            group = j.export([f.restore(z["state"]) for z in rec],name,out)
            groups[name] = group
            check(snapshot(group)==wire(rec), "fixture drift "+name)
            prior[name] = (root, count, vector(old,names.index(name)), summary["arms"][name])
    check(tuple(groups)==NAMES,"fixture order")
    return prior


def extend(group, name, prior, out):
    root, count, _, arm = prior
    copy = j.restart(group,name,out)
    for z in copy:
        z["phases"].extend(j.r.phase_descriptions(z, PHASES[:1]+PHASES[5:])[1:])
    arrays = j.raster_arrays(copy)
    suffix = "-audit" if count==9 else "-full"
    for stem,n in (("",5),(suffix,count)):
        with np.load(root/(name+stem+"-pixels.npz"),allow_pickle=False) as ref:
            check(set(ref.files)==set(arrays) and all(np.array_equal(ref[k],v[:,:n])
                  for k,v in arrays.items()), "archived pixels "+name)
    np.savez_compressed(out/(name+"-audit-pixels.npz"),**arrays)
    j.r.phase_charts(copy,out,name+"-audit",range(33))
    nine = j.guards([dict(z,phases=z["phases"][:9]) for z in copy])
    check(nine["affine"]["tested"]==6 and all(len(z["phases"])==33 for z in copy), "guard coverage")
    top = [j.r.topology_profile(z["phases"]) for z in copy]
    check(all(row["tested"]==198 for row in top),"topology coverage")
    views, unique = j.foundation.orbit_views(copy)
    copies = [dict(pair=[i,k],**hit) for i,k in PAIRS
              for hit in j.foundation.pair_orbits(views[i],views[k])]
    valid = bool(nine["passed"] and not copies and not any(t["mismatches"] for t in top))
    check(nine["passed"]==arm["guards"],"archived nine-offset guards "+name)
    if count==13:
        check(not any(t!=z["d"]["quality"]["vector_topology"] for z,p in zip(copy,top,strict=True)
                      for row in p["rows"][:13] for t in row.values()),"terminal topology replay")
        initial,_ = j.foundation.orbit_views([dict(z,phases=z["phases"][:13]) for z in copy])
        check(not any(j.foundation.pair_orbits(initial[i],initial[k]) for i,k in PAIRS),
              "terminal orbit replay")
    save(out/(name+"-guards.json"),dict(nine=nine,topology=top,unique_masks=unique,
         copies=copies,passed=valid))
    return copy, dict(nine=bool(nine["passed"]),full=valid)


def novelty(group):
    def counts(images):
        keys = [np.ascontiguousarray(z).tobytes() for z in images]
        old, fresh = set(keys[:17]), keys[17:]
        return dict(unique=len(set(fresh)),new_unique=len(set(fresh)-old),
                    repeated=sum(key in old for key in fresh))
    rows = []
    for z in group:
        phases = z["phases"]
        row = dict(ink=counts(p["ink"] for p in phases))
        for h,ch in enumerate(VIEWS[1:]):
            row[ch] = counts(p["stages"][h//2][h%2] for p in phases)
        rows.append(row)
    return rows


def relationships(group, name, out):
    earlier = name in terminal.ARMS
    profiles = np.empty((4,33,3,2,5),int)
    kept = np.ones((4,33,3,2),bool)
    traces = {}
    for slot,z in enumerate(group):
        if not earlier:
            if slot==0:
                target = (12., r.c.Y-.75*r.c.HEIGHT)
                expect = (2,[])
            elif slot==1:
                hub, _, rays = c3.axes(z["s"].graph)
                target, expect = "area", (3,[hub])
            elif slot==2:
                target, expect = "topology", (0,[])
            else:
                sites = np.array([[x,12.] for x in r.X])+r.SHIFTS[int(name[-1])]
                target, expect = "topology", (4,list(sites))
            rows = b.trace(z,target,expect,phases=PHASES)
            check(len(rows)==99,"relationship coverage")
            traces[slot] = rows
        for p,(offset,desc) in enumerate(zip(PHASES,z["phases"],strict=True)):
            for h,(size,stages) in enumerate(zip(sv.SIZES,desc["stages"],strict=True)):
                frame = a.vc.inverse_frame(desc["ink"],size)
                if not earlier:
                    row = rows[3*p+h]
                    check(row["offset"]==offset and row["size"]==size,"trace order")
                    row["links"] = []
                check(len(stages)==2, "mask channels")
                for kind,mask in enumerate(stages):
                    profile = sv.incidence(mask)
                    profiles[slot,p,h,kind] = profile
                    if earlier:
                        kept[slot,p,h,kind] = profile==PROFILE[slot]
                        continue
                    e = row["extraction"][kind]
                    check(profile==(*e["topology"],e["isolated"],e["terminal_pixels"],
                                    len(e["junction_pixels"])), "incidence parity")
                    if slot==0:
                        detail = dict(linked=all(v==name.startswith("fanBoth") for v in row["values"]))
                    elif slot==1:
                        detail = c3.terminal_view(mask,frame,hub+offset,rays)
                    elif slot==2:
                        detail = dict(linked=all(v==(1,1) for v in row["values"]))
                    else:
                        detail = dict(linked=r.linkage(mask,frame,sites+offset))
                    row["links"].append(detail)
                    kept[slot,p,h,kind] = e["incidence"] and detail["linked"]
    if earlier:
        expected = [[8,0,1]] if name=="S0" else []
        check(np.argwhere(~kept[2,:13]).tolist()==expected, "terminal incidence replay "+name)
    save(out/(name+"-support.json"),dict(profiles=profiles,kept=kept,traces=traces))
    return dict(nine=bool(kept[:,:9].all()), full=bool(kept.all()), novelty=novelty(group),
                fresh=bool(kept[:,17:].all()), misses=np.argwhere(~kept),
                links=kept.sum(axis=(1,2)))


def replay_centers(groups, scores):
    rows = {}
    for key in ("fanTips","fanBoth"):
        x,y = key+"0",key+"1"
        left = groups[x][3]["phases"][0]
        right = groups[y][3]["phases"][14]
        ink = np.array_equal(left["ink"],right["ink"])
        masks = [np.array_equal(u,v) for l,rhs in zip(left["stages"],right["stages"],strict=True)
                 for u,v in zip(l,rhs,strict=True)]
        def focal(name,h):
            return scores[name][[ix for ix,(i,k,ch,p,t) in enumerate(IDS)
                                 if (i,k,ch,t)==(1,3,"14/minimized",h) and p<9]]
        old, new = focal(x,0), focal(y,14)
        check(len(masks)==6 and len(old)==len(new)==9 and
              np.flatnonzero(old>.74).tolist()==[0,2,3,4,6,8], "C3 reversal control")
        err = float(abs(old-new).max())
        same = bool(np.array_equal(old>.74,new>.74) and err<=1e-6)
        rows[key] = dict(ink=ink,masks=masks,original=old,shifted=new,error=err,
                         failed=np.flatnonzero(new>.74),reproduced=bool(ink and all(masks) and same))
        check(not ink or all(masks), "equal ink with inconsistent extraction")
        check(not all(masks) or same, "equal masks with inconsistent scores")
    return rows


def wire(records):
    return f.wire([dict(state=z["state"],path=z["path"]) for z in records]).encode()


def snapshot(group):
    return wire(z["record"] for z in group)


def reload_bytes(data):
    records = json.loads(data)
    check(len(records)==4 and wire(records)==data, "checkpoint shape or canonical bytes")
    states = [f.restore(z["state"]) for z in records]
    check(wire(dict(state=q.serial(s),path=q.v.path(s.region(q.v.FINE_TOL))) for s in states)==data,
          "checkpoint re-export")


def transaction(path, original, trial, replace):
    """Rollback leaves the original file untouched, even on a bad staged export."""
    stage = path.with_suffix(".stage")
    check(not path.exists() and not stage.exists(), "occupied replay path")
    reload_bytes(original)
    path.write_bytes(original)
    try:
        stage.write_bytes(trial)
        data = stage.read_bytes()
        check(data==trial and path.read_bytes()==original, "staging changed snapshot")
        reload_bytes(data)
        if replace:
            stage.replace(path)
    finally:
        stage.unlink(missing_ok=True)
    result = path.read_bytes()
    check(result==(trial if replace else original), "non-atomic checkpoint")
    reload_bytes(result)
    return dict(file=path.name,original=sha256(original).hexdigest(),
                trial=sha256(trial).hexdigest(),result=sha256(result).hexdigest())


def changes(x,y,rx,ry,guards,retained):
    for values,ref in ((x,rx),(y,ry)):
        check(values.shape==ref.shape==(len(IDS),), "transaction coverage")
        j.jr.parity(values,ref)
    delta = j.jr.change(x,y)
    partitions = {}
    for label,mask in CUTS.items():
        chosen = np.flatnonzero(mask)
        repaired = chosen[(x[mask]>.74)&(y[mask]<=.74)]
        lost = chosen[(x[mask]<=.74)&(y[mask]>.74)]
        partitions[label] = dict(rows=len(chosen),repaired=len(repaired),new=len(lost),
            before=float(x[mask].max()),after=float(y[mask].max()),
            worst_new=int(lost[y[lost].argmax()]) if len(lost) else None)
    progress = {}
    for key in ("nine","full"):
        flags = []
        for which in ("all","visible"):
            ix = CUTS[key] if which=="all" else CUTS[key] & ~CUTS["axis"]
            primary = j.jr.change(x[ix],y[ix])
            independent = j.jr.change(rx[ix],ry[ix])
            partitions[key][which] = dict(gain=primary["gain"],verified_gain=independent["gain"],
                agrees=primary["protected_gain"]==independent["protected_gain"])
            flags.append(primary["protected_gain"] and independent["protected_gain"])
        progress[key] = bool(guards[key] and all(flags))
    protected = all(progress.values())
    return dict(partitions=partitions,new=delta["new_failures"],repaired=delta["resolved"],
                guards=guards,progress=progress,protected=protected,retained=retained,
                replace=bool(protected and retained and not np.any(y>.74)))


def run(out,groups):
    start = perf_counter()
    prior = fixtures(out,groups)
    before = {name:snapshot(group) for name,group in groups.items()}
    first = list(groups.values())
    initial = j.measure(first,j.r.PHASES,out/"five.npz",within=True)
    measured = perf_counter()
    copies, guards, support = {}, {}, {}
    for name,group in groups.items():
        copies[name],guards[name] = extend(group,name,prior[name],out)
        support[name] = relationships(copies[name],name,out)
    full = list(copies.values())
    save(out/"index.json",dict(arms=NAMES,phases=PHASES,rows=IDS,transforms=d.GRID,
         partitions=PARTS,layer=LAYER,moves=MOVES,terminal_profiles=PROFILE))
    restarted = perf_counter()
    table = j.measure(full,PHASES,out/"full.npz",within=True)
    scored = perf_counter()
    opt = dict(phase_count=33,filename="full.npz")
    verification = d.verify(full,out,expected_groups=12,within=True,**opt)
    verified = c3.diagonal(out/"verified.npz","dense")
    scores, refs, arms = {}, {}, {}
    for h,name in enumerate(NAMES):
        root, n, old, arm = prior[name]
        x = scores[name] = vector(table,h)
        y = refs[name] = vector(verified,h)
        err = j.jr.parity(x[CUTS["nine" if n==9 else "thirteen"]],old)
        overlap = j.jr.parity(x[LAYER<=1],vector(initial,h))
        check(before[name]==snapshot(copies[name])==wire(read(root/(name+".json"))),
              "restart mutation "+name)
        if n==9:
            check(support[name]["nine"]==arm["retained"],"C3 relationship replay "+name)
        parts = {}
        for label,mask in CUTS.items():
            ids = np.flatnonzero(mask)
            parts[label] = dict(**j.jr.statistics(x[mask]),worst_row=IDS[ids[x[mask].argmax()]])
        check(parts["nine" if n==9 else "thirteen"]["flags"]==
              arm["scores" if n==9 else "all"]["flags"], "archived flags")
        arms[name] = dict(guards=guards[name],support=support[name],partitions=parts,
             archive_error=err,overlap_error=overlap,verification_error=j.jr.parity(x,y))
    centers = replay_centers(copies,scores)
    save(out/"centers.json",centers)
    winners = d.witness_chart(full,out,NAMES,**opt)
    for label in ("crossed","fresh"):
        winners_at = d.witness_chart(full,out,NAMES,visible=CUTS[label][1:6535],chart=label+".png",**opt)
        save(out/(label+".json"),winners_at)
    results = {}
    for x,y in MOVES:
        valid = {k:guards[x][k] and guards[y][k] for k in ("nine","full")}
        record = changes(scores[x],scores[y],refs[x],refs[y],valid,support[y]["full"])
        key = x+"-"+y
        record["checkpoint"] = transaction(out/(key+"-state.json"), before[x],before[y],record["replace"])
        results[key] = record
    check(all(before[n]==snapshot(groups[n])==snapshot(copies[n])==wire(read(out/(n+".json")))
              for n in NAMES),"initial state mutated")
    save(out/"transactions.json",results)
    renders = sum(len(z["phases"])*2 for g in first for z in g) + sum(
        len(z["phases"])-5 for g in full for z in g)
    check(renders==1824 and sum(row.size for row in table.values())==470520, "work coverage")
    save(out/"summary.json",dict(status="DIAGNOSTIC_ONLY",request=os.environ["GITHUB_SHA"],
         source=read(Path(__file__).with_name("response-audit-request.json"))["source_commit"],
         arms=arms,centers=centers,winners=winners,verification=verification,
         work=[d.work(first),d.work(full)],observation_renders=renders,
         raw_masks=3*renders,minimized_masks=3*renders,
         progress=[k for k,z in results.items() if z["protected"]],
         replacements=[k for k,z in results.items() if z["replace"]],
         initial_seconds=measured-start,restart_and_guards_seconds=restarted-measured,
         full_seconds=scored-restarted,seconds=perf_counter()-start,
         peak_KiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss))


if __name__=="__main__":
    out = Path(sys.argv[1])
    groups = {}
    try:
        try:
            run(out,groups)
        finally:
            if groups:
                intro = ["# D1. Fixed repairs across raster positions","",
                    "Rows 1–8 show C3 before and after the junction, H and bend edits at each placement. "
                    "Rows 9–12 show the original and rerouted terminal at two placements. "
                    "All rejections included. The axes omit the signed bridge. "
                    "Triplets show 14, 18 and 24 px. Blue is transformed onto orange.","",
                    "View indices 0–8 reproduce the original comparisons. Positions 9–12 are outer axial "
                    "offsets and 13–16 are corners. H at 14 replays the old center for shifted C3. "
                    "Positions 17–32 sample the new four-by-four grid.","",
                    "[Protocol](../../../PLACEMENT_TRANSFER.md) · [Offsets and rows](index.json) · "
                    "[Results](summary.json) · [Before and after](transactions.json) · "
                    "[Center replay](centers.json)",""]
                for label,title in (("crossed","One new position"),("fresh","Both positions new")):
                    if (out/(label+".png")).exists():
                        intro.extend([f"## {title}", "", f"![{title}]({label}.png)", ""])
                intro.extend(["## Whole panel",""])
                d.gallery(groups,out,intro)
    except Exception as exc:
        tb = exc.__traceback__
        while tb.tb_next:
            tb = tb.tb_next
        print(f"D1 {type(exc).__name__} in {tb.tb_frame.f_code.co_name} line {tb.tb_lineno}, "
              f"{' '.join(str(exc).splitlines())[:210]}",file=sys.stderr)
        sys.exit(19)
