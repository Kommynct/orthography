"""Frozen multi-position development targets; independent geometry/holdout audit."""
import argparse,json,time
from pathlib import Path
import numpy as np
import shapely as S
from shapely import affinity as A
from shapely.geometry import Polygon,MultiPolygon,Point
from signed_region import Native,polygonal,rings_of
from subpixel_topology import MultiNative,initial,HOLD
from test_signed_region import topology

HERE=Path(__file__).resolve().parent


def curved():
    rng=np.random.default_rng(112031)
    ellipse=A.scale(Point(0,0).buffer(1,quad_segs=64),4.8,7.1)
    outer=A.scale(Point(0,0).buffer(1,quad_segs=64),5.5,7.6)
    inner=A.translate(A.scale(Point(0,0).buffer(1,quad_segs=64),2.65,4.6),.9,-.5)
    annulus=outer.difference(inner)
    union=A.translate(A.scale(Point(0,0).buffer(1,quad_segs=64),4.2,4.7),-1.2,-2.6).union(A.translate(A.scale(Point(0,0).buffer(1,quad_segs=64),3.9,5.2),1.4,3.1))
    # Bezier outline sampled at a fixed high precision for target geometry only.
    knots=np.array([[-3.8,-6.2],[4.1,-4.9],[2.4,.5],[3.5,6.2],[-4.2,4.7],[-3.8,-6.2]])
    controls=np.array([[[-.6,-8.],[4.8,-7.]],[[3.9,-2.3],[.3,-1.]],[[1.3,3.],[4.9,4.8]],[[1.4,8.],[-4.9,7.]],[[-6.,1.],[-2.1,-2.7]]])
    t=np.linspace(0,1,65)[:-1,None];u=1-t
    points=np.concatenate([u**3*p+3*u*u*t*c+3*u*t*t*d+t**3*q for p,q,(c,d) in zip(knots[:-1],knots[1:],controls)])
    lobed=Polygon(points).union(Point(5.1,-6.8).buffer(.72,quad_segs=40))
    for p in (ellipse,annulus,union,lobed):
        p=polygonal(A.translate(A.rotate(p,float(rng.uniform(-11,11)),origin=(0,0)),7.5,14.5))
        assert p.is_valid and not p.is_empty
        yield p


def metrics(n,hold,native,p,q,train,other):
    return {'train_loss':n.loss(q,train),'holdout_loss':hold.loss(q,other),'original_loss':native.loss(q,native.render(p)),'iou':p.intersection(q).area/p.union(q).area if not q.is_empty else 0.,'missed':p.difference(q).area,'extra':q.difference(p).area,'topology':topology(q),'vertices':sum(len(r) for part in rings_of(q) for r in part),'wkt':q.wkt}


def run(index):
    n=MultiNative();hold=MultiNative(shifts=HOLD);native=Native()
    if index<12:
        seed=(111001,111011)[index//6];row=json.loads((HERE/f'evidence-{seed}-{index%6}.json').read_text())['rows'][0]
        p=S.from_wkt(row['target_wkt']);g=S.from_wkt(row['output_wkt']);name=str(seed)+'-'+row['name']
    else:
        p=list(curved())[index-12];g=Polygon();name=('ellipse','annulus','curved_union','lobed_satellite')[index-12]
    train=n.render(p);other=hold.render(p);before=metrics(n,hold,native,p,g,train,other)
    start=time.monotonic()
    q,state=n.solve(train,initial(g),steps=8)
    after=metrics(n,hold,native,p,q,train,other)
    if index==0:
        a,x=n.solve(train,initial(g),steps=1);b,y=n.solve(train,x,steps=7)
        assert q.wkb==b.wkb and state==y
    z,state0=n.solve(train,{'wkb':p.wkb_hex,'trace':[],'iteration':0,'terminated':False},steps=8)
    zz,state1=n.solve(train,state0,steps=8)
    assert z.wkb==zz.wkb==p.wkb and state0==state1 and state1['terminated']
    assert after['train_loss']<=before['train_loss']+1e-12 and q.is_valid
    return {'index':index,'name':name,'target_wkt':p.wkt,'target_topology':topology(p),'before':before,'after':after,'checkpoint':state,'seconds':time.monotonic()-start}


def oracle():
    n=MultiNative();p=polygonal(MultiPolygon([Polygon([(1.3,1.2),(10.4,2.1),(11.2,12.3),(2.2,11.4)], [[(3.2,3.3),(7.1,3.6),(7.4,7.8),(3.5,7.1)]]),S.box(11.6,15.2,13.3,17.6)]))
    r=rings_of(p);rng=np.random.default_rng(112032);w=rng.normal(size=n.render(p).shape);d=[[rng.normal(size=x.shape) for x in part] for part in r]
    expected=sum(float(np.sum(n.gradient(x,w)*dx)) for part,dp in zip(r,d) for x,dx in zip(part,dp))
    def value(e):
        parts=[Polygon(p[0]+e*v[0],[x+e*y for x,y in zip(p[1:],v[1:])]) for p,v in zip(r,d)]
        return float(np.sum(n.render(MultiPolygon(parts))*w)/len(n.shifts))
    observed=(value(1e-6)-value(-1e-6))/2e-6
    assert abs(expected-observed)<1e-6,(expected,observed)
    return {'analytic':expected,'finite_difference':observed,'absolute_error':abs(expected-observed)}

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('index',type=int);args=p.parse_args();o=oracle();r=run(args.index);r['oracle']=o
    (HERE/f'subpixel-{args.index}.json').write_text(json.dumps(r,indent=2,allow_nan=False)+'\n')
    print(r['name'],r['target_topology'],r['before']['topology'],r['after']['topology'],r['before']['iou'],r['after']['iou'],r['before']['holdout_loss'],r['after']['holdout_loss'],r['seconds'],flush=True)
