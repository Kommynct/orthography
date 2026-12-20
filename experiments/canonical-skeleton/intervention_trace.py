"""Exposed mathematical tests of structural retention. No search or admission."""
import os
from pathlib import Path
import resource
import sys
from time import perf_counter

import numpy as np
from PIL import Image, ImageDraw
from shapely.geometry import Point, box

import partition_attribution as pa
from response_audit import check, read, save

a, d, f, j, q, v = pa.a, pa.d, pa.f, pa.j, pa.q, pa.v
NAMES = ("source","split","shift","transpose","micro","decoration","A","B","C","D")
SHIFT = (.23,-.17)
SWAP = np.array([[0.,1.],[1.,0.]])
R = 1.12
# Column, before, after, independent physical landmark or topology, expected states.
TESTS = {
    "bow": (0,0,6,(12.,9.75),False,True),
    "taper": (0,0,7,"area",None,None),
    "attached": (0,1,8,(12.,9.),False,True),
    "overlaid": (0,1,9,(12.,9.),False,True),
    "extend": (1,0,6,(8.,12.),False,True),
    "remove": (1,0,7,(15.,12.),True,False),
    "relocate": (1,0,8,(14.5,9.25),False,True),
    "reconnect": (1,0,9,(13.5,9.5),False,True),
    "open": (2,0,6,"topology",(1,1),(1,0)),
    "close": (2,6,7,"topology",(1,0),(1,1)),
    "delete_arc": (2,0,9,"topology",(1,1),(1,0)),
    "spacing": (3,8,6,(13.,12.),False,True),
    "nonaffine": (3,8,7,(18.4,12.),False,True),
    "bridge": (3,8,0,"topology",(2,0),(1,0)),
    "sever": (3,8,9,"topology",(2,0),(3,0)),
}
MATCHES = [(i,i,0,u) for i in range(4) for u in range(10)]
MATCHES += [(i,i,u,b) for i,u,b,*_ in TESTS.values() if u] + [(0,0,8,9)]


def stroke(s,p,b,ends=(None,None)):
    return s.insert(a.c.line(p,b),[R,R],ends)[0]


def alter(s, *, handle=None, node=None, edges=None):
    g = s.graph
    nodes, handles = g.nodes.copy(),g.handles.copy()
    if handle is not None:
        e,k,x = handle
        handles[e,:,k] = x
    if node is not None:
        i,k,x = node
        nodes[i,k] = x
    return s.replace_graph(a.Graph(nodes,edges or g.edges,handles))


def transpose(s):
    g = s.graph
    graph = a.Graph(g.nodes[:,[1,0,2]],g.edges,g.handles[:,:,::-1].copy())
    def patch(z):
        return q.sr.affine.transform(z,SWAP,np.zeros(2)) if not z.is_empty else z
    return q.f.State(graph,patch(s.added),patch(s.cut),s.precision)


def divided_counter(ring):
    return ring.surgery(add=box(11.25,8,12.75,16))


def programs():
    line,fork,ring,pair = q.joint_empty()
    line = stroke(line,[7,13.5],[17,13.5])
    fork = stroke(fork,[11,7],[11,12])
    fork = stroke(fork,[11,12],[11,17],(1,None))
    fork = stroke(fork,[11,12],[16,12],(1,None))
    ring,_ = ring.insert([[8,12],[8,6.5],[16,6.5],[16,12]],[R,R])
    ring,_ = ring.insert([[16,12],[16,17.5],[8,17.5],[8,12]],[R,R],(1,0))
    pair = stroke(stroke(pair,[8,7],[8,17]),[16,8],[16,16])
    bridge = pair.surgery(add=box(8,10.9,16,13.1))
    base = [line,fork,ring,bridge]
    divided = [f.replay(s,[[0,.5]])[0] for s in base]
    micro = [alter(s,node=(0,0,float(np.nextafter(s.graph.nodes[0,0],np.inf)))) for s in base]
    decoration = []
    for s,delta in zip(base,[(-R,0),(0,-R),(-R,0),(0,-R)],strict=True):
        center = s.graph.nodes[0,:2]+delta
        decoration.append(s.surgery(add=Point(*center).buffer(.32,quad_segs=16)))
    opened = ring.surgery(cut=box(14,9.75,18,14.25))
    closed = opened.surgery(add=box(14.75,8.9,17,15.1))
    moved = alter(alter(fork,node=(1,1,9.25)),node=(3,1,9.25))
    narrow = alter(alter(pair,node=(2,0,13)),node=(3,0,13))
    attached = stroke(divided[0],[12,13.5],[12,8],(2,None))
    overlap = stroke(divided[0],[12,13.5],[12,8])
    return [base,divided,[q.translated(s,np.array(SHIFT)) for s in base],
            [transpose(s) for s in base],micro,decoration,
            [alter(line,handle=(0,1,-5)),stroke(fork,[11,12],[7,12],(1,None)),opened,narrow],
            [alter(line,node=(1,2,1.30)),fork.delete([2]),closed,alter(pair,handle=(1,0,3.2))],
            [attached,moved,ring,pair],
            [overlap,alter(fork,edges=((0,1),(1,2),(0,3))),ring.delete([1]),
             pair.surgery(cut=box(14,10,18,14))]]


