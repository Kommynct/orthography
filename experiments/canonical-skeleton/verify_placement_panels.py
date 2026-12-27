"""Independent dense control using only loss tuples and row IDs from saved restarts."""
from itertools import combinations

import numpy as np


def tally(misses,failed,rows,n):
    veto = np.zeros((4,n),bool)
    for i,p,size,kind in misses:
        veto[i,p] = True
    pairs = list(combinations(range(4),2))
    raw = {edge:np.zeros((n,n),np.int32) for edge in pairs}
    early = {edge:np.zeros((n,n),np.int32) for edge in pairs}
    axis = False
    for code in failed:
        i,j,view,x,y = rows[code]
        if view=="axis":
            axis = True
        else:
            raw[i,j][x,y] = 1
            if view in ("14/raw","14/minimized"):
                early[i,j][x,y] = 1
    def lift(value,*axes):
        return value.reshape([n-2 if k in axes else 1 for k in range(4)])
    def hit(vectors,mats):
        # Enumerate every quadruple. Never prune a domain or share a solver.
        bad = np.zeros((n-2,)*4,bool)
        for i,x in enumerate(vectors):
            bad |= lift(x,i)
        for (i,j),mat in mats.items():
            bad |= lift(mat,i,j)
        return int(np.count_nonzero(bad))
    answers = []
    for b in range(1,n):
        fixed = np.zeros(n,np.int32)
        fixed[0] = fixed[b] = 1
        physical = bool((veto @ fixed).any())
        pair = any(int(fixed @ mat @ fixed)>0 for mat in raw.values())
        row = dict(local=physical,visible=pair,axis=axis)
        answers.append(row)
        if physical or pair or axis:
            continue
        extra = np.eye(n,dtype=np.int32)[fixed==0]
        all_three = extra+fixed
        loss = (veto @ all_three.T)>0
        single = loss.copy()
        complete,partial,fresh = {},{},{}
        isolated = []
        for edge in pairs:
            mat = raw[edge]
            i,j = edge
            complete[edge] = (all_three @ mat @ all_three.T)>0
            partial[edge] = (all_three @ early[edge] @ all_three.T)>0
            fresh[edge] = (extra @ mat @ extra.T)>0
            isolated.append(int((complete[edge]|loss[i,:,None]|loss[j,None,:]).sum()))
            single[i] |= (all_three @ mat @ fixed)>0
            single[j] |= (fixed @ mat @ all_three.T)>0
        diagonal = loss.any(axis=0)
        for i in range(len(diagonal)):
            diagonal[i] |= any(mat[i,i] for mat in complete.values())
        row["hits"] = dict(physical=hit(loss,{}),old=hit(single,{}),new=hit(loss,fresh),
            small=hit(loss,partial),full=hit(loss,complete),shared=int(diagonal.sum()),
            member=single.sum(axis=1).tolist(),edge=isolated)
    return answers


def verify(rows,summary,reference,n):
    if rows!=reference:
        raise ValueError("extension control disagrees")
    valid = [r["hits"] for r in reference if "hits" in r]
    if len(valid)!=summary["bases"]:
        raise ValueError("base count")
    for field in ("local","axis","visible"):
        if summary["excluded"][field]!=sum(1 for r in reference if r[field]):
            raise ValueError("exclusions")
    den = {"physical":(n-2)**4,"new":(n-2)**4,"old":(n-2)**4,
           "small":(n-2)**4,"full":(n-2)**4,"shared":n-2,
           "member":4*(n-2),"edge":6*(n-2)**2,
           "member_oracle":n-2,"edge_oracle":(n-2)**2}
    totals = summary["vetoes_and_denominators"]
    if set(totals)!=set(den):
        raise ValueError("policies")
    for key,scale in den.items():
        count = 0
        for sample in valid:
            if key.endswith("_oracle"):
                count += max(sample[key[:-7]])
            elif key in ("member","edge"):
                count += sum(sample[key])
            else:
                count += sample[key]
        if totals[key]!=[count,len(valid)*scale]:
            raise ValueError("unverified policy totals")
