"""Run the frozen four-block Phase246 numerical experiment on public Actions."""
import json
import os
from pathlib import Path
import sys
from time import perf_counter

import numpy as np

import joint_response as jr
from joint_response import require
import structural_identity_foundation as foundation

w = jr.w
q, a, r = w.q, w.a, w.r
AUDIT = r.AUDIT_PHASES
PROBES = ("baseline", "theta1-plus", "theta1-minus", "theta2-plus", "theta2-minus",
          "theta3-plus", "theta3-minus", "radius-plus", "radius-minus")


def save(path, data):
    path.write_text(json.dumps(data, allow_nan=False, default=lambda z: z.tolist(),
                               separators=(",", ":")) + "\n")


def contrast():
    H = np.zeros((4, 3))
    for j in range(1, 4):
        H[:j, j-1] = 1
        H[j, j-1] = -j
        H[:, j-1] /= np.sqrt(j * (j+1))
    return 1.08 * H @ a.dct(np.eye(3), type=2, norm="ortho")


def chart(delta):
    d = jr.finite(delta, (16,)).reshape(4, 4)
    coef = contrast() + .12 * d[:, :3]
    radii = 1.08 + .08 * d[:, 3]
    basis = np.cos(np.pi * np.linspace(0, 1, 9)[:, None] * np.arange(1, 4))
    theta = coef @ basis.T
    velocity = np.stack([np.sin(theta), np.cos(theta)], axis=-1)
    states = []
    for s, u, radius in zip(q.joint_empty(), velocity, radii, strict=True):
        require(not s.graph.edges and s.added.is_empty and s.cut.is_empty, "nonempty start")
        x = np.zeros(2)
        last = None
        length = 12.4 / 4
        for k in range(0, 8, 2):
            y = x + length * (u[k] + 4*u[k+1] + u[k+2]) / 6
            controls = [x, x + length/3*u[k], y - length/3*u[k+2], y]
            s, (_, last) = s.insert(controls, [radius, radius], (last, None))
            x = y
        states.append(q.center(s))
    return states


def raster_arrays(group):
    return dict(ink=np.stack([[d["ink"] for d in z["phases"]] for z in group]),
                **{f"masks_{s}": np.stack([[d["stages"][k] for d in z["phases"]]
                                            for z in group])
                   for k, s in enumerate(q.sr.SIZES)})


def export(states, name, out):
    group = [w.materialize(s, i, 0, name) for i, s in enumerate(states)]
    save(out / f"{name}.json", [z["record"] for z in group])
    require(len(group) == 4 and all(len(z.get("phases", [])) == 5 for z in group),
            "missing materialized phase " + name)
    np.savez_compressed(out / f"{name}-pixels.npz", **raster_arrays(group))
    r.phase_charts(group, out, name, r.PHASES)
    return group


def same_state(a, b):
    def wire(x):
        return json.dumps(x, allow_nan=False, sort_keys=True, separators=(",", ":"))
    return wire(a) == wire(b)


def restart(group, name, out):
    records = json.loads((out / f"{name}.json").read_text())
    copy = []
    for i, rec in enumerate(records):
        s = foundation.archived.restore(rec["state"])
        z = w.materialize(s, i, 0, name)
        require(same_state(z["record"]["state"], rec["state"]), f"state restart {name} {i}")
        require(z["record"]["path"] == rec["path"], f"path restart {name} {i}")
        require("phases" in z, f"phase restart {name} {i}")
        copy.append(z)
    pixels = raster_arrays(copy)
    with np.load(out / f"{name}-pixels.npz", allow_pickle=False) as old:
        require(set(old.files) == set(pixels)
                and all(np.array_equal(old[k], v) for k, v in pixels.items()),
                "pixel restart " + name)
    for x, y in zip(group, copy, strict=True):
        require(np.array_equal(x["d"]["points"]["axis"], y["d"]["points"]["axis"]),
                "axis restart " + name)
    return copy


