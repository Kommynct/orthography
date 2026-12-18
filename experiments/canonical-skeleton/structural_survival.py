"""Read-only structural survival replay. No constructor, selection or admission."""
from itertools import combinations
from pathlib import Path
import math
import os
import resource
import sys
from time import perf_counter

import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import gaussian_filter

import skeleton_geometry as sk
import subdivision_audit as d
from response_audit import ROOT, PAIRS, VIEWS, check, read, save

j = d.j
CFG = d.q.c.CFG
SIZES = (14, 18, 24)
STAGES = ("raw", "prune", "fit", "full")
PANEL = {5: ("S0", "S1", "T0", "T1"), 9: ("P-source", "Q-source"),
         15: ("base", "bow", "long", "shift", "shiftBow", "shiftLong")}
FOCUS = {5: (2, 3), 9: (0, 1), 15: (0, 3)}
TRANSITIONS = (("S0","T0"), ("S1","T1"), ("S0","S1"),
               ("base","bow"), ("long","bow"), ("shift","shiftBow"), ("shiftLong","shiftBow"))
LIMIT = j.jr.LIMIT


def archive(k):
    return ROOT / f"response-audit-20261217-{k:02d}"


def failures(rows):
    """One flag per unordered pair, with all 487 obligations required."""
    check(rows.ndim == 2 and rows.shape[1] == 487 and np.isfinite(rows).all(), "score coverage")
    axes = rows[:, 0] > LIMIT
    views = rows[:, 1:].reshape(-1, 3, 2, 9, 9) > LIMIT
    raw, mini = views.any(axis=(1, 3, 4)).T
    return dict(axes=axes, raw=raw, minimized=mini, axes_raw=axes | raw,
                visible=raw | mini, nominal=axes | views[..., 0, 0].any(axis=(1, 2)),
                all=axes | raw | mini)


def census(rows, n):
    pairs = list(combinations(range(n), 2))
    check(n >= 4 and len(rows) == len(pairs), "pair coverage")
    quads = np.array(list(combinations(range(n), 4)))
    left, right = np.asarray(PAIRS).T
    index = np.full((n, n), -1, dtype=int)
    index[tuple(np.array(pairs).T)] = np.arange(len(pairs))
    ids = index[quads[:, left], quads[:, right]]
    check(ids.shape == (math.comb(n, 4), 6) and ids.min() >= 0 and
          np.all(np.bincount(ids.ravel()) == math.comb(n-2, 2)), "subset incidence")
    result = {}
    flags = failures(rows)
    for key, bad in flags.items():
        h = np.bincount(bad[ids].sum(axis=1), minlength=7)
        check(h.sum() == len(quads) and h @ np.arange(7) == bad.sum()*math.comb(n-2, 2),
              "subset counts")
        result[key] = dict(failed_pairs=bad.sum(), histogram=h)
    result["only_after_minimization"] = int((flags["all"] & ~flags["axes_raw"]).sum())
    return result


def alphabet():
    base = archive(12) / "alphabet"
    meta = read(base / "summary.json")
    check(np.array_equal(meta["grid"], d.GRID) and np.array_equal(meta["offsets"], j.AUDIT),
          "alphabet domain")
    blocks = []
    errors = []
    for c, channel in enumerate(VIEWS):
        with np.load(base / f"channel-{c}.npz", allow_pickle=False) as f:
            x = f["values"]
            n = 9 if c else 1
            check(x.shape == (630, n, n) and np.array_equal(f["pairs"], list(combinations(range(36), 2))),
                  "alphabet indices")
            errors.extend(j.jr.parity(x.ravel(), f[k].ravel()) for k in ("recorded", "dense"))
            check((x > LIMIT).sum() == meta["channels"][channel]["flags"], "channel flags")
            blocks.append(x.reshape(630, -1))
    rows = np.hstack(blocks)
    count = census(rows, 36)
    check(count["all"]["failed_pairs"] == 609 and count["axes"]["failed_pairs"] == 572
          and count["all"]["histogram"][6] >= 47124, "pair count bound")
    return dict(subsets=math.comb(36, 4), counts=count, verification_error=max(errors))


