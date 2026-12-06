"""Baseline-relative exact pair expansion for a simultaneous rewrite MILP.
For 2 choices per identity, one binary variable per identity and one
McCormick product per identity pair, not four pair-indicator variables.
"""
import numpy as np
from scipy.optimize import milp,Bounds,LinearConstraint
from scipy.sparse import coo_matrix

def solve(risk,opt,ctx,owner,base,initial=False,seconds=5.,exact_floors=None,blank=None,blank_floors=None,exclude=(),gap=.015,guard=None,worst_weight=8.):
    risk=np.asarray(risk,float);opt=np.asarray(opt,float);ctx=np.asarray(ctx,float);owner=np.asarray(owner,int);base=np.asarray(base,int);n=len(base);I,J=np.triu_indices(n,1)
    groups=[np.flatnonzero(owner==i) for i in range(n)];alts=[[int(a) for a in g if a!=base[i]] for i,g in enumerate(groups)];alt=[a for g in alts for a in g];var={a:k for k,a in enumerate(alt)};m=len(alt);products={};k=m
    for i,j in zip(I,J):
        for a in alts[i]:
            for b in alts[j]:products[a,b]=k;k+=1
    t=k;u=k+1;vmax=k+2;size=k+3;rows=[];cols=[];data=[];lo=[];hi=[]
    def add(v,l=-np.inf,h=np.inf):
        row=len(lo);lo.append(l);hi.append(h)
        for j,x in v.items():
            if abs(x)>1e-14:rows.append(row);cols.append(j);data.append(x)
    def merge(*vs):
        out={}
        for v in vs:
            for j,x in v.items():out[j]=out.get(j,0)+x
        return out
    def scale(v,s):return {j:x*s for j,x in v.items()}
    def indicator(a):
        return (0,{var[a]:1.}) if a in var else (1,{var[b]:-1. for b in alts[owner[a]]})
    for g in alts:add({var[a]:1 for a in g},h=1)
    for (a,b),z in products.items():
        x,y=var[a],var[b];add({x:1,y:1,z:-1},h=1);add({z:1,x:-1},h=0);add({z:1,y:-1},h=0)
    def expand(matrix,i,j):
        x,y=base[i],base[j];c=matrix[x,y];v={}
        for a in alts[i]:v[var[a]]=matrix[a,y]-c
        for b in alts[j]:v[var[b]]=matrix[x,b]-c
        for a in alts[i]:
            for b in alts[j]:v[products[a,b]]=matrix[a,b]-matrix[a,y]-matrix[x,b]+c
        return c,v
    def score(p):
        a=risk[np.ix_(p,p)].copy();np.fill_diagonal(a,0);b=opt[:,p[I],p[J]];return {'worst_risk':float(a.max()),'max_load':float(a.sum(1).max()),'mean_risk':float(a[I,J].mean()),'optical_min':b.min(1).tolist(),'context':float(ctx[p[I],p[J]].sum())}
    old=score(base);cap=old['worst_risk']+1e-9;guard_cap=np.inf if guard is None else float(guard[np.ix_(base,base)].max())+1e-9;floors=np.minimum([.020,.035],old['optical_min'] if exact_floors is None else exact_floors)
    if blank is not None and blank_floors is not None and not initial:
        for a in range(len(owner)):
            if np.any(blank[:,a]<blank_floors-1e-7):c,v=indicator(a);add(v,h=-c)
    for p in exclude:
        c=0;v={}
        for a in p:
            d,w=indicator(int(a));c+=d;v=merge(v,w)
        add(v,h=len(p)-1-c)
    loads=[{} for _ in range(n)];lc=np.zeros(n);total={};tc=0.;obj=np.zeros(size);obj[t]=1;obj[u]=8;obj[vmax]=worst_weight
    for i,j in zip(I,J):
        c,v=expand(risk,i,j);lc[i]+=c;lc[j]+=c;loads[i]=merge(loads[i],v);loads[j]=merge(loads[j],v);total=merge(total,v);tc+=c
        cc,cv=expand(ctx,i,j)
        for k,x in merge(scale(v,.20/n),scale(cv,2)).items():obj[k]+=x
        for a in groups[i]:
            for b in groups[j]:
                ca,va=indicator(int(a));cb,vb=indicator(int(b));v=merge(va,vb);c=ca+cb
                if not initial and (risk[a,b]>cap or (guard is not None and guard[a,b]>guard_cap) or np.any(opt[:,a,b]<floors-1e-7)):add(v,h=1-c);continue
                add(merge(scale(v,risk[a,b]),{vmax:-1}),h=risk[a,b]*(1-c))
                short=float(np.maximum(0,1-opt[:,a,b]/[.020,.035]).max())
                if short>0:add(merge(scale(v,short),{u:-1}),h=short*(1-c))
    for c,v in zip(lc,loads):add(merge(v,{t:-1}),h=-c)
    if not initial:add({t:1},h=old['max_load']+1e-8);add(total,h=old['mean_risk']*len(I)-tc+1e-8)
    A=coo_matrix((data,(rows,cols)),shape=(len(lo),size)).tocsc();result=milp(obj,integrality=np.r_[np.ones(m),np.zeros(size-m)],bounds=Bounds(np.zeros(size),np.r_[np.ones(t),np.inf,np.inf,np.inf]),constraints=LinearConstraint(A,lo,hi),options={'time_limit':seconds,'mip_rel_gap':gap})
    if result.x is None:return base,{'status':int(result.status),'message':result.message,'accepted':False,'before':old,'after':old,'changed':0}
    p=base.copy()
    for i,g in enumerate(alts):
        if g:
            k=max(g,key=lambda a:result.x[var[a]])
            if result.x[var[k]]>.5:p[i]=k
    new=score(p)
    def merit(v):return worst_weight*v['worst_risk']+v['max_load']+.20*(n-1)/2*v['mean_risk']+2*v['context']+8*np.maximum(0,1-np.array(v['optical_min'])/[.020,.035]).max()
    feasible=initial or (new['worst_risk']<=cap+1e-8 and (guard is None or guard[np.ix_(p,p)].max()<=guard_cap+1e-8) and new['max_load']<=old['max_load']+1e-8 and new['mean_risk']<=old['mean_risk']+1e-8 and np.all(np.array(new['optical_min'])>=floors-1e-7) and (blank is None or blank_floors is None or np.all(blank[:,p]>=np.asarray(blank_floors)[:,None]-1e-7)))
    accept=feasible and (initial or merit(new)<merit(old)-1e-7)
    return p if accept else base,{'status':int(result.status),'message':result.message,'mip_gap':getattr(result,'mip_gap',None),'accepted':bool(accept),'before':old,'after':new if accept else old,'changed':int((p!=base).sum()) if accept else 0,'binary_variables':m,'pair_products':len(products)}

