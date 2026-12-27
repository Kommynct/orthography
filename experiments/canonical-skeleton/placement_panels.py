"""Exact finite veto coverage on already observed positions. No geometry or scoring."""
from itertools import combinations, product
from math import prod

import numpy as np

MEMBERS = tuple(range(4))
EDGES = tuple(combinations(MEMBERS,2))
VIEWS = tuple(f"{s}/{kind}" for s in (14,18,24) for kind in ("raw","minimized"))
POLICIES = ("physical","old","new","small","full")
COST = {"physical":[4,0],"old":[4,144],"new":[4,36],"small":[4,60],
        "full":[4,180],"shared":[4,180],"member":[1,36],"edge":[2,30]}


def require(ok,what):
    if not ok:
        raise ValueError(what)


def compatible(domains,relations,*,limit=32768):
    """Count assignments on *complete* Boolean relations. An absent comparison is an error.

    Matrix row and column order must match the supplied domain vectors. Propagate
    to all remaining domains, choosing a shortest domain on each branch.
    """
    keys = tuple(domains)
    require(keys and set(relations)==set(combinations(keys,2)),"incomplete relations")
    def mask(a):
        return sum(1<<int(i) for i in np.flatnonzero(a))
    available = {}
    for key,row in domains.items():
        require(row.ndim==1 and row.dtype==np.bool_ and not np.ma.isMaskedArray(row),
                "incomplete domain")
        available[key] = mask(row)
    allowed = {}
    for (i,j),a in relations.items():
        require(a.dtype==np.bool_ and not np.ma.isMaskedArray(a) and
                a.shape==(len(domains[i]),len(domains[j])),"incomplete edge")
        allowed[i,j] = tuple(map(mask,a))
        allowed[j,i] = tuple(map(mask,a.T))
    visits = 0
    def count(left):
        nonlocal visits
        visits += 1
        if visits>limit:
            raise RuntimeError("compatibility bound exceeded")
        key = min(left,key=lambda i:left[i].bit_count())
        bits = left[key]
        if len(left)==1:
            return bits.bit_count()
        total = 0
        while bits:
            low = bits & -bits
            bits ^= low
            row = low.bit_length()-1
            total += count({j:v & allowed[key,j][row] for j,v in left.items() if j!=key})
        return total
    return count(available),visits


def detail(missing,axis,cube):
    """A Boolean True is a veto. Preserve channels before collapsing placements."""
    n = missing.shape[1]
    require(missing.shape==(4,n,3,2) and axis.shape==(6,) and cube.shape==(6,6,n,n)
            and all(a.dtype==np.bool_ for a in (missing,axis,cube)),"panel layout")
    corners = {"nominal":cube[:,:,0,0],"left":cube[:,:,1:,0],
               "right":cube[:,:,0,1:],"both":cube[:,:,1:,1:]}
    return dict(axis=int(axis.sum()),visible=int(cube.sum()),
        channels=cube.sum(axis=(0,2,3)).tolist(),corners={k:int(x.sum()) for k,x in corners.items()},
        edges=cube.sum(axis=(1,2,3)).tolist(),failed_edges=int((axis|cube.any((1,2,3))).sum()))


def contrast(lost,pairs,small,base):
    """One extension of each member, conditioned on a clear two-position base."""
    n = lost.shape[1]
    anchors = [0,base]
    pool = np.array([k for k in range(1,n) if k!=base])
    side = len(pool)
    local = ~lost[:,pool]
    full = local.copy()
    tiny = local.copy()
    links,subset,alone = {},{},[]
    for k,(i,j) in enumerate(EDGES):
        ok = ~pairs[k]
        a = ok[np.ix_(pool,anchors)].all(axis=1)
        b = ok[np.ix_(anchors,pool)].all(axis=0)
        links[i,j] = ok[np.ix_(pool,pool)]
        full[i] &= a
        full[j] &= b
        # This edge in isolation. Never include unpurchased incident edges.
        one = links[i,j] & (local[i]&a)[:,None] & (local[j]&b)[None,:]
        alone.append(side**2-int(one.sum()))
        ok = ~small[k]
        tiny[i] &= ok[np.ix_(pool,anchors)].all(axis=1)
        tiny[j] &= ok[np.ix_(anchors,pool)].all(axis=0)
        subset[i,j] = ok[np.ix_(pool,pool)]
    total = side**4
    answer = dict(member=(side-full.sum(axis=1)).tolist(),edge=alone,
        physical=total-prod(int(r.sum()) for r in local),
        old=total-prod(int(r.sum()) for r in full))
    shared = full.all(axis=0)
    for mat in links.values():
        shared &= mat.diagonal()
    answer["shared"] = side-int(shared.sum())
    visits = {}
    for name,unary,binary in (("new",local,links),("small",tiny,subset),("full",full,links)):
        passing,visits[name] = compatible(dict(enumerate(unary)),binary)
        answer[name] = total-passing
    require(all(answer["physical"]<=answer[k]<=answer["full"]<=total for k in POLICIES),
            "nonmonotone extension")
    return answer,visits


def measure(missing,axis,cube):
    detail(missing,axis,cube)
    n = missing.shape[1]
    require(3<=n<=33,"position count")
    local = missing.any((2,3))
    joint = cube.any(1)
    small = cube[:,:2].any(1)
    rows,visits = [],[]
    for b in range(1,n):
        lost = bool(local[:,[0,b]].any())
        hit = bool(any(joint[:,x,y].any() for x,y in product((0,b),repeat=2)))
        result = dict(local=lost,axis=bool(axis.any()),visible=hit)
        if not any(result.values()):
            result["hits"],work = contrast(local,joint,small,b)
            visits.append(work)
        rows.append(result)
    return rows,visits


def totals(rows):
    good = [r["hits"] for r in rows if "hits" in r]
    m = len(rows)-1
    n = len(good)
    counts = {k:[sum(r[k] for r in good),n*m**4] for k in POLICIES}
    counts["shared"] = [sum(r["shared"] for r in good),n*m]
    for k,width,scale in (("member",4,m),("edge",6,m*m)):
        counts[k] = [sum(sum(r[k]) for r in good),n*scale*width]
        counts[k+"_oracle"] = [sum(max(r[k]) for r in good),n*scale]
    return dict(bases=n,excluded={k:sum(r[k] for r in rows) for k in ("local","axis","visible")},
                vetoes_and_denominators=counts)
