"""Frozen geometry-only diagnostics; target vectors never enter solver."""
import json
import time
import numpy as np
import shapely as S
from shapely import affinity as A
from shapely.geometry import Polygon, MultiPolygon
from signed_region import Native, rings_of, polygonal


def targets(seed):
    rng=np.random.default_rng(seed)
    w=float(rng.uniform(2.6,3.3)); l=float(rng.uniform(10.5,12.0)); v=float(rng.uniform(12,16))
    cross=S.box(-l/2,-w/2,l/2,w/2).union(S.box(-w/2,-v/2,w/2,v/2))
    tee=S.box(-l/2,3,l/2,3+w).union(S.box(-w/2,-v/2,w/2,3+w))
    loop=S.box(-4.5,-6,4.5,6).difference(S.box(-4.5+w,-6+w,4.5-w,6-w))
    poly=Polygon([(-3,-6),(3,-5),(4,1),(1,6),(-4,3),(-4,-2)])
    out=[A.translate(A.rotate(p,float(rng.uniform(-12,12)),origin=(0,0)),7.5,14.5) for p in (cross,tee,loop,poly)]
    branch=Polygon([(-5,-5),(-1,-5),(-1,-1),(2,-4),(4,-2),(1,2),(4,6),(1,7),(-3,2),(-5,2)]).union(S.box(4,-7,5.8,-5.1))
    cut=S.box(-5,-7,5,7).difference(S.box(-2.8,-4.7,2.8,4.7)).difference(S.box(-.7,4.5,.7,8))
    out.extend(A.translate(A.rotate(p,float(rng.uniform(-12,12)),origin=(0,0)),7.5,14.5) for p in (branch,cut))
    return out


def topology(g):
    p=rings_of(g)
    return [len(p),sum(len(x)-1 for x in p)]


def oracle(n):
    p=polygonal(MultiPolygon([Polygon([(1.3,1.2),(10.4,2.1),(11.2,12.3),(2.2,11.4)], [[(3.2,3.3),(7.1,3.6),(7.4,7.8),(3.5,7.1)]]),S.box(11.6,15.2,13.3,17.6)]))
    r=rings_of(p)
    rng=np.random.default_rng(112001)
    w=rng.normal(size=(n.h,n.w))
    d=[[rng.normal(size=x.shape) for x in part] for part in r]
    expected=sum(float(np.sum(n.gradient(x,w)*dx)) for part,dp in zip(r,d) for x,dx in zip(part,dp))
    def value(e):
        parts=[Polygon(p[0]+e*v[0],[x+e*y for x,y in zip(p[1:],v[1:])]) for p,v in zip(r,d)]
        return float(np.sum(n.render(MultiPolygon(parts))*w))
    observed=(value(1e-6)-value(-1e-6))/2e-6
    assert abs(expected-observed)<1e-6,(expected,observed)
    zero=n.render(p); q,t=n.solve(zero,p.wkb)
    assert not t and q.wkb==p.wkb
    assert n.render(Polygon()).sum()==0
    return {'analytic':expected,'finite_difference':observed,'absolute_error':abs(expected-observed),'zero_loss_idempotent':True}


def run(seed, index):
    n=Native(); report={'oracle':oracle(n),'rows':[]}
    for i,(name,p) in enumerate(zip(('cross','tee','loop','compact','branch_satellite','cut_ring'),targets(seed))):
        if i!=index: continue
        t=time.monotonic(); target=n.render(p); q,trace=n.solve(target)
        if seed==111001 and name=='cross':
            a,x=n.solve(target,steps=1); b,y=n.solve(target,a.wkb,steps=7)
            assert q.wkb==b.wkb and trace==x+y
            report['restart_exact']=True
        row={'seed':seed,'name':name,'iou':p.intersection(q).area/p.union(q).area,'missed_ink':p.difference(q).area,'extra_ink':q.difference(p).area,'topology':topology(q),'target_topology':topology(p),'vertices':sum(len(r) for part in rings_of(q) for r in part),'native_loss':n.loss(q,target),'trace':trace,'valid':q.is_valid,'seconds':time.monotonic()-t,'target_wkt':p.wkt,'output_wkt':q.wkt}
        report['rows'].append(row)
        print(seed,name,round(row['iou'],4),row['topology'],row['vertices'],round(row['native_loss'],6),round(row['seconds'],2),flush=True)
    return report


if __name__=='__main__':
    import sys
    seed,index=map(int,sys.argv[1:]); report=run(seed,index)
    with open(f'evidence-{seed}-{index}.json','w') as f:
        json.dump(report,f,indent=2,allow_nan=False)
