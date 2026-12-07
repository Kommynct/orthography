"""Independent geometry checks and adaptive free cubic fit of control outputs."""
from pathlib import Path
import json,sys
import numpy as np
import shapely as S
from shapely.geometry import Point,LineString,Polygon,MultiPolygon
from controls import *

def basis(t):
    t=np.asarray(t);u=1-t;return np.stack((u**3,3*u*u*t,3*u*t*t,t**3),axis=-1)
def line(a,b):return np.array([a,(2*a+b)/3,(a+2*b)/3,b])
def flatten(c,tol=.003):
    # Adaptive de Casteljau subdivision with chord bound.
    stack=[np.asarray(c)];out=[c[0]]
    while stack:
        q=stack.pop();d=q[-1]-q[0];s=d@d;v=q[1:3]-q[0];p=np.clip(v@d/s,0,1)[:,None]*d if s>1e-15 else np.zeros_like(v)
        if np.linalg.norm(v-p,axis=1).max()<=tol:out.append(q[-1]);continue
        a=(q[:-1]+q[1:])/2;b=(a[:-1]+a[1:])/2;m=(b[0]+b[1])/2;stack.extend((np.array([m,b[1],a[2],q[-1]]),np.array([q[0],a[0],b[0],m])))
    return np.array(out)
def arc(q,tol):
    a,b=q[0],q[-1]
    if len(q)==2 or LineString(q).hausdorff_distance(LineString([a,b]))<tol*.5:return [line(a,b)]
    s=np.r_[0,np.linalg.norm(np.diff(q,axis=0),axis=1).cumsum()];t=s/s[-1];B=basis(t);c=np.empty((4,2));c[0]=a;c[-1]=b;c[1:3]=np.linalg.lstsq(B[:,1:3],q-B[:,0,None]*a-B[:,3,None]*b,rcond=None)[0];err=np.linalg.norm(B@c-q,axis=1)
    if err.max()<tol*.5 and LineString(flatten(c,tol/8)).hausdorff_distance(LineString(q))<tol*.5:return [c]
    k=int(err[1:-1].argmax())+1;return arc(q[:k+1],tol)+arc(q[k:],tol)
def ring(r,tol):
    q=np.asarray(r.coords)[:-1];q=np.roll(q,-q[:,0].argmin(),axis=0);k=int(np.linalg.norm(q-q[0],axis=1).argmax());c=arc(q[:k+1],tol)+arc(np.vstack((q[k:],q[0])),tol)
    return c if len(c)>=3 else [line(a,b) for a,b in zip(q,np.roll(q,-1,axis=0))]
def fit(g,tol):
    return [[ring(r,tol) for r in (p.exterior,*p.interiors)] for p in parts(S.orient_polygons(g))]
def geom(c,tol):
    a=[]
    for p in c:
        r=[np.concatenate([flatten(seg,tol)[:-1] for seg in ring]) for ring in p];a.append(Polygon(r[0],r[1:]))
    return MultiPolygon(a) if len(a)>1 else a[0]
def safe(g):
    for j in range(7):
        c=fit(g,.16/2**j);q=geom(c,.0025);f=geom(c,.000625)
        if q.is_valid and f.is_valid and topology(q)==topology(f)==topology(g) and DOMAIN.covers(f) and g.symmetric_difference(f).area<=.012*g.area:return c,q,f,j
    raise ValueError('adaptive fit failed')
def independent(g,t,offset=(.17,-.13)):
    dx,dy=offset;cells=S.box(X.ravel()/2+dx,Y.ravel()/2+dy,(X.ravel()+1)/2+dx,(Y.ravel()+1)/2+dy);a=S.area(S.intersection(cells,g))*4;b=S.area(S.intersection(cells,t))*4;return float(((a-b)**2).sum()),float((b*b).sum())
def topology_cases():
    a=Point(5,12).buffer(2.0,quad_segs=32);b=Point(9,12).buffer(1.5,quad_segs=32);start=a.union(b);target=start.union(S.box(4.8,11,9.2,13));g,k=coherent(start,2*(raster(start)-raster(target)),.8,.4)
    assert k=='add' and topology(g)[0]==1
    target=Point(7,12).buffer(4.5,quad_segs=48).difference(Point(7,12).buffer(2,quad_segs=48));start=Point(7,12).buffer(4.5,quad_segs=48);g0,k0=coherent(start,2*(raster(start)-raster(target)),.8,.4)
    # Preserve the failed predicted-best selection; exact comparison retains each
    # connected patch separately rather than throwing away the useful alternative.
    w=2*(raster(start)-raster(target));z=gaussian_filter(w,.8);peak=abs(z).max();proposals=[start,*[start.difference(p) for p in parts(region(z-peak*.4))],*[start.difference(p) for p in parts(start)]]
    losses=[float(((raster(g)-raster(target))**2).sum()) for g in proposals];g2=proposals[int(np.argmin(losses))];assert topology(g2)==[1,1] and min(losses)<losses[0]
    return {'merge':{'operation':k,'before':topology(a.union(b)),'after':topology(g)},'cut':{'operation':'cut','before':[1,0],'after':topology(g2),'predicted_best':k0,'predicted_best_topology':topology(g0),'exact_candidate_losses':losses}}
def main(out):
    d=json.loads((out/'regions.json').read_text());target=[S.from_geojson(x) for x in d['targets']];gs=[S.from_geojson(x) for x in d['results']];rows=[];curve=[]
    for i,(g,t) in enumerate(zip(gs,target)):
        c,q,f,j=safe(g);e,empty=independent(f,t);rows.append({'i':i,'segments':sum(len(r) for p in c for r in p),'nonlinear_cubics':sum(int(np.linalg.norm(a-line(a[0],a[-1]))>1e-7) for p in c for r in p for a in r),'topology':topology(f),'fit_backoffs':j,'fit_symmetric_difference':g.symmetric_difference(f).area,'tessellation_difference':q.symmetric_difference(f).area,'shifted_sse':e,'shifted_empty_sse':empty,'iou':f.intersection(t).area/f.union(t).area});curve.append([[[a.tolist() for a in r] for r in p] for p in c])
    info={'controls':rows,'topology_cases':topology_cases()};(out/'verification.json').write_text(json.dumps(info,indent=2)+'\n');(out/'curves.json').write_text(json.dumps(curve)+'\n');print(json.dumps(info,indent=2))
if __name__=='__main__':main(Path(sys.argv[1]))