def incidence(graph):
    degree = np.bincount(np.ravel(graph.edges),minlength=len(graph.nodes))
    sets = [{i} for i in range(len(degree))]
    for i,k in graph.edges:
        both = sets[i] | sets[k]
        for u in both:
            sets[u] = both
    components = len({min(s) for s in sets})
    return dict(degrees=degree,components=components,cycles=len(graph.edges)-len(degree)+components,
                junctions=(degree >= 3).sum(),terminals=(degree == 1).sum())


def prepare(out,groups):
    proof = {}
    states = programs()
    for name,row in zip(NAMES,states,strict=True):
        canonical = [f.restore(q.serial(s)) for s in row]
        for s,t in zip(row,canonical,strict=True):
            check(s.region(.01).equals(t.region(.01)), "program round trip")
            check(all(pa.resolution(max(r)) == 9 for p,r in a.curves(t.graph)), "disk resolution")
        groups[name] = j.export(canonical,name,out)
    for i,root in enumerate(states[0]):
        child = states[1][i]
        data = q.serial(root)
        resolved,info = f.resolve(data,dict(parent=f.digest(data),steps=[[0,.5]],presented=q.serial(child)))
        check(info["unchanged"] and f.wire(data) == f.wire(resolved), "split replay")
        grid = pa.clouds(child,info["segments"])[3]
        original = a.axis_points(root.graph)
        check(grid.shape == original.shape and np.max(abs(grid-original)) <= 1e-10, "axis control")
        check(f.wire(data) != f.wire(q.serial(states[4][i])), "missing micro edit")
        region = groups["source"][i]["d"]["region"]
        for name,m,t in (("shift",np.eye(2),SHIFT),("transpose",SWAP,(0,0))):
            other = groups[name][i]["d"]["region"]
            info[name] = q.sr.affine.distance(q.sr.affine.transform(region,m,np.asarray(t)),other)
        info["grid_error"] = abs(grid-original).max()
        proof[i] = info
    save(out/"controls.json",proof)


def feature_mode(feature):
    if isinstance(feature,str):
        check(feature in ("area","topology"),"unknown feature")
        return feature
    return "point"


def probe(region,feature):
    mode = feature_mode(feature)
    if mode == "topology":
        return v.curves.topology(region)
    if mode == "area":
        return region.area
    return Point(*feature).distance(region) <= 1.


def support(before,after,feature,lo,hi):
    rows = []
    for z in (before,after):
        state = z["s"]
        actual = z["d"]["region"]
        path = j.foundation.archived.read_path(z["record"]["path"])
        check(path.equals(actual) and path.is_valid,"path replay")
        inner,outer = d.envelope(state)
        fine = state.region(.0025)
        check(inner.difference(outer).area < 1e-9, "enclosure")
        rows.append(dict(graph=incidence(state.graph),topology=v.curves.topology(actual),
            probes=[probe(g,feature) for g in (inner,outer,fine,path)],
            area_bounds=[inner.area,outer.area],area=path.area,
            discrepancy_upper=path.difference(inner).area+outer.difference(path).area,
            finer_delta=fine.symmetric_difference(actual).area))
    x,y = rows
    if feature_mode(feature) == "area":
        intended = y["probes"][0] > x["probes"][1]
        exported = all(y["probes"][k] > x["probes"][k] for k in (2,3))
    else:
        intended = all(all(t == target for t in row["probes"][:2])
                       for row,target in zip(rows,(lo,hi),strict=True))
        exported = all(all(t == target for t in row["probes"][2:])
                       for row,target in zip(rows,(lo,hi),strict=True))
    return dict(ends=rows,envelopes_agree=intended,export_agrees=exported,
                area_delta=before["d"]["region"].symmetric_difference(after["d"]["region"]).area)


