"""Analytic joint-construction fixture, not an orthography synthesizer.

LP proposals use conservative disjointness cuts for violated native margin
constraints. Independent oracle checks every constraint, including inactive
rivals; it alone determines whether the toy result is feasible.
"""
from dataclasses import dataclass
from itertools import permutations
import json
import numpy as np
from scipy.optimize import linprog
import shapely as S


@dataclass(frozen=True)
class Spec:
    n:int=4
    cell:float=5.
    minimum:float=1.
    removal:float=.2
    margin:float=.5


def shape(x,w):
    return S.box(x-w/2,0.,x+w/2,1.) if w>0 else S.Polygon()


def expected(spec):
    return {*(f'area:{i}' for i in range(spec.n)),*(f'cell:{i}' for i in range(spec.n)),*(f'margin:{i}:{j}' for i,j in permutations(range(spec.n),2))}


def oracle(params,spec):
    """Independent exact native-area oracle; no proposal cut or LP row reuse."""
    params=np.asarray(params,float)
    if params.shape!=(spec.n,2) or not np.isfinite(params).all() or np.any(params[:,1]<0):raise ValueError('invalid native program')
    p=[shape(x,w) for x,w in params];cell=S.box(0,0,spec.cell,1);result={}
    for i,a in enumerate(p):
        result[f'area:{i}']=spec.minimum-a.area;result[f'cell:{i}']=a.difference(cell).area
        if not a.is_empty:
            # Native export is a closed polygon; verify read-back geometry.
            encoded=json.dumps(list(a.exterior.coords));rebuilt=S.Polygon(json.loads(encoded));assert rebuilt.symmetric_difference(a).area==0.
        for j,b in enumerate(p):
            if i==j:continue
            key=f'margin:{i}:{j}'
            if min(a.area,b.area)<=0:result[key]=None;continue
            inter=a.intersection(b).area;outside=a.area-inter;ia=1/np.sqrt(a.area);ib=1/np.sqrt(b.area)
            c=[(ia,outside),(ia-ib,inter)];remaining=spec.removal*a.area;margin=ia*a.area-ib*inter
            for value,area in sorted(c,reverse=True):
                if value<=0:break
                d=min(remaining,area);margin-=d*value;remaining-=d
            result[key]=spec.margin-margin
    assert set(result)==expected(spec)
    return result


def feasible(residuals,spec,tol=1e-9):
    return set(residuals)==expected(spec) and all(v is not None and np.isfinite(v) and v<=tol for v in residuals.values())


class Exchange:
    def __init__(self,spec=Spec(),seed=110111):
        if spec.n<2 or spec.cell<=0 or spec.minimum<=0 or not 0<=spec.removal<1 or spec.margin<=0:raise ValueError('bad toy spec')
        self.spec=spec;self.rng=np.random.default_rng(seed);self.seed=seed
        # All programs begin empty. Random latent centers are not ink.
        self.initial=self.rng.uniform(.45*spec.cell,.55*spec.cell,spec.n)
        self.parameters=np.column_stack((self.initial,np.zeros(spec.n)))
        self.order=np.argsort(self.initial,kind='stable').tolist();self.active=set();self.trace=[];self.status='working'
        self.residuals=oracle(self.parameters,spec)

    def propose(self):
        s=self.spec;n=s.n;A=[];b=[]
        # Variables: all n centers, all n widths, n absolute movements.
        for i in range(n):
            a=np.zeros(3*n);a[i]=-1;a[n+i]=.5;A.append(a);b.append(0.)
            a=np.zeros(3*n);a[i]=1;a[n+i]=.5;A.append(a);b.append(s.cell)
            a=np.zeros(3*n);a[i]=1;a[2*n+i]=-1;A.append(a);b.append(self.initial[i])
            a=np.zeros(3*n);a[i]=-1;a[2*n+i]=-1;A.append(a);b.append(-self.initial[i])
        rank={i:k for k,i in enumerate(self.order)}
        for u,v in sorted(self.active):
            i,j=sorted((u,v),key=rank.get);a=np.zeros(3*n);a[i]=1;a[j]=-1;a[n+i]=.5;a[n+j]=.5;A.append(a);b.append(0.)
        # No aggregate objective is used to certify independent residuals.
        result=linprog(np.r_[np.zeros(n),np.ones(n),np.ones(n)],A_ub=A,b_ub=b,bounds=[(0.,s.cell)]*n+[(s.minimum,None)]*n+[(0.,None)]*n,method='highs')
        if not result.success:return None,int(result.status)
        return np.column_stack((result.x[:n],result.x[n:2*n])),int(result.status)

    def step(self):
        if self.status!='working':return self.status
        p,lp=self.propose()
        if p is None:
            self.status='certified_impossible_area' if self.spec.minimum>self.spec.cell else 'proposal_infeasible';self.trace.append({'status':self.status,'lp':lp,'active':sorted(self.active)});return self.status
        self.parameters=p;self.residuals=oracle(p,self.spec)
        if feasible(self.residuals,self.spec):self.status='toy_feasible'
        bad=[k for k,v in self.residuals.items() if v is None or v>1e-9];cuts=set()
        for k in bad:
            if k.startswith('margin:'):_,i,j=k.split(':');cuts.add(tuple(sorted((int(i),int(j)))))
        new=cuts-self.active
        self.trace.append({'parameters':p.tolist(),'residuals':self.residuals.copy(),'violations':bad,'active':sorted(self.active),'new':sorted(new),'status':self.status})
        if self.status=='working' and not new:self.status='unresolved'
        self.active.update(new);return self.status

    def run(self):
        for _ in range(self.spec.n*(self.spec.n-1)//2+2):
            if self.step()!='working':return self.status
        self.status='unresolved';return self.status

    def checkpoint(self):
        return json.dumps({'spec':vars(self.spec),'seed':self.seed,'initial':self.initial.tolist(),'parameters':self.parameters.tolist(),'order':self.order,'rng':self.rng.bit_generator.state,'active':sorted(self.active),'trace':self.trace,'status':self.status,'residuals':self.residuals},sort_keys=True,allow_nan=False)

    @classmethod
    def restore(cls,serialized):
        d=json.loads(serialized);x=cls(Spec(**d['spec']),d['seed']);x.initial=np.array(d['initial']);x.parameters=np.array(d['parameters']);x.order=d['order'];x.rng.bit_generator.state=d['rng'];x.active={tuple(p) for p in d['active']};x.trace=d['trace'];x.status=d['status'];x.residuals=d['residuals']
        if oracle(x.parameters,x.spec)!=x.residuals:raise ValueError('checkpoint residual mismatch')
        if x.status=='toy_feasible' and not feasible(x.residuals,x.spec):raise ValueError('invalid feasible checkpoint')
        return x
