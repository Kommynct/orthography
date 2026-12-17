"""Exhaust the recorded Phase246 pair table. No renderer or search imports."""
from itertools import combinations, product
import json
import os
from pathlib import Path
import resource
import sys
from time import perf_counter

import numpy as np

ROOT = Path(__file__).parent / "results/joint-response"
FIRST, SECOND = (ROOT / f"joint-response-20261215-0{i}" for i in (1, 2))
PAIRS = list(combinations(range(4), 2))
VIEWS = ["axis"] + [f"{s}/{t}" for s in (14, 18, 24) for t in ("raw", "minimized")]
NAMES = ["baseline"] + [f"{t}-{s}" for t in ("theta1", "theta2", "theta3", "radius")
                        for s in ("plus", "minus")]
EPS = 1e-6
UNIT = 2**36
DEN = UNIT * 50


def check(value, label):
    if not value:
        raise ValueError(label)


def read(path):
    return json.loads(path.read_text())


def save(path, data):
    path.write_text(json.dumps(data, allow_nan=False, default=lambda x: x.tolist(),
                               separators=(",", ":")) + "\n")


def rows(n):
    return [[i, j, c, p, q] for i, j in PAIRS for c in VIEWS
            for p, q in product(range(1 if c == "axis" else n), repeat=2)]


def table(path, k=1, n=5):
    with np.load(path, allow_pickle=False) as z:
        keys = [[i, j, u, v] for i, j in PAIRS for u, v in product(range(k), repeat=2)]
        check(z["keys"].tolist() == keys, "pair/option order or coverage")
        y, w, r = (z[a] for a in ("values", "transform", "reverse"))
        check(y.shape == w.shape == r.shape == (len(keys), 1+6*n*n), "dimensions")
        check(r.dtype == bool and w.dtype.kind in "iu" and w.min() >= 0 and w.max() < 1200,
              "transform range")
        check(np.isfinite(y).all() and y.min() >= 0 and y.max() <= 1+EPS, "scores")
        return tuple(a.reshape(6,k,k,-1) if k > 1 else a.ravel() for a in (y,w,r))


def central(y):
    a = (y[:,1::2,0] - y[:,2::2,0])/2
    b = (y[:,0,1::2] - y[:,0,2::2])/2
    jac = np.zeros((6, y.shape[-1], 4, 4))
    delta = np.zeros_like(y)
    for k,(i,j) in enumerate(PAIRS):
        jac[k,:,i] = a[k].T
        jac[k,:,j] = b[k].T
    for sl,sign in ((slice(1,None,2),1), (slice(2,None,2),-1)):
        delta[:,sl] += sign*a[:,:,None]
        delta[:,:,sl] += sign*b[:,None]
    anchor = y[:,:1,:1]
    mixed = y - y[:,:,:1] - y[:,:1] + anchor
    return jac.reshape(-1,16), anchor+delta, mixed


def exact(y):
    num = (y*UNIT).astype(np.int64)
    check(np.array_equal(num/UNIT, y) and y.min() >= 0 and y.max() <= 2, "inexact conversion")
    return np.maximum(num*50-37*UNIT, 0)


def join(cost, choices):
    return np.column_stack([cost[k,choices[:,i],choices[:,j]] for k,(i,j) in enumerate(PAIRS)])


def domain(y, choices):
    excess = exact(y)
    peak = join(y.max(-1), choices)
    total = join(excess.sum(-1), choices)
    count = join((excess>0).sum(-1), choices)
    return peak, total, count


def independently_verify(y, choices, high, total, flags):
    # Direct gather by endpoint key and flat reduction, independent of factor reductions.
    values = {(i,j,u,v):y[k,u,v] for k,(i,j) in enumerate(PAIRS)
              for u,v in product(range(y.shape[1]), repeat=2)}
    for a,hi,t,f in zip(choices, high, total, flags, strict=True):
        z = np.concatenate([values[i,j,a[i],a[j]] for i,j in combinations(range(4),2)])
        check(z.max()==hi and exact(z).sum()==t and (z>.74).sum()==f, "join mismatch")


def errors(x):
    return dict(n=x.size, mae=abs(x).mean(), rms=np.sqrt((x*x).mean()), maximum=abs(x).max())


def predictions(truth, pred, ref):
    hit, claim = truth < ref-EPS, pred < ref-EPS
    return dict(**errors(pred-truth), actual=hit.sum(), predicted=claim.sum(),
                both=(hit & claim).sum(), false_gain=(~hit & claim).sum(),
                opposite=((truth>ref+EPS) & claim).sum(), missed=(hit & ~claim).sum())


