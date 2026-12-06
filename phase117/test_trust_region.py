import json
import platform
import numpy as np
import scipy
from trust_region import Snapshot,Linearization,step


def affine(A,c,B,b,*,reverse=False,primary_scale=1.):
    pi=[f'p{i:04}' for i in range(len(c))];gi=[f'g{i:04}' for i in range(len(b))]
    A,c=np.asarray(A)*primary_scale,np.asarray(c)*primary_scale
    B,b=np.asarray(B),np.asarray(b)
    def mapping(keys,values):
        z=list(zip(keys,values));return dict(z[::-1] if reverse else z)
    def ev(x):return Snapshot(mapping(pi,c+A@x),mapping(gi,b+B@x))
    def lin(x):return Linearization(ev(x),mapping(pi,A),mapping(gi,B))
    return ev,lin


def row(s):return {'x':s.x.tolist(),'radius':s.radius,'accepted':s.accepted,'reason':s.reason,**s.trace}


def test():
    out={'python':platform.python_version(),'numpy':np.__version__,'scipy':scipy.__version__}
    A=np.array([[-1.,0],[0,-1.],[1.,1.]])
    c=np.array([1.,1.,.9]);B=np.zeros((0,2));b=np.zeros(0)
    def tied(reverse=False,scale=1.):
        ev,lin=affine(A,c,B,b,reverse=reverse,primary_scale=scale)
        return step(np.zeros(2),.5,-np.ones(2),np.ones(2),np.ones(2),lin,ev,{})
    q=tied();assert q.accepted and np.allclose(q.x,[1/30,1/30],atol=1e-10) and len(q.trace['lp'])==2
    assert np.array_equal(q.x,tied(True).x) and np.allclose(q.x,tied(False,1000).x,atol=1e-10)
    out['tied_near_active']=row(q)
    out['single_row_step_worst']=float((c+A@np.array([.5,0])).max())
    # Full 630-pair oracle: intentionally non-perceptual algebra, no glyphs.
    rng=np.random.default_rng(117001);n=36
    pairs=[(i,j) for i in range(n) for j in range(i+1,n)]
    A=np.zeros((len(pairs),n))
    for k,(i,j) in enumerate(pairs):A[k,i]=A[k,j]=-1
    c=rng.uniform(.65,1.,len(pairs));B=np.vstack([np.ones(n),np.eye(n)]);b=np.zeros(n+1)
    ceilings={'g0000':3.,**{f'g{i+1:04}':.18 for i in range(n)}}
    ev,lin=affine(A,c,B,b)
    args=(np.zeros(n),.5,-np.ones(n),np.ones(n),np.ones(n),lin,ev,ceilings)
    a=step(*args);f=step(*args,full=True);again=step(*args)
    # Allow a numerical guard boundary discrepancy to be reported rather than
    # modifying the exact guard. Test full linear optimum separately.
    assert np.array_equal(a.x,again.x) and a.trace==again.trace
    assert abs(a.trace['predicted_gain']-f.trace['predicted_gain'])<1e-8
    assert len(a.trace['lp'])>1 and a.trace['primary_rows']==630
    out['all_pairs_exchange']=row(a);out['all_pairs_complete']=row(f)
    # A nonlinear guard is invisible in the linearization at zero.
    def ev(x):return Snapshot({'risk':1.-x[0]},{'guard':x[0]**2})
    def lin(x):return Linearization(ev(x),{'risk':[-1.]},{'guard':[2*x[0]]})
    x=np.zeros(1);r=.5;tr=[]
    for _ in range(3):
        a=step(x,r,[-1.],[1.],[1.],lin,ev,{'guard':.04});tr.append(row(a));x,r=a.x,a.radius
    assert [t['reason'] for t in tr]==['exact_guard_violation','exact_guard_violation','accepted'] and x[0]==.125
    out['nonlinear_guard']=tr
    def ev(x):return Snapshot({'risk':1.-x[0]+1.9*x[0]**2},{})
    def lin(x):return Linearization(ev(x),{'risk':[-1.+3.8*x[0]]},{})
    a=step([0.],.5,[-1.],[1.],[1.],lin,ev,{});b=step(a.x,a.radius,[-1.],[1.],[1.],lin,ev,{})
    assert not a.accepted and a.reason=='insufficient_exact_gain' and b.accepted
    out['model_agreement']=[row(a),row(b)]
    def ev(x):return Snapshot({'risk':1.-x[0]},{'guard':1.})
    def lin(x):return Linearization(ev(x),{'risk':[-1.]},{'guard':[0.]})
    q=step([0.],.5,[-1.],[1.],[1.],lin,ev,{'guard':0.});assert q.reason=='base_infeasible'
    out['base_infeasible']=row(q)
    def ev(x):return Snapshot({'risk':1.-x[0]} if x[0]==0 else {},{})
    def lin(x):return Linearization(ev(x),{'risk':[-1.]},{})
    q=step([0.],.5,[-1.],[1.],[1.],lin,ev,{});assert q.reason=='invalid_exact_trial' and q.x[0]==0.
    out['missing_trial_rows']=row(q)
    return out

if __name__=='__main__':print(json.dumps(test(),indent=2,allow_nan=False))
