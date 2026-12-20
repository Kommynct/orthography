"""D2. Locate failed D1 comparisons without proposing or accepting geometry."""
from pathlib import Path
import os
import resource
import sys
from time import perf_counter

import numpy as np
from PIL import Image, ImageDraw

import placement_transfer as t
from response_audit import EPS, PAIRS, ROOT, check, read, save

D1 = ROOT/"response-audit-20261220-01"
REQUEST = "63fc3eee617fd91e251de93fea8ae15527792b88"
N, WIDTH = len(t.NAMES), len(t.IDS)
LIMIT = .74
KEYS = [(i,k,h,h) for i,k in PAIRS for h in range(N)]


def by_arm(array, width):
    check(array.shape==(6*N,width) and np.isfinite(array).all(), "numerical coverage")
    return array.reshape(6,N,width).transpose(1,0,2).reshape(N,-1)


def tables():
    meta = read(D1/"index.json")
    check(meta["arms"]==list(t.NAMES) and meta["rows"]==t.IDS and
          np.array_equal(meta["phases"],t.PHASES) and np.array_equal(meta["transforms"],t.d.GRID)
          and np.array_equal(meta["layer"],t.LAYER), "D1 index")
    check(read(D1/"failure.json")==dict(status="FAILED_NO_ADMISSION",exit=19,request=REQUEST)
          and not (D1/"summary.json").exists(), "unexpected D1 outcome")
    with np.load(D1/"full.npz") as g, np.load(D1/"verified.npz") as v, np.load(D1/"five.npz") as f:
        check(all(np.array_equal(a["keys"],KEYS) for a in (g,v,f)), "pair order")
        scores, win, rev = (by_arm(g[key],6535) for key in ("values","transform","reverse"))
        check(win.dtype.kind in "iu" and win.min()>=0 and win.max()<1200 and rev.dtype==bool,
              "witness identity")
        dense, winner = (by_arm(v[k],6535) for k in ("dense","winner"))
        five = by_arm(f["values"],151)
    return scores,win,rev,dense,winner,five


def historical(root, names, count, file):
    meta = read(root/"index.json")
    check(meta["rows"]==t.j.index(count) and np.array_equal(meta["phases"],t.PHASES[:count])
          and np.array_equal(meta["transforms"],t.d.GRID), "historical grid")
    data = t.c3.diagonal(root/file,"values")
    return np.stack([t.vector(data,meta["arms"].index(n)) for n in names])


