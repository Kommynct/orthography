"""Read-only factor attribution on exposed controls. No acceptance path."""
import math
import os
from pathlib import Path
import resource
import sys
from time import perf_counter

import numpy as np
from PIL import Image, ImageDraw
import shapely as S
from shapely.geometry import Point

import refinement_controls as f
from response_audit import check, read, save

d, a, q, v, j = f.d, f.a, f.q, f.v, f.j
A, B = f.ARCHIVE, f.ARCHIVE.with_name("response-audit-20261217-09")
METHODS = ("direct", "once", "joined", "grid")
CELLS = ("original", "flat-root", "grouped-root", "flat-local", "grouped-local")


def archive(root, names, request):
    check(read(root/"summary.json")["request"] == request, "archive request")
    index = read(root/"index.json")
    check(index["arms"] == list(names) and index["rows"] == d.IDS and
          np.array_equal(index["phases"], j.AUDIT) and
          np.array_equal(index["transforms"], d.GRID), "archive index")
    expected = [(i,k,u,b) for i,k in d.PAIRS for u in range(8) for b in range(8)]
    with np.load(root/"nine.npz", allow_pickle=False) as data, np.load(
            root/"verified.npz", allow_pickle=False) as verified, np.load(
            root/"five.npz", allow_pickle=False) as first:
        y = data["values"]
        check(y.shape == (384,487) and all(np.array_equal(z["keys"], expected)
              for z in (data, verified, first)), "archive keys")
        for name in ("dense","winner"):
            j.jr.parity(y.ravel(), verified[name].ravel())
        j.jr.parity(y[:,d.FIRST[:487]].ravel(), first["values"].ravel())
    return dict(zip(expected, y, strict=True))


def select(table, root, option, column=None):
    ids = [option if column is None or i == column else root for i in range(4)]
    return np.concatenate([table[i,k,ids[i],ids[k]] for i,k in d.PAIRS])


def flips(x, y, mask=True):
    return [d.IDS[k] for k in np.flatnonzero(((x > .74) != (y > .74)) & mask)]


def sample(z):
    lengths = np.r_[0., np.cumsum(np.linalg.norm(np.diff(z, axis=0), axis=1))]
    check(np.all(np.diff(lengths) > 0), "degenerate chord")
    positions = np.linspace(0, lengths[-1], max(3, math.ceil(lengths[-1]/.35)+1))
    return np.column_stack([np.interp(positions, lengths, p) for p in z.T])


def clouds(state, segments):
    edges = list(a.curves(state.graph))
    rows = list(zip(segments, edges, strict=True))
    dense = [a.c.bezier(97) @ p for p,r in edges]
    direct = a.axis_points(state.graph)
    parts = [sample(z) for z in dense]
    check(np.array_equal(np.concatenate(parts), direct), "direct sampler")
    once = np.concatenate([p[int(x > 0):] for p,((k,x,y),_) in zip(parts,rows,strict=True)])
    joined, grid = [], []
    t = np.linspace(0., 1., 97)
    for k in range(1+max(r[0] for r in segments)):
        spans = sorted((x,y,i) for i,((owner,x,y),_) in enumerate(rows) if owner == k)
        z = np.empty((97,2))
        last = 0.
        for x,y,i in spans:
            check(x == last and x < y <= 1., "partition gap or overlap")
            use = (t >= x) & ((t < y) | (y == 1.))
            u = (t[use]-x)/(y-x)
            z[use] = np.column_stack(((1-u)**3, 3*u*(1-u)**2, 3*u*u*(1-u), u**3)) @ edges[i][0]
            last = y
        check(last == 1., "incomplete partition")
        joined.append(sample(np.concatenate([dense[i][int(x > 0):] for x,y,i in spans])))
        grid.append(sample(z))
    return direct, once, np.concatenate(joined), np.concatenate(grid)


def score_axes(points, out, panel):
    score, win, lookup, n = j.r.directional_scores(points)
    start = perf_counter()
    unique = list({p.tobytes():p for p in points}.values())
    check(len(unique) == n and all(np.array_equal(unique[i], p)
          for i,p in zip(lookup, points, strict=True)), "axis cache")
    refs = np.stack([d.fields(p, d.IDENTITY)[0] for p in unique])
    dense, saved = np.empty((n,n)), np.empty((n,n))
    for k,p in enumerate(unique):
        m = refs @ d.fields(p, d.GRID).T
        dense[:,k] = m.max(axis=1)
        saved[:,k] = m[np.arange(n),win[:,k]]
    peak = np.maximum(score, score.T)
    errors = [j.jr.parity(peak.ravel(), z.ravel()) for z in
              (np.maximum(dense,dense.T), np.where(score >= score.T,saved,saved.T))]
    costs = dict(requests=len(points), hits=len(points)-n, transforms=n*n*len(d.GRID),
                 verification_transforms=n*n*len(d.GRID), dense_error=errors[0],
                 winner_error=errors[1], verification_seconds=perf_counter()-start)
    np.savez_compressed(out/(panel+"-axes.npz"), score=score, transform=win, lookup=lookup,
                        dense=dense, winner=saved)
    return peak, lookup.reshape(-1,4), costs


