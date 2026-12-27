"""Independent D6 reconstruction from D5 exported programs and dense float64 fields."""
from collections import Counter, defaultdict
from itertools import combinations, product
import json
import os
from pathlib import Path
import resource
import sys
from time import perf_counter
from unittest.mock import patch

import numpy as np

import description_models as dm
import structural_survival as sv
import verify_branch_feasibility as branch
import verify_joint_feasibility as audit
from feasibility_observations import d, extend, j, t
from response_audit import ROOT, read, save

PRIOR = ROOT/"response-audit-20261220-06"
SIZES = (14,18,24)


def compare(x,y):
    assert x.shape==y.shape and x.dtype==y.dtype==np.float64
    assert np.isfinite(x).all() and np.isfinite(y).all()
    error = float(np.abs(x-y).max())
    assert error<=1e-12 and np.array_equal(x>.74,y>.74)
    return error


def rebuild():
    records = read(PRIOR/"11.json")
    t.reload_bytes(audit.saved(records))
    before = perf_counter()
    group = [j.w.materialize(t.f.restore(row["state"]),i,0,"11") for i,row in enumerate(records)]
    assert audit.saved([z["record"] for z in group])==audit.saved(records)
    extend(group)
    arrays = j.raster_arrays(group)
    rendering = perf_counter()-before
    with np.load(PRIOR/"11-audit-pixels.npz",allow_pickle=False) as old:
        assert set(old.files)==set(arrays)
        for k,v in arrays.items():
            assert v.dtype==old[k].dtype and v.shape==old[k].shape and v.tobytes()==old[k].tobytes()
    g = read(PRIOR/"11-guards.json")
    assert json.loads(json.dumps(branch.guards(group),default=lambda x:x.tolist(),allow_nan=False))==g
    assert branch.inspect(g)==(True,False)
    for r,z in zip(records,group,strict=True):
        assert r["physical"]==json.loads(json.dumps(z["record"]["physical"],default=lambda x:x.tolist()))
    return group,np.asarray(g["kept"]),rendering


def layout(keys,idx):
    assert keys.shape==(46533,7) and keys.dtype.kind in "iu"
    assert np.array_equal(idx["transforms"],d.GRID) and np.array_equal(idx["phases"],t.PHASES)
    assert idx["directions"]==["right_to_left","left_to_right"]
    assert idx["roles"]==["axis","raw","minimized","horizontal_raw","horizontal_minimized"]
    assert idx["grids"]==["uniform","without_extremes","full"]
    groups = Counter()
    lookup = {}
    for h,row in enumerate(keys.tolist()):
        i,jj,s,u,v,p,q = row
        assert 0<=i<jj<3 and 0<=p<(33 if u else 1) and 0<=q<(33 if v else 1)
        if u==v==0:
            assert s==0
        else:
            assert s in SIZES and 0<=u<=2
            assert 0<=v<=2 or (jj==2 and u in (1,2) and v==u+2)
            assert jj==2 or u==v
        lookup[tuple(row)] = h
        groups[i,jj] += 1
    # The validated finite product has this exact cardinality. Duplicates imply omissions.
    assert len(lookup)==46533 and groups=={(0,1):6535,(0,2):19999,(1,2):19999}
    sx,sy = d.GRID[:,:2].T
    extreme = ((sx==1.5)&(sy==.67)) | ((sy==1.5)&(sx==.67))
    masks = np.stack([sx==sy,~extreme,np.ones(len(sx),bool)])
    assert np.array_equal(idx["grid_membership"],masks)
    assert masks.sum(1).tolist()==[240,1104,1200]
    return lookup,masks


def independent(group,keys,masks,winners):
    assert winners.dtype.kind in "iu" and winners.shape==(len(keys),2,3)
    assert winners.min()>=0 and winners.max()<1200
    assert all(m[winners[:,:,k]].all() for k,m in enumerate(masks))
    items,cache,ident = [],{},{}
    def code(i,s,k,p):
        tag = (i,s if k else 0,k,p)
        if tag not in ident:
            ch = "axis" if k==0 else f"{s}/"+("raw" if k%2 else "minimized")
            points = d.points(group[i],ch,p)
            if k>=3:
                assert i==2
                points = np.column_stack((points[:,0],np.zeros(len(points))))
            idx = cache.setdefault((i,ch,k,points.tobytes()),len(items))
            if idx==len(items):
                items.append(points)
            ident[tag] = idx
        return ident[tag]
    jobs = defaultdict(list)
    for r,(i,jj,s,u,v,p,q) in enumerate(keys.tolist()):
        x,y = code(i,s,u,p),code(jj,s,v,q)
        jobs[x].append((r,1,y))
        jobs[y].append((r,0,x))
    base = np.stack([d.fields(p,d.IDENTITY)[0] for p in items])
    dense,chosen = [np.full(winners.shape,np.nan) for _ in range(2)]
    count = 0
    for src,work in jobs.items():
        rows,direction,target = np.array(work).T
        ids,rev = np.unique(target,return_inverse=True)
        count += len(ids)
        matrix = base[ids]@d.fields(items[src],d.GRID).T
        for k,m in enumerate(masks):
            dense[rows,direction,k] = matrix[:,m].max(1)[rev]
            chosen[rows,direction,k] = matrix[rev,winners[rows,direction,k]]
    assert len(jobs)==len(items) and len(ident)==795
    return dense,chosen,dict(inputs=len(ident),unique_inputs=len(items),directed_requests=2*len(keys),
                             directed_reused=2*len(keys)-count,directed_evaluations=count*1200)


