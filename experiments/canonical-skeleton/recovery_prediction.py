"""Before any trial export, predict every affected row from only its axis and the start."""
import resource
from time import perf_counter

import numpy as np

from feasibility_observations import a, t
from response_audit import check, save


def predict(out,groups):
    begin = perf_counter()
    names = list(groups)[1:]
    clouds = [a.axis_points(groups[n][0].graph) for n in names]
    def transform(p):
        return a.old.point_vectors(p,a.old.FINE,dtype=np.float64)
    def identity(p):
        return a.old.point_vectors(p,[a.ID],dtype=np.float64)[0]
    original = np.stack([identity(p) for p in clouds])
    warped = np.stack([transform(p) for p in clouds])
    # New extraction approximated by the same generating path at all offsets.
    # Direction 0 warps the fixed right side (same convention as the full table).
    maxima = np.empty((len(names),19605,2))
    choices = np.empty(maxima.shape,dtype=np.int32)
    ties = np.empty(maxima.shape,dtype=np.int32)
    hits = requests = 0
    with np.load(out/"reference/start-audit-pixels.npz",allow_pickle=False) as arrays:
        images = {s:arrays["masks_"+str(s)] for s in (14,18,24)}
    cache = {}
    for r,(i,k,channel,left,right) in enumerate(t.IDS[:19605]):
        check(i==0 and k!=0,"affected rows")
        if channel=="axis":
            p = a.axis_points(groups["base"][k].graph)
        else:
            size,kind = channel.split("/")
            p = np.argwhere(images[int(size)][k,right,int(kind=="minimized")])[:,::-1].astype(float)
        requests += 1
        key = channel,np.ascontiguousarray(p).tobytes()
        if key not in cache:
            sim = np.stack([original@transform(p).T,warped@identity(p)],axis=1)
            peak = sim.max(axis=2)
            cache[key] = peak,sim.argmax(axis=2),((peak[:,:,None]-sim)<=1e-12).sum(2)
        else:
            hits += 1
        maxima[:,r],choices[:,r],ties[:,r] = cache[key]
    np.savez_compressed(out/"forecast.npz",names=names,directed=maxima,choices=choices,ties=ties)
    save(out/"prediction-cost.json",dict(requests=requests,hits=hits,
         directed_scores=len(names)*len(cache)*2*len(a.old.FINE),seconds=perf_counter()-begin,
         peak_KiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss))


def diagnostics(fit,truth,baseline,flips,ties,keep):
    x,y,b = fit[keep],truth[keep],baseline[keep]
    return dict(rows=len(x),peak=x.max(),observed=y.max(),mean_error=abs(x-y).mean(),
        maximum_error=abs(x-y).max(),misses=((x<=.74)&(y>.74)).sum(),
        false_alarms=((x>.74)&(y<=.74)).sum(),changed_winners=flips[keep].sum(),
        predicted_ties=ties[keep].sum(),predicted_new=((x>.74)&(b<=.74)).sum(),
        actual_new=((y>.74)&(b<=.74)).sum())


def compare(out):
    """Check the frozen predictions against primary and independent measurements."""
    with (np.load(out/"forecast.npz",allow_pickle=False) as f,
          np.load(out/"trials/full.npz",allow_pickle=False) as primary,
          np.load(out/"trials/verified.npz",allow_pickle=False) as independent):
        names = f["names"].tolist()
        width = len(names)+1
        check(f["directed"].shape==(len(names),19605,2) and np.isfinite(f["directed"]).all(),"forecast")
        def observation(z,h):
            return z[h:3*width:width].reshape(19605,2)
        baseline = observation(independent["maxima"],0).max(1)
        result = {}
        for h,n in enumerate(names,1):
            pred = f["directed"][h-1]
            exact = observation(independent["maxima"],h)
            check(np.max(abs(pred[::6535]-exact[::6535]))<=1e-12,"axis prediction")
            truth = exact.max(axis=1)
            fit = pred.max(axis=1)
            actual = observation(primary["choices"],h)
            flips = np.any(f["choices"][h-1]!=actual,axis=1)
            ties = np.any(f["ties"][h-1]>1,axis=1)
            record = {}
            for key,keep in (("all",np.ones(len(fit),bool)),("axis",np.arange(len(fit))%6535==0),
                             ("original",np.array([c!="axis" and max(p,q)<9 for i,k,c,p,q in t.IDS[:19605]])),
                             ("additional",np.array([max(p,q)>=9 for i,k,c,p,q in t.IDS[:19605]]))):
                record[key] = diagnostics(fit,truth,baseline,flips,ties,keep)
            result[n] = record
    save(out/"prediction.json",result)


