"""Certified continuous similarity search on finite polyline supports.

The result concerns geometric Hausdorff support, not coherent graph incidence,
ink, or a human discrimination threshold. Unknown is never a separation pass.
"""
import numpy as np
from scipy.spatial import cKDTree
from scipy.spatial.distance import pdist
from scipy.spatial import ConvexHull,QhullError
from heapq import heappush,heappop
from itertools import count

SLACK=1e-10
DIRECTIONS=np.column_stack((np.cos(np.arange(16)*np.pi/8),np.sin(np.arange(16)*np.pi/8)))


def hull(x):
    if len(x)<=2:return x
    try:return x[ConvexHull(x).vertices]
    except QhullError:return x


class Support:
    def __init__(self,g,step=.00625):
        x=np.asarray(g['points'],float);e=np.asarray(g['edges'],int).reshape(-1,2)
        if x.ndim!=2 or x.shape[1]!=2 or not len(x) or not np.isfinite(x).all() or step<=0:raise ValueError('invalid support')
        self.center=x.mean(0);self.points=x-self.center;self.hull=hull(self.points);self.radius=float(np.linalg.norm(self.hull,axis=1).max());self.diameter=float(pdist(self.hull).max()) if len(self.hull)>1 else 0.
        p=self.points;z=p[e];d=np.linalg.norm(z[:,1]-z[:,0],axis=1);n=np.maximum(1,np.ceil(d/step).astype(int));ix=np.repeat(np.arange(len(e)),n);k=np.arange(len(ix))-np.repeat(np.cumsum(n)-n,n);t=(k+.5)/n[ix]
        self.samples=np.vstack((p,z[ix,0]+(z[ix,1]-z[ix,0])*t[:,None]));self.cover=float((d/n).max()/2) if len(n) else 0.;self.tree=cKDTree(self.samples);q=self.hull@DIRECTIONS.T;self.minimum=q.min(0);self.maximum=q.max(0)


def linear(theta,s,reflect):
    c,d=np.cos(theta)*s,np.sin(theta)*s;return np.array([[c,-reflect*d],[d,reflect*c]])


def interval(a,b,m,t):
    s=float(np.hypot(m[0,0],m[1,0]));x=(a.samples-t)@m/(s*s);y=b.samples@m.T+t
    d1=float(b.tree.query(x)[0].max()*s);d2=float(a.tree.query(y)[0].max());lo=max(0.,d1-s*b.cover,d2-a.cover)-SLACK;hi=max(d1+a.cover,d2+s*b.cover)+SLACK
    return max(0.,lo),hi


def domain(a,b,delta):
    if min(a.diameter,b.diameter)<=SLACK:return None
    lo=max(a.diameter/(b.diameter+2*delta),(a.diameter-2*delta)/b.diameter);hi=min((a.diameter+2*delta)/b.diameter,a.diameter/(b.diameter-2*delta) if b.diameter>2*delta else np.inf)
    if lo>hi+SLACK:return np.empty((0,2))
    r=a.radius+hi*b.radius+delta+SLACK
    return np.array([[-np.pi,np.pi],[max(lo-SLACK,SLACK),hi+SLACK],[-r,r],[-r,r]])


