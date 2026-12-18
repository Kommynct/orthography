"""C2. Exposed physical edits on a two-factor control. No search or admission."""
import math
import os
from pathlib import Path
import resource
import sys
from time import perf_counter

import numpy as np
from shapely.geometry import box

import controlled_opportunities as c
import structural_survival as sv
from response_audit import check, read, save

a, b, d, j, q = c.a, c.b, c.d, c.j, c.q
R = b.R
X = (8.45, 15.55)
SHIFTS = ((0., 0.), (.10, -.10))
# Bend, distribution of extra rail length, and four outward boundary patches.
CASES = {"line": (False, 0, False), "bend": (True, 0, False),
         "tips": (False, 1, False), "both": (True, 1, False),
         "diagonal": (True, 2, False), "tabs": (True, 0, True),
         "bothTabs": (True, 1, True)}
NAMES = tuple(name+str(u) for u in range(2) for name in CASES)
EDGES = (("line","bend"), ("line","tips"), ("line","both"), ("bend","both"),
         ("tips","both"), ("bend","diagonal"), ("bend","tabs"), ("both","bothTabs"),
         ("tabs","bothTabs"), ("diagonal","both"), ("tabs","both"))


def edit(s, mode, tabs):
    check(mode in (0, 1, 2), "extension mode")
    delta = ((0,0,0,0), (-1,1,-1,1), (-2,0,0,2))[mode]
    for i, amount in enumerate(delta):
        if amount:
            s = b.alter(s, node=(i, 1, s.graph.nodes[i, 1]+amount*R))
    if tabs:
        for x, sign in zip(X, (-1, 1), strict=True):
            left, right = sorted((x, x+sign*2*R))
            for y in (10., 14.):
                s = s.surgery(add=box(left, y-R, right, y+R))
    return s


def programs():
    controls = c.programs()[:2]
    rows = {}
    for u, shift in enumerate(SHIFTS):
        for name, (bend, mode, tabs) in CASES.items():
            row = controls[int(bend)].copy()
            s = edit(row[3], mode, tabs)
            row[3] = q.translated(s, np.asarray(shift)) if u else s
            rows[name+str(u)] = row
    return rows


def expected_area(mode, tabs):
    length = 16 + 4*R*bool(mode)
    return 2*R*length + 2*math.pi*R**2 + (X[1]-X[0]-2*R)*2.1 + 8*R**2*tabs


def geometry(z, mode, tabs):
    state = z["s"]
    g = state.graph
    span = np.linalg.norm(g.nodes[[1,3], :2]-g.nodes[[0,2], :2], axis=1)
    check(g.edges == ((0,1),(2,3)) and np.max(abs(g.handles)) < 1e-12
          and abs(span.sum()-16-4*R*bool(mode)) < 1e-8, "rail arclength")
    actual = z["d"]["region"]
    check(j.foundation.archived.read_path(z["record"]["path"]).equals(actual), "path parity")
    inner, outer = d.envelope(state)
    area = expected_area(mode, tabs)
    check(inner.area <= area <= outer.area and inner.difference(outer).area < 1e-9, "area enclosure")
    fine = state.region(.0025)
    return dict(lengths=span, ideal=area, bounds=[inner.area,outer.area], exported=actual.area,
                fine=fine.area, fine_delta=fine.symmetric_difference(actual).area,
                error_bound=actual.difference(inner).area+outer.difference(actual).area)


def linkage(mask, frame, sites):
    """Strict witness for the two named junctions, four limbs and one connecting path."""
    chains, pts = sv.sk._chains(mask)
    deg = {p:len(sv.sk._neighbors(p, pts)) for p in pts}
    roles = {}
    for p, k in deg.items():
        if k == 2:
            continue
        xy = np.asarray(frame(p))
        dist = np.linalg.norm(sites-xy, axis=1)
        i = int(dist.argmin())
        if k == 3 and dist[i] <= 1.:
            roles[p] = i
        elif k == 1 and xy[1] != sites[i, 1]:
            roles[p] = 2+2*i+int(xy[1] > sites[i, 1])
        else:
            return False
    if sorted(roles.values()) != list(range(6)) or len(chains) != 5:
        return False
    links = [sorted((roles.get(ch[0], -1), roles.get(ch[-1], -1))) for ch in chains]
    return sorted(links) == [[0,1], [0,2], [0,3], [1,4], [1,5]]


