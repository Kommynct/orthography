"""Public inputs rebuilt only from first-group observations, never a design tape."""
from itertools import combinations

import numpy as np

from feasibility_observations import a, d, q, t
from response_audit import read


def project(records,images,scores,order):
    """order[anonymous] is the input identity. Rebuild all identifiers after permutation."""
    assert sorted(order)==list(range(len(records))) and len(order)==4
    assert scores.shape==(6,6535) and scores.dtype==np.float64 and np.isfinite(scores).all()
    members = []
    for i in order:
        # Round-trip through the physical state to exclude record metadata.
        state = t.f.restore(records[i]["state"])
        members.append(dict(state=q.serial(state)))
    pairs = list(combinations(range(len(order)),2))
    result = []
    for u,v in pairs:
        i,k = sorted((order[u],order[v]))
        rows = scores[pairs.index((i,k))]
        witnesses = {}
        peaks = []
        vis = rows[1:].reshape(3,2,33,33)
        for h in (u,v):
            original = order[h]
            state = t.f.restore(members[h]["state"])
            points = [a.axis_points(state.graph).tolist()]
            for size,channels in zip((14,18,24),vis,strict=True):
                for view,block in enumerate(channels):
                    p,r = np.unravel_index(block.argmax(),block.shape)
                    phase = p if original==i else r
                    mask = images[f"masks_{size}"][original,phase,view]
                    points.append(np.argwhere(mask)[:,::-1].astype(float).tolist())
                    if h==u:
                        peaks.append(float(block.max()))
            witnesses[str(h)] = points
        result.append(dict(pair=[u,v],failures=int((rows>.74).sum()),
                           peaks=[float(rows[0]),*peaks],witnesses=witnesses))
    assert np.array_equal(a.MATRICES,a.old.transform_matrices(d.GRID))
    return dict(members=members,pairs=result,maps=np.asarray(a.MATRICES).tolist(),
                peripheral=float(q.LIMITS["generated_peripheral"][0]))


def read_start(out,order,*,name="start",width=2,areas=False):
    records = read(out/(name+".json"))
    with np.load(out/(name+"-audit-pixels.npz"),allow_pickle=False) as saved:
        images = {k:saved[k] for k in ("masks_14","masks_18","masks_24")}
    with np.load(out/"full.npz",allow_pickle=False) as data:
        wanted = [[i,k,0,0] for i,k in combinations(range(4),2)]
        assert data["keys"][::width].tolist()==wanted
        start = data["values"][::width].copy()
    result = project(records,images,start,order)
    if areas:
        for m in result["members"]:
            m["area"] = float(t.f.restore(m["state"]).region(q.v.FINE_TOL).area)
    return result
