"""Matched coordinate and physical interventions. No selection or search."""
import os
from pathlib import Path
import resource
import sys
from time import perf_counter

import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import gaussian_filter
import shapely as S
from shapely.geometry import Point, box

import joint_response_controls as j
from response_audit import PAIRS, VIEWS, check, read, save
from terminal_placement import work
from witness_attribution import point_fields

a, q, v = j.a, j.q, j.q.v
NAMES = ("original", "half", "early", "interior", "nested", "reverse", "speed", "physical")
SPLITS = {"half": (.5,), "early": (.0625,), "interior": (.31,), "nested": (.5, .125)}
IDS = j.index(9)
AXIS = np.array([c == "axis" for i,k,c,p,r in IDS])
FIRST = np.array([max(p,r) < 5 for i,k,c,p,r in IDS])
GRID = np.asarray(a.old.FINE, float)
IDENTITY = np.asarray([a.ID], float)
T, W = np.polynomial.legendre.leggauss(64)


def instruments(physical=False, slow=False):
    line, arch, fork, loop = q.joint_empty()
    straight = a.c.line([7,12], [17,12])
    if slow:
        straight[1] = [7.1,12]
    line, _ = line.insert(straight, [.95 if physical else 1.2]*2)
    height = 11 if physical else 7
    arch, _ = arch.insert([[7,14],[8,height],[16,height],[17,14]], [1.1,1.35])
    branch = a.c.line([11,12],[12,12]) if physical else [[11,12],[13,12],[14,10],[16,10]]
    fork, (node,_) = fork.insert(branch, [1.2]*2)
    for end in (7,17):
        fork, _ = fork.insert(a.c.line([11,12],[11,end]), [1.2]*2, (node,None))
    points = np.array([[4.2,0],[0,4.2],[-4.2,0],[0,-4.2]])
    first = last = None
    for k,p in enumerate(points):
        b = points[(k+1)%4]
        controls = 12+np.array([p,p+.55*b,b+.55*p,b])
        loop, (u,last) = loop.insert(controls, [1.05]*2, (last,first if k==3 else None))
        if k==0:
            first = u
    plus = box(10.5,6,13.5,8)
    minus = box(10.5,14 if physical else 16.75,13.5,18)
    loop = q.f.State(loop.graph,plus,minus,loop.precision)
    return [line,arch,fork,loop]


def arm(base, name):
    if name == "physical":
        return instruments(physical=True)
    if name == "speed":
        return instruments(slow=True)
    result = []
    for s in base:
        if name == "reverse":
            g = s.graph
            s = s.replace_graph(a.Graph(g.nodes,tuple((y,x) for x,y in g.edges),g.handles[:,::-1].copy()))
        for t in SPLITS.get(name, ()):
            s, _ = s.split(0,t)
        result.append(s)
    return result


def intervals(n, name):
    rows = [(k,1.,0.) if name=="reverse" else (k,0.,1.) for k in range(n)]
    for t in SPLITS.get(name, ()):
        k,x,y = rows[0]
        z = x+(y-x)*t
        rows[0] = k,x,z
        rows.append((k,z,y))
    return rows


def restriction(p, x, y):
    # Hermite endpoints of the restricted polynomial, independent of split_cubic.
    def endpoint(t, step):
        u = 1-t
        pos = np.array([u**3,3*t*u*u,3*t*t*u,t**3])@p
        handle = np.array([u*u,2*t*u,t*t])@np.diff(p,axis=0)
        return pos, pos+step*handle
    return np.array([*endpoint(x,y-x), *endpoint(y,x-y)[::-1]])


def equivalence(src, dst, name, i):
    g,h = src.graph,dst.graph
    check(src.precision==dst.precision and src.added.equals(dst.added) and
          src.cut.equals(dst.cut), "changed signed support")
    original = list(a.curves(g))
    edges = list(g.edges)
    if name=="reverse":
        edges = [(k,u) for u,k in edges]
    for idx,_ in enumerate(SPLITS.get(name, ())):
        u,k = edges[0]
        key = len(g.nodes)+idx
        edges[0] = (u,key)
        edges.append((key,k))
    check(tuple(edges)==h.edges and len(h.nodes)==len(g.nodes)+len(SPLITS.get(name, ()))
          and a.connected(h), "attachment changed")
    err = 0.
    for (p,r),(k,x,y) in zip(a.curves(h),intervals(len(original),name),strict=True):
        old,radius = original[k]
        expected = restriction(old,x,y)
        if name=="speed" and i==0:
            check(np.all(np.diff(p[:,0])>0) and np.all(r==1.2), "non-monotone or variable radius")
            expected[1:3,0] = p[1:3,0]
        err = max(err,abs(p-expected).max(),abs(r-restriction(radius,x,y)).max())
    check(err<=1e-10,"curve or radius mismatch")
    return err


