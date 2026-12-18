"""One exposed 36-base stress test. No admission or selection."""
from itertools import combinations
from pathlib import Path
import resource
import sys
from time import perf_counter

import numpy as np
from shapely.affinity import translate

import adaptive_curve_inventory as inv
import subdivision_audit as d
from response_audit import check, read, save

j = d.j
pairs = np.array(list(combinations(range(36),2)))


def score(points):
    primary,winners,index,n = j.r.directional_scores(points)
    start = perf_counter()
    unique = [points[i] for i in np.unique(index,return_index=True)[1]]
    refs = np.stack([d.fields(p,d.IDENTITY)[0] for p in unique])
    dense = np.empty((n,n))
    recorded = np.empty_like(dense)
    for k,p in enumerate(unique):
        matrix = refs @ d.fields(p,d.GRID).T
        dense[:,k] = matrix.max(1)
        recorded[:,k] = matrix[np.arange(n),winners[:,k]]
    ids = index.reshape(36,-1)
    l,r = ids[pairs[:,0],:,None],ids[pairs[:,1],None,:]
    rev = primary[l,r] < primary[r,l]
    x,y = np.where(rev,r,l),np.where(rev,l,r)
    values = primary[x,y]
    verify = np.maximum(dense[l,r],dense[r,l])
    errors = [j.jr.parity(values.ravel(),v.ravel()) for v in (verify,recorded[x,y])]
    return values,winners[x,y],rev,verify,recorded[x,y],dict(
        requests=len(index),unique=n,hits=len(index)-n,transforms=n*n*len(d.GRID),
        errors=errors,verification_seconds=perf_counter()-start)


def run(out):
    start = perf_counter()
    inv.birth(out,mix_type=3)
    birth = read(out/"birth.json")
    check(birth["alphabet_generated"] and birth["birth"]["mix_type"]==3,"projection incomplete")
    files = ["chart","generated-axes","styles"] + [
        f"specimen-{style}-{size}px" for style in inv.STYLES for size in inv.SIZES]
    files += [f"{kind}-{n}" for kind in ("raw","minimized") for n in (14,18,24)]
    (out/"GALLERY.md").write_text("# Unqualified 36-base diagnostic\n\nLabels index anonymous slots. No assignment.\n\n"+
        "\n\n".join(f"![{name}]({name}.png)" for name in files)+"\n")
    check(all((out/(name+".png")).stat().st_size for name in files),"specimens")
    graphs = [inv.load_graph(z) for z in read(out/"graphs.json")]
    paths = read(out/"paths.json")["paths"]
    check(len(graphs)==len(paths)==36 and len(d.GRID)==1200 and j.jr.LIMIT==.74,"domain")
    views = []
    for g,path in zip(graphs,paths,strict=True):
        region = inv.a.region(g,allow_disconnected=True)
        check(inv.v.path(region)==path,"restart")
        phases = []
        for x,y in j.AUDIT:
            ink = inv.v.raster(inv.v.path(translate(region,x,y)) if x or y else path,inv.c.CFG["analysis_px"])
            phases.append(dict(stages=inv.v.engine.observer_skeleton_stages(ink,inv.c.CFG)))
        views.append(dict(phases=phases))
    masks = np.array([[p["stages"] for p in z["phases"]] for z in views])
    np.savez_compressed(out/"masks.npz",masks=masks)
    missing = np.argwhere(masks.sum(axis=(-2,-1))<2)
    save(out/"degenerate.json",missing)
    inv.audit(out)
    nominal = read(out/"audit.json")
    check(nominal["affine"]["tested"]==630 and not len(missing) and not nominal["missing"],"incomplete masks or affine")
    orbits,count = j.foundation.orbit_views(views)
    copies = [dict(pair=[i,k],**hit) for i,k in pairs for hit in j.foundation.pair_orbits(orbits[i],orbits[k])]
    save(out/"copies.json",copies)
    summary = {}
    flags = np.zeros(630,bool)
    for c,name in enumerate(d.VIEWS):
        pts = [inv.a.axis_points(g) for g in graphs] if not c else [
            d.points(z,name,h) for z in views for h in range(9)]
        values,w,rev,verified,saved,cost = score(pts)
        np.savez_compressed(out/f"channel-{c}.npz",pairs=pairs,values=values,winner=w,
                            reverse=rev,dense=verified,recorded=saved)
        original = nominal["channels"][name]["pairs"]
        check(np.array_equal(pairs,[r["pair"] for r in original]),"nominal order")
        cost["nominal_error"] = j.jr.parity(values[:,0,0],np.array([r["similarity"] for r in original]))
        bad = values>.74
        affected = bad.any(axis=(1,2))
        flags |= affected
        i,h,k = np.unravel_index(values.argmax(),values.shape)
        summary[name] = dict(rows=values.size,flags=bad.sum(),pairs=affected.sum(),
            extra_pairs=(affected & ~bad[:,0,0]).sum(),peak=values.max(),pair=pairs[i],
            offsets=[h,k],reverse=rev[i,h,k],transform=w[i,h,k],cost=cost)
    check(sum(row["rows"] for row in summary.values())==306810,"coverage")
    save(out/"summary.json",dict(status="UNQUALIFIED",labels=inv.LABELS,channels=summary,
        offsets=j.AUDIT,grid=d.GRID,failed_pairs=flags.sum(),copies=len(copies),unique_masks=count,
        offset_renders=324,offset_extractions_per_kind=972,seconds=perf_counter()-start,
        peak_KiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss))


if __name__=="__main__":
    try:
        run(Path(sys.argv[1]))
    except Exception as exc:
        tb = exc.__traceback__
        while tb.tb_next:
            tb = tb.tb_next
        print(f"Alphabet {type(exc).__name__} in {tb.tb_frame.f_code.co_name} line {tb.tb_lineno}, "
              f"{' '.join(str(exc).splitlines())[:180]}",file=sys.stderr)
        sys.exit(12)
