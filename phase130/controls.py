"""Numerical falsification fixtures: coherent signed patch response and component uncertainty."""
import json, sys, itertools
from pathlib import Path
import numpy as np
from scipy.ndimage import gaussian_filter
from skimage.measure import find_contours
import shapely as S
from shapely.geometry import Polygon, Point, LineString

W,H=14,24; NX,NY=28,48
Y,X=np.indices((NY,NX));CELLS=S.box(X.ravel()/2,Y.ravel()/2,(X.ravel()+1)/2,(Y.ravel()+1)/2);DOMAIN=S.box(0,0,W,H)

def raster(g):
    a=np.zeros(NY*NX)
    if not g.is_empty:
        l,t,r,b=g.bounds;mask=((X+1)/2>l)&(X/2<r)&((Y+1)/2>t)&(Y/2<b);m=mask.ravel();a[m]=S.area(S.intersection(CELLS[m],g))*4
    return a.reshape(NY,NX)
def region(v):
    g=Polygon()
    for q in find_contours(np.pad(v,1,constant_values=-100),0):
        p=Polygon((q[:,::-1]-.5)/2)
        if not p.is_valid:raise ValueError('invalid level set')
        if p.area>1e-10:g=g.symmetric_difference(p)
    return g.intersection(DOMAIN)
def parts(g):return [p for p in S.get_parts(g) if isinstance(p,Polygon) and not p.is_empty]
def topology(g):return [len(parts(g)),sum(len(p.interiors) for p in parts(g))]
def fields(g):return [raster(p) for p in parts(g)]
def stress(g,budget=.22):
    x=raster(g);total=x.sum();out=[x]
    for c in fields(g):
        out.append(x-c*min(1.,budget*total/max(c.sum(),1e-12)))
    return np.stack(out)
def largest(g):return raster(max(parts(g),key=lambda p:p.area))
def maxrisk(obs,templates,target):
    t=templates.reshape(len(templates),-1);q=obs.reshape(len(obs),-1);d=((q[:,None]-t[None])**2).sum(2);margin=d-d[:,target,None];margin[:,target]=np.inf;return float(-margin.min())

def crossover():
    def shape(e):return Point(4,8).buffer(2+e,quad_segs=48).union(Point(10,16).buffer(2-e,quad_segs=48))
    templates=np.stack([raster(shape(0)),raster(Point(4,8).buffer(2,quad_segs=48)),raster(Point(10,16).buffer(2,quad_segs=48).union(S.box(9,18,11,20)))])
    vals=[]
    for e in [-.01,-.001,-.0001,.0001,.001,.01]:
        g=shape(e);vals.append({'epsilon':e,'largest_risk':maxrisk(largest(g)[None],templates,0),'all_component_risk':maxrisk(stress(g),templates,0)})
    a,b=vals[2:4];return {'rows':vals,'largest_switch_jump':abs(a['largest_risk']-b['largest_risk']),'all_component_jump':abs(a['all_component_risk']-b['all_component_risk'])}

def snapshot(gs,T):
    X=np.stack([raster(g) for g in gs]);D=X-T
    native=(D*D).sum((1,2));pair=np.array([((D[i]-D[j])**2).sum()/2 for i,j in itertools.combinations(range(len(gs)),2)])
    return X,D,np.r_[native,pair]
def coherent(g,w,sigma,fraction):
    # One connected positive and negative patch from a common global derivative.
    z=gaussian_filter(w,sigma);peak=abs(z).max();best=g;best_gain=0.;kind='none'
    if peak<1e-12:return best,kind
    x0=raster(g)
    for sign in [-1,1]:
        p=region(sign*z-peak*fraction)
        candidates=parts(p)
        # Whole-component cut is a distinct finite operation.
        if sign==1:candidates=candidates+parts(g)
        for c in candidates:
            q=g.union(c) if sign<0 else g.difference(c)
            if not q.is_valid:continue
            change=raster(q)-x0;gain=-np.sum(w*change)
            if gain>best_gain+1e-9:best,best_gain,kind=q,float(gain),'add' if sign<0 else 'cut'
    return best,kind