def axis_panel(panel, table, out):
    root = f.NAMES.index(panel+"-source")
    parents = [row["state"] for row in read(B/(panel+"-source.json"))]
    inputs = {"source":[a.axis_points(f.restore(p).graph) for p in parents]}
    for kind in f.KINDS[1:]:
        name = panel+"-"+kind
        records = read(B/(name+"-records.json"))
        actual = read(B/(name+".json"))
        inputs_by_column = []
        for i,(_,proof) in enumerate(f.decide(parents,records)):
            data = actual[i]["state"]
            check(proof["unchanged"] == (kind == "split") and
                  proof["presented"] == f.digest(data), "child lineage")
            inputs_by_column.append(clouds(f.restore(data),proof["segments"]))
        for method,points in zip(METHODS, zip(*inputs_by_column, strict=True), strict=True):
            inputs[kind+"-"+method] = points
    save(out/(panel+"-points.json"), inputs)
    pts = [p for group in inputs.values() for p in group]
    peak, ids, work = score_axes(pts, out, panel)
    source = select(table,root,root)
    j.jr.parity(source[d.AXIS], np.array([peak[ids[0,i],ids[0,k]] for i,k in d.PAIRS]))
    results = {}
    for method in METHODS:
        cases = {}
        sensitive = []
        for kind in f.KINDS[1:]:
            key = kind+"-"+method
            arm = list(inputs).index(key)
            option = root+f.KINDS.index(kind)
            deltas = []
            for col in (0,1,2,3,None):
                row = select(table,root,option,col)
                use = [ids[arm if col is None or i == col else 0,i] for i in range(4)]
                axis = np.array([peak[use[i],use[k]] for i,k in d.PAIRS],float)
                if method == "direct":
                    j.jr.parity(row[d.AXIS],axis)
                else:
                    row[d.AXIS] = axis
                delta = d.contrast(source,row)
                deltas.append(dict(column=col,values=row[d.AXIS],axis=delta["axis"],
                                   all_rows=delta["all"],axis_flips=flips(source,row,d.AXIS),
                                   peak=row.max(),flags=(row > .74).sum()))
                if kind in ("split","micro") and method == "direct":
                    check(np.array_equal(row,select(table,root,root+1,col)),"micro observation replay")
                    deltas[-1]["inherited"] = flips(source,row)
                if kind == "broad" and col is not None:
                    change = not np.array_equal(inputs[key][col],inputs["split-"+method][col])
                    before = cases["split"]["effects"][col]["values"]
                    sensitive.append(dict(moved=change,delta=abs(row[d.AXIS]-before).max()))
            cases[kind] = dict(counts=[len(p) for p in inputs[key]], effects=deltas)
        stable = all(not item["axis"]["changed"] and not item["axis_flips"]
                     for k in ("split","micro") for item in cases[k]["effects"])
        responsive = all(sensitive[i]["moved"] and sensitive[i]["delta"] > 1e-6
                         for i in (0,2)) and all(not sensitive[i]["moved"] for i in (1,3))
        results[method] = dict(cases=cases,stable=stable,sensitivity=sensitive,responsive=responsive)
    effects = results["direct"]["cases"]["split"]["effects"]
    col = 1 if panel == "P" else 0
    check([len(item["inherited"]) for item in effects] ==
          ([0,1,0,0,0] if panel == "P" else [1,0,0,0,0]) and
          effects[col]["all_rows"]["new" if panel == "P" else "repaired"] == 1, "A2 turnover")
    save(out/(panel+"-effects.json"), results)
    return dict(work=work, inherited=effects[col]["inherited"][0],
                methods={k:dict(stable=z["stable"],responsive=z["responsive"],
                         isolated=z["cases"]["split"]["effects"][col]["axis_flips"])
                         for k,z in results.items()})


def resolution(radius):
    return max(4,math.ceil(math.pi/(4*math.acos(1-min(.99,v.FINE_TOL/(2*radius))))))


