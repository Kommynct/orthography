"""D6. Re-score fixed D5 observations. No new physical states or transactions."""
from itertools import product
import os
from pathlib import Path
import resource
import sys
from time import perf_counter

import numpy as np

import verify_joint_feasibility as audit
from feasibility_observations import a, d, j, t
from response_audit import ROOT, check, read, save

PRIOR = ROOT/"response-audit-20261220-06"
SIZES = (14,18,24)
KINDS = ("axis","raw","minimized","horizontal_raw","horizontal_minimized")
GRIDS = ("uniform","without_extremes","full")
PAIRS = ((0,1),(0,2),(1,2))


def archive():
    report = read(PRIOR/"summary.json")
    check(report["source"]=="cc8b32d0eb9cde32bffcf3e9129f55cd3ee1164c" and
          report["request"]=="5bdc05df79fba91cb12811144ebe5815dfcd1402" and
          report["restart"]["verified"] and report["decision"]["outcome"]=="no_feasible_corner"
          and read(PRIOR/"verification.json")["verified"],"D5 provenance")
    rows = audit.index(PRIOR)
    scores,dense = audit.tables(PRIOR)
    check(scores.size==156840 and len(rows)==39210 and j.jr.LIMIT==.74 and
          np.array_equal(np.flatnonzero((dense>.74).all(0)),np.flatnonzero(scores[3]>.74))
          and (scores[3]>.74).sum()==6460,"D5 intersection")
    for u,v in audit.MOVES:
        check((PRIOR/f"{u}-{v}-state.json").read_bytes()==audit.saved(read(PRIOR/(u+".json"))),
              "D5 rollback")
    return rows,scores[3]


def domain():
    for i,jj in PAIRS:
        yield i,jj,0,0,0,0,0
        for size in SIZES:
            modes = [(1,1),(2,2)] if jj==1 else [
                (u,v) for u,v in product(range(3),repeat=2) if u or v]+[(1,3),(2,4)]
            for u,v in modes:
                for p,q in product(range(33 if u else 1),range(33 if v else 1)):
                    yield i,jj,size,u,v,p,q


def operand(slot,size,kind,phase):
    return slot,size if kind else 0,kind,phase


def inputs():
    records = read(PRIOR/"11.json")
    check([z["identity"] for z in records]==list(range(4)),"identity order")
    points = {}
    with np.load(PRIOR/"11-audit-pixels.npz",allow_pickle=False) as data:
        for i in range(3):
            graph = t.f.restore(records[i]["state"]).graph
            points[i,0,0,0] = a.axis_points(graph)
        check(np.ptp(points[2,0,0,0][:,1])<1e-12,"nonhorizontal reference")
        for size in SIZES:
            masks = data[f"masks_{size}"]
            check(masks.shape==(4,33,2,64,64),"D5 masks")
            for i,p,k in product(range(3),range(33),range(2)):
                xy = np.argwhere(masks[i,p,k])[:,::-1].astype(np.float64)
                points[i,size,k+1,p] = xy
                if i==2:
                    flat = xy.copy()
                    flat[:,1] = 0.
                    points[i,size,k+3,p] = flat
    return points


def score(keys,points):
    unique,arrays,lookup = {},[],{}
    for tag,xy in points.items():
        check(xy.ndim==2 and xy.shape[1]==2 and xy.dtype==np.float64 and np.isfinite(xy).all(),
              "point input")
        k = unique.setdefault((tag[:3],xy.tobytes()),len(arrays))
        if k==len(arrays):
            arrays.append(xy)
        lookup[tag] = k
    masks = t.c3.grids(d.GRID)
    check(masks.sum(1).tolist()==[240,1104,1200],"transform coverage")
    ends = np.asarray([(lookup[operand(i,s,u,p)],lookup[operand(jj,s,v,q)])
                       for i,jj,s,u,v,p,q in keys])
    # Direction zero transforms the right operand onto the left, exactly as in D5.
    directed = np.stack((ends[:,::-1],ends),axis=1).reshape(-1,2)
    pairs,back = np.unique(directed,axis=0,return_inverse=True)
    refs = np.stack([a.old.point_vectors(x,[a.ID],dtype=np.float64)[0] for x in arrays])
    values = np.empty((len(pairs),3))
    winners = np.empty((len(pairs),3),np.int16)
    for h,xy in enumerate(arrays):
        ids = np.flatnonzero(pairs[:,0]==h)
        check(ids.size,"unused input")
        tiles = a.old.point_vectors(xy,a.old.FINE,dtype=np.float64)
        sims = refs[pairs[ids,1]]@tiles.T
        for level,mask in enumerate(masks):
            tr = np.flatnonzero(mask)[sims[:,mask].argmax(1)]
            winners[ids,level] = tr
            values[ids,level] = sims[np.arange(len(ids)),tr]
    work = dict(inputs=len(points),unique_inputs=len(arrays),directed_requests=len(directed),
                directed_reused=len(directed)-len(pairs),directed_evaluations=len(pairs)*1200)
    return (values[back].reshape(-1,2,3),winners[back].reshape(-1,2,3),work)


def parity(rows,old,keys,values):
    by_id = {tuple(row):i for i,row in enumerate(rows)}
    actual = []
    for r,(i,jj,s,u,v,p,q) in enumerate(keys):
        if u==v:
            name = f"{s}/{KINDS[u]}" if u else "axis"
            actual.append((r,by_id[i,jj,name,p,q]))
    index = np.asarray(actual)
    check(len(index)==19605 and len(set(index[:,1]))==19605,"binding rows")
    error = j.jr.parity(values[index[:,0],:,-1].max(1),old[index[:,1]])
    check(error<=1e-12,"binding score mismatch")
    return index,error


def run(out):
    import collision_evidence as evidence
    start = perf_counter()
    rows,old = archive()
    keys = list(domain())
    check(len(keys)==len(set(keys))==46533,"D6 domain")
    points = inputs()
    ready = perf_counter()
    values,winners,work = score(keys,points)
    scored = perf_counter()
    actual,error = parity(rows,old,keys,values)
    np.savez_compressed(out/"scores.npz",keys=np.asarray(keys,dtype=np.int16),values=values,
                        transform=winners,binding=actual)
    save(out/"index.json",dict(roles=KINDS,grids=GRIDS,phases=t.PHASES,transforms=d.GRID,
         grid_membership=t.c3.grids(d.GRID),directions=["right_to_left","left_to_right"],
         columns=["left","right","size","left_role","right_role","left_phase","right_phase"]))
    support = evidence.losses(out,PRIOR)
    traced = perf_counter()
    results = evidence.explain(keys,values,winners,points,out,PRIOR)
    save(out/"diagnosis.json",dict(request=os.environ["GITHUB_SHA"],
         source=read(Path(__file__).with_name("response-audit-request.json"))["source_commit"],
         d5_binding_error=error,results=results,losses=support,work=work,
         input_seconds=ready-start,scoring_seconds=scored-ready,trace_and_write_seconds=traced-scored,
         seconds=perf_counter()-start,peak_KiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss))


if __name__=="__main__":
    try:
        check(__debug__ and len(sys.argv)==2,"D6 arguments")
        run(Path(sys.argv[1]))
    except Exception as exc:
        tb = exc.__traceback__
        while tb.tb_next:
            tb = tb.tb_next
        print(f"D6 {type(exc).__name__} in {tb.tb_frame.f_code.co_name} line {tb.tb_lineno}, "
              f"{' '.join(str(exc).splitlines())[:180]}",file=sys.stderr)
        sys.exit(51)