def independent_lengths(g, name, i):
    lengths = []
    by_source = np.zeros((1,1,3,4)[i])
    t = (1+T)/2
    derivative = 3*np.column_stack(((1-t)**2,2*t*(1-t),t*t))
    for (p,_),(k,_,_) in zip(a.curves(g),intervals(len(by_source),name),strict=True):
        value = W@np.linalg.norm(derivative@np.diff(p,axis=0),axis=1)/2
        lengths.append(value)
        by_source[k] += value
    paths = sorted(by_source) if i==2 else [by_source.sum()]
    check(np.allclose(paths,q.ga.path_lengths(g),rtol=0,atol=1e-8),"arclength parity")
    return lengths,paths


def envelope(s):
    t = np.linspace(0,1,65)
    u = 1-t
    basis = np.column_stack((u**3,3*u*u*t,3*u*t*t,t**3))
    inner,outer = [],[]
    for p,r in a.curves(s.graph):
        delta = 6*np.linalg.norm(np.diff(p,n=2,axis=0),axis=1).max()/(8*64**2)
        points = basis@p
        radii = u*r[0]+t*r[-1]
        for parts,sizes in ((inner,radii-delta),(outer,(radii+delta)/np.cos(np.pi/128))):
            disks = [Point(*z).buffer(float(d),quad_segs=32) for z,d in zip(points,sizes)]
            parts.extend(S.union_all([x,y]).convex_hull for x,y in zip(disks,disks[1:]))
    return [S.union_all(parts).union(s.added).difference(s.cut) for parts in (inner,outer)]


def geometry(name,i,z,ref):
    s = z["s"]
    g = s.graph
    region = z["d"]["region"]
    original = ref["d"]["region"]
    exported = j.foundation.archived.read_path(z["record"]["path"])
    check(exported.equals(region) and exported.is_valid, "polygon replay")
    edge,paths = independent_lengths(g,name,i)
    quality = q.ga.legacy_parts(g,region.area)
    delta = original.symmetric_difference(region).area
    err = None
    if name!="physical":
        err = equivalence(ref["s"],s,name,i)
        check(np.allclose(paths,q.ga.path_lengths(ref["s"].graph),rtol=0,atol=1e-8),"physical length changed")
    else:
        check(delta>1e-3,"missing physical effect")
    inner,outer = envelope(s)
    check(inner.is_valid and outer.is_valid and inner.difference(outer).area<1e-9, "support order")
    lower = inner.difference(exported).area+exported.difference(outer).area
    upper = outer.difference(exported).area+exported.difference(inner).area
    if i==0:
        r = g.nodes[0,2]
        check(inner.area<=20*r+np.pi*r*r<=outer.area,"capsule bound")
    sweep = a.region(g,v.FINE_TOL)
    add = s.added.difference(sweep).area
    cut = sweep.intersection(s.cut).area
    if i==3:
        check(min(add,cut)>0 and v.curves.topology(region)==(1,int(name!="physical")), "signed control")
    if i==2 and name=="physical":
        check(min(paths)<1.5 and "short_coherent_path" in z["record"]["physical"]["bad"],"true shortening")
    resolution = {}
    for tol in (v.TOL,v.FINE_TOL,.0025):
        other = s.region(tol)
        resolution[str(tol)] = dict(topology=v.curves.topology(other),
                                    difference=region.symmetric_difference(other).area)
    return dict(control_error=err,edges=edge,paths=paths,legacy=quality,
                degrees=np.bincount(np.ravel(g.edges)),connected=a.connected(g),
                cycles=len(g.edges)-len(g.nodes)+1,add=add,cut=cut,delta=delta,
                topology=v.curves.topology(region),resolution=resolution,
                area=region.area,area_bounds=[inner.area,outer.area],
                support_error_bounds=[lower,upper],envelope_topology=[v.curves.topology(x) for x in (inner,outer)],
                axis_samples=len(z["d"]["points"]["axis"]))