def leaves(p, r):
    chord = np.asarray(v.c.line(p[0],p[-1]))
    deviation = np.linalg.norm(p-chord,axis=1)+abs(r-np.linspace(r[0],r[-1],4))
    if deviation.max() <= v.FINE_TOL/2:
        yield p,r
    else:
        for x,y in zip(v.x.split_cubic(p,.5),v.x.split_cubic(r,.5),strict=True):
            yield from leaves(x,y)


def hull(p,r,n):
    return S.union_all([Point(*p[k]).buffer(float(r[k]),quad_segs=n) for k in (0,3)]).convex_hull


def exports(state):
    curves = list(a.curves(state.graph))
    sizes = [resolution(max(r)) for p,r in curves]
    check(sizes == [9,10] and state.added.is_empty and state.cut.is_empty, "arch input")
    halves = [list(leaves(p,r)) for p,r in curves]
    result = {}
    for disk,counts in (("root",[max(sizes)]*2),("local",sizes)):
        parts = [[hull(p,r,n) for p,r in group] for n,group in zip(counts,halves,strict=True)]
        for order,blocks in (("flat",[parts[0]+parts[1]]),("grouped",parts)):
            pieces = [v.polygonal(S.union_all(z)) for z in blocks]
            base = v.polygonal(S.union_all(pieces))
            region = v.polygonal(state._difference(state._union(base,state.added),state.cut))
            check(region.is_valid and not region.is_empty, "invalid arch")
            result[order+"-"+disk] = region
    check(v.path(result["grouped-local"]) == v.path(state.region(v.FINE_TOL)), "native sweep")
    return result, [len(group) for group in halves]


def original_group():
    group = []
    for i,rec in enumerate(read(A/"original.json")):
        z = j.w.materialize(f.restore(rec["state"]),i,0,"original")
        check(rec["path"] == z["record"]["path"], "original path")
        z["phases"].extend(j.r.phase_descriptions(z,(j.AUDIT[0],)+j.AUDIT[5:])[1:])
        group.append(z)
    return group


def endpoint(group, arm, col):
    with np.load(A/(arm+"-audit-pixels.npz"),allow_pickle=False) as old:
        for key,arr in j.raster_arrays(group).items():
            check(np.array_equal(arr[col],old[key][col]), "archive endpoint "+arm+" "+key)


def build(groups, out):
    base = original_group()
    groups["original"] = base
    endpoint(base,"original",slice(None))
    rec = read(A/"half.json")[1]
    child = f.restore(rec["state"])
    d.equivalence(base[1]["s"],child,"half",1)
    paths, counts, shapes = [], [], []
    for h,offset in enumerate(j.AUDIT):
        s = q.translated(child,np.array(offset)) if h else child
        regions, n = exports(s)
        shapes.append(regions)
        counts.append(n)
        paths.append({k:v.path(r) for k,r in regions.items()})
    check(paths[0]["grouped-local"] == rec["path"], "half path")
    save(out/"exports.json", dict(offsets=j.AUDIT,paths=paths,leaves=counts))
    stored = read(out/"exports.json")["paths"]
    for name in CELLS[1:]:
        phases = []
        for h,row in enumerate(stored):
            region = shapes[h][name]
            parsed = j.foundation.archived.read_path(row[name])
            check(v.path(parsed) == row[name] == v.path(region) and parsed.equals(region),
                  "serialized region")
            phases.append(q.visible_description(region) if h else
                          a.describe(child.graph,allow_disconnected=True,region_override=region))
        desc = phases[0]
        record = dict(state=q.serial(child),path=stored[0][name],quality=desc["quality"],
                      physical=q.physical(child,desc),coherence=j.r.m.coherence(child,desc))
        candidate = dict(s=child,d=desc,record=record,phases=phases)
        group = base.copy()
        group[1] = candidate
        groups[name] = group
        save(out/(name+"-observations.json"),d.changes(base[1],candidate))
    endpoint(groups["grouped-local"],"half",1)
    return counts


def contrast(group, other, x, y):
    left,right = group[1],other[1]
    views = d.contrast(x,y)
    visible = ~d.AXIS
    return dict(area=left["d"]["region"].symmetric_difference(right["d"]["region"]).area,
                ink=sum((u["ink"] != b["ink"]).sum() for u,b in
                        zip(left["phases"],right["phases"],strict=True)),
                masks=sum((m != n).sum() for u,b in zip(left["phases"],right["phases"],strict=True)
                          for pair,both in zip(u["stages"],b["stages"],strict=True)
                          for m,n in zip(pair,both,strict=True)),
                visible_delta=abs(x[visible]-y[visible]).max(),
                initial=views["initial"],extra=views["extra"],
                visible_flips=flips(x,y,visible))