def official(k, arm):
    root = archive(k)
    meta = read(root / "index.json")
    n = len(meta["phases"])
    check(n == (13 if k == 5 else 9) and np.array_equal(meta["phases"][:9], j.AUDIT)
          and meta["rows"] == j.index(n) and np.array_equal(meta["transforms"], d.GRID), "panel index")
    pos = meta["arms"].index(arm)
    with np.load(root / ("full.npz" if k == 5 else "nine.npz"), allow_pickle=False) as f:
        keys = [tuple(z) for z in f["keys"]]
        check(len(keys) == len(set(keys)), "duplicate pair key")
        ix = [keys.index((i, l, pos, pos)) for i, l in PAIRS]
        x = f["values"][ix]
    check(x.shape == (6, 1+6*n*n), "panel width")
    return np.column_stack((x[:, 0], x[:, 1:].reshape(6, 6, n, n)[:, :, :9, :9].reshape(6, -1)))


def incidence(mask):
    pixels = set(map(tuple, np.argwhere(mask)))
    degree = [len(sk._neighbors(p, pixels)) for p in pixels]
    return (*sk.topology(mask), degree.count(0), degree.count(1), sum(v >= 3 for v in degree))


def prune(raw, limit):
    # Canonical thinning uses a D4 frame. Check that pruning in the returned frame agrees.
    cut = sk._prune_subvisual_terminal_branches(raw, limit)
    for mirror in (False, True):
        x, y = (np.fliplr(raw), np.fliplr(cut)) if mirror else (raw, cut)
        for rot in range(4):
            trial = sk._prune_subvisual_terminal_branches(np.rot90(x, rot), limit)
            check(np.array_equal(trial, np.rot90(y, rot)), "ambiguous pruning orientation")
    return cut


def stages(ink):
    original = d.v.engine.observer_skeleton_stages(ink, CFG)
    isolated = d.v.engine.observer_skeleton_stages(ink, dict(CFG, skeleton_spur_tolerance_native_px=0.))
    out, limits = [], []
    for size, blur, (raw, full), (same, fit) in zip(
            SIZES, CFG["simplification_blurs"], original, isolated, strict=True):
        check(np.array_equal(raw, same), "changed raw skeleton")
        img = gaussian_filter(ink, CFG["analysis_px"]*blur/size)
        span = np.max(np.ptp(np.argwhere(img > CFG["threshold"]), axis=0)+1)*size/CFG["analysis_px"]
        limit = CFG["skeleton_spur_tolerance_native_px"]*((CFG["canonical_canvas"]-16)/max(1., span))
        cut = prune(raw, limit)
        if np.array_equal(cut, raw):
            check(np.array_equal(fit, full), "fit changed without pruning")
        out.append(np.stack((raw, cut, fit, full)))
        limits.append(limit)
    return np.stack(out), limits


def images(k, name, cache):
    suffix = "full" if k == 5 else "audit"
    with np.load(archive(k) / f"{name}-{suffix}-pixels.npz", allow_pickle=False) as f:
        ink = f["ink"][:, :9]
        baseline = np.stack([f[f"masks_{s}"][:, :9] for s in SIZES], axis=2)
    check(ink.shape == (4, 9, 112, 112) and np.isfinite(ink).all(), "ink")
    obs, cuts = [], []
    for img in ink.reshape(-1, 112, 112):
        key = img.dtype.str, img.tobytes()
        if key not in cache:
            cache[key] = stages(img)
        masks, limits = cache[key]
        obs.append(masks)
        cuts.append(limits)
    masks = np.stack(obs).reshape(4, 9, 3, 4, 64, 64)
    check(np.array_equal(masks[:, :, :, [0, 3]], baseline), "archived masks " + name)
    check(masks.sum(axis=(-1, -2)).min() >= 2, "unscorable intervention " + name)
    stats = np.array([incidence(x) for x in masks.reshape(-1, 64, 64)]).reshape(4, 9, 3, 4, 5)
    return masks, stats, np.reshape(cuts, (4, 9, 3))


