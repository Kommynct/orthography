"""Independent comparison replay on the original masks, with frozen direction and transform."""
from collections import defaultdict
from itertools import product
import os
from pathlib import Path
import resource
import sys
from time import perf_counter

import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import gaussian_filter1d

import response_audit as a
from response_audit import check, EPS

ARMS = ["joint", "pair", "independent"]
OPTIONS = list(product(range(9),repeat=2)) + [(k,k) for k in range(9,12)]
LABELS = [row for row in a.rows(5) if row[2]!="axis"]


def vectors(mask, grid):
    y,x = np.nonzero(mask)
    return point_fields(x,y,grid)


def point_fields(x,y,grid):
    check(len(x)>=2, "degenerate mask")
    sx,sy,mirror,angle = np.asarray(grid,float).T
    angle = np.radians(angle)
    c,s = np.cos(angle)[:,None], np.sin(angle)[:,None]
    u = (x-x.mean())*(sx*(1-2*mirror))[:,None]
    v = (y-y.mean())*sy[:,None]
    scale = 11.75/np.hypot(u,v).max(1)[:,None]
    px,py = 15.75+(u*c-v*s)*scale,15.75+(u*s+v*c)*scale
    ix,iy = px.astype(int),py.astype(int)
    fx,fy = px-ix,py-iy
    if len(grid)<=48:
        return _bins(ix,iy,fx,fy)
    # Preserve the replay's own transform and summation order. Only the
    # local plane number within each histogram changes.
    output = np.empty((len(grid),1024))
    for start in range(0,len(grid),48):
        rows = slice(start,start+48)
        output[rows] = _bins(ix[rows],iy[rows],fx[rows],fy[rows])
    return output


def _bins(ix,iy,fx,fy):
    flat = 1024*np.arange(len(ix))[:,None]+32*iy+ix
    z = np.zeros(1024*len(ix))
    for offset,weight in ((0,(1-fx)*(1-fy)),(1,fx*(1-fy)),(32,(1-fx)*fy),(33,fx*fy)):
        z += np.bincount((flat+offset).ravel(),weight.ravel(),minlength=len(z))
    z = gaussian_filter1d(z.reshape(-1,32,32),1.15,axis=1)
    z = gaussian_filter1d(z,1.15,axis=2).reshape(-1,1024)
    return z/np.linalg.norm(z,axis=1)[:,None]


def parts(d, scores):
    h = d-d[0]
    tangent = -(h*d[0]).sum(1)
    curvature = -.5*(h*h).sum(1)
    fixed = 1-.5*(d*d).sum(1)
    check(np.max(abs(fixed-fixed[0]-tangent-curvature))<1e-12, "cosine decomposition")
    return fixed, np.stack([tangent,curvature,scores-fixed])


def keys(i,j,c,p,q,u,v,reverse,t,identity):
    return (i,p,c,u,t if reverse else identity),(j,q,c,v,identity if reverse else t)


def input_table():
    st = a.table(a.FIRST/"stencil.npz",9)
    trials = [a.table(a.SECOND/f"{name}-five.npz") for name in ARMS]
    return [np.concatenate([z.transpose(0,3,1,2).reshape(6,151,81)] +
            [t[k].reshape(6,151,1) for t in trials],axis=2) for k,z in enumerate(st)]


def reconstruct(masks,grid,values,w,r,identity):
    need = defaultdict(set)
    lookup = []
    for n,(i,j,ch,p,q) in enumerate(LABELS):
        c = a.VIEWS.index(ch)-1
        rows = []
        for k,(u,v) in enumerate(OPTIONS):
            row = [keys(i,j,c,p,q,u,v,r[n,t],int(w[n,t]),identity) for t in (0,k)]
            for left,right in row:
                for key in (left,right):
                    need[key[:-1]].add(key[-1])
            rows.append(row)
        lookup.append(rows)
    cache = {}
    for key,ts in need.items():
        i,p,c,u = key
        ids = sorted(ts)
        z = vectors(masks[u,i,p,c],grid[ids])
        cache.update({(*key,t):vec for t,vec in zip(ids,z,strict=True)})
    fixed, observed = np.empty_like(values),np.empty_like(values)
    factors = np.empty((3,*values.shape))
    for n,rows in enumerate(lookup):
        for k in (0,1):
            lhs = np.stack([cache[row[k][0]] for row in rows])
            rhs = np.stack([cache[row[k][1]] for row in rows])
            if k==0:
                fixed[n],factors[:,n] = parts(lhs-rhs,values[n])
            else:
                observed[n] = (lhs*rhs).sum(1)
    check((fixed-values).max()<=EPS, "fixed exceeds maximum")
    drift = a.parity(observed,values)
    return fixed,factors,dict(replay_error=drift,vector_requests=4*values.size,
          unique_vectors=len(cache),cache_hits=4*values.size-len(cache))