def rail_trace(z, shift):
    rows = []
    for p, (offset, desc) in enumerate(zip(j.AUDIT, z["phases"], strict=True)):
        sites = np.array([[x,12.] for x in X])+shift+offset
        masks, limits = sv.stages(desc["ink"])
        optical = d.optical(desc)
        for size, images, limit, views in zip(sv.SIZES, masks, limits, optical, strict=True):
            frame = a.vc.inverse_frame(desc["ink"], size)
            check(np.array_equal(images[[0,3]], views[-2:]), "observer parity")
            passing = [linkage(m, frame, sites) for m in images]
            incidence = [sv.incidence(m) for m in images]
            lengths = []
            chains, pts = sv.sk._chains(images[0])
            for ch in chains:
                deg = sorted(len(sv.sk._neighbors(x, pts)) for x in (ch[0], ch[-1]))
                if deg[0] == 1 and deg[1] >= 3:
                    lengths.append(sum(float(np.linalg.norm(np.subtract(x,y))) for x,y in zip(ch,ch[1:])))
            mass = [float(b.observe(im, None if h<2 else frame, "area"))
                    for h, im in enumerate((desc["ink"], *views[:3]))]
            rows.append(dict(size=size, offset=p, mass=mass, cutoff=limit, lengths=sorted(lengths),
                             margins=sorted(l-limit for l in lengths), incidence=incidence, links=passing))
    check(len(rows) == 27, "rail views")
    return rows


def evidence(full, out):
    rail, stats, others = {}, {}, {}
    for name, group in zip(NAMES, full, strict=True):
        shift = SHIFTS[int(name[-1])]
        bend, mode, tabs = CASES[name[:-1]]
        key = (mode, tabs, shift)
        if key not in rail:
            rail[key] = (geometry(group[3], mode, tabs), rail_trace(group[3], shift))
        geo, trace = rail[key]
        counts = np.sum([r["links"] for r in trace], axis=0)
        # Re-use probes only after verifying the fixed columns.
        for i, (feature, expect) in enumerate((((12., c.Y-.75*c.HEIGHT), (2, [])),
                        ("area", (3, [(10.6,12.3)])), ("topology", (0, [])))):
            label = (i, bool(bend) if i==0 else False)
            if label not in others:
                other = b.trace(group[i], feature, expect)
                ok = all(all(e["incidence"] for e in r["extraction"]) for r in other)
                if i == 0:
                    ok &= all(all(v == bend for v in r["values"]) for r in other)
                others[label] = dict(rows=other, passed=bool(ok))
        rivals = [others[k]["passed"] for k in ((0,bend),(1,False),(2,False))]
        stats[name] = dict(geometry=geo, links=counts, other_probes=rivals,
               retained=bool(counts[0] == counts[3] == 27 and all(rivals)))
        save(out / (name+"-relation.json"), dict(**stats[name], rows=trace))
    save(out / "other-probes.json", {str(k):v for k,v in others.items()})
    return stats


def inputs(out, groups):
    rows = programs()
    check(tuple(rows) == NAMES and len(d.IDS)==2922 and len(d.GRID)==1200 and j.jr.LIMIT==.74,
          "domain")
    for name, row in rows.items():
        canonical = [c.f.restore(q.serial(s)) for s in row]
        for s, z in zip(row, canonical, strict=True):
            check(s.region(.01).equals(z.region(.01)) and
                  all(b.pa.resolution(max(r))==9 for p,r in a.curves(z.graph)), "geometry replay")
        groups[name] = j.export(canonical, name, out)


def checks(full, out):
    seen = {}
    for name, group in zip(NAMES, full, strict=True):
        arrays = j.raster_arrays(group)
        bend, mode, tabs = CASES[name[:-1]]
        for i, z in enumerate(group):
            k = (i, (mode, tabs, name[-1]) if i==3 else (bend if i==0 else None))
            pixels = tuple(t[i] for t in arrays.values())
            if k in seen:
                parent, ref = seen[k]
                check(j.same_state(z["record"]["state"], parent["state"]) and
                      z["record"]["path"] == parent["path"] and
                      all(np.array_equal(u,v) for u,v in zip(pixels,ref,strict=True)), "fixed column")
            else:
                seen[k] = (z["record"], pixels)
        if name in ("line0","bend0"):
            old = "base" if name == "line0" else "bow"
            with np.load(sv.archive(15)/(old+"-audit-pixels.npz"), allow_pickle=False) as data:
                check(all(np.array_equal(data[k],v) for k,v in arrays.items()), "C1 pixels")
    check(len(seen) == 14, "program count")