def contrast(x, y, arms, rows):
    """Full row ids survive projection to the five, nine and thirteen offset domains."""
    a = x[np.ix_(arms,rows)]
    check(a.shape==y.shape and np.isfinite(a).all() and np.isfinite(y).all(), "comparison domain")
    error = np.abs(a-y)
    flag = (a>LIMIT)!=(y>LIMIT)
    numeric = error>EPS
    ih,ir = np.nonzero(flag|numeric)
    bad = np.column_stack((arms[ih],rows[ir]))
    if len(bad) and len(rows)==WIDTH:
        h,r = bad.T
        bad = bad[np.argsort((r//6535*N+h)*6535+r%6535)]
    report = dict(rows=int(a.size),error=float(error.max()),over=int(numeric.sum()),
                  flips=int(flag.sum()),both=int((flag&numeric).sum()),bad=len(bad))
    if len(bad):
        report["first"] = bad[0].tolist()
        for label,mask in (("largest",numeric),("flip",flag)):
            if mask.any():
                u,v = np.unravel_index(np.where(mask,error,-1.).argmax(),a.shape)
                report[label] = [int(arms[u]),int(rows[v])]
    return report,bad


def compare(out, x, dense, winner, five):
    arms,rows = np.arange(N),np.arange(WIDTH)
    plan = [("dense",dense,arms,rows),("winner",winner,arms,rows),
            ("five",five,arms,np.flatnonzero(t.LAYER<=1)),
            ("c3",historical(t.C3,t.NAMES[:8],9,"nine.npz"),arms[:8],np.flatnonzero(t.LAYER<=2)),
            ("early",historical(t.EARLY,t.NAMES[8:],13,"full.npz"),arms[8:],np.flatnonzero(t.LAYER<=3))]
    reports, failures, selected = {}, {}, {}
    for name,values,hh,rr in plan:
        rec,bad = contrast(x,values,hh,rr)
        reports[name],failures[name] = rec,bad
        for key in ("first","largest","flip"):
            if key in rec:
                selected.setdefault(tuple(rec[key]),[]).append(name+"-"+key)
    for key,mask in (("below",x<=LIMIT),("above",x>LIMIT)):
        check(mask.any(),"missing boundary control")
        index = np.where(mask,abs(x-LIMIT),np.inf).argmin()
        selected.setdefault(tuple(map(int,np.unravel_index(index,x.shape))),[]).append(key)
    # D1 first checks dense and winner globally, then archive and five for each arm.
    first = next((k for k in ("dense","winner") if reports[k]["bad"]),None)
    if first is None:
        candidates = [(reports[k]["first"][0],priority,k)
                      for priority,k in enumerate(("c3","early","five")) if reports[k]["bad"]]
        first = min(candidates)[2] if candidates else None
    for (h,r),labels in selected.items():
        values_at_row = {key:float(values[np.searchsorted(hh,h),np.searchsorted(rr,r)])
                         for key,values,hh,rr in plan if h in hh and r in rr}
        selected[h,r] = labels,values_at_row
    np.savez_compressed(out/"disagreements.npz",**failures)
    save(out/"comparisons.json",dict(first=first,comparisons=reports))
    return first,reports,selected


def cloud(name, slot, channel, phase):
    if channel=="axis":
        state = read(D1/(name+".json"))[slot]["state"]
        return t.a.axis_points(t.f.restore(state).graph)
    size,kind = channel.split("/")
    with np.load(D1/(name+"-audit-pixels.npz")) as data:
        mask = data["masks_"+size][slot,phase,int(kind=="minimized")]
    return np.argwhere(mask)[:,::-1].astype(float)


def replay(left, right, reverse, index):
    """Evaluate both directions. Keep the original winner even on an exact tie."""
    mixed,reference = [],[]
    for backward,(target,source) in enumerate(((left,right),(right,left))):
        x = t.a.old.point_vectors(target,[t.a.ID])[0]
        y = t.a.old.point_vectors(source,t.a.old.FINE)
        check(x.dtype==y.dtype==np.float32, "primary field dtype")
        mixed.append(y.astype(float) @ x.astype(float))
        a = t.d.fields(target,t.d.IDENTITY)[0]
        b = t.d.fields(source,t.d.GRID)
        reference.append(b @ a)
        if backward==reverse:
            pair = b[index],a
    def describe(m):
        m = np.stack(m)
        check(m.shape==(2,1200) and np.isfinite(m).all(),"bidirectional replay")
        s,k = np.unravel_index(m.argmax(),m.shape)
        return dict(at_saved=float(m[int(reverse),index]),peak=float(m[s,k]),
                    reverse=bool(s),transform=int(k),direction_max=m.max(axis=1))
    return describe(mixed),describe(reference),pair


def witnesses(out, x, win, rev, dense, winner, selected):
    sheet = Image.new("RGB",(910,50+112*len(selected)),"white")
    draw = ImageDraw.Draw(sheet)
    draw.text((12,12),"D1 archived winners, zero-based slots and phases",
              fill="#183451",font_size=17)
    for dx,label in zip((543,670,794),("Source","Target","Overlap")):
        draw.text((dx,12),label,fill="#183451",font_size=17)
    records = []
    for n,((h,r),(labels,values)) in enumerate(selected.items()):
        name = t.NAMES[h]
        i,k,ch,p,q = t.IDS[r]
        index,back = int(win[h,r]),bool(rev[h,r])
        mixed,ref,pair = replay(cloud(name,i,ch,p),cloud(name,k,ch,q),back,index)
        primary = float(x[h,r])
        parts = [primary-mixed["at_saved"],mixed["at_saved"]-ref["at_saved"],
                 ref["at_saved"]-winner[h,r],winner[h,r]-dense[h,r]]
        check(abs(sum(parts)-(primary-dense[h,r]))<1e-12, "score decomposition")
        records.append(dict(arm=name,h=h,row=r,key=t.IDS[r],reasons=labels,
            comparison=values,primary=primary,reverse=back,
            transform=index,grid=t.d.GRID[index],mixed=mixed,reference=ref,parts=parts,
            peak_residual=ref["peak"]-dense[h,r]))
        if not back:
            i,k,p,q = k,i,q,p
        top = 50+112*n
        draw.multiline_text((12,top+7),f"{name}   {ch}   row {r}\n{i} to {k}, phases {p} and {q}, transform {index}\n"
            f"Primary {primary:.10f}     Dense {dense[h,r]:.10f}",fill="#183451",font_size=16,spacing=7)
        a,b = np.stack(pair).reshape(2,32,32,1)/max(z.max() for z in pair)
        blue,orange = 1-a*[.95,.54,.14],1-b*[.04,.61,.95]
        for offset,view in zip((530,657,784),(blue,orange,blue*orange)):
            tile = Image.fromarray(np.uint8(np.rint(view*255)))
            sheet.paste(tile.resize((100,100),Image.Resampling.NEAREST),(offset,top))
    sheet.save(out/"witnesses.png")
    save(out/"witnesses.json",records)


def impact(out, x, dense):
    """Report the two flag tables separately. Neither path authorizes a move."""
    arms = {}
    for h,name in enumerate(t.NAMES):
        kept = np.asarray(read(D1/(name+"-support.json"))["kept"])
        check(kept.shape==(4,33,3,2) and kept.dtype==bool,"support coverage")
        guard = read(D1/(name+"-guards.json"))
        arms[name] = dict(guards=guard["passed"],misses=np.argwhere(~kept),
                          disagree=np.flatnonzero((x[h]>LIMIT)!=(dense[h]>LIMIT)))
        for key,table in (("primary",x),("dense",dense)):
            arms[name][key] = {part:t.j.jr.statistics(table[h,mask]) for part,mask in t.CUTS.items()}
    moves = {}
    for a,b in t.MOVES:
        i,k = t.NAMES.index(a),t.NAMES.index(b)
        moves[a+"-"+b] = entry = {}
        for label,table in (("primary",x),("dense",dense)):
            old,new = table[i]>LIMIT,table[k]>LIMIT
            entry[label] = dict(lost=np.flatnonzero(new & ~old),repaired=np.flatnonzero(old & ~new))
    save(out/"impact.json",dict(arms=arms,moves=moves,decisions="WITHHELD"))


def scope():
    """Synthetic score tables only. Never evaluate an alternative admission rule."""
    clear = np.full(WIDTH,.5)
    cases = {"nine":1,"axis":0,"crossed":int(np.flatnonzero(t.CUTS["crossed"])[0]),
             "fresh":int(np.flatnonzero(t.CUTS["fresh"])[0]),"clean":None}
    records = {}
    for key,row in cases.items():
        x,y = clear.copy(),clear.copy()
        if row is not None:
            x[row] = .8
        result = t.changes(x,y,x,y,dict(nine=True,full=True),True)
        records[key] = dict(row=row,start_flags=int((x>LIMIT).sum()),end_flags=int((y>LIMIT).sum()),
                            progress=result["progress"],d1_replace=result["replace"])
    return records


def run(out):
    start = perf_counter()
    check(N==12 and WIDTH==39210 and t.j.jr.LIMIT==LIMIT and t.j.jr.EPS==EPS==1e-6,
          "frozen constants")
    x,win,rev,dense,winner,five = tables()
    first,reports,selected = compare(out,x,dense,winner,five)
    check(sum(v["rows"] for v in reports.values())==999648 and 2<=len(selected)<=17,"audit coverage")
    impact(out,x,dense)
    save(out/"scope.json",scope())
    before = perf_counter()
    witnesses(out,x,win,rev,dense,winner,selected)
    save(out/"summary.json",dict(status="DIAGNOSTIC_ONLY",request=os.environ["GITHUB_SHA"],
         source=read(Path(__file__).with_name("response-audit-request.json"))["source_commit"],
         archive_request=REQUEST,first=first,transactions=0,admission=False,rows=999648,
         renders=0,extractions=0,cache_hits=0,probes=len(selected),
         transform_scores=2*2*1200*len(selected),replay_seconds=perf_counter()-before,
         seconds=perf_counter()-start,peak_KiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss))


if __name__=="__main__":
    try:
        run(Path(sys.argv[1]))
    except Exception as exc:
        print(f"D2 {type(exc).__name__}, {' '.join(str(exc).splitlines())[:195]}",file=sys.stderr)
        sys.exit(20)