def observe(image, frame, feature):
    mode = feature_mode(feature)
    if mode == "topology":
        return q.sr.sk.topology(image > q.c.CFG["threshold"])
    if mode == "area":
        if frame is None:
            pixel = (24/len(image))**2
        else:
            pixel = np.prod(frame([1,1])-frame([0,0]))
        return float(image.sum(dtype=float)*pixel)
    yx = np.argwhere(image > q.c.CFG["threshold"])
    xy = (yx[:,::-1]+.5)*24/len(image) if frame is None else frame(yx)
    return bool(len(xy) and np.linalg.norm(xy-feature,axis=1).min() <= 1.)


# Junction locations are assertions about visible centerlines, including signed ink.
def expected(i,u):
    if i == 0:
        return (3,[(12,13.5)]) if u in (8,9) else (2,[])
    if i == 1:
        if u in (7,9):
            return 2,[]
        return (4 if u == 6 else 3),[(11,9.25 if u == 8 else 12.)]
    if i == 2:
        if u == 8:
            return 0,[(12,7.875),(12,16.125)]
        return (2 if u in (6,9) else 0),[]
    if u == 0:
        return 4,[(8,12),(16,12)]
    return (6 if u == 9 else 4),[]


def extracted(mask,frame,offset,expect):
    terminals,sites = expect
    pixels = set(map(tuple,np.argwhere(mask)))
    degrees = {p:len(q.sr.sk._neighbors(p,pixels)) for p in pixels}
    ends = sum(k == 1 for k in degrees.values())
    isolated = sum(k == 0 for k in degrees.values())
    centers = [frame(p)-offset for p,k in degrees.items() if k >= 3]
    ok = not centers and not sites
    if centers and sites:
        dist = np.linalg.norm(np.asarray(centers)[:,None,:]-np.asarray(sites)[None,:,:],axis=-1)
        ok = max(dist.min(0).max(),dist.min(1).max()) <= 1.
    return dict(terminal_pixels=ends,isolated=isolated,junction_pixels=centers,
                topology=q.sr.sk.topology(mask),incidence=bool(ok and ends == terminals and not isolated))


def trace(z,feature,expect,*,phases=j.AUDIT):
    mode = feature_mode(feature)
    if mode == "point":
        feature = np.asarray(feature,dtype=float)
        check(feature.shape==(2,) and np.isfinite(feature).all(),"invalid feature point")
    rows = []
    for offset,desc in zip(phases,z["phases"],strict=True):
        ink = desc["ink"]
        target = feature+offset if mode == "point" else feature
        for size,stages in zip(q.sr.SIZES,d.optical(desc),strict=True):
            frame = a.vc.inverse_frame(ink,size)
            values = [observe(p,None if k < 2 else frame,target)
                      for k,p in enumerate((ink,*stages)) if k < 4 or mode != "area"]
            raw,mini = stages[-2:]
            graph = [extracted(m,frame,offset,expect) for m in (raw,mini)]
            rows.append(dict(offset=offset,size=size,values=values,extraction=graph))
    return rows


def retention(x,y,feature,lo,hi,geometry):
    stages = ("raster","filtered","normalized","threshold","raw","minimized")
    area = feature_mode(feature) == "area"
    steps = stages[:4] if area else stages
    counts = {k:0 for k in steps}
    first = {}
    by_size = {s:{k:0 for k in steps} for s in q.sr.SIZES}
    for u,b in zip(x,y,strict=True):
        lost = None
        for k,stage in enumerate(steps):
            p,r = u["values"][k],b["values"][k]
            ok = r > p if area else (p == lo and r == hi)
            if not ok and lost is None:
                lost = stage
            counts[stage] += int(ok)
            by_size[u["size"]][stage] += int(ok)
        first[lost or "retained"] = first.get(lost or "retained",0)+1
    check(len(x) == 27 and sum(first.values()) == 27,"feature coverage")
    incidence_counts = [sum(u["extraction"][k]["incidence"] and b["extraction"][k]["incidence"]
                            for u,b in zip(x,y,strict=True)) for k in (0,1)]
    return dict(counts=counts,by_size=by_size,first_miss=first,incidence_counts=incidence_counts,
                retained=bool(geometry["envelopes_agree"] and geometry["export_agrees"]
                              and first.get("retained",0)==27))


