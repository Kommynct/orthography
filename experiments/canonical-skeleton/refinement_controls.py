"""Diagnostic refinement records. No admission or changes to existing guards."""
import hashlib
import json
import os
from pathlib import Path
import resource
import sys
from time import perf_counter

import numpy as np
from shapely.geometry import box

import subdivision_audit as d
from response_audit import check, read, save

a, q, v, j = d.a, d.q, d.v, d.j
ARCHIVE = Path(__file__).parent/"results/joint-response/response-audit-20261217-08"
KINDS = ("source","split","micro","broad")
NAMES = tuple(panel+"-"+kind for panel in ("P","Q") for kind in KINDS)


def wire(data):
    return json.dumps(data,sort_keys=True,separators=(",",":"),allow_nan=False)


def digest(data):
    return hashlib.sha256(wire(data).encode()).hexdigest()


def restore(data):
    state = j.foundation.archived.restore(data)
    check(wire(q.serial(state))==wire(data),"unstable geometry record")
    return state


def replay(base,steps):
    check(bool(steps),"missing refinement")
    edges = list(base.graph.edges)
    source = list(a.curves(base.graph))
    segments = [(k,0.,1.) for k in range(len(edges))]
    current = base
    for offset,(e,t) in enumerate(steps):
        check(type(e) is int and 0<=e<len(edges) and type(t) is float and 0<t<1,"invalid split")
        k,x,y = segments[e]
        mid = x+(y-x)*t
        check(x<mid<y,"interval collapse")
        segments[e] = k,x,mid
        segments.append((k,mid,y))
        u,b = edges[e]
        node = len(base.graph.nodes)+offset
        edges[e] = u,node
        edges.append((node,b))
        current,child = current.split(e,t)
        check(node==child,"node identity")
    g = current.graph
    check(g.edges==tuple(edges) and len(g.nodes)==node+1 and
          current.precision==base.precision and current.added.equals(base.added) and
          current.cut.equals(base.cut),"attachment or patch drift")
    err = 0.
    for (k,x,y),(points,radii) in zip(segments,a.curves(g),strict=True):
        p,r = source[k]
        err = max(err,abs(d.restriction(p,x,y)-points).max(),abs(d.restriction(r,x,y)-radii).max())
    lhs,rhs = q.ga.path_lengths(base.graph),q.ga.path_lengths(g)
    check(err<=1e-10 and len(lhs)==len(rhs) and np.allclose(lhs,rhs,rtol=0,atol=1e-8),"invalid refinement")
    return current,dict(restriction_error=err,length_error=max(abs(x-y) for x,y in zip(lhs,rhs)),
                        segments=segments)


def resolve(parent,record):
    # Parent comes from the transaction, never from the submitted chart.
    check(set(record)=={"parent","steps","presented"} and digest(parent)==record["parent"],"stale record")
    expected,proof = replay(restore(parent),record["steps"])
    proposed = record["presented"]
    restore(proposed)
    same = wire(q.serial(expected))==wire(proposed)
    resolved = parent if same else proposed
    return resolved,dict(**proof,unchanged=same,physical=digest(resolved),presented=digest(proposed))


def regression():
    old = read(ARCHIVE/"summary.json")
    check(old["primary"] and old["request"]=="dba5d6acae6c37419eb2c2c5603e8e05d791bc3f","archive lineage")
    parents = read(ARCHIVE/"original.json")
    controls = {}
    for name,ts in d.SPLITS.items():
        rows = []
        for root,variant in zip(parents,read(ARCHIVE/(name+".json")),strict=True):
            source = root["state"]
            packet = dict(parent=digest(source),steps=[[0,t] for t in ts],presented=variant["state"])
            result,info = resolve(source,packet)
            check(info["unchanged"] and wire(result)==wire(source),"missed archived split")
            rows.append(info)
        controls[name] = rows
    for name,i in (("speed",0),("physical",2)):
        src = parents[i]["state"]
        other = read(ARCHIVE/(name+".json"))[i]["state"]
        data,info = resolve(src,dict(parent=digest(src),steps=[[0,.5]],presented=other))
        check(not info["unchanged"] and wire(data)==wire(other),"erased negative")
        controls[name] = info
    return controls


