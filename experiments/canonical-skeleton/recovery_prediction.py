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
                x,y,b = fit[keep],truth[keep],baseline[keep]
                record[key] = dict(rows=len(x),peak=x.max(),observed=y.max(),mean_error=abs(x-y).mean(),
                    maximum_error=abs(x-y).max(),misses=((x<=.74)&(y>.74)).sum(),
                    false_alarms=((x>.74)&(y<=.74)).sum(),changed_winners=flips[keep].sum(),
                    predicted_ties=ties[keep].sum(),predicted_new=((x>.74)&(b<=.74)).sum(),
                    actual_new=((y>.74)&(b<=.74)).sum())
            result[n] = record
    save(out/"prediction.json",result)