def contrast(x,y):
    info = d.contrast(x,y)
    info.update(peak_before=x.max(),peak_after=y.max(),flags_before=(x>.74).sum(),flags_after=(y>.74).sum(),
                protected_peak=bool(x.max()-y.max() > 1e-6 and not info["all"]["new"]))
    return info


def report_matches(full,guards,table,out):
    views = [j.foundation.orbit_views(group)[0] for group in full]
    seen = {}
    for group,guard in zip(full,guards,strict=True):
        for row in guard["affine"]["pairs"]:
            i,k = row["pair"]
            seen[group[i]["record"]["path"],group[k]["record"]["path"]] = {
                key:value for key,value in row.items() if key!="pair"}
    cache = {}
    def checks(col,option):
        if (col,option) not in cache:
            selected = [option if i == col else 0 for i in range(4)]
            ds = [full[u][i]["d"] for i,u in enumerate(selected)]
            ok = [guards[u]["local"][i]["passed"] for i,u in enumerate(selected)]
            audit = q.audit_affine(ds,seen)
            copies = [dict(pair=[i,k],**hit) for i,k in d.PAIRS
                      for hit in j.foundation.pair_orbits(views[selected[i]][i],views[selected[k]][k])]
            cache[col,option] = dict(column=col,option=option,affine=audit,copies=copies,local=ok,
                    guards=bool(all(ok) and j.w.h.valid_audit(audit) and not copies))
        return cache[col,option]["guards"]
    matched = {}
    for key in MATCHES:
        i,k,u,b = key
        left,right = full[u][i],full[b][i]
        name = f"{i}-{u}-{b}"
        y = table[key]
        scores = {"axis":j.jr.statistics(y[:1])}
        for c,ch in enumerate(d.VIEWS[1:]):
            scores[ch] = j.jr.statistics(y[1+81*c:1+81*(c+1)])
        affine = q.sr.affine_audit([left["d"]["region"],right["d"]["region"]],[u,b])
        copies = j.foundation.pair_orbits(views[u][i],views[b][i])
        save(out/(name+"-pair.json"),dict(affine=affine,copies=copies))
        matched[name] = dict(scores=scores,peak=y.max(),flags=(y>.74).sum(),
            initial=(y[d.FIRST[:487]]>.74).sum(),additional=(y[~d.FIRST[:487]]>.74).sum(),
            copies=len(copies),affine_residual=affine["pairs"][0]["residual"])
    save(out/"matched.json",matched)
    arms,tests = {},{}
    baseline = pa.select(table,0,0)
    for k,name in enumerate(NAMES):
        y = pa.select(table,0,k)
        arms[name] = dict(summary=j.describe(y,d.IDS),guard=guards[k]["passed"],
                          change=contrast(baseline,y))
    for name,(i,u,b,feature,lo,hi) in TESTS.items():
        left,right = full[u][i],full[b][i]
        geometry = support(left,right,feature,lo,hi)
        x,y = trace(left,feature,expected(i,u)),trace(right,feature,expected(i,b))
        result = retention(x,y,feature,lo,hi,geometry)
        save(out/(name+"-trace.json"),dict(test=TESTS[name],geometry=geometry,before=x,after=y,
                                          expected_incidence=[expected(i,u),expected(i,b)],
                                          observations=d.changes(left,right)))
        change = contrast(pa.select(table,0,u,i),pa.select(table,0,b,i))
        tests[name] = dict(column=i,before=NAMES[u],after=NAMES[b],envelopes=geometry["envelopes_agree"],
            export=geometry["export_agrees"],area_delta=geometry["area_delta"],retention=result,
            match=matched[f"{i}-{u}-{b}"],change=change,against_source=contrast(baseline,pa.select(table,0,b,i)),
            guards=[checks(i,u),checks(i,b)])
    nuisance = {}
    for u in range(1,6):
        items = []
        for i in range(4):
            left,right = full[0][i],full[u][i]
            change = contrast(baseline,pa.select(table,0,u,i))
            delta = f.compare_views(left,right,out/f"{NAMES[u]}-{i}-observations.json")
            items.append(dict(change=change,observations=delta,guards=checks(i,u),
                              matched=matched[f"{i}-0-{u}"]))
        nuisance[NAMES[u]] = items
    save(out/"isolated-guards.json",list(cache.values()))
    x,y = full[8][0],full[9][0]
    twins = f.compare_views(x,y,out/"junction-comparison.json")
    twins.update(graphs=[incidence(z["s"].graph) for z in (x,y)],
                 local=[guards[k]["local"][0]["passed"] for k in (8,9)],
                 joint_rival_change=contrast(pa.select(table,0,8,0),pa.select(table,0,9,0)),
                 match=matched["0-8-9"])
    return arms,tests,nuisance,twins