def score(masks):
    points = [np.argwhere(x)[:, ::-1].astype(float) for x in masks.reshape(-1, 64, 64)]
    z, w, lookup, count = j.r.directional_scores(points)
    unique = [points[i] for i in np.unique(lookup, return_index=True)[1]]
    refs = np.stack([d.fields(p, d.IDENTITY)[0] for p in unique])
    dense = np.empty((count, count))
    recorded = np.empty_like(dense)
    for h, p in enumerate(unique):
        sims = refs @ d.fields(p, d.GRID).T
        dense[:, h] = sims.max(1)
        recorded[:, h] = sims[np.arange(count), w[:, h]]
    ids = lookup.reshape(4, 9, 4).transpose(0, 2, 1)
    i, l = np.asarray(PAIRS).T
    u, v = ids[i, :, None, :, None], ids[l, None, :, None, :]
    rev = z[u, v] < z[v, u]
    x, y = np.where(rev, v, u), np.where(rev, u, v)
    values = z[x, y].astype(float)
    verify = np.maximum(dense[u, v], dense[v, u])
    saved = recorded[x, y]
    err = max(j.jr.parity(values.ravel(), t.ravel()) for t in (verify, saved))
    return (values, w[x, y], rev, verify, saved), dict(unique=count, hits=len(points)-count,
              transforms=count*count*len(d.GRID), verification_error=err)


def compare(key, table):
    """For rows failing in full, report all 16 interventions on that same row set."""
    full = table[3, 3] > LIMIT
    f = int(full.sum())
    def patterns(side):
        codes = np.array([8, 4, 2, 1]) @ (side[:, full] > LIMIT)
        return {format(i, "04b"): int(n) for i, n in enumerate(np.bincount(codes)) if n}
    return dict(pair=key, failures=f, locations=np.argwhere(full), peaks=table.max(axis=(-2, -1)),
                left_with_right_full=patterns(table[:, 3]), right_with_left_full=patterns(table[3]),
                left_with_right_raw=patterns(table[:, 0]), right_with_left_raw=patterns(table[0]),
                failing_total=(table > LIMIT).sum(axis=(-2, -1)),
                failing_on_full=(table[:, :, full] > LIMIT).sum(axis=2))


def comparison(x, y, valid):
    check(x.shape == y.shape == (6, 487), "transition shape")
    result = {}
    for name, mask in (("initial", d.FIRST), ("extra", ~d.FIRST), ("visible", ~d.AXIS),
                       ("all", np.ones(len(d.IDS), bool))):
        rec = j.jr.change(x.ravel()[mask], y.ravel()[mask])
        rec["new_rows"] = [d.IDS[h] for h in np.flatnonzero(mask & (x.ravel() <= LIMIT) & (y.ravel() > LIMIT))]
        rec["guarded_gain"] = bool(valid and rec["protected_gain"])
        result[name] = rec
    return result


def chart(name, masks, pair, out):
    canvas = Image.new("RGB", (848, 746), "white")
    draw = ImageDraw.Draw(canvas)
    draw.text((12, 8), f"{name}    14 px    Diagnostic interventions on archived masks", fill="#172a42")
    for jx, slot in enumerate(pair):
        for m, stage in enumerate(STAGES):
            draw.text((92+94*(4*jx+m), 36), f"{slot}  {stage}", fill="#172a42")
    for p, offset in enumerate(j.AUDIT):
        draw.text((6, 84+76*p), f"{p}  {offset[0]:+.2f}", fill="#172a42")
        draw.text((19, 98+76*p), f"{offset[1]:+.2f}", fill="#172a42")
        for jx, slot in enumerate(pair):
            for m, mask in enumerate(masks[slot, p, 0]):
                tile = Image.fromarray(np.where(mask, 0, 255).astype(np.uint8))
                canvas.paste(tile, (92+94*(4*jx+m), 56+76*p))
    canvas.save(out / f"{name}.png")