def dense(masks,grid,expected,identity):
    # Independent direct search only on the critical pair and channel.
    scores = np.zeros((5,5,len(OPTIONS)))
    comparisons = 0
    for i,j in ((1,3),(3,1)):
        for u in range(12):
            vs = range(9) if u<9 else [u]
            targets = vectors_for_identity(masks,j,vs,grid[identity])
            for p in range(5):
                z = vectors(masks[u,i,p,1],grid)
                best = (targets@z.T).max(1).reshape(-1,5)
                comparisons += len(targets)*len(grid)
                for v,b in zip(vs,best,strict=True):
                    slot = scores[:,:,OPTIONS.index((u,v) if i==1 else (v,u))]
                    line = slot[p,:] if i==1 else slot[:,p]
                    np.maximum(line,b,out=line)
    check(comparisons==5040000,"dense coverage")
    return dict(comparisons=comparisons, error=a.parity(scores.reshape(25,-1),expected))


def vectors_for_identity(masks,i,vs,transform):
    return np.stack([vectors(masks[u,i,p,1],[transform])[0] for u in vs for p in range(5)])


def linear(x,steps):
    # x in (row, option) order, first 81 columns are a two-endpoint product.
    table = x[:,:81].reshape(6,150,9,9).transpose(0,2,3,1)
    J,corners,_ = a.central(table)
    arms = x[:,:1]+J@steps.T
    return np.column_stack([corners.transpose(0,3,1,2).reshape(900,81),arms])


def breakdown(resid):
    x = resid.reshape(3,-1)
    err = x.sum(0)
    return dict(n=err.size, full=a.errors(err), fixed_error=a.errors(x[0]+x[1]),
                parts=[a.errors(z) for z in x], cross=x@x.T/err.size)


def decision(peak,base):
    if peak>base+EPS:
        return "REGRESSION_WITH_FIXED_WITNESSES"
    if peak<base-EPS:
        return "IMPROVEMENT_WITH_FIXED_WITNESSES"
    return "UNRESOLVED"


def population(fixed,actual,axis):
    choices = np.array(list(product(range(9),repeat=4)))
    def peak(z):
        visible = z[:,:81].reshape(6,150,9,9).max(1)
        return a.join(np.maximum(axis[:,:81].reshape(6,9,9),visible),choices).max(1)
    v = peak(actual)
    z = peak(fixed)
    a0 = v<v[0]-EPS
    b0 = z<v[0]-EPS
    check(a0.sum()==74,"population parity")
    return dict(actual=a0.sum(), fixed=b0.sum(), shared=(a0&b0).sum(),
                fixed_gain_actual_loss=(b0 & (v>v[0]+EPS)).sum(),best_fixed=z.min())


def chart(out,masks,grid,identity,values,fixed,w,r):
    image = Image.new("RGB",(890,660),"white")
    draw = ImageDraw.Draw(image)
    draw.text((18,12),"Phase246    |    14 px minimized    |    Actual worst offset of each trial",fill="#17243b",font_size=21)
    draw.text((18,46),"Block 1 in blue, block 3 in orange. Dark ink shows overlap of normalized score fields.",fill="#384861",font_size=16)
    for k,title in enumerate(("Baseline","Trial, fixed transform","Trial, winning transform")):
        draw.text((200+k*230,87),title,fill="#17243b",font_size=16)
    for arm,name in enumerate(ARMS):
        t = arm+81
        n = values[:,t].argmax()
        i,j,ch,p,q = LABELS[n]
        check([i,j,ch]==[1,3,"14/minimized"],"unexpected trial witness")
        y = 120+arm*177
        draw.text((18,y+25),name.capitalize(),fill="#17243b",font_size=19)
        draw.text((18,y+54),f"Offsets {p} and {q}",fill="#384861",font_size=15)
        for k,(u,b,score) in enumerate([(0,0,values[n,0]),(arm+9,0,fixed[n,t]),(arm+9,t,values[n,t])]):
            x = 201+230*k
            transform = int(w[n,b])
            pair = keys(i,j,1,p,q,u,u,r[n,b],transform,identity)
            data = [vectors(masks[h,a0,f,c],grid[[g]])[0].reshape(32,32) for a0,f,c,h,g in pair]
            z = np.stack(data,axis=-1)/np.max(data)
            rgb = (1-z[...,0,None]*np.array([.94,.57,.12]))*(1-z[...,1,None]*np.array([.03,.61,.92]))
            tile = Image.fromarray(np.rint(255*rgb).astype("uint8"))
            image.paste(tile.resize((128,128),Image.Resampling.NEAREST),(x,y))
            draw.text((x,y+131),f"{score:.6f}   T{transform}   target {j if r[n,b] else i}",
                      font_size=14,fill="#17243b")
    image.save(out/"witnesses.png")