def enclosure(a,b,box,reflect,delta):
    """Intersect necessary projection ranges; lower bound all surviving transforms."""
    q=box.copy();v=q.mean(1);h=(q[:,1]-q[:,0])/2;m=linear(*v[:2],reflect);motion=b.radius*(h[1]+q[1,1]*2*np.sin(h[0]/2));tol=delta*min(1.,q[1,1]);u=b.hull@m.T@DIRECTIONS.T;mn,mx=u.min(0),u.max(0);r=tol+motion+SLACK
    lower=np.maximum(a.minimum-mn,a.maximum-mx)-r;upper=np.minimum(a.minimum-mn,a.maximum-mx)+r
    if np.any(lower>upper):return None
    # Directions 0 and 4 are x and y. Use exact axes to avoid roundoff.
    q[2:,0]=np.maximum(q[2:,0],lower[[0,4]]-SLACK);q[2:,1]=np.minimum(q[2:,1],upper[[0,4]]+SLACK)
    if np.any(q[:,0]>q[:,1]):return None
    t=q[2:].mean(1);th=(q[2:,1]-q[2:,0])/2;mid=t@DIRECTIONS.T;span=th@abs(DIRECTIONS.T)
    if np.any(mid-span>upper+SLACK) or np.any(mid+span<lower-SLACK):return None
    lo,hi=interval(a,b,m,t);radius=motion+np.linalg.norm(th);return q,max(0.,lo-radius-SLACK),hi,tol


def compare(a,b,delta,proposals=(),max_boxes=12000):
    if delta<=0 or max_boxes<1:raise ValueError('bad certificate request')
    d=domain(a,b,delta)
    if d is None:
        if max(a.diameter,b.diameter)<=SLACK:return {'status':'witness','upper':0.,'matrix':[1.,0.,0.,1.,*(a.center-b.center).tolist()],'boxes':0,'scope':'point support only'}
        if max(a.diameter,b.diameter)>2*delta+SLACK:return {'status':'absent','reason':'point/nonpoint diameter','boxes':0}
        return {'status':'unknown','reason':'point/nonpoint domain','boxes':0}
    if not len(d):return {'status':'absent','boxes':0,'reason':'diameter bounds'}
    best=float('inf');best_m=None;heap=[];serial=count();work=0
    def witness(m,t):
        nonlocal best,best_m
        s=float(np.hypot(m[0,0],m[1,0]));_,hi=interval(a,b,m,t);u=hi/min(1.,s)
        if u<best:best=u;best_m=[*m.ravel(),*(t+a.center-m@b.center)]
    for z in proposals:
        m=np.asarray(z[:4]).reshape(2,2);s=float(np.linalg.norm(m[:,0]));t=m@b.center+z[4:]-a.center
        if s>SLACK and np.max(abs(m.T@m-s*s*np.eye(2)))<=SLACK*max(1.,s*s):witness(m,t)
    if best<=delta-SLACK:return {'status':'witness','upper':best,'matrix':None if best_m is None else list(map(float,best_m)),'boxes':work}
    def add(q,f):
        nonlocal work,best,best_m
        work+=1;v=enclosure(a,b,q,f,delta)
        if v is None:return
        q,lo,hi,tol=v;s=q[1].mean();u=hi/min(1.,s)
        if u<best:
            m=linear(q[0].mean(),s,f);t=q[2:].mean(1);best=u;best_m=[*m.ravel(),*(t+a.center-m@b.center)]
        if lo<=tol+SLACK:heappush(heap,(lo/max(min(1.,q[1,1]),SLACK),next(serial),q,f))
    for f in (1,-1):
        for l,r in zip(np.linspace(-np.pi,np.pi,17)[:-1],np.linspace(-np.pi,np.pi,17)[1:]):
            q=d.copy();q[0]=l,r;add(q,f)
    while heap and best>delta-SLACK and work+2<=max_boxes:
        lo,_,q,f=heappop(heap);h=(q[:,1]-q[:,0])/2;k=int(np.argmax(h*np.array([b.radius*q[1,1],b.radius,1.,1.])));m=q[k].mean()
        if m==q[k,0] or m==q[k,1]:heappush(heap,(lo,next(serial),q,f));break
        x=q.copy();y=q.copy();x[k,1]=m;y[k,0]=m;add(x,f);add(y,f)
    return {'status':'witness' if best<=delta-SLACK else 'unknown' if heap else 'absent','upper':best if np.isfinite(best) else None,'matrix':None if best_m is None else list(map(float,best_m)),'boxes':work,'remaining':len(heap),'scope':'continuous similarity domain at specified symmetric support tolerance'}