def decision(x, y, ref_x, ref_y, valid):
    rows = c.change(x, y, ref_x, ref_y, valid)
    for name, mask in c.MASKS.items():
        main = j.jr.change(x[mask], y[mask])
        replay = j.jr.change(ref_x[mask], ref_y[mask])
        rows[name].update(excess_gain=main["gain"], reference_excess_gain=replay["gain"],
            protected_excess=bool(valid and main["protected_gain"] and replay["protected_gain"]))
    return rows


def evaluate(full, guards, table, out):
    checks(full, out)
    stats = evidence(full, out)
    with np.load(out/"verified.npz", allow_pickle=False) as f:
        verified = {tuple(k):v for k,v in zip(f["keys"], f["dense"], strict=True)}
    scores, refs, arms = {}, {}, {}
    for h, name in enumerate(NAMES):
        x, y = [np.concatenate([t[i,k,h,h] for i,k in d.PAIRS]) for t in (table, verified)]
        scores[name], refs[name] = x, y
        report = j.describe(x, d.IDS)
        arms[name] = dict(**stats[name], scores=report, guards=guards[h]["passed"],
                          verification_error=j.jr.parity(x,y))
        if name in ("line0","bend0"):
            old = sv.official(15, "base" if name=="line0" else "bow")
            arms[name]["c1_error"] = j.jr.parity(x, old.ravel())
    detailed, contrasts, panels = {}, {}, {}
    for suffix in ("0","1"):
        for u, v in EDGES:
            p, r = u+suffix, v+suffix
            key = p+"-"+r
            rows = decision(scores[p], scores[r], refs[p], refs[r],
                            arms[p]["guards"] and arms[r]["guards"])
            detailed[key] = rows
            contrasts[key] = {k:dict(gain=t["excess_gain"], new=len(t["new"]),
                repaired=len(t["repaired"]), protected=t["protected_excess"]) for k,t in rows.items()}
        def gain(u, v):
            t = contrasts[u+suffix+"-"+v+suffix]
            return t["all"]["protected"] and t["visible"]["protected"]
        def clean(name):
            z = arms[name+suffix]
            return bool(z["guards"] and z["retained"] and not z["scores"]["flags"])
        panels[suffix] = dict(protected_joint=gain("line","both"),
            protected_rival=gain("bend","both"), clean_joint=clean("both"),
            single_bend=gain("line","bend"), single_tips=gain("line","tips"),
            diagonal=clean("diagonal"), tabs=clean("tabs"), both_tabs=clean("bothTabs"))
    save(out/"contrasts.json", detailed)
    check(arms["line0"]["scores"]["flags"]==437 and arms["bend0"]["scores"]["flags"]==36,
          "C1 flags")
    return dict(arms=arms, contrasts=contrasts, panels=panels,
                replicated_repair=all(p["protected_joint"] and p["clean_joint"] for p in panels.values()))


def run(out, groups):
    start = perf_counter()
    inputs(out, groups)
    full, guards, table, overlap, verification, peaks, first, restarted, scored = d.measure_panel(
        groups, out, expected_groups=len(NAMES))
    report = evaluate(full, guards, table, out)
    save(out/"summary.json", dict(status="DIAGNOSTIC_ONLY", request=os.environ["GITHUB_SHA"],
        source=read(Path(__file__).with_name("response-audit-request.json"))["source_commit"],
        **report, shifts=SHIFTS, stages=sv.STAGES, verification=verification,
        winners=peaks, overlap_error=overlap, work=[d.work(list(groups.values())), d.work(full)],
        observation_renders=784, raw_masks=2352, minimized_masks=2352, extra_observer_calls=180,
        initial_seconds=first-start, restart_and_guards_seconds=restarted-first, full_seconds=scored-restarted,
        seconds=perf_counter()-start, peak_KiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss))


if __name__=="__main__":
    out = Path(sys.argv[1])
    groups = {}
    try:
        try:
            run(out, groups)
        finally:
            if groups:
                d.gallery(groups, out, ["# C2. Physical support and matched side protrusions","",
                    "The second seven rows move only the fourth slot. All rejections included. "
                    "Triplets show 14, 18 and 24 px. Generating axes omit the bridge and tabs added as "
                    "filled regions. Witnesses overlay blue source and orange target.","",
                    "[Protocol](../../../RIVAL_SUPPORT.md) · [Results](summary.json) · [Changes](contrasts.json)",""])
    except Exception as exc:
        tb = exc.__traceback__
        while tb.tb_next:
            tb = tb.tb_next
        print(f"Support {type(exc).__name__} in {tb.tb_frame.f_code.co_name} line {tb.tb_lineno}, "
              f"{' '.join(str(exc).splitlines())[:180]}", file=sys.stderr)
        sys.exit(17)