def optical(d):
    cfg = q.c.CFG
    n = cfg["canonical_canvas"]
    rows = []
    for size,blur,(raw,mini) in zip(q.sr.SIZES,cfg["simplification_blurs"],d["stages"],strict=True):
        visible = gaussian_filter(d["ink"],cfg["analysis_px"]*blur/size)
        center = v.engine.center_shape(visible.astype(np.float32),n,n-16)
        rows.append((visible,center,center>cfg["threshold"],raw,mini))
    return rows


def changes(ref,z):
    rows = []
    for before,after in zip(ref["phases"],z["phases"],strict=True):
        data = []
        for size,x,y in zip(q.sr.SIZES,optical(before),optical(after),strict=True):
            incidence = [j.w.m.actual_samples(after["ink"],size,b)[1] for b in y[-2:]]
            data.append(dict(size=size,filtered=abs(x[0]-y[0]).max(),normalized=abs(x[1]-y[1]).max(),
                             threshold=(x[2]!=y[2]).sum(),raw=(x[3]!=y[3]).sum(),
                             minimized=(x[4]!=y[4]).sum(),incidence=incidence))
        rows.append(dict(pixels=(before["ink"]!=after["ink"]).sum(),
                         maximum=abs(before["ink"]-after["ink"]).max(),views=data))
    return rows


def points(z,channel,h):
    if channel=="axis":
        return a.axis_points(z["s"].graph)
    c,k = divmod(VIEWS.index(channel)-1,2)
    return np.argwhere(z["phases"][h]["stages"][c][k])[:,::-1].astype(float)


def fields(p,grid):
    return point_fields(p[:,0],p[:,1],grid)