if __name__=='__main__':
    import itertools
    n=36;owner=np.repeat(np.arange(n),2);base=np.arange(0,2*n,2);d=np.zeros((2*n,2*n))
    for i in range(n):
        for j in range(i):d[2*i:2*i+2,2*j:2*j+2]=[[.6,.9],[.9,.1]];d[2*j:2*j+2,2*i:2*i+2]=[[.6,.9],[.9,.1]]
    p,r=solve(d,np.ones((2,2*n,2*n)),np.zeros_like(d),owner,base);print(r);assert r['accepted'] and np.all(p==base+1)
    rng=np.random.default_rng(9704)
    for _ in range(10):
        n=5;owner=np.repeat(np.arange(n),3);base=np.arange(0,3*n,3);d=rng.random((3*n,3*n));d=(d+d.T)/2;ctx=rng.random(d.shape)*.01;ctx=(ctx+ctx.T)/2;np.fill_diagonal(d,0);np.fill_diagonal(ctx,0);opt=np.ones((2,3*n,3*n));I,J=np.triu_indices(n,1)
        def merit(p):
            z=d[np.ix_(p,p)];return 8*z.max()+z.sum(1).max()+.20/n*z[I,J].sum()+2*ctx[p[I],p[J]].sum()
        p,r=solve(d,opt,ctx,owner,base,initial=True,seconds=10,gap=0.);exact=min(merit(np.array(x)) for x in itertools.product(*[range(i*3,i*3+3) for i in range(n)]));assert abs(merit(p)-exact)<1e-7,(merit(p),exact)
    print('10 exhaustive 3^5 subproblems matched')