def panel(hard):
    bend,line,fork,loop = q.joint_empty()
    y = 16. if hard else 18.
    bend,_ = bend.insert([[7,15],[7,5],[17,y],[17,9]],[1.03,1.39])
    controls = a.c.line([12,6.5],[12,17.5])
    if hard:
        controls[1] = [12,6.6]
    line,_ = line.insert(controls,[1.12]*2)
    center = [12.,12.]
    junction = None
    for tip in ([8.,8.],[16.,8.],[12.,13. if hard else 17.]):
        fork,(junction,_) = fork.insert(a.c.line(center,tip),[1.1]*2,(junction,None))
    loop,(u,b) = loop.insert([[7.5,12],[7.5,5.8],[16.5,5.8],[16.5,12]],[1.1,1.15])
    loop,_ = loop.insert([[16.5,12],[16.5,17.4],[7.5,17.4],[7.5,12]],[1.15,1.1],(b,u))
    loop = q.f.State(loop.graph,box(6.,11.,8.,13.),box(16.95,10.,18.,14.),loop.precision)
    return [bend,line,fork,loop]


def recipe(s,hard):
    return [[0,.31],[len(s.graph.edges),.41]] if hard else [[0,.5]]


def perturb(s,i,broad):
    def move(x,step):
        return x+step if broad else float(np.nextafter(x,np.inf))
    g = s.graph
    nodes,handles = g.nodes.copy(),g.handles.copy()
    if i==0:
        handles[0,0,1] = move(handles[0,0,1],2.5)
    elif i==1:
        nodes[-1,2] = move(nodes[-1,2],.31)
    elif i==2:
        nodes[0,0] = move(nodes[0,0],1.7)
    else:
        x,y,end,top = s.cut.bounds
        return q.f.State(g,s.added,box(move(x,-2.95),y,end,top),s.precision)
    return s.replace_graph(a.Graph(nodes,g.edges,handles))


def packet(base,hard,kind):
    rows = []
    for i,s in enumerate(base):
        steps = recipe(s,hard)
        child = s
        for edge,t in steps:
            child,_ = child.split(edge,t)
        if kind!="split":
            child = perturb(child,i,kind=="broad")
        rows.append(dict(parent=digest(q.serial(s)),steps=steps,presented=q.serial(child)))
    return rows


def decide(roots,records):
    return [resolve(src,row) for src,row in zip(roots,records,strict=True)]


def prepare(out,groups):
    routes = {}
    for hard in (False,True):
        base = panel(hard)
        roots = [q.serial(s) for s in base]
        prefix = "Q-" if hard else "P-"
        groups[prefix+"source"] = j.export(base,prefix+"source",out)
        for kind in KINDS[1:]:
            name = prefix+kind
            rows = packet(base,hard,kind)
            first = decide(roots,rows)
            path = out/(name+"-records.json")
            save(path,rows)
            second = decide([r["state"] for r in read(out/(prefix+"source.json"))],read(path))
            check(wire(first)==wire(second),"decision restart")
            raw = [restore(r["presented"]) for r in rows]
            groups[name] = j.export(raw,name,out)
            routes[name] = []
            for i,(resolved,info) in enumerate(second):
                check(info["unchanged"]==(kind=="split"),"wrong route "+name)
                which = prefix+"source" if info["unchanged"] else name
                check(wire(resolved)==wire(groups[which][i]["record"]["state"]),"substitution")
                routes[name].append(dict(**info,measured=which))
    return routes


def effects(baseline,split,edited):
    old = baseline>.74
    cut = split>.74
    new = edited>.74
    def contrast(x):
        return dict(**d.contrast(x,edited)["all"],gain=float(x.max()-edited.max()),
                    protected_score_gain=bool(x.max()-edited.max()>1e-6 and not ((x<=.74)&new).any()))
    return dict(against_source=contrast(baseline),against_split=contrast(split),
                prior_repairs=(old&~cut&~new).sum(),prior_damage=(~old&cut&new).sum(),
                identical_to_split=bool(np.array_equal(split,edited)))


def compare_views(before,after,path):
    if before is after:
        return dict(area=0.,axis_equal=True,pixels=0,raw=0,minimized=0)
    rows = d.changes(before,after)
    save(path,rows)
    return dict(area=before["d"]["region"].symmetric_difference(after["d"]["region"]).area,
                axis_equal=np.array_equal(before["d"]["points"]["axis"],after["d"]["points"]["axis"]),
                pixels=sum(z["pixels"] for z in rows),
                raw=sum(x["raw"] for row in rows for x in row["views"]),
                minimized=sum(x["minimized"] for row in rows for x in row["views"]))