def verify(groups,out,*,expected_groups=8,matched=(),phase_count=9,filename="nine.npz",within=False,extra_grid=None,fixed_views=False):
    check(len(groups)==expected_groups,"group coverage")
    grid = GRID if extra_grid is None else np.asarray(extra_grid,float)
    check(len(GRID)==1200 and grid.ndim==2 and grid.shape[1]==4 and np.isfinite(grid).all(),"grid")
    check(extra_grid is None or (len(grid)>0 and filename=="supplement.npz"),"distinct audit")
    start = perf_counter()
    with np.load(out/filename,allow_pickle=False) as archive:
        keys,y,w,r = (archive[k] for k in ("keys","values","transform","reverse"))
        audit_both = "directed" in archive
        if audit_both:
            directed,choices = archive["directed"],archive["choices"]
            check(directed.shape==choices.shape==y.shape+(2,) and
                  choices.dtype.kind in "iu" and choices.min()>=0 and choices.max()<len(grid),
                  "directional choices")
            check(np.array_equal(directed.max(-1),y) and np.array_equal(directed.argmax(-1),r)
                  and np.array_equal(np.take_along_axis(choices,r.astype(int)[...,None],-1)[...,0],w),
                  "directional reduction")
            maxima,selected = (np.full_like(directed,np.nan) for _ in range(2))
    expected = [(i,k,u,b) for i,k in PAIRS for u in range(len(groups)) for b in range(len(groups))] + list(matched)
    if within:
        check(not matched,"unexpected extra comparison")
        expected = [key for key in expected if key[2]==key[3]]
    if fixed_views:
        check(audit_both,"two directions required for nominal transfer")
        frozen = np.full_like(directed,np.nan)
    width = 1+6*phase_count**2
    check(np.array_equal(keys,expected) and w.shape==y.shape==r.shape==(len(expected),width) and
          r.dtype==bool and w.min()>=0 and w.max()<len(grid), "winner coverage")
    costs = dict(transforms=0,requests=0,hits=0)
    dense = np.empty_like(y)
    recorded = np.empty_like(y)
    for c,channel in enumerate(VIEWS):
        n = 1 if not c else phase_count
        sl = slice(0,1) if not c else slice(1+(c-1)*n*n,1+c*n*n)
        unique = {}
        data = []
        lookup = np.empty((4,len(groups),n),int)
        for u,group in enumerate(groups):
            for i,z in enumerate(group):
                for h in range(n):
                    p = points(z,channel,h)
                    idx = unique.setdefault(p.tobytes(),len(unique))
                    if idx==len(data):
                        data.append(p)
                    lookup[i,u,h] = idx
        count = len(data)
        costs["transforms"] += count**2*len(grid)
        costs["requests"] += lookup.size
        costs["hits"] += lookup.size-count
        left,right,x,yid = keys.T
        b,d = lookup[left,x,:,None],lookup[right,yid,None,:]
        shape = (len(keys),n*n)
        fwd = np.broadcast_to(b,(len(keys),n,n)).reshape(shape)
        back = np.broadcast_to(d,(len(keys),n,n)).reshape(shape)
        target = np.where(r[:,sl],back,fwd)
        source = np.where(r[:,sl],fwd,back)
        refs = np.stack([fields(p,IDENTITY)[0] for p in data])
        peak = np.empty((count,count))
        saved = recorded[:,sl]
        for k,p in enumerate(data):
            matrix = refs@fields(p,grid).T
            peak[:,k] = matrix.max(axis=1)
            ix = source==k
            saved[ix] = matrix[target[ix],w[:,sl][ix]]
            if audit_both:
                for direction,(src,dst) in enumerate(((back,fwd),(fwd,back))):
                    active = src==k
                    selected[:,sl,direction][active] = matrix[dst[active],choices[:,sl,direction][active]]
                    if fixed_views:
                        # Read the two channel-specific nominal winners at
                        # each placement from the existing dense products.
                        idx = np.broadcast_to(choices[:,sl.start,direction,None],shape)
                        frozen[:,sl,direction][active] = matrix[dst[active],idx[active]]
        dense[:,sl] = np.maximum(peak[fwd,back],peak[back,fwd])
        if audit_both:
            maxima[:,sl,0],maxima[:,sl,1] = peak[fwd,back],peak[back,fwd]
    extra = {}
    if audit_both:
        costs["direction_error"] = j.jr.parity(directed.ravel(),maxima.ravel())
        costs["selected_error"] = j.jr.parity(directed.ravel(),selected.ravel())
        check(max(costs["direction_error"],costs["selected_error"])<=1e-12,"directional drift")
        extra = dict(maxima=maxima,selected=selected)
        if fixed_views:
            check(np.isfinite(frozen).all() and np.all(frozen<=maxima),"frozen alignment")
            extra["at_nominal_transforms"] = frozen
    np.savez_compressed(out/"verified.npz",keys=keys,dense=dense,winner=recorded,**extra)
    costs.update(dense_error=j.jr.parity(y.ravel(),dense.ravel()),
                 winner_error=j.jr.parity(y.ravel(),recorded.ravel()),
                 seconds=perf_counter()-start)
    return costs


def contrast(x,y):
    result = {}
    for label,mask in (("axis",AXIS),("initial",FIRST & ~AXIS),("extra",~FIRST),("all",AXIS | ~AXIS)):
        u,b = x[mask],y[mask]
        change = abs(u-b)
        result[label] = dict(maximum_delta=change.max(),changed=(change>1e-6).sum(),
                             new=((u<=.74)&(b>.74)).sum(),repaired=((u>.74)&(b<=.74)).sum(),
                             largest_row=IDS[np.flatnonzero(mask)[change.argmax()]])
    return result


def isolated(original,local,shape,delta,rows):
    phys = local["physical"]
    return bool(original["passed"] and not local["passed"] and not phys["bad"] and
                phys["legacy"]==["curve_regularity_or_overlap"] and
                shape["legacy"]["flags"]==["shortest_cubic"] and min(shape["paths"])>=1.5 and
                shape["control_error"] is not None and shape["delta"]<=1e-9 and
                not local["topology"]["mismatches"] and
                all(r["pixels"]==0 and not any(v["threshold"] or v["raw"] or v["minimized"]
                    for v in r["views"]) for r in delta) and
                not any(rows[k][p] for k in ("initial","extra") for p in ("changed","new","repaired")))


def draw_witness(canvas,top,source,target):
    x,y = np.stack([source,target]).reshape(2,32,32,1)/max(source.max(),target.max())
    blue,orange = 1-x*[.95,.54,.14],1-y*[.04,.61,.95]
    for offset,img in zip((359,478,597),(blue,orange,blue*orange)):
        tile = Image.fromarray(np.uint8(np.rint(255*img)))
        canvas.paste(tile.resize((100,100),Image.Resampling.NEAREST),(offset,top))


