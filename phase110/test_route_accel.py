"""Fresh differential checks of the bounded continuous-route shortcut."""
from pathlib import Path
import json
import numpy as np
from route import frechet
from route_accel import decide,simplify,synchronous


def dense(p,n):
    return np.vstack([*(a+(b-a)*np.arange(n)[:,None]/n for a,b in zip(p[:-1],p[1:])),p[-1:]])


def run():
    rows=[]
    for seed in (110331,110341):
        rng=np.random.default_rng(seed)
        for i in range(80):
            p=np.cumsum(rng.normal(size=(rng.integers(3,12),2)),axis=0);q=p+rng.normal(0,.1,p.shape) if i%2 else np.cumsum(rng.normal(size=(rng.integers(3,12),2)),axis=0);eps=float(rng.uniform(.04,1.5));truth=frechet(p,q,eps);got,work,kind=decide(p,q,eps,frechet,20000);assert got is not None and got==truth,(seed,i,got,truth);rows.append({'seed':seed,'case':i,'truth':truth,'result':got,'cells':work,'method':kind})
    # Same endpoints, different speed along the path, and near-boundary tests.
    for seed in (110351,110361):
        rng=np.random.default_rng(seed)
        for i in range(20):
            p=np.cumsum(rng.normal(size=(8,2)),axis=0);q=p.copy();q[1:-1]+=rng.normal(0,.4,(6,2));lo=0.;hi=2.*max(np.linalg.norm(p-p[0],axis=1).max(),np.linalg.norm(q-q[0],axis=1).max())
            for _ in range(30):
                mid=(lo+hi)/2
                if frechet(p,q,mid):hi=mid
                else:lo=mid
            for eps in (lo*.98,hi*1.02):
                truth=frechet(p,q,eps);got,work,kind=decide(p,q,eps,frechet,20000);assert got==truth,(seed,i,got,truth);rows.append({'seed':seed,'case':i,'eps':eps,'truth':truth,'result':got,'cells':work,'method':kind})
    for i,p in enumerate([np.array([[0.,0.],[1.,0.],[1.,1.]]),np.array([[0.,0.],[1.,0.],[1.,1.],[0.,1.],[0.,0.]])]):
        a,b=dense(p,600),dense(p,777)+[.001,.002]
        got,work,kind=decide(a,b,.01,frechet,10);assert got is True and work<=10;rows.append({'case':f'long-{i}','result':got,'cells':work,'method':kind})
        q,e=simplify(a,.001);assert e<=.001 and len(q)==len(p);assert synchronous(a,q)<1e-10
    p=np.array([[0.,0.],[1.,0.],[1.,1.],[2.,1.]]);q=p.copy();q[1]+=[.02,.04];z=decide(p,q,.001,frechet,0);assert z[0] is None or z[0] is False
    return rows

if __name__=='__main__':
    rows=run();p=Path(__file__).resolve().parents[1]/'.ci-output/phase110/route_accel.json';p.write_text(json.dumps(rows,indent=2)+'\n');print(len(rows),'checks passed',dict(zip(*np.unique([x['method'] for x in rows],return_counts=True))))