def analyze(k, name, rows, cache, out):
    guard = read(archive(k) / f"{name}-guards.json")
    valid = (guard["nine"] if k == 5 else guard)["passed"]
    masks, stats, limits = images(k, name, cache)
    batches, costs = zip(*(score(masks[:, :, s]) for s in range(3)), strict=True)
    vals, winner, reverse, dense, saved = [np.stack(t, axis=1) for t in zip(*batches, strict=True)]
    check(vals.shape == (6, 3, 4, 4, 9, 9), "stage combinations")
    observed = np.stack([vals[:, :, h, h] for h in (0, 3)], axis=2).reshape(6, -1)
    err = j.jr.parity(rows[:, 1:].ravel(), observed.ravel())
    np.savez_compressed(out / f"{name}.npz", original=rows, masks=masks, incidence=stats,
                        limits=limits, values=vals, winner=winner, reverse=reverse, dense=dense, saved=saved)
    pair = FOCUS[k]
    chart(name, masks, pair, out)
    samples = vals[PAIRS.index(pair)]
    return dict(archive=k, guards=valid, counts=census(rows, 4), flags=(rows > LIMIT).sum(),
                peak=rows.max(), replay_error=err, costs=costs,
                focus=[compare(pair, t) for t in samples], incidence_14=stats[list(pair), :, 0])


def run(out):
    started = perf_counter()
    check(tuple(CFG["skeleton_observer_sizes_px"]) == SIZES and LIMIT == .74 and
          len(d.GRID) == 1200 and j.index(9) == d.IDS and len(d.IDS) == 2922 and
          CFG["skeleton_spur_tolerance_native_px"] == 1.5, "domain")
    inventory = alphabet()
    save(out / "census.json", inventory)
    gallery = ["# Archived inputs and matched 14 px comparisons", "",
               "[Protocol](../../../STRUCTURAL_SURVIVAL.md) · [Full 36-slot gallery]"
               "(../response-audit-20261217-12/alphabet/GALLERY.md) · [Subset census](census.json)", "",
               "Each row is one archived physical offset. Columns show raw, pruning alone, "
               "fitting alone and the original minimized mask on each side. "
               "Only raw and full are official observations. The links include all groups, "
               "filled shapes, generating axes and original views at 14, 18 and 24 px.", ""]
    arms, data, cache = {}, {}, {}
    for k, names in PANEL.items():
        gallery.extend([f"[Source gallery {k}](../{archive(k).name}/GALLERY.md)", ""])
        for name in names:
            data[name] = official(k, name)
            arms[name] = analyze(k, name, data[name], cache, out)
            gallery.extend([f"![{name}]({name}.png)", ""])
            (out / "GALLERY.md").write_text("\n".join(gallery))
    gains = {f"{a}-{b}": comparison(data[a], data[b], arms[a]["guards"] and arms[b]["guards"])
             for a, b in TRANSITIONS}
    save(out / "transitions.json", gains)
    for name in ("S0-T0", "S1-T1"):
        check(gains[name]["all"]["guarded_gain"], "missing repair control")
    check(arms["P-source"]["flags"] == 647 and arms["Q-source"]["flags"] == 1444
          and arms["T0"]["flags"] == arms["T1"]["flags"] == 0, "reference labels")
    for a, b in TRANSITIONS[3:]:
        edge = gains[f"{a}-{b}"]
        check(edge["initial"]["guarded_gain"] and not edge["all"]["guarded_gain"]
              and edge["all"]["new_rows"] == [[0, 3, "14/minimized", u, v]
                       for u in range(9) for v in range(5, 9)], "missing reversal")
    save(out / "summary.json", dict(status="DIAGNOSTIC_ONLY", request=os.environ["GITHUB_SHA"],
         source=read(Path(__file__).with_name("response-audit-request.json"))["source_commit"],
         census=inventory, arms=arms, stages=STAGES, sizes=SIZES, pairs=PAIRS, offsets=j.AUDIT,
         transforms=d.GRID, ink_requests=36*len(arms), ink_unique=len(cache),
         observer_calls=2*len(cache), comparisons=6*3*16*81*len(arms),
         directed_per_pass=sum(c["transforms"] for v in arms.values() for c in v["costs"]),
         seconds=perf_counter()-started, peak_KiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss))


if __name__ == "__main__":
    try:
        run(Path(sys.argv[1]))
    except Exception as exc:
        tb = exc.__traceback__
        while tb.tb_next:
            tb = tb.tb_next
        print(f"Survival {type(exc).__name__} in {tb.tb_frame.f_code.co_name} line {tb.tb_lineno}, "
              f"{' '.join(str(exc).splitlines())[:180]}", file=sys.stderr)
        sys.exit(16)