def witness_chart(groups,out,names=NAMES,*,phase_count=9,filename="nine.npz",
                  visible=None,chart="witnesses.png",pair=None,fixed_row=None,extra_grid=None):
    ids = j.index(phase_count)
    width = 6*phase_count**2
    columns = np.arange(width) if visible is None else np.flatnonzero(visible)
    check(len(columns)>0 and (visible is None or len(visible)==width), "witness domain")
    canvas = Image.new("RGB",(820,52+len(groups)*110),"white")
    draw = ImageDraw.Draw(canvas)
    title = "Worst visible comparison per arm" if fixed_row is None else f"Same comparison, row {fixed_row}"
    draw.text((12,12),title,fill="#183451",font_size=19)
    draw.text((359,12),"Source         Target        Overlap",fill="#183451",font_size=19)
    with np.load(out/filename,allow_pickle=False) as data:
        lookup = {tuple(row):k for k,row in enumerate(data["keys"])}
        values,win,rev = (data[k] for k in ("values","transform","reverse"))
    rows = []
    for u,(name,group) in enumerate(zip(names,groups,strict=True)):
        indices = [lookup[i,k,u,u] for i,k in PAIRS]
        if fixed_row is None:
            subset = values[indices,1:][:,columns]
            if pair is None:
                which,pos = np.unravel_index(subset.argmax(),subset.shape)
            else:
                which = PAIRS.index(pair)
                pos = subset[which].argmax()
            col = 1+columns[pos]
        else:
            check(pair is None and visible is None and 0<=fixed_row<len(ids),"fixed witness row")
            which,col = divmod(fixed_row,1+width)
        idx = indices[which]
        i,k,ch,h,l = ids[(1+width)*which+col]
        t = int(win[idx,col])
        if not rev[idx,col]:
            i,k,h,l = k,i,l,h
        grid = GRID if extra_grid is None else np.asarray(extra_grid,float)
        source = fields(points(group[i],ch,h),grid[[t]])[0]
        target = fields(points(group[k],ch,l),IDENTITY)[0]
        score = values[idx,col]
        check(abs(source@target-score)<1e-6,"overlay witness")
        rows.append(dict(arm=name,source=i,target=k,phases=[h,l],channel=ch,transform=t,score=score))
        top = 50+110*u
        draw.multiline_text((12,top+12),f"{name}    {ch}    {score:.6f}\n{i} to {k}, phases {h} and {l}\nTransform {t}",
                            fill="#183451",font_size=16,spacing=6)
        draw_witness(canvas,top,source,target)
    canvas.save(out/chart)
    return rows


def gallery(groups,out,intro=None):
    a.charts([(name,[z["s"].graph for z in g],[z["d"] for z in g]) for name,g in groups.items()],out)
    md = intro or ["# Subdivision and physical controls", "",
          "Columns show the straight segment, variable-radius arch, shared branch and signed closed sweep. "
          "Rows include every rejected arm. The first seven rows have identical ideal supports by design. "
          "Each skeleton triplet shows 14, 18 and 24 px. The axes omit signed patches. "
          "The blue source is transformed onto the orange target. Offsets are indexed from zero.", ""]
    for key in ("controls","generated-axes","raw-controls","minimized-controls","witnesses"):
        if (out/(key+".png")).exists():
            md.extend([f"![{key}]({key}.png)",""])
    for name in groups:
        md.extend(["## "+name,""])
        stem = name+"-audit" if (out/(name+"-audit-raw.png")).exists() else name
        for suffix in ("filled","raw","minimized"):
            md.extend([f"![{name} {suffix}]({stem}-{suffix}.png)",""])
    (out/"GALLERY.md").write_text("\n".join(md))

