"""Simultaneous all-identity rewrite selection. No coordinate sweeps.
Local alternatives must be freshly constructed from the same incumbent;
this is a mixed-integer subproblem, not a static glyph bank or global solver.
"""
import numpy as np
from scipy.optimize import milp,Bounds,LinearConstraint
from scipy.sparse import coo_matrix

def solve(cost,owner,incumbent,time_limit=15.,pair_cap=None):
    cost=np.asarray(cost,float);owner=np.asarray(owner,int);inc=np.asarray(incumbent,int)
    m=len(owner);n=len(inc);assert cost.shape==(m,m) and np.isfinite(cost).all() and np.all(cost>=0) and np.allclose(cost,cost.T)
    assert np.array_equal(owner[inc],np.arange(n));assert np.array_equal(np.unique(owner),np.arange(n))
    if pair_cap is None:pair_cap=float(cost[np.ix_(inc,inc)][np.triu_indices(n,1)].max())
    pairs=[(a,b) for a in range(m) for b in range(a) if owner[a]!=owner[b] and cost[a,b]<=pair_cap+1e-10]
    t=m+len(pairs);size=t+1;rows=[];cols=[];data=[];lo=[];hi=[]
    def constraint(items,l=-np.inf,h=np.inf):
        k=len(lo);lo.append(l);hi.append(h)
        for j,v in items:rows.append(k);cols.append(j);data.append(v)
    for i in range(n):constraint([(a,1) for a in np.flatnonzero(owner==i)],1,1)
    for a in range(m):
        for b in range(a):
            if owner[a]!=owner[b] and cost[a,b]>pair_cap+1e-10:constraint([(a,1),(b,1)],h=1)
    loads=[[] for _ in range(n)]
    for j,(a,b) in enumerate(pairs,m):
        # y >= x_a+x_b-1. Upper links ensure exact pair activity.
        constraint([(a,1),(b,1),(j,-1)],h=1);constraint([(j,1),(a,-1)],h=0);constraint([(j,1),(b,-1)],h=0)
        loads[owner[a]].append((j,cost[a,b]));loads[owner[b]].append((j,cost[a,b]))
    for row in loads:constraint(row+[(t,-1)],h=0)
    A=coo_matrix((data,(rows,cols)),shape=(len(lo),size)).tocsc();bounds=Bounds(np.zeros(size),np.r_[np.ones(t),np.inf]);integrality=np.r_[np.ones(m),np.zeros(size-m)];obj=np.zeros(size);obj[t]=1
    result=milp(obj,integrality=integrality,bounds=bounds,constraints=LinearConstraint(A,lo,hi),options={'time_limit':time_limit})
    def score(p):
        v=cost[np.ix_(p,p)].copy();np.fill_diagonal(v,0);return (float(v.max()),float(v.sum(1).max()),float(v.sum()))
    if result.x is None:return inc,{'status':int(result.status),'message':result.message,'accepted':False,'before':score(inc),'after':score(inc)}
    selected=np.array([np.flatnonzero(owner==i)[np.argmax(result.x[:m][owner==i])] for i in range(n)])
    before=score(inc);after=score(selected)
    # Transactional recheck, no acceptance based on fractional MILP solution.
    accept=after[0]<=pair_cap+1e-8 and after[0]<=before[0]+1e-8 and (after[1]<before[1]-1e-8 or (abs(after[1]-before[1])<=1e-8 and after[2]<before[2]-1e-8))
    return selected if accept else inc,{'status':int(result.status),'message':result.message,'accepted':bool(accept),'before':before,'after':after,'changed':int((selected!=inc).sum())}

if __name__=='__main__':
    # Every single-coordinate rewrite worsens the pair, whereas the joint
    # rewrite resolves all 630 conflicts. No glyphs or shape seeds used.
    n=36;owner=np.repeat(np.arange(n),2);inc=np.arange(0,2*n,2);cost=np.zeros((2*n,2*n))
    for i in range(n):
        for j in range(i):
            cost[2*i:2*i+2,2*j:2*j+2]=[[.6,.9],[.9,.1]];cost[2*j:2*j+2,2*i:2*i+2]=[[.6,.9],[.9,.1]]
    p,report=solve(cost,owner,inc);print(report);assert report['accepted'] and np.all(p==inc+1) and report['changed']==36
