"""Independent exact face enumeration and directional attenuation tests."""
from itertools import product
import json
from pathlib import Path
import numpy as np
from attenuation import solve,gaussian,exact_identity,native_l1,continuous_minimum

ROOT=Path(__file__).resolve().parents[1]


def face_oracle(a,b,ba,bb,k):
    """Enumerate active box faces and budget faces; solve equality-constrained QP."""
    n=len(a);cap=np.r_[a,b];bud=np.array([ba,bb]);m=np.column_stack((-k,k));r=k@(a-b);best=np.inf
    groups=np.vstack((np.r_[np.ones(n),np.zeros(n)],np.r_[np.zeros(n),np.ones(n)]))
    for status in product((0,1,2),repeat=2*n):
        status=np.array(status);free=np.flatnonzero(status==2);fixed=np.where(status==1,cap,0.);q=r+m@fixed
        for active in product((False,True),repeat=2):
            active=np.asarray(active);g=groups[active][:,free];h=bud[active]-groups[active]@fixed
            if len(free):
                mf=m[:,free];mat=np.block([[mf.T@mf,g.T],[g,np.zeros((len(h),len(h)))]])
                rhs=np.r_[-mf.T@q,h];z=np.linalg.lstsq(mat,rhs,rcond=None)[0]
                if np.max(abs(mat@z-rhs),initial=0.)>1e-8:continue
                x=fixed.copy();x[free]=z[:len(free)]
            else:
                if np.max(abs(h),initial=0.)>1e-8:continue
                x=fixed
            if np.any(x< -1e-8) or np.any(x>cap+1e-8) or np.any(groups@x>bud+1e-8):continue
            d=r+m@x;best=min(best,float(d@d))
    if not np.isfinite(best):raise ValueError('oracle no feasible solution')
    return best


def main():
    rng=np.random.default_rng(110051);rows=[]
    for i in range(20):
        n=2 if i<10 else 3;a=rng.uniform(0,1,n);b=rng.uniform(0,1,n);ba=float(rng.uniform(0,a.sum()));bb=float(rng.uniform(0,b.sum()));k=rng.uniform(0,1,(n+1,n));L=2*np.linalg.norm(k,2)**2
        if i%4==0:ba=0.
        if i%4==1:bb=0.
        oracle=face_oracle(a,b,ba,bb,k);q,_,_=solve(a,b,ba,bb,lambda x:k@x,lambda x:k.T@x,L,max_iter=400,abs_gap=1e-11,rel_gap=1e-8)
        assert q['lower']-1e-8<=oracle<=q['upper']+1e-8
        rows.append({'a':a.tolist(),'b':b.tolist(),'budget_a':ba,'budget_b':bb,'operator':k.tolist(),'oracle':oracle,'bounds':q})
    for i in range(60):
        n=8;a=rng.random(n);b=rng.random(n);ba=float(rng.uniform(0,a.sum()));bb=float(rng.uniform(0,b.sum()));q,_,_=exact_identity(a,b,ba,bb);z,_,_=solve(a,b,ba,bb,lambda x:x,lambda x:x,max_iter=50,abs_gap=1e-10,rel_gap=1e-8)
        assert z['lower']-1e-8<=q['upper']<=z['upper']+1e-8
        w,_,_=exact_identity(b,a,bb,ba);assert abs(q['upper']-w['upper'])<1e-10
    # Independent simple native area oracle and point-spread adjoint.
    assert native_l1(10,8,7,2,0)==2 and native_l1(10,8,7,3,1)==0
    a=np.zeros((9,9));a[2:7,2:7]=1;b=a.copy();b[1,4]=.5
    c=[]
    for fraction in (0.,.01,.025,.05,.1,.2,1.):
        z,_,_=gaussian(a,b,0.,fraction*b.sum(),.8,max_iter=200);c.append(z)
    assert all(c[i]['upper']>=c[i+1]['lower']-1e-8 for i in range(len(c)-1));assert c[-1]['upper']<1e-10
    dest=ROOT/'.ci-output/phase110';dest.mkdir(parents=True,exist_ok=True);(dest/'attenuation_toy.json').write_text(json.dumps({'blurred_oracles':rows,'identity_oracles':60,'directional_curve':c,'scope':'convex bounds, not perceptual calibration'},indent=2,allow_nan=False)+'\n')
    print(json.dumps({'blurred_oracles':len(rows),'identity_oracles':60,'max_dual_gap':max(r['bounds']['gap'] for r in rows)}))


if __name__=='__main__':main()