def measure_panel(groups,out,*,expected_groups=8,matched=()):
    check(len(groups)==expected_groups and all(len(g)==4 for g in groups.values()),"panel coverage")
    first = list(groups.values())
    train = j.measure(first,j.r.PHASES,out/"five.npz",matched=matched)
    measured = perf_counter()
    full,guards = [],[]
    for name,group in groups.items():
        copy = j.restart(group,name,out)
        for z in copy:
            z["phases"].extend(j.r.phase_descriptions(z,(j.AUDIT[0],)+j.AUDIT[5:])[1:])
        full.append(copy)
        j.r.phase_charts(copy,out,name+"-audit",j.AUDIT)
        np.savez_compressed(out/(name+"-audit-pixels.npz"),**j.raster_arrays(copy))
        guard = j.guards(copy)
        check(guard["affine"]["tested"]==6,"incomplete affine")
        save(out/(name+"-guards.json"),guard)
        guards.append(guard)
    restarted = perf_counter()
    table = j.measure(full,j.AUDIT,out/"nine.npz",matched=matched)
    overlap = max(j.jr.parity(train[k],row[FIRST[:487]]) for k,row in table.items())
    save(out/"index.json",dict(arms=tuple(groups),phases=j.AUDIT,rows=IDS,transforms=a.old.FINE))
    scored = perf_counter()
    validation = verify(full,out,expected_groups=expected_groups,matched=matched)
    peaks = witness_chart(full,out,tuple(groups))
    return full,guards,table,overlap,validation,peaks,measured,restarted,scored


def run(out,groups):
    start = perf_counter()
    check(a.N==q.N==4 and len(GRID)==1200 and j.jr.LIMIT==.74 and
          list(a.CHANNELS)==VIEWS and list(j.jr.PAIRS)==PAIRS and len(IDS)==2922 and
          [k for k,b in zip(IDS,FIRST) if b]==j.index(5), "configuration")
    base = instruments()
    for name in NAMES:
        groups[name] = j.export(arm(base,name),name,out)
    first = list(groups.values())
    shapes = {}
    full,guards,table,overlap,validation,peaks,measured,restarted,scored = measure_panel(groups,out)
    verified = perf_counter()
    ref = j.vector(table)
    for u,name in enumerate(NAMES):
        y = np.concatenate([table[i,k,u,u] for i,k in PAIRS])
        items = []
        for col,z in enumerate(full[u]):
            subset = np.concatenate([table[i,k,u if i==col else 0,u if k==col else 0] for i,k in PAIRS])
            rows = contrast(ref,subset)
            before = full[0][col]
            geom = geometry(name,col,z,before)
            delta = changes(before,z)
            local = guards[u]["local"][col]
            pure = isolated(guards[0]["local"][col],local,geom,delta,rows)
            items.append(dict(geometry=geom,original_rivals=rows,isolated_edge_flip=pure,
                              local=local["passed"],bad=local["physical"]["bad"],
                              legacy=local["physical"]["legacy"],mismatches=local["topology"]["mismatches"],
                              pixels=sum(d["pixels"] for d in delta),
                              raw=sum(m["raw"] for d in delta for m in d["views"]),
                              minimized=sum(m["minimized"] for d in delta for m in d["views"])))
            save(out/f"{name}-{col}-observations.json",delta)
        shapes[name] = dict(items=items,guard=guards[u]["passed"],restart=True,
                            summary=j.describe(y,IDS),joint=contrast(ref,y))
    save(out/"summary.json",dict(status="DIAGNOSTIC_ONLY",request=os.environ["GITHUB_SHA"],
        source=read(Path(__file__).with_name("response-audit-request.json"))["source_commit"],
        primary=shapes["early"]["items"][0]["isolated_edge_flip"],arms=shapes,winners=peaks,
        work=[work(first),work(full)],verification=validation,overlap_error=overlap,
        observation_renders=448,raw_masks=1344,minimized_masks=1344,
        initial_seconds=measured-start,restart_and_guards_seconds=restarted-measured,
        full_seconds=scored-restarted,geometry_and_observations_seconds=perf_counter()-verified,
        seconds=perf_counter()-start,peak_KiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss))


if __name__=="__main__":
    out = Path(sys.argv[1])
    groups = {}
    try:
        try:
            run(out,groups)
        finally:
            if groups:
                gallery(groups,out)
    except Exception as exc:
        tb = exc.__traceback__
        while tb.tb_next:
            tb = tb.tb_next
        print(f"Subdivision {type(exc).__name__} in {tb.tb_frame.f_code.co_name} line {tb.tb_lineno}, "
              f"{' '.join(str(exc).splitlines())[:240]}",file=sys.stderr)
        sys.exit(8)