def arch_panel(groups, old, out):
    counts = build(groups,out)
    panel = list(groups.values())
    check(tuple(groups) == CELLS and all(len(g)==4 for g in panel), "arch coverage")
    arms = {}
    for name,group in groups.items():
        guard = j.guards(group)
        check(guard["affine"]["tested"] == 6,"affine coverage")
        save(out/(name+"-guards.json"),guard)
        save(out/(name+".json"),[z["record"] for z in group])
        np.savez_compressed(out/(name+"-pixels.npz"),**j.raster_arrays(group))
        j.r.phase_charts(group,out,name,j.AUDIT)
        arms[name] = dict(guards=guard["passed"])
    table = j.measure(panel,j.AUDIT,out/"nine.npz")
    save(out/"index.json",dict(arms=CELLS,phases=j.AUDIT,rows=d.IDS,transforms=a.old.FINE))
    validation = d.verify(panel,out,expected_groups=len(CELLS))
    peaks = d.witness_chart(panel,out,CELLS)
    scores = {name:select(table,0,k) for k,name in enumerate(CELLS)}
    for name,option in (("original",0),("grouped-local",1)):
        archived = select(old,0,option,1)
        arms[name]["archive_error"] = j.jr.parity(scores[name],archived)
    def compare(x,y):
        return contrast(groups[x],groups[y],scores[x],scores[y])
    for name in CELLS:
        arms[name].update(summary=j.describe(scores[name],d.IDS),source=compare("original",name))
    native = arms["grouped-local"]["source"]
    check(native["initial"]["repaired"] == 10 and native["extra"]["repaired"] == 8 and
          len(native["visible_flips"]) == 18,"arch control")
    grouping = {k:compare("flat-"+k,"grouped-"+k) for k in ("root","local")}
    disks = {k:compare(k+"-root",k+"-local") for k in ("flat","grouped")}
    supported = (all(not arms[k+"-root"]["source"]["visible_flips"] and
                     arms[k+"-local"]["source"]["visible_flips"] == native["visible_flips"]
                     for k in ("flat","grouped")) and
                 all(z["visible_delta"] <= 1e-6 and not z["visible_flips"] for z in grouping.values()))
    return dict(arms=arms,grouping=grouping,disks=disks,matched_flags=supported,leaves=counts,
                winners=peaks,work=d.work(panel),verification=validation)


def witness(folder, names, ids, row, title):
    i,k,ch,h,b = row
    pair,slot = divmod(d.IDS.index(row),487)
    with np.load(folder/"nine.npz", allow_pickle=False) as t:
        pos = (pair*len(names)+ids[i])*len(names)+ids[k]
        check(tuple(t["keys"][pos]) == (i,k,ids[i],ids[k]),"witness key")
        score,win,rev = (t[p][pos,slot] for p in ("values","transform","reverse"))
    def points(col, phase):
        name = names[ids[col]]
        if ch == "axis":
            return a.axis_points(f.restore(read(folder/(name+".json"))[col]["state"]).graph)
        size,stage = ch.split("/")
        suffix = "-audit-pixels.npz" if folder == B else "-pixels.npz"
        with np.load(folder/(name+suffix),allow_pickle=False) as px:
            mask = px["masks_"+size][col,phase,int(stage=="minimized")]
            return np.argwhere(mask)[:,::-1].astype(float)
    if not rev:
        i,k,h,b = k,i,b,h
    x = d.fields(points(i,h),d.GRID[[win]])[0]
    y = d.fields(points(k,b),d.IDENTITY)[0]
    check(abs(x@y-score) <= 1e-6, "witness replay")
    return dict(title=title,row=row,source=i,target=k,phases=[h,b],score=score,transform=win),x,y