def binding(lookup,mapping,full):
    rows = audit.index(PRIOR)
    _,old = audit.tables(PRIOR)
    expected = []
    for r,(i,jj,ch,p,q) in enumerate(rows):
        if jj==3:
            assert old[3,r]<=.74
            continue
        s,k = (0,0) if ch=="axis" else (int(ch[:2]),1 if ch.endswith("/raw") else 2)
        expected.append([lookup[i,jj,s,k,k,p,q],r])
    assert sorted(expected)==sorted(mapping.tolist()) and len(expected)==19605
    a,b = np.asarray(expected).T
    assert (full[a]>.74).sum()==6460
    return compare(full[a],old[3,b])


def check_report(result,lookup,dense,kept):
    scores = dense.max(1)
    for i,jj in combinations(range(3),2):
        pair = result[f"{i}-{jj}"]
        axis = scores[lookup[i,jj,0,0,0,0,0]]
        compare(axis,np.asarray(pair["axis"]))
        assert len(pair["views"])==6 and axis[2]<=.74
        for item,(s,k) in zip(pair["views"],product(SIZES,(1,2)),strict=True):
            assert (item["size"],item["role"])==(s,k)
            h = SIZES.index(s)
            def ids(u,v):
                return [lookup[i,jj,s,u,v,p if u else 0,q if v else 0]
                        for p,q in product(range(33),repeat=2)]
            ix = ids(k,k)
            z = scores[ix]
            compare(z.max(0),np.asarray(item["peak"]))
            flags = z>.74
            assert flags.sum(0).tolist()==item["failed"]
            tier = 3-flags.sum(1)
            both = np.logical_and.outer(kept[i,:,h,k-1],kept[jj,:,h,k-1]).ravel()
            for name,take in (("necessity",tier),("both_supported",tier[both])):
                assert np.bincount(take,minlength=4)[:3].tolist()==item[name]
            assert (dense[ix,:,2]>.74).sum(0).tolist()==item["direction_flags"]
            f = flags[:,2].reshape(33,33)
            assert f.sum(0).tolist()==item["right_offsets"] and f.sum(1).tolist()==item["left_offsets"]
            if jj!=2:
                assert not f.any()
                continue
            def bad(u,v):
                return scores[ids(u,v),2]>.74
            def hist(first,second,third):
                codes = np.stack([first,second,third,flags[:,2]]).T@np.array([8,4,2,1])
                return np.bincount(codes,minlength=16).tolist()
            assert hist(np.zeros(len(ix),bool),bad(k,0),bad(0,k))==item["operand_patterns"]
            if k==2:
                assert hist(bad(1,1),bad(2,1),bad(1,2))==item["minimization_patterns"]
            flat = bad(k,k+2)
            assert item["line_projection"]==dict(failed=flat.sum(),cleared=(~flat&flags[:,2]).sum(),
                                                 introduced=(flat&~flags[:,2]).sum())


def fitted(ink,size,item):
    cfg = dict(sv.CFG,skeleton_observer_sizes_px=[size],
               simplification_blurs=[sv.CFG["simplification_blurs"][SIZES.index(size)]])
    describe = dm.describe_chain
    calls,log = [],[]
    def record(chain,*args,**kwargs):
        result = describe(chain,*args,**kwargs)
        calls.append((chain,result))
        return result
    with patch.object(dm,"describe_chain",side_effect=record):
        sv.d.v.engine.observer_skeleton_stages(ink,cfg,model_traces=log)
    assert json.loads(json.dumps(log[0],default=lambda x:x.tolist(),allow_nan=False))==item["model"]
    (path,models), = calls
    expected = []
    for model,step in zip(models,log[0]["chains"][0]["steps"],strict=True):
        if step["accepted"]:
            expected.append(model.coordinates.tolist())
        else:
            expected.extend([[list(path[k]),list(path[k+1])] for k in range(model.start,model.end)])
    assert expected==item["pieces"]