def optimize(targets,steps=8):
    T=np.stack([raster(g) for g in targets]);n=len(T);gs=[Polygon() for _ in T];X,D,v=snapshot(gs,T);trace=[{'step':0,'worst':float(v.max()),'rows':v.tolist(),'topology':[topology(g) for g in gs]}]
    guards=v.copy();pairs=list(itertools.combinations(range(n),2));operations=[]
    for it in range(steps):
        # Smooth approximation to max over each native and each set-relative residual.
        a=np.exp((v-v.max())/max(1.,v.max()*.12));a/=a.sum();grad=2*a[:n,None,None]*D
        for k,(i,j) in enumerate(pairs):grad[i]+=a[n+k]*(D[i]-D[j]);grad[j]-=a[n+k]*(D[i]-D[j])
        best=None
        old_merit=tuple(np.sort(v)[::-1])
        # Local predicted directions, exact joint merit. Search step length at
        # several scales and allow one-block directions only if global rows improve.
        for sigma in (2.4,.8):
            for fraction in (.4,.75,.92,.98):
                q,kinds=zip(*(coherent(g,w,sigma,fraction) for g,w in zip(gs,grad)))
                # First use the coupled update, then independently screen each
                # active coordinate in the SAME complete-set objective.
                Q=np.stack([raster(p) for p in q]);
                for changed in [tuple(range(n)),*((i,) for i in range(n) if kinds[i]!='none')]:
                    h=[q[i] if i in changed else gs[i] for i in range(n)]
                    XX=X.copy();XX[list(changed)]=Q[list(changed)];DD=XX-T;vv=np.r_[(DD*DD).sum((1,2)),[((DD[i]-DD[j])**2).sum()/2 for i,j in pairs]];merit=tuple(np.sort(vv)[::-1])
                    if merit<old_merit and np.all(vv<=guards+1e-8):
                        if best is None or merit<best[0]:best=(merit,h,XX,DD,vv,[kinds[i] if i in changed else 'none' for i in range(n)],sigma,fraction)
        if best is None:break
        _,q,X,D,v,kinds,sigma,fraction=best
        for i,(g,h,kind) in enumerate(zip(gs,q,kinds)):
            if kind!='none':operations.append({'step':it+1,'control':i,'kind':kind,'before':topology(g),'after':topology(h)})
        gs=q;print("step",it+1,"worst",v.max(),"topology",[topology(g) for g in gs],flush=True);trace.append({'step':it+1,'worst':float(v.max()),'rows':v.tolist(),'topology':[topology(g) for g in gs],'sigma':sigma,'fraction':fraction})
    return gs,{'trace':trace,'operations':operations,'target_topology':[topology(g) for g in targets],'iou':[g.intersection(t).area/g.union(t).area for g,t in zip(gs,targets)]}

def main(out):
    out.mkdir(exist_ok=True,parents=True)
    targets=[S.box(5.2,3,8.8,21).union(S.box(2,9.4,12,13)),Point(7,12).buffer(6,quad_segs=48).difference(Point(7.6,11.5).buffer(3.2,quad_segs=48)),Point(4,7).buffer(2.7,quad_segs=40).union(Point(9.7,17).buffer(2.8,quad_segs=40)),LineString([(3,18),(3,8),(6,5),(10,7),(10,12),(7,16)]).buffer(1.5,quad_segs=32)]
    gs,res=optimize(targets);res['crossover']=crossover();(out/'controls.json').write_text(json.dumps(res,indent=2)+'\n');(out/'regions.json').write_text(json.dumps({'targets':[S.to_geojson(g) for g in targets],'results':[S.to_geojson(g) for g in gs]})+'\n');print('steps',len(res['trace'])-1,'worst',res['trace'][0]['worst'],res['trace'][-1]['worst'],'IoU',res['iou'],'topologies',res['trace'][-1]['topology'],'target',res['target_topology']);print('crossover',res['crossover']);print('operation counts', {k:sum(x['kind']==k for x in res['operations']) for k in ['add','cut']},'topology changes',sum(x['before']!=x['after'] for x in res['operations']))
if __name__=='__main__':main(Path(sys.argv[1]))