def matched_chart(full,out):
    image = Image.new("RGB",(800,42+len(TESTS)*88),"white")
    draw = ImageDraw.Draw(image)
    draw.text((12,8),"Highest visible similarity per edit",fill="#163957",font_size=18)
    for x,label in ((421,"Source"),(534,"Target"),(647,"Overlay")):
        draw.text((x,8),label,fill="#163957",font_size=16)
    rows = []
    with np.load(out/"nine.npz",allow_pickle=False) as data:
        keys,values,win,reverse = (data[k] for k in ("keys","values","transform","reverse"))
    lookup = {tuple(row):k for k,row in enumerate(keys)}
    for n,(name,(i,u,b,*_)) in enumerate(TESTS.items()):
        rank = lookup[i,i,u,b]
        k = 1+values[rank,1:].argmax()
        ch,h,l = d.IDS[k][2:]
        t = int(win[rank,k])
        if not reverse[rank,k]:
            u,b,h,l = b,u,l,h
        source = d.fields(d.points(full[u][i],ch,h),d.GRID[[t]])[0]
        target = d.fields(d.points(full[b][i],ch,l),d.IDENTITY)[0]
        score = values[rank,k]
        check(abs(source@target-score) <= 1e-6,"matched overlay")
        rows.append(dict(edit=name,column=i,source=NAMES[u],target=NAMES[b],phases=[h,l],
                         channel=ch,transform=t,score=score))
        top = 40+n*88
        label = (f"{name}    {ch}    {score:.6f}\n{NAMES[u]} to {NAMES[b]}, phases {h} and {l}\nTransform {t}")
        draw.multiline_text((12,top+8),label,fill="#163957",font_size=15,spacing=4)
        x,y = np.stack([source,target]).reshape(2,32,32,1)/max(source.max(),target.max())
        blue,orange = 1-x*[.95,.54,.14],1-y*[.04,.61,.95]
        for col,img in zip((415,528,641),(blue,orange,blue*orange)):
            tile = Image.fromarray(np.uint8(np.rint(255*img)))
            image.paste(tile.resize((80,80),Image.Resampling.NEAREST),(col,top))
    image.save(out/"matched.png")
    save(out/"matched-winners.json",rows)


def division_views(state):
    views = []
    for offset in j.AUDIT:
        s = q.translated(state,np.asarray(offset)) if any(offset) else state
        ink = v.raster(v.path(s.region(v.FINE_TOL)),q.c.CFG["analysis_px"])
        views.append(dict(ink=ink,stages=v.engine.observer_skeleton_stages(ink,q.c.CFG)))
    return views