def show_changes(out, axes, arch):
    views = []
    for panel,info in axes.items():
        u = f.NAMES.index(panel+"-source")
        col = 1 if panel == "P" else 0
        for kind,offset,all_changed in (("source",0,False),("split alone",1,False),
                                         ("micro alone",2,False),("joint split",1,True)):
            ids = [u+offset if i == col or all_changed else u for i in range(4)]
            views.append(witness(B,f.NAMES,ids,info["inherited"],panel+" "+kind))
    rows = arch["arms"]["grouped-local"]["source"]["visible_flips"]
    with np.load(out/"nine.npz", allow_pickle=False) as z:
        table = dict(zip(map(tuple,z["keys"]),z["values"],strict=True))
    diff = abs(select(table,0,0)-select(table,0,4))
    row = max(rows,key=lambda r:diff[d.IDS.index(r)])
    for i,name in enumerate(CELLS):
        views.append(witness(out,CELLS,[i]*4,row,"Arch "+name))
    image = Image.new("RGB",(790,40+96*len(views)),"white")
    draw = ImageDraw.Draw(image)
    draw.text((12,8),"Same comparison across arms                         Source       Target       Overlap",
              fill="#183451",font_size=17)
    for n,(info,x,y) in enumerate(views):
        top = 40+n*96
        src,dst = info["source"],info["target"]
        label = (f"{info['title']}    {info['row'][2]}    {info['score']:.6f}\n"
                 f"{src} to {dst}, phases {info['phases']}\nTransform {info['transform']}")
        draw.multiline_text((12,top+10),label,fill="#183451",font_size=16,spacing=5)
        x,y = np.stack([x,y]).reshape(2,32,32,1)/max(x.max(),y.max())
        left,right = 1-x*[.95,.54,.14],1-y*[.04,.61,.95]
        for offset,tile in zip((385,496,607),(left,right,left*right)):
            patch = Image.fromarray(np.uint8(np.rint(255*tile)))
            image.paste(patch.resize((88,88),Image.Resampling.NEAREST),(offset,top))
    image.save(out/"turnover.png")
    save(out/"turnover.json",[view[0] for view in views])


def run(out,groups):
    start = perf_counter()
    check(len(d.GRID) == 1200 and len(d.IDS) == 2922 and j.jr.LIMIT == .74 and
          [row for row,keep in zip(d.IDS,d.FIRST) if keep] == j.index(5), "coverage")
    prior = archive(A,d.NAMES,"dba5d6acae6c37419eb2c2c5603e8e05d791bc3f")
    table = archive(B,f.NAMES,"8f36dae13c379879c358ca5b7f4312f1870eb7dc")
    summary = read(B/"summary.json")["arms"]
    negative = summary["Q-source"]["items"]
    check("legacy_parameter_regularity" in negative[1]["bad"] and
          "short_coherent_path" in negative[2]["bad"] and
          all(x["split_delta"]["minimized"] and x["split_delta"]["raw"]
              for p in ("P","Q") for x in summary[p+"-broad"]["items"]), "A2 controls")
    verified = perf_counter()
    axes = {panel:axis_panel(panel,table,out) for panel in ("P","Q")}
    split = perf_counter()
    arch = arch_panel(groups,prior,out)
    show_changes(out,axes,arch)
    save(out/"summary.json",dict(status="DIAGNOSTIC_ONLY", request=os.environ["GITHUB_SHA"],
        source=read(Path(__file__).with_name("response-audit-request.json"))["source_commit"],
        axes=axes,arch=arch,observation_renders=72,raw_masks=216,minimized_masks=216,
        archive_seconds=verified-start,axis_seconds=split-verified,seconds=perf_counter()-start,
        peak_KiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss))


if __name__ == "__main__":
    output = Path(sys.argv[1])
    groups = {}
    try:
        try:
            run(output,groups)
        finally:
            if groups:
                intro = ["# Partition effects on exposed controls","",
                    "[P and Q programs, axes, raw and minimized controls at all offsets]"
                    "(../response-audit-20261217-09/GALLERY.md) · [P effects](P-effects.json) · "
                    "[Q effects](Q-effects.json) · [Scores and witnesses](turnover.json)","",
                    "Compare each inherited crossing against the original rivals and with all splits "
                    "together. The arch row has the largest score change among its 18 cleared rows. "
                    "Blue is the transformed source. Orange is the target. Offset indices start at zero.",""]
                if (output/"turnover.png").exists():
                    intro.extend(["![Matched threshold crossings](turnover.png)",""])
                intro.extend(["Only the second column varies below. Flat combines all hulls at once. "
                    "Grouped combines each half first. Root and local select the radius bound for "
                    "disk resolution. All rows include 14, 18 and 24 px raw and minimized views, "
                    "including rejected groups. The second witness chart shows the worst visible "
                    "comparison in each arm.",""])
                d.gallery(groups,output,intro)
    except Exception as exc:
        tb = exc.__traceback__
        while tb.tb_next:
            tb = tb.tb_next
        print(f"Attribution {type(exc).__name__} in {tb.tb_frame.f_code.co_name} line {tb.tb_lineno}, "
              f"{' '.join(str(exc).splitlines())[:240]}",file=sys.stderr)
        sys.exit(10)
