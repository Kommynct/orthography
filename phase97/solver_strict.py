"""Simultaneous multiple-choice constrained geometric rewrite subproblem.
All options are temporary local operations on the same partial alphabet.
No coordinate sweep, no static glyph pool, no identity can be frozen.
"""
import numpy as np
from scipy.optimize import milp,Bounds,LinearConstraint
from scipy.sparse import coo_matrix

def solve(risk,opt,context,owner,base,initial=False,seconds=7,exact_floors=None):
    risk=np.asarray(risk,float);opt=np.asarray(opt,float);owner=np.asarray(owner,int);base=np.asarray(base,int)
    n=len(base);m=len(owner);I,J=np.triu_indices(n,1);assert np.array_equal(owner[base],np.arange(n))
    def score(p):
        a=risk[np.ix_(p,p)].copy();np.fill_diagonal(a,0);b=opt[:,p[I],p[J]]
        return {'worst_risk':float(a.max()),'max_load':float(a.sum(1).max()),'mean_risk':float(a[I,J].mean()),'optical_min':b.min(1).tolist(),'context':float(context[p[I],p[J]].sum())}
    old=score(base);floors=np.minimum(np.array([.020,.035]),old['optical_min'] if exact_floors is None else exact_floors);cap=1.0 if initial else old['worst_risk']+1e-9
    allowed=[];forbid=[]
    for a in range(m):
        for b in range(a):
            if owner[a]==owner[b]:continue
            if not initial and (risk[a,b]>cap or np.any(opt[:,a,b]<floors-1e-7)):forbid.append((a,b))
            else:allowed.append((a,b))
    t=m+len(allowed);u=t+1;rows=[];cols=[];data=[];lo=[];hi=[]
    def add(v,l=-np.inf,h=np.inf):
        k=len(lo);lo.append(l);hi.append(h)
        for j,x in v:rows.append(k);cols.append(j);data.append(x)
    for i in range(n):add([(a,1) for a in np.flatnonzero(owner==i)],1,1)
    for a,b in forbid:add([(a,1),(b,1)],h=1)
    loads=[[] for _ in range(n)];obj=np.zeros(t+2);obj[t]=1;obj[u]=8;total=[]
    for j,(a,b) in enumerate(allowed,m):
        add([(a,1),(b,1),(j,-1)],h=1)
        # Objective coefficients and load coefficients nonnegative, so y is
        # pushed down to its exact active value. No fractional x allowed.
        loads[owner[a]].append((j,risk[a,b]));loads[owner[b]].append((j,risk[a,b]));obj[j]=.20*risk[a,b]/n+2*context[a,b]
        total.append((j,risk[a,b]));shortfall=float(np.maximum(0,1-opt[:,a,b]/[.020,.035]).max());add([(j,shortfall),(u,-1)],h=0)
    for row in loads:add(row+[(t,-1)],h=0)
    if not initial:
        add([(t,1)],h=old['max_load']+1e-8);add(total,h=old['mean_risk']*len(I)+1e-8)
    A=coo_matrix((data,(rows,cols)),shape=(len(lo),t+2)).tocsc()
    result=milp(obj,integrality=np.r_[np.ones(m),np.zeros(t+2-m)],bounds=Bounds(np.zeros(t+2),np.r_[np.ones(t),np.inf,np.inf]),constraints=LinearConstraint(A,lo,hi),options={'time_limit':seconds,'mip_rel_gap':.015})
    if result.x is None:return base,{'status':int(result.status),'message':result.message,'accepted':False,'before':old,'after':old,'changed':0}
    p=np.array([np.flatnonzero(owner==i)[np.argmax(result.x[:m][owner==i])] for i in range(n)]);new=score(p)
    def merit(v):return v['max_load']+.20*(n-1)/2*v['mean_risk']+2*v['context']+8*np.maximum(0,1-np.array(v['optical_min'])/[.020,.035]).max()
    improved=merit(new)<merit(old)-1e-7
    feasible=initial or (new['worst_risk']<=cap+1e-8 and new['max_load']<=old['max_load']+1e-8 and new['mean_risk']<=old['mean_risk']+1e-8 and np.all(np.array(new['optical_min'])>=floors-1e-7))
    accept=feasible and (initial or improved)
    return p if accept else base,{'status':int(result.status),'message':result.message,'mip_gap':getattr(result,'mip_gap',None),'accepted':bool(accept),'before':old,'after':new if accept else old,'changed':int((p!=base).sum()) if accept else 0}

if __name__=='__main__':
    n=36;owner=np.repeat(np.arange(n),2);base=np.arange(0,2*n,2);d=np.zeros((2*n,2*n))
    for i in range(n):
        for j in range(i):d[2*i:2*i+2,2*j:2*j+2]=[[.6,.9],[.9,.1]];d[2*j:2*j+2,2*i:2*i+2]=[[.6,.9],[.9,.1]]
    p,r=solve(d,np.ones((2,2*n,2*n)),np.zeros_like(d),owner,base);print(r);assert r['accepted'] and np.all(p==base+1)