def frontier(hi, total, flags, ref, base):
    return dict(n=len(hi), minimum=hi.min(), total_min_numerator=total.min(),
                minimum_sum=total.min()/DEN, minimum_flags=flags.min(),
                peak_ties=(hi==hi.min()).sum(), sum_ties=(total==total.min()).sum(),
                shared_optima=((hi==hi.min()) & (total==total.min())).sum(),
                peak_better=(hi<ref).sum(), peak_gain=(hi<ref-EPS).sum(),
                sum_better=(total<base).sum(), sum_gain=(base-total>DEN*EPS).sum(),
                both=((hi<ref) & (total<base)).sum(), feasible=(flags==0).sum())


def exhaustive(out, y, pred, valid):
    choices = np.array(list(product(range(9), repeat=4)))
    peak, sums, count = domain(y, choices)
    hi, total, flags = peak.max(1), sums.sum(1), count.sum(1)
    independently_verify(y, choices, hi, total, flags)
    estimate = join(pred.max(-1), choices).max(1)
    estsum = join(np.maximum(0,pred-.74).sum(-1),choices).sum(1)
    changed = (choices>0).sum(1)
    angular = ((choices>0) & (choices<7)).any(1)
    radius = (choices>=7).any(1)
    subsets = {str(i):changed==i for i in range(5)}
    subsets.update(angles=angular & ~radius, radius=radius & ~angular, mixed=angular & radius,
                   local_only=valid[np.arange(4),choices].all(1))
    for k in range(4):
        subsets[f"coordinate_{k}"] = ((choices==0) | ((choices-1)//2==k)).all(1)
    def stats(mask):
        if not mask.any():
            return dict(n=0)
        return dict(**frontier(hi[mask],total[mask],flags[mask],hi[0],total[0]),
                    model=predictions(hi[mask],estimate[mask],hi[0]))
    quantiles = [0,.01,.05,.25,.5,.75,.95,.99,1]
    def dist(x):
        return np.quantile(x,quantiles)
    result = dict(all=stats(changed>=0), by_change={k:stats(v) for k,v in subsets.items()},
                  sum_model=predictions(total/DEN,estsum,total[0]/DEN),
                  q=quantiles, peak=dist(hi), summed=dist(total/DEN), failures=dist(flags),
                  denominator=DEN, baseline=[hi[0],total[0]/DEN,flags[0]])
    np.savez_compressed(out/"population.npz", choices=choices, peak=hi, numerator=total,
                        flags=flags, predicted=estimate, predicted_sum=estsum)
    channels = np.array(["axis"] + [c for c in VIEWS[1:] for _ in range(25)])
    masks = {c:channels==c for c in VIEWS}
    masks.update(raw=np.char.endswith(channels,"/raw"), minimized=np.char.endswith(channels,"/minimized"),
                 visible=channels!="axis", complete=channels!="")
    parts = {}
    for name,mask in masks.items():
        a,b,f = domain(y[...,mask], choices)
        parts[name] = dict(global_minimum=a.max(1).min(), global_sum=b.sum(1).min()/DEN,
                           pair_minimum=a.min(0), pair_sum=b.min(0)/DEN, min_flags=f.min(0),
                           feasible=(f.sum(1)==0).sum())
    # A pair is compatible at a level only if every one of its rows passes.
    local = y.max(-1)
    matrix = {str(i)+str(j):dict(peak=z, pass_count=(z<=.74).sum(),
              better_count=(z<z[0,0]-EPS).sum(), optimal_level_count=(z<=hi.min()).sum())
              for (i,j),z in zip(PAIRS,local,strict=True)}
    save(out/"compatibility.json",matrix)
    result.update(pairs=PAIRS, representations=parts, pair_pass=(local<=.74).sum((1,2)),
                  pair_min=peak.min(0), pair_base=peak[0], best_independent_bound=peak.min(0).max(),
                  paired_optima=(peak==peak.min(0)).all(1).sum(),
                  sum_bound=sums.min(0).sum()/DEN, simultaneous_sum_optima=(sums==sums.min(0)).all(1).sum(),
                  most_pairs_improved=(peak<peak[0]-EPS).sum(1).max(),
                  all_pairs_improved=(peak<peak[0]-EPS).all(1).sum(),
                  all_pairs_nonworse=(peak<=peak[0]).all(1).sum(),
                  simultaneous_row_minima=(join((y==y.min((1,2),keepdims=True)).all(-1),choices).all(1)).sum())
    lo, top = y.min((1,2)), y.max((1,2))
    result.update(always_failed=(lo>.74).sum(), invariant=(lo==top).sum(),
                  smallest_score=lo.min(), attainable_row_bound=lo.max(),
                  row_sum_bound=exact(lo).sum()/DEN, row_can_improve=(lo<y[:,0,0]-EPS).sum())
    save(out/"ranges.json",[dict(row=row, low=a, high=b, pass_options=k)
         for row,a,b,k in zip(rows(5),lo.ravel(),top.ravel(),(y<=.74).sum((1,2)).ravel(),strict=True)])
    return result


def pixels(path, n):
    with np.load(path, allow_pickle=False) as z:
        ink = z["ink"].astype(float)
        masks = np.stack([z[f"masks_{s}"] for s in (14,18,24)],axis=2)
    check(ink.shape==(4,n,112,112) and np.isfinite(ink).all(), "ink shape")
    check(masks.shape==(4,n,3,2,64,64) and np.isin(masks,[0,1]).all(), "skeleton coverage")
    return ink,masks


def motion(out, names):
    valid = np.zeros((4,len(names)),bool)
    profile = {}
    for k,name in enumerate(names):
        data = read(FIRST/f"{name}.json")
        check(len(data)==4 and all(d["identity"]==i and d["operation"]==name and d["path"]
                                   for i,d in enumerate(data)), "block identity")
        bad = []
        for i,d in enumerate(data):
            a,t = d["physical"],d["phase_topology"]
            check(t["tested"]==30 and a["generated_axis_present"], "missing local evidence")
            valid[i,k] = a["bad"]==a["legacy"]==[] and t["mismatches"]==0
            if not valid[i,k]:
                bad.append([i,a["bad"],a["legacy"],t["mismatches"]])
        nodes = np.array([d["state"]["graph"]["nodes"] for d in data])
        check(nodes.shape==(4,5,3) and np.isfinite(nodes).all(), "invalid state")
        ink,m = pixels(FIRST/f"{name}-pixels.npz",5)
        if k==0:
            x0,b0,m0 = nodes,ink,m
        dif = (m!=m0).sum((-1,-2))
        profile[name] = dict(block_max_node_shift=np.linalg.norm((nodes-x0)[:,:,:2],axis=2).max(1),
             radius_shift=(nodes-x0)[:,0,2], ink_mean_abs=abs(ink-b0).mean((-1,-2)), mask_xor=dif,
             mean_xor=dif.mean((0,1)), changed=(dif>0).sum((0,1)), failures=bad)
        if k==0 or k>=9:
            b,q = pixels(SECOND/f"{name}-audit-pixels.npz",9)
            check(np.array_equal(ink,b[:,:5]) and np.array_equal(m,q[:,:5]), "pixel overlap")
            profile[name].update(phase_mean_abs=abs(b[:,1:]-b[:,:1]).mean(),
                                 phase_mean_xor=(q[:,1:]!=q[:,:1]).sum((-1,-2)).mean((0,1)))
    save(out/"motion.json",profile)
    return valid[:,:9]


def parity(a,b):
    drift = abs(a-b).max()
    check(drift<=EPS and np.array_equal(a>.74,b>.74), "overlap")
    return drift


def model(y,w,r,pred,mixed,grid):
    scale = [(round(x/b,12),f,t) for x,b,f,t in grid]
    ids = np.array([scale.index(v) for v in scale])
    changed = (ids[w]!=ids[w[:,:1,:1]]) | (r!=r[:,:1,:1])
    by_index = (w!=w[:,:1,:1]) | (r!=r[:,:1,:1])
    result = dict(normalized_grid=len(set(scale)))
    c = np.array(["axis"]+[ch for ch in VIEWS[1:] for _ in range(25)])
    i,j = np.indices((9,9))
    for part,mask in {"single":(i==0)^(j==0), "double":(i>0)&(j>0)}.items():
        obs,lin = y[:,mask],pred[:,mask]
        base = y[:,0,0][:,None]
        ch = changed[:,mask]
        result[part] = dict(**predictions(obs,lin,base), index_switch=by_index[:,mask].sum(),
                            normalized_switch=ch.sum(), switched=errors((obs-lin)[ch]) if ch.any() else None,
                            stable=errors((obs-lin)[~ch]) if not ch.all() else None,
                            views={v:errors((obs-lin)[...,c==v]) for v in VIEWS})
    result["mixed"] = dict(all=errors(mixed[:,1:,1:]), by_pair=[errors(z[1:,1:]) for z in mixed],
                           views={v:errors(mixed[:,1:,1:,c==v]) for v in VIEWS})
    return result


def audit(old,p,J,frozen,idx):
    ids,full = rows(5),rows(9)
    mask = np.array([max(z[3:])<5 for z in full])
    grid = idx["transform_grid"]
    check(idx["construction"]==ids and idx["additional"]==[z for z,t in zip(full,mask) if not t]
          and idx["probe_names"]==NAMES and len(grid)==1200 and idx["reversed_target"]=="j"
          and idx["phases"]==[[0,0],[.05,0],[-.05,0],[0,.05],[0,-.05],[.05,.05],
                              [.05,-.05],[-.05,.05],[-.05,-.05]], "index")
    record = {}
    for name in ["baseline","joint","pair","independent"]:
        saved = old["results"][name]
        guard = saved["guards"]
        check(saved==read(SECOND/f"{name}-audit.json") and saved["restart_exact"] and guard["passed"]
              and len(guard["local"])==4 and all(x["passed"] and x["topology"]["tested"]==54
              for x in guard["local"]) and guard["exact_PL_copies"]==[]
              and [x["pair"] for x in guard["affine"]["pairs"]]==list(map(list,PAIRS))
              and all(len(x["witnesses"])==2 for x in guard["affine"]["pairs"])
              and guard["affine"]["exact_flags"]==0, "guard or replay record")
        y,w,r = table(SECOND/f"{name}-five.npz")
        z,tw,tr = table(SECOND/f"{name}-nine.npz", n=9)
        a = z[~mask]
        for key,x in (("construction",y),("additional",a)):
            q = saved[key]
            check(q["maximum"]==x.max() and q["flags"]==(x>.74).sum() and q["rows"]==len(x)
                  and abs(q["total_excess"]-exact(x).sum()/DEN)<1e-10, "summary disagreement")
        drift = parity(y,z[mask])
        if name=="baseline":
            base,more,bw,br = y,a,w,r
            record[name] = dict(stencil=parity(p,y), original=parity(table(FIRST/"baseline-five.npz")[0],y))
            lin = y
        else:
            step = np.array(frozen["directions"][name])
            lin = np.array(frozen["predictions"][name])
            check(abs(p+J@step-lin).max()<=1e-12 and abs(step).max()<=1+1e-8, "forecast")
            check(abs(abs(lin-y).max()-old["decisions"][name]["linear_max_error"])<=1e-12,
                  "prediction audit")
            record[name] = dict(model=predictions(y,lin,base), multi=(step.reshape(4,4)!=0).sum(1),
                                changed_index=((bw!=w)|(br!=r)).sum(),
                                extra_better=(a<more-EPS).sum(),extra_worse=(a>more+EPS).sum())
        def witness(k):
            return dict(row=ids[k],baseline=base[k],model=lin[k],actual=y[k],
                        before=[bool(br[k]),int(bw[k]),grid[bw[k]]],
                        after=[bool(r[k]),int(w[k]),grid[w[k]]])
        record[name].update(batch=drift, overlap_index_changes=((tw[mask]!=w)|(tr[mask]!=r)).sum(),
              at_base=witness(base.argmax()), at_predicted=witness(lin.argmax()), at_actual=witness(y.argmax()),
              at_error=witness(abs(y-lin).argmax()), extra_winner=[full[np.flatnonzero(~mask)[a.argmax()]],
              bool(tr[~mask][a.argmax()]),int(tw[~mask][a.argmax()])])
    return record


def run(out):
    start = perf_counter()
    idx, frozen, old = read(FIRST/"index.json"),read(FIRST/"proposals.json"),read(SECOND/"summary.json")
    check(old["decision"]=="HOLD" and old["threshold"]==.74 and old["groups"]==NAMES+["joint","pair","independent"]
          and old["source_commit"]=="8e2d850aaf1c6281932a0d2c7243625c323e35b2"
          and old["request_commit"]=="c0ca21239527367774ecfd6727aefcdaafe1e231","source")
    y,w,r = table(FIRST/"stencil.npz",9)
    p = y[:,0,0].ravel()
    J,pred,mixed = central(y)
    with np.load(FIRST/"response.npz",allow_pickle=False) as f:
        check(np.array_equal(J,f["jacobian"]) and np.array_equal(p,f["baseline"]), "central response")
    s = np.linalg.svd(J,compute_uv=False)
    audit_rows = audit(old,p,J,frozen,idx)
    valid = motion(out,old["groups"])
    metrics = model(y,w,r,pred,mixed,idx["transform_grid"])
    before = perf_counter()
    finite = exhaustive(out,y,pred,valid)
    save(out/"summary.json",dict(decision="HOLD", source=read(Path(__file__).with_name(
         "response-audit-request.json"))["source_commit"],request=os.environ["GITHUB_SHA"],
         table=y.shape, local=valid, singular_values=s, condition=s[0]/s[-1], checks=audit_rows,
         prediction=metrics, finite=finite, new_renders=0, extractions=0, transform_searches=0,
         preflight_seconds=before-start, enumeration_seconds=perf_counter()-before,
         peak_KiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss))


if __name__=="__main__":
    try:
        run(Path(sys.argv[1]))
    except Exception as exc:
        tb = exc.__traceback__
        while tb.tb_next:
            tb = tb.tb_next
        print(f"Audit {type(exc).__name__} line {tb.tb_lineno}, {' '.join(str(exc).splitlines())[:240]}",
              file=sys.stderr)
        sys.exit(2)