def measure(groups, phases, file, *, matched=(), within=False, directions=False, separate_start=False, extra_grid=None):
    size, n = len(groups), len(phases)
    captured = {}

    def scores(name, points):
        ties = [] if directions else None
        width = 1 if name == "axis" else n
        require(extra_grid is None or separate_start,"separate supplemental grid")
        if separate_start:
            require(within and directions and len(points)==4*size*width,"start layout")
            public = (np.arange(len(points))//width)%size==0
            score, winner, lookup, count = r.directional_scores(points,ties=ties,public=public,transforms=extra_grid)
        else:
            score, winner, lookup, count = (r.directional_scores(points, ties=ties) if directions
                                            else r.directional_scores(points))
        ids = lookup.reshape(4, size, width)
        captured[name] = (score, winner, ids, np.stack(ties,axis=1) if directions else None)
        return score, winner, lookup, count

    options = [list(block) for block in zip(*groups, strict=True)]
    require(len(set(matched)) == len(matched) and all(i == b and 0 <= i < 4 and
            0 <= u < size and 0 <= k < size for i,b,u,k in matched), "matched keys")
    nominal, _, tensor, keys, _ = r.phase_tables(options, phases, score_fn=scores,
                                                 matched=matched, within=within)
    blocks = 6 * size if within else 6 * size**2 + len(matched)
    require(set(captured) == set(a.CHANNELS) and len(keys) == blocks, "channel coverage")
    values = np.column_stack(([nominal[k][0]["similarity"] for k in keys],
                              tensor.reshape(len(keys), -1))).astype(float)
    require(all(nominal[k][0]["channel"] == "axis" for k in keys), "missing axis")
    jr.finite(values, (len(keys), 1 + 6*n*n))
    transforms = []
    reverse = []
    products = {"directed":[], "choices":[], "tie_counts":[]} if directions else {}
    for name in a.CHANNELS:
        score, winner, idx, ties = captured[name]
        i, j, u, v = np.array(keys).T
        left, right = idx[i, u, :, None], idx[j, v, None, :]
        rev = score[left, right] < score[right, left]
        transforms.append(np.where(rev, winner[right, left], winner[left, right])
                          .reshape(len(keys), -1))
        reverse.append(rev.reshape(len(keys), -1))
        if directions:
            for label,table in zip(products,(score,winner,ties),strict=True):
                # Direction 0 transforms right onto left. The tie axis counts
                # exact maxima and transforms no more than 1e-12 below them.
                part = np.stack([table[left,right],table[right,left]],axis=3)
                products[label].append(part.reshape(len(keys),-1,2,*table.shape[2:]))
    np.savez_compressed(file, keys=keys, values=values,
                        transform=np.hstack(transforms), reverse=np.hstack(reverse),
                        **{k:np.concatenate(v,axis=1) for k,v in products.items()})
    return dict(zip(keys, values, strict=True))


def index(n):
    return [[i, j, ch, x, y] for i, j in jr.PAIRS for ch in a.CHANNELS
            for x in range(1 if ch == "axis" else n)
            for y in range(1 if ch == "axis" else n)]


def vector(table):
    return np.concatenate([table[i, j, 0, 0] for i, j in jr.PAIRS])


def describe(x, ids):
    require(len(x) == len(ids), "index coverage")
    by_channel = {}
    for ch in a.CHANNELS:
        which = [i for i, row in enumerate(ids) if row[2] == ch]
        if which:
            by_channel[ch] = jr.statistics(x[which])
    return dict(**jr.statistics(x), worst_row=ids[x.argmax()], channels=by_channel)


def guards(group):
    local = []
    for z in group:
        rec = z["record"]
        top = r.topology_profile(z["phases"])
        require(top["tested"] == 54, "topology coverage")
        rec["nine_phase_topology"] = top
        local.append(dict(physical=rec["physical"], topology=top,
                          persistence=w.persistence(z["phases"], AUDIT),
                          passed=foundation.local_pass(z)))
    affine = q.sr.affine_audit([z["d"]["region"] for z in group], range(4))
    views, count = foundation.orbit_views(group)
    copies = [dict(pair=[i, j], **hit) for i, j in jr.PAIRS
              for hit in foundation.pair_orbits(views[i], views[j])]
    return dict(local=local, affine=affine, exact_PL_copies=copies, unique_masks=count,
                passed=bool(all(x["passed"] for x in local)
                            and w.h.valid_audit(affine) and not copies))


def audit(name, group, out, ids, extra, overlap, origin):
    train = vector(measure([group], r.PHASES, out / f"{name}-five.npz"))
    copy = restart(group, name, origin)
    for z in copy:
        z["phases"] = r.phase_descriptions(z, AUDIT)
    r.phase_charts(copy, out, name + "-audit", AUDIT)
    np.savez_compressed(out / f"{name}-audit-pixels.npz", **raster_arrays(copy))
    full = vector(measure([copy], AUDIT, out / f"{name}-nine.npz"))
    err = jr.parity(train, full[overlap])
    add = full[~overlap]
    report = dict(construction=describe(train, ids), additional=describe(add, extra),
                  overlap_error=err, restart_exact=True, guards=guards(copy))
    save(out / f"{name}-audit.json", report)
    return (train, add), report


def charts(groups, out):
    a.charts([(name, [z["s"].graph for z in g], [z["d"] for z in g])
              for name, g in groups.items()], out)
    md = ["# Phase246 numerical controls", "",
          "Columns are anonymous blocks 0 through 3. The extracted views within each block "
          "use 14, 18 and 24 px in order. All probes and rejected trials are included.", ""]
    for name in ("controls", "generated-axes", "raw-controls", "minimized-controls"):
        md.extend([f"![{name}]({name}.png)", ""])
    for name in groups:
        md.extend(["## " + name, ""])
        for suffix in ("", "-audit") if (out / (name+"-audit-filled.png")).exists() else ("",):
            for view in ("filled", "raw", "minimized"):
                stem = f"{name}{suffix}-{view}"
                md.extend([f"![{stem}]({stem}.png)", ""])
    (out / "GALLERY.md").write_text("\n".join(md))

def recover(origin, groups):
    frozen = json.loads((origin / "proposals.json").read_text())
    with np.load(origin / "stencil.npz", allow_pickle=False) as st:
        table = dict(zip(map(tuple, st["keys"]), st["values"], strict=True))
    p, J, _ = jr.response(table, 151)
    with np.load(origin / "response.npz", allow_pickle=False) as old:
        require(np.array_equal(old["baseline"], p) and np.array_equal(old["jacobian"], J),
                "archived response mismatch")
    require(set(frozen["directions"]) == set(frozen["predictions"]) == set(jr.ARMS),
            "arm mismatch")
    for name in ("baseline", *jr.ARMS):
        if name != "baseline":
            d = jr.finite(frozen["directions"][name], (16,))
            pred = jr.finite(frozen["predictions"][name], (906,))
            require(abs(p + J @ d - pred).max() <= 1e-12, "frozen prediction mismatch")
        records = json.loads((origin / f"{name}.json").read_text())
        require(len(records) == 4 and all(z["identity"] == i and z["operation"] == name
                                         for i, z in enumerate(records)), "group identity")
        groups[name] = [w.materialize(foundation.archived.restore(rec["state"]), i, 0, name)
                        for i, rec in enumerate(records)]
        require(all("phases" in z for z in groups[name]), "invalid retained export")
    return p, frozen


def recovery_gallery(out, origin, groups):
    md = ["# Phase246 completed audit", "",
          f"[All twelve original controls and five-phase views](../{origin.name}/GALLERY.md)",
          "", "The four blocks appear left to right. Extraction sizes are 14, 18 and 24 px.", ""]
    for f in ("controls", "generated-axes", "raw-controls", "minimized-controls"):
        md.extend([f"![{f}](../{origin.name}/{f}.png)", ""])
    for name in groups:
        md.extend(["## " + name, ""])
        for view in ("filled", "raw", "minimized"):
            stem = f"{name}-audit-{view}"
            if (out / f"{stem}.png").exists():
                md.extend([f"![{stem}]({stem}.png)", ""])
    (out / "GALLERY.md").write_text("\n".join(md))


def run(out, groups, origin):
    start = perf_counter()
    require(q.N == a.N == 4 and q.PAIRS == jr.PAIRS and len(jr.PAIRS) == 6
            and jr.LIMIT == .74 and len(a.old.FINE) == 1200
            and tuple(q.sr.SIZES) == (14, 18, 24) and AUDIT[:5] == r.PHASES,
            "unexpected measurement configuration")
    ids, all_ids = index(5), index(9)
    overlap = np.array([x < 5 and y < 5 for i, j, ch, x, y in all_ids])
    extra = [z for z, b in zip(all_ids, overlap) if not b]
    require([z for z, b in zip(all_ids, overlap) if b] == ids
            and len(ids) == 906 and len(extra) == 2016, "phase nesting")
    if origin == out:
        save(out / "index.json", dict(construction=ids, additional=extra, phases=AUDIT,
             columns=["i", "j", "channel", "phase_i", "phase_j"],
             transform_grid=a.old.FINE, reversed_target="j", probe_names=PROBES))
        for k, name in enumerate(PROBES):
            delta = np.zeros((4, 4))
            if k:
                delta[:, (k-1)//2] = 1 if k % 2 else -1
            groups[name] = export(chart(delta.ravel()), name, out)
        probe_time = perf_counter()
        table = measure(list(groups.values()), r.PHASES, out / "stencil.npz")
        p, J, mixed = jr.response(table, 151)
        np.savez_compressed(out / "response.npz", baseline=p, jacobian=J)
        moves, history = jr.directions(p, J)
        predictions = {k: p + J @ d for k, d in moves.items()}
        freeze = dict(chart=contrast(), directions=moves, predictions=predictions, LP=history,
                      rank=np.linalg.matrix_rank(J), zero_columns=np.flatnonzero(~J.any(axis=0)),
                      nonlinear_interaction=mixed, stencil_maximum=float(abs(J).max()))
        save(out / "proposals.json", freeze)
        frozen = json.loads((out / "proposals.json").read_text())
        freeze_time = perf_counter()
        for k in jr.ARMS:
            groups[k] = export(chart(frozen["directions"][k]), k, out)
    else:
        p, frozen = recover(origin, groups)
        predictions = {k: np.asarray(x) for k, x in frozen["predictions"].items()}
        probe_time = freeze_time = start
    results, observed = {}, {}
    for k in ("baseline", *jr.ARMS):
        observed[k], results[k] = audit(k, groups[k], out, ids, extra, overlap, origin)
    base = results["baseline"]
    err = jr.parity(p, observed["baseline"][0])
    decisions = {}
    for k in jr.ARMS:
        moved = [i for i in range(4) if groups[k][i]["record"]["path"] !=
                 groups["baseline"][i]["record"]["path"]]
        decision = jr.transaction(observed["baseline"], observed[k], frozen["predictions"][k],
                                  moved, base["guards"]["passed"], results[k]["guards"]["passed"])
        decision["predicted"] = describe(predictions[k], ids)
        decision["linear_max_error"] = float(abs(predictions[k] - observed[k][0]).max())
        for field, labels in (("construction", ids), ("additional", extra)):
            z = decision[field]
            z["first_new_failure"] = labels[z["new_failures"][0]] if z["new_failures"] else None
        decisions[k] = decision
    finish = perf_counter()
    return dict(status="JOINT_RESPONSE_DIAGNOSTIC_ONLY", threshold=jr.LIMIT,
                source_commit=json.loads((Path(__file__).with_name("joint-response-request.json"))
                                         .read_text())["source_commit"],
                request_commit=os.environ["GITHUB_SHA"], results=results, decisions=decisions,
                decision="TEST_EXCHANGE" if jr.advance(decisions) else "HOLD",
                affine_equivalence_certified=False, formal_synthesis_authorized=False,
                gate_changed=False, alphabet_generated=False, historical_seed_used=False,
                protected_outcomes_read=False, baseline_stencil_error=err,
                rank=frozen["rank"], zero_columns=frozen["zero_columns"],
                groups=[*PROBES, *jr.ARMS], input_directory=origin.name, seconds=dict(probes=probe_time-start,
                    model=freeze_time-probe_time, trials_and_audit=finish-freeze_time))


def main(out):
    groups = {}
    origin = out.parent / "joint-response-20261215-01"
    try:
        result = run(out, groups, origin)
    finally:
        if groups:
            if origin == out:
                charts(groups, out)
            else:
                recovery_gallery(out, origin, groups)
    save(out / "summary.json", result)


if __name__ == "__main__":
    out = Path(sys.argv[1])
    try:
        main(out)
    except Exception as exc:
        tb = exc.__traceback__
        while tb.tb_next:
            tb = tb.tb_next
        message = " ".join(str(exc).splitlines())[:400]
        error = dict(kind=type(exc).__name__, function=tb.tb_frame.f_code.co_name,
                     line=tb.tb_lineno, message=message)
        save(out / "error.json", error)
        print(f"Phase246 {error['kind']} at {error['function']}({tb.tb_lineno}), {message}",
              file=sys.stderr)
        sys.exit(2)