def division(out):
    src = programs()[0][2]
    cut = f.restore(q.serial(divided_counter(src)))
    old = read(out.parent/"response-audit-20261217-11"/"C.json")[2]
    check(old["phase_error"]=="degenerate 14/raw" and
          j.same_state(old["state"],q.serial(cut)) and old["path"]==v.path(cut.region(v.FINE_TOL)),
          "division replay")
    blocks = [dict(s=s,d=dict(region=s.region(v.FINE_TOL)),record=dict(path=v.path(s.region(v.FINE_TOL))),
                   phases=division_views(s)) for s in (src,cut)]
    geometry = support(*blocks,"topology",(1,1),(1,2))
    before,after = [trace(z,"topology",expected(2,u)) for z,u in zip(blocks,(0,8))]
    masks = np.asarray([[p["stages"] for p in z["phases"]] for z in blocks])
    counts = masks.sum(axis=(-2,-1))
    np.savez_compressed(out/"division.npz",masks=masks,ink=[[p["ink"] for p in z["phases"]] for z in blocks])
    save(out/"division.json",dict(geometry=geometry,before=before,after=after,pixels=counts,
        retention=retention(before,after,"topology",(1,1),(1,2),geometry),scorable=False))
    sheet = Image.new("L",(9*96,14*96),255)
    draw = ImageDraw.Draw(sheet)
    for i,z in enumerate(blocks):
        for h,p in enumerate(z["phases"]):
            for k,m in enumerate([p["ink"],*masks[i,h].reshape(6,*masks.shape[-2:])]):
                x,y = 96*h,96*(7*i+k)
                draw.text((x,y),f"{'div' if i else 'base'} {h} {['ink','14r','14m','18r','18m','24r','24m'][k]}",fill=0)
                sheet.paste(Image.fromarray(np.uint8(255-255*m)).resize((80,80),Image.Resampling.NEAREST),(x,y+15))
    sheet.save(out/"division.png")
    check(np.any(counts[1,1:5,0,0]<2),"missing archived collapse")


def run(out,groups):
    start = perf_counter()
    check(len(d.IDS)==2922 and len(d.GRID)==1200 and j.jr.LIMIT==.74 and
          [row for row,flag in zip(d.IDS,d.FIRST) if flag]==j.index(5) and
          len(MATCHES)==48 and len(TESTS)==15,"configuration")
    division(out)
    prepare(out,groups)
    save(out/"design.json",dict(arms=NAMES,tests=TESTS,matched=MATCHES,offsets=j.AUDIT))
    full,guards,table,error,verification,peaks,first,restarted,scored = d.measure_panel(
        groups,out,expected_groups=10,matched=MATCHES)
    matched_chart(full,out)
    arms,tests,nuisance,twins = report_matches(full,guards,table,out)
    save(out/"summary.json",dict(status="DIAGNOSTIC_ONLY",request=os.environ["GITHUB_SHA"],
        source=read(Path(__file__).with_name("response-audit-request.json"))["source_commit"],
        arms=arms,tests=tests,nuisance=nuisance,twins=twins,winners=peaks,overlap_error=error,
        verification=verification,work=[d.work(list(groups.values())),d.work(full)],
        observation_renders=560,raw_masks=1680,minimized_masks=1680,
        initial_seconds=first-start,restart_and_guards_seconds=restarted-first,full_seconds=scored-restarted,
        seconds=perf_counter()-start,peak_KiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss))


if __name__=="__main__":
    groups = {}
    out = Path(sys.argv[1])
    try:
        try:
            run(out,groups)
        finally:
            if groups:
                intro = ["# Structural intervention controls","","C column 2 repeats the source. Division is unscorable. Columns below are offsets 0–8, raw and minimized at each size.","![Division](division.png)","",
                    "Columns are the stroke, junction, counter and component controls. Every arm is shown, "
                    "including rejections. Triplets show 14, 18 and 24 px. [Protocol](../../../INTERVENTION_TRACE.md) "
                    "· [Design](design.json) · [Matched comparisons](matched.json).",""]
                for k,(i,u,b,*_) in TESTS.items():
                    intro.append(f"- [{k}]({k}-trace.json) in column {i}, {NAMES[u]} to {NAMES[b]}")
                intro.extend(["","Blue is the transformed source and orange the target. The first chart "
                              "compares each intervention with its matched reference. The final witness "
                              "chart compares rivals. Offsets are indexed from zero.",""])
                if (out/"matched.png").exists():
                    intro += ["![Matched visible witnesses](matched.png)",""]
                d.gallery(groups,out,intro)
    except Exception as exc:
        tb = exc.__traceback__
        while tb.tb_next:
            tb = tb.tb_next
        print(f"Trace {type(exc).__name__} in {tb.tb_frame.f_code.co_name} line {tb.tb_lineno}, "
              f"{' '.join(str(exc).splitlines())[:240]}",file=sys.stderr)
        sys.exit(11)