def run(out):
    start = perf_counter()
    idx = a.read(a.FIRST/"index.json")
    grid = np.array(idx["transform_grid"],float)
    identity, = np.flatnonzero((grid==[1,1,0,0]).all(1))
    old = a.read(a.FIRST/"proposals.json")
    steps = np.array([old["directions"][k] for k in ARMS])
    masks = np.stack([a.pixels(a.FIRST/f"{name}-pixels.npz",5)[1]
                      for name in a.NAMES+ARMS]).reshape(12,4,5,6,64,64)
    combined = input_table()
    axis = combined[0][:,0]
    values,w,r = [z[:,1:].reshape(900,84) for z in combined]
    fixed,factors,replay = reconstruct(masks,grid,values,w,r,identity)
    split = perf_counter()
    mask = [x[:3]==[1,3,"14/minimized"] for x in LABELS]
    replay["dense"] = dense(masks,grid,values[mask],identity)
    verified = perf_counter()
    pred = linear(values,steps)
    for k,name in enumerate(ARMS):
        old_pred = np.array(old["predictions"][name]).reshape(6,151)[:,1:].ravel()
        check(abs(pred[:,81+k]-old_pred).max()<=1e-12, "forecast parity")
    err = np.stack([x-linear(x,steps) for x in factors])
    check(abs(err.sum(0)-(values-pred)).max()<1e-10,"error accounting")
    u,v = np.array(OPTIONS).T
    groups = {"single":(u==0)^(v==0),"corner":(u>0)&(v>0)&(u<9)}
    report = {label:breakdown(err[:,:,which]) for label,which in groups.items()}
    base = max(axis[:,0].max(),values[:,0].max())
    for k,name in enumerate(ARMS):
        t = k+81
        y,z = values[:,t],fixed[:,t]
        def row(n):
            return dict(label=LABELS[n],base=values[n,0],actual=y[n],fixed=z[n],model=pred[n,t],
                        uplift=y[n]-z[n],components=err[:,n,t],before=[int(w[n,0]),bool(r[n,0])],
                        after=[int(w[n,t]),bool(r[n,t])])
        high = max(z.max(),axis[:,t].max())
        report[name] = dict(**breakdown(err[:,:,t]),axis=axis[:,t].max(),actual=y.max(),fixed=high,
                    decision=decision(high,base),fixed_regressions=(z>base+EPS).sum(),
                    actual_regressions=(y>base+EPS).sum(),at_fixed=row(z.argmax()),
                    at_actual=row(y.argmax()),at_old=row(values[:,0].argmax()))
    np.savez_compressed(out/"attribution.npz",fixed=fixed,actual=values,forecast=pred,residuals=err,
                        transform=w,reverse=r,options=OPTIONS)
    chart(out,masks,grid,identity,values,fixed,w,r)
    a.save(out/"summary.json",dict(status="DIAGNOSTIC_ONLY", request=os.environ["GITHUB_SHA"],
        source=a.read(Path(__file__).with_name("response-audit-request.json"))["source_commit"],
        replay=replay,baseline=base,rows=values.size,components=["displacement","squared","remax"],
        population=population(fixed,values,axis),results=report,renderings=0,extractions=0,
        replay_seconds=split-start,dense_seconds=verified-split,total_seconds=perf_counter()-start,
        peak_KiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss))


if __name__=="__main__":
    try:
        run(Path(sys.argv[1]))
    except Exception as exc:
        tb = exc.__traceback__
        while tb.tb_next:
            tb = tb.tb_next
        print(f"Attribution {type(exc).__name__} line {tb.tb_lineno}, {' '.join(str(exc).splitlines())[:240]}",
              file=sys.stderr)
        sys.exit(3)