def check_losses(out):
    cases = set()
    for name in ("00","11"):
        g = read(PRIOR/(name+"-guards.json"))
        for i,p,k,u in g["misses"]:
            assert u==1
            cases.add((name,i,p,SIZES[k]))
    evidence = read(out/"support.json")
    assert len(evidence)==len(cases)==5 and {tuple(z["case"]) for z in evidence}==cases
    for item in evidence:
        name,i,p,s = item["case"]
        row = read(PRIOR/(name+"-guards.json"))["traces"][i][3*p+SIZES.index(s)]
        assert item["losses"]==row["losses"] and not item["pruning_changed"]
        with np.load(PRIOR/f"{name}-audit-pixels.npz",allow_pickle=False) as f:
            raw,mini = f[f"masks_{s}"][i,p]
            ink = f["ink"][i,p]
            stages,_ = sv.stages(ink)
            fitted(ink,s,item)
        r,cut,fit,m = stages[SIZES.index(s)]
        assert all(np.array_equal(a,b) for a,b in ((r,raw),(r,cut),(fit,mini),(m,mini)))
        assert list(sv.incidence(r))==item["raw"]==[1,0,0,2,0]
        assert list(sv.incidence(m))==item["minimized"]
        pieces = item["pieces"]
        joined = bool(pieces) and all(a[-1]==b[0] for a,b in zip(pieces,pieces[1:]))
        def ordered(h,sign):
            for points in pieces:
                v = [sign*p[h] for p in points]
                if len(v) not in (2,3) or v!=sorted(v) or v[-1]==v[0]:
                    return False
            return True
        assert item["projection_proved"]==(joined and any(ordered(h,k) for h in (0,1) for k in (-1,1)))
    return dict(cases=5,simple_fitted_chains=sum(z["projection_proved"] for z in evidence))


def run(out):
    started = perf_counter()
    report = read(out/"diagnosis.json")
    request = read(Path(__file__).with_name("response-audit-request.json"))
    assert request["mode"]=="collision-attribution" and request["source_commit"]==report["source"]
    assert (out/"provenance.txt").read_text().splitlines()[:2]==[os.environ["GITHUB_SHA"],report["source"]]
    assert report["request"]==os.environ["GITHUB_SHA"]
    group,kept,rendering = rebuild()
    assert check_losses(out)==report["losses"]
    with np.load(out/"scores.npz",allow_pickle=False) as f:
        keys,values,winners,mapping = (f[k] for k in ("keys","values","transform","binding"))
    lookup,masks = layout(keys,read(out/"index.json"))
    ready = perf_counter()
    dense,chosen,work = independent(group,keys,masks,winners)
    scored = perf_counter()
    assert work==report["work"] and (np.diff(values,axis=2)>=0).all()
    error = compare(values,dense)
    selected = compare(values,chosen)
    prior = binding(lookup,mapping,dense[:,:,2].max(1))
    check_report(report["results"],lookup,dense,kept)
    matches = read(out/"matches.json")
    assert set(matches)=={"0-2","1-2"}
    for pair,rows in matches.items():
        assert len(rows)==7 and (out/f"pair-{pair}.png").stat().st_size
        i,jj = map(int,pair.split("-"))
        worst = rows[-1]["row"]
        _,_,s,u,v,p,q = keys[worst]
        assert u==v and u in (1,2)
        candidates = [r for key,r in lookup.items() if key[:2]==(i,jj) and key[3]==key[4]!=0]
        assert values[worst,:,2].max()==values[candidates,:,2].max()
        anchor = lookup[i,jj,s,u,u,p,q]
        assert [m["row"] for m in rows]==[lookup[i,jj,0,0,0,0,0],lookup[i,jj,s,u,0,p,0],
              lookup[i,jj,s,0,u,0,q],lookup[i,jj,s,u,u+2,p,q],anchor,anchor,anchor]
        assert [m["level"] for m in rows]==[2,2,2,2,0,1,2]
        for m in rows:
            r,h,k = m["row"],m["direction"],m["level"]
            assert winners[r,h,k]==m["transform"] and values[r,h,k]==m["score"]==values[r,:,k].max()
    np.savez_compressed(out/"verified.npz",dense=dense,selected=chosen)
    save(out/"summary.json",dict(status="DIAGNOSTIC_ONLY",verified=True,request=report["request"],
         source=report["source"],prior_rows=156840,binding_rows=19605,keys=len(keys),
         renders=132,mask_pairs=396,extra_trace_pairs=dict(primary=10,verification=35),
         directional_maxima=dense.size,work=work,dense_error=error,winner_error=selected,
         archive_error=prior,render_extract_seconds=rendering,guard_and_input_seconds=ready-started-rendering,
         independent_seconds=scored-ready,seconds=perf_counter()-started,
         peak_KiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss))


if __name__=="__main__":
    try:
        if not __debug__ or len(sys.argv)!=2:
            raise ValueError("D6 verification arguments")
        run(Path(sys.argv[1]))
    except Exception as exc:
        tb = exc.__traceback__
        while tb.tb_next:
            tb = tb.tb_next
        print(f"D6 verification {type(exc).__name__} in {tb.tb_frame.f_code.co_name} line {tb.tb_lineno}, "
              f"{' '.join(str(exc).splitlines())[:180]}",file=sys.stderr)
        sys.exit(52)