def forecast_block(out,groups):
    """Axis proxy for every changed side. Keep original placement on untouched sides."""
    begin = perf_counter()
    changes = {name:{i for i,b in enumerate(name) if b=="1"} for name in groups if name!="00"}
    slots = sorted(set.union(*changes.values()))
    axes = [a.axis_points(groups["11"][i].graph) for i in slots]
    def field(p):
        return (a.old.point_vectors(p,[a.ID],dtype=np.float64)[0],
                a.old.point_vectors(p,a.old.FINE,dtype=np.float64))
    bank = [field(p) for p in axes]
    original = np.stack([f[0] for f in bank])
    warped = np.stack([f[1] for f in bank])
    with np.load(out/"reference/00-audit-pixels.npz",allow_pickle=False) as saved:
        images = {s:saved["masks_"+str(s)] for s in (14,18,24)}
    def summarize(sim):
        best = sim.max(-1)
        return best,sim.argmax(-1),(best[...,None]-sim<=1e-12).sum(-1)
    cache,archive = {},{}
    requests = direct = 0
    for name,changed in changes.items():
        rows = [r for r,(i,k,*_) in enumerate(t.IDS) if changed.intersection((i,k))]
        directed = np.empty((len(rows),2),np.float64)
        choice = np.empty_like(directed,dtype=np.int32)
        ties = np.empty_like(choice)
        pairs = {}
        for h,row in enumerate(rows):
            i,k,channel,l,r = t.IDS[row]
            if i in changed and k in changed:
                if (i,k) not in pairs:
                    u,v = slots.index(i),slots.index(k)
                    pairs[i,k] = summarize(np.stack((original[u]@warped[v].T,original[v]@warped[u].T)))
                    direct += 1
                result = pairs[i,k]
            else:
                moved,fixed,p = (i,k,r) if i in changed else (k,i,l)
                if channel=="axis":
                    cloud = a.axis_points(groups["00"][fixed].graph)
                else:
                    size,kind = channel.split("/")
                    mask = images[int(size)][fixed,p,int(kind=="minimized")]
                    cloud = np.argwhere(mask)[:,::-1].astype(float)
                key = channel,np.ascontiguousarray(cloud,dtype=np.float64).tobytes()
                requests += 1
                if key not in cache:
                    ident,shifted = field(cloud)
                    cache[key] = summarize(np.stack((original@shifted.T,warped@ident),axis=1))
                u = slots.index(moved)
                result = tuple(x[u] if moved==i else x[u,::-1] for x in cache[key])
            directed[h],choice[h],ties[h] = result
        archive[name+"_rows"] = rows
        archive[name+"_directed"] = directed
        archive[name+"_choices"] = choice
        archive[name+"_ties"] = ties
    np.savez_compressed(out/"forecast.npz",**archive)
    save(out/"prediction-cost.json",dict(requests=requests,hits=requests-len(cache),
         directed_scores=(len(slots)*len(cache)+direct)*2*len(a.old.FINE),seconds=perf_counter()-begin,
         peak_KiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss))


def compare_block(out):
    """Independent trial tables. Compare each arm on its own affected rows."""
    with (np.load(out/"forecast.npz",allow_pickle=False) as f,
          np.load(out/"trials/full.npz",allow_pickle=False) as primary,
          np.load(out/"trials/verified.npz",allow_pickle=False) as independent):
        result = {}
        for h,n in enumerate(("10","01","11"),1):
            indices = f[n+"_rows"]
            pairs = [[0,1,2],[0,3,4],[0,1,2,3,4]][h-1]
            assert indices.tolist()==[i*6535+j for i in pairs for j in range(6535)]
            pred = f[n+"_directed"]
            assert pred.shape==(len(indices),2) and np.isfinite(pred).all()
            def observation(z,k):
                return z[k::4].reshape(-1,2)[indices]
            baseline = observation(independent["maxima"],0).max(1)
            exact = observation(independent["maxima"],h)
            check(np.max(abs(pred[::6535]-exact[::6535]))<=1e-12,"axis prediction")
            truth = exact.max(axis=1)
            fit = pred.max(axis=1)
            actual = observation(primary["choices"],h)
            flips = np.any(f[n+"_choices"]!=actual,axis=1)
            ties = np.any(f[n+"_ties"]>1,axis=1)
            rows = [t.IDS[r] for r in indices]
            record = {}
            for key,keep in (("all",np.ones(len(fit),bool)),("axis",indices%6535==0),
                             ("original",np.array([c!="axis" and max(p,q)<9 for i,k,c,p,q in rows])),
                             ("additional",np.array([max(p,q)>=9 for i,k,c,p,q in rows])),
                             ("shared",indices<6535)):
                record[key] = diagnostics(fit,truth,baseline,flips,ties,keep)
            result[n] = record
    save(out/"prediction.json",result)
