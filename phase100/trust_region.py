"""Joint native-constraint trust-region step in a shared parameter space.
The black-box assessor can include non-differentiable motif matching and exact
finite contextual tests. The LP is only a local linear model; acceptance
always re-evaluates every constraint on the hardened native geometry.
"""
import copy
import numpy as np
import torch as T
from scipy.optimize import linprog
from gate import compare,assess_model

def step(x,evaluate,directions,radius=.1,epsilon=.01,tries=4):
    x=np.asarray(x,float);directions=np.asarray(directions,float)
    if directions.ndim!=2 or directions.shape[1]!=len(x):raise ValueError('direction dimensions')
    if not np.isfinite(directions).all():raise ValueError('invalid direction')
    base=evaluate(x);keys=tuple(base);a=np.array([base[k] for k in keys]);columns=[];basis=[]
    for d in directions:
        norm=np.linalg.norm(d)
        if norm<1e-12:continue
        d=d/norm
        try:
            l=evaluate(x-epsilon*d);r=evaluate(x+epsilon*d)
        except ValueError:continue
        if l.keys()!=base.keys() or r.keys()!=base.keys():raise ValueError('unstable constraint set')
        c=np.array([r[k]-l[k] for k in keys])/(2*epsilon)
        if not np.isfinite(c).all():continue
        columns.append(c);basis.append(d)
    if not columns:return x,{'accepted':False,'reason':'no valid local directions'}
    J=np.stack(columns,1);B=np.stack(basis);positive=a>1e-8;limit=np.maximum(a,0)-a
    # No existing violation may worsen and no feasible constraint may become
    # violated in the local model. Objective reduces positive violations only.
    if not positive.any():return x,{'accepted':False,'reason':'feasible; no density objective enabled'}
    cost=J[positive].sum(0);history=[]
    for _ in range(tries):
        q=linprog(cost,A_ub=J,b_ub=limit,bounds=[(-radius,radius)]*len(B),method='highs')
        if not q.success or np.linalg.norm(q.x)<1e-12:radius*=.5;continue
        candidate=x+q.x@B
        try:after=evaluate(candidate);decision=compare(base,after)
        except ValueError as e:decision={'accepted':False,'reason':str(e)}
        history.append({'radius':radius,'linear_predicted_change':float(cost@q.x),'decision':decision})
        if decision['accepted']:return candidate,{'accepted':True,'directions':len(B),'history':history}
        radius*=.5
    return x,{'accepted':False,'directions':len(B),'history':history}

def native_step(model,policy,seed=100,ndirections=4,radius=.1,epsilon=.02):
    """Experimental continuous stage, after a joint graph has hardened.
    No per-glyph choice or freeze. All native coordinates, widths and cubic
    controls are one parameter vector. Does not generate a fresh alphabet.
    """
    work=copy.deepcopy(model);names=('xy','width','bend','angle');pars=[getattr(work,n) for n in names]
    initial=T.cat([p.detach().flatten() for p in pars]).numpy().copy();rng=np.random.default_rng(seed)
    def assign(x):
        off=0
        with T.no_grad():
            for p in pars:
                n=p.numel();p.copy_(T.as_tensor(x[off:off+n],dtype=p.dtype).reshape(p.shape));off+=n
    def eval(x):
        assign(x);return assess_model(work,policy)['residuals']
    directions=rng.normal(size=(ndirections,len(initial)))
    chosen,result=step(initial,eval,directions,radius,epsilon);assign(chosen)
    return work if result['accepted'] else model,result

if __name__=='__main__':
    # All 36 variables must move in the same direction. Any isolated move
    # violates a two-sided coupling constraint. This is a solver regression,
    # not a visual or 36-glyph generation experiment.
    n=36
    def evaluate(x):
        d={f'progress/{i}':1-v for i,v in enumerate(x)}
        for i in range(n-1):d[f'couple+/{i}']=x[i]-x[i+1];d[f'couple-/{i}']=x[i+1]-x[i]
        return d
    x=np.zeros(n);y,r=step(x,evaluate,np.eye(n),radius=.2,epsilon=.01)
    assert r['accepted'] and np.allclose(y,.2);print('36-way LP trust-region regression passed')