def evaluate(full,guards,table,routes,out):
    def scores(root,k,col=None):
        ids = [k if col is None or i==col else root for i in range(4)]
        return np.concatenate([table[i,b,ids[i],ids[b]] for i,b in d.PAIRS])
    arms = {}
    for k,(name,group) in enumerate(zip(NAMES,full,strict=True)):
        root = k-k%4
        y = scores(root,k)
        source = scores(root,root)
        split = scores(root,root+1)
        items = []
        for i,z in enumerate(group):
            g = guards[k]["local"][i]
            physical = g["physical"]
            original,chart = full[root][i],full[root+1][i]
            base_delta = compare_views(original,z,out/f"{name}-{i}-from-source.json")
            edit_delta = compare_views(chart,z,out/f"{name}-{i}-from-split.json")
            if k%4==3:
                check(edit_delta["area"]>.001,"no broad displacement")
            if i==3:
                check(v.curves.topology(z["d"]["region"])==(1,int(k%4!=3)),"signed intervention")
            if k==4 and i==1:
                check("legacy_parameter_regularity" in physical["bad"],"lost slow-line veto")
            if k==4 and i==2:
                check("short_coherent_path" in physical["bad"],"lost true short veto")
            rec = z["record"]
            check(j.foundation.archived.read_path(rec["path"]).equals(z["d"]["region"]),"export replay")
            items.append(dict(local=g["passed"],bad=physical["bad"],legacy=physical["legacy"],
                topology_mismatches=g["topology"]["mismatches"],source_delta=base_delta,split_delta=edit_delta,
                rows=effects(source,scores(root,root+1,i),scores(root,k,i))))
        chosen = name
        if k%4:
            choices = {r["measured"] for r in routes[name]}
            check(len(choices)==1,"mixed route")
            chosen, = choices
            for i,r in enumerate(routes[name]):
                check(digest(q.serial(full[NAMES.index(chosen)][i]["s"]))==r["physical"],"restart routing")
        routed = scores(root,NAMES.index(chosen))
        if k%4==1:
            check(np.array_equal(routed,source) and chosen==NAMES[root],"apparent refinement gain")
        else:
            check(np.array_equal(routed,y) and chosen==name,"lost physical edit")
        arms[name] = dict(restart=True,items=items,summary=j.describe(y,d.IDS),guard=guards[k]["passed"],
                          direct=effects(source,split,y),measured=chosen,
                          retained_guard=guards[NAMES.index(chosen)]["passed"],
                          retained_comparison=d.contrast(source,routed)["all"])
    return arms


def run(out,groups):
    start = perf_counter()
    check(q.N==a.N==4 and len(d.GRID)==1200 and j.jr.LIMIT==.74 and list(a.CHANNELS)==d.VIEWS and
          [r for r,b in zip(d.IDS,d.FIRST) if b]==j.index(5),"configuration")
    prior = regression()
    save(out/"archive-check.json",prior)
    routes = prepare(out,groups)
    save(out/"routes.json",routes)
    first = list(groups.values())
    full,guards,table,overlap,verification,peaks,initial,restarted,scored = d.measure_panel(groups,out)
    arms = evaluate(full,guards,table,routes,out)
    save(out/"summary.json",dict(status="DIAGNOSTIC_ONLY",request=os.environ["GITHUB_SHA"],
        source=read(Path(__file__).with_name("response-audit-request.json"))["source_commit"],
        arms=arms,winners=peaks,verification=verification,work=[d.work(first),d.work(full)],
        overlap_error=overlap,observation_renders=448,raw_masks=1344,minimized_masks=1344,
        exact_splits=sum(x["unchanged"] for row in routes.values() for x in row),
        edits=sum(not x["unchanged"] for row in routes.values() for x in row),
        initial_seconds=initial-start,restart_and_guards_seconds=restarted-initial,full_seconds=scored-restarted,
        seconds=perf_counter()-start,peak_KiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss))


if __name__=="__main__":
    out = Path(sys.argv[1])
    groups = {}
    try:
        try:
            run(out,groups)
        finally:
            if groups:
                d.gallery(groups,out,["# Physical programs and refinement controls","",
                    "Columns show a bend, line, junction and signed loop. P and Q each show their "
                    "source, direct split, one-step floating-point edit and broad edit. All rejected "
                    "controls remain visible. The source is retained only on certified pure splits. "
                    "Triplets show 14, 18 and 24 px. Blue sources are transformed onto orange targets. "
                    "Offsets start at zero. [Routing decisions](routes.json).",""])
    except Exception as exc:
        tb = exc.__traceback__
        while tb.tb_next:
            tb = tb.tb_next
        print(f"Refinement {type(exc).__name__} in {tb.tb_frame.f_code.co_name} line {tb.tb_lineno}, "
              f"{' '.join(str(exc).splitlines())[:240]}",file=sys.stderr)
        sys.exit(9)
