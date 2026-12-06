"""Bounded exact-native common-ink registration, not calibrated recognition.

One rotation/reflection, isotropic scale and translation per witness. Necessary
area and centroid inequalities bound the search for any specified removal
fraction. Conservative geometric enclosure supplies lower bounds on required
removal; floating polygon operations have explicit numerical slack. Unknown
is distinct from ruled out. No arbitrary finite transform grid is authoritative.
"""
from dataclasses import dataclass
from heapq import heappop,heappush
from itertools import count
import numpy as np
import shapely as S
from shapely import affinity as A
from scipy.spatial.distance import pdist
from scipy.optimize import minimize

BUDGETS=(.01,.025,.05,.10)
SLACK=1e-9


@dataclass
class Shape:
    p: object
    diameter: float
    radius: float
    points: np.ndarray
    angles: np.ndarray


def describe(p):
    if p.is_empty or not p.is_valid or p.area<=0:raise ValueError('invalid shape')
    h=S.get_coordinates(p.convex_hull.exterior)[:-1];d=float(pdist(h).max())
    c=np.array([p.centroid.x,p.centroid.y]);q=A.scale(A.translate(p,*(-c)),1/d,1/d,origin=(0,0));h=(h-c)/d
    r=np.linalg.norm(h,axis=1);radius=float(r.max());angles=np.arctan2(h[:,1],h[:,0]);far=angles[r>=radius-1e-9]
    return Shape(q,d,radius,h,far)


def apply(p,t):
    a,s,r,x,y=map(float,t);c=np.cos(a)*s;d=np.sin(a)*s
    return A.affine_transform(p,[r*c,-d,r*d,c,x,y])


def loss(a,b):
    i=a.intersection(b).area
    return max(0.,1.-i/max(a.area,b.area))


def evaluate(a,b,t):
    q=apply(b.p,t);i=a.p.intersection(q).area
    return max(0.,1.-i/max(a.p.area,q.area)),i,q


def domain(a,b,f):
    s0=np.sqrt(a.p.area/b.p.area);lo=s0*np.sqrt(1-f);hi=s0/np.sqrt(1-f)
    t=f/(1-f)*(a.radius+hi*b.radius)+SLACK
    return np.array([[-np.pi,np.pi],[lo,hi],[-t,t],[-t,t]])


def enclosure(a,b,box,reflect):
    v=box.mean(1);half=(box[:,1]-box[:,0])*.5
    t=np.array([v[0],v[1],reflect,v[2],v[3]])
    witness,inter,q=evaluate(a,b,t)
    # All points in T(B) lie within delta of their corresponding point in
    # the center transform; this also holds for inverse point correspondence.
    delta=np.hypot(half[2],half[3])+b.radius*(half[1]+box[1,1]*2*np.sin(half[0]*.5))
    # Round-join polygon buffer inscribes each circular arc. Inflate to
    # circumscribe the required disk, with explicit floating area slack.
    rad=(delta+SLACK)/np.cos(np.pi/32)
    area_a=a.p.area;area_b=b.p.area;min_b=area_b*box[1,0]**2;max_b=area_b*box[1,1]**2
    # Mass ratio alone already bounds required removal when no scales in the
    # interval can equalize mass.
    mass=max(0.,1.-area_a/min_b,1.-max_b/area_a)
    # Directional enclosures. The second intersection is pulled back to the
    # center transform, so true overlap gains at most the scale ratio squared.
    up_a=a.p.intersection(q.buffer(rad,quad_segs=8)).area
    up_b=q.intersection(a.p.buffer(rad,quad_segs=8)).area*(box[1,1]/v[1])**2
    overlap=min(area_a,max_b,up_a+SLACK,up_b+SLACK)
    lower=max(0.,mass-SLACK,1.-overlap/max(area_a,min_b)-SLACK)
    return lower,witness,t,delta


def proposals(a,b,box):
    # An exact similarity copy shares a farthest hull vertex from the centroid
    # and its radius. Retain all numerical ties for symmetric shapes.
    # No reliance on raster registration or orientation quantization.
    aa=a.angles[0];s0=np.sqrt(a.p.area/b.p.area)
    for r in (1,-1):
        angles=[aa-(v if r==1 else np.pi-v) for v in b.angles]
        angles.extend(np.arange(8)*np.pi/4)
        for angle in angles:
            angle=(angle+np.pi)%(2*np.pi)-np.pi
            for scale in np.unique([1.,s0]):
                if box[1,0]-SLACK<=scale<=box[1,1]+SLACK:
                    yield np.array([angle,scale,r,0.,0.])


def compare(a,b,budgets=BUDGETS,max_boxes=2000,refine=True):
    if not budgets or sorted(budgets)!=list(budgets) or min(budgets)<=0 or max(budgets)>=1:raise ValueError('bad budgets')
    f=max(budgets);box=domain(a,b,f);best=1.;best_t=None;work=0
    seeds=[]
    for t in proposals(a,b,box):
        value,_,_=evaluate(a,b,t);seeds.append((value,t))
        if best_t is None or value<best:best,best_t=value,t.copy()
    if best<=min(budgets)-SLACK:
        return result(best,best_t,0.,budgets,0,False,False)
    if refine:
        # Only feasible witness search; a failed local optimizer can never
        # certify absence. Limit it to the best few native seed alignments.
        for _,t in sorted(seeds,key=lambda x:x[0])[:2]:
            r=t[2]
            def obj(x):return evaluate(a,b,[x[0],x[1],r,x[2],x[3]])[0]
            z=minimize(obj,t[[0,1,3,4]],bounds=box,method='Powell',options={'maxfev':120,'xtol':1e-5,'ftol':1e-6})
            if z.fun<best:best=float(z.fun);best_t=np.array([z.x[0],z.x[1],r,z.x[2],z.x[3]])
            if best<=min(budgets)-SLACK:return result(best,best_t,0.,budgets,0,False,False)
    heap=[];serial=count();discard=float('inf');finished=False
    def add(q,r):
        nonlocal best,best_t,work,discard
        lo,value,t,_=enclosure(a,b,q,r);work+=1
        if best_t is None or value<best:best,best_t=value,t.copy()
        # Only thresholds lower than the best constructive witness need proof.
        pending=[x for x in budgets if x<best+SLACK]
        target=max(pending,default=0.)
        if lo>target+SLACK:discard=min(discard,lo)
        else:heappush(heap,(lo,next(serial),q,r))
    for r in (1,-1):
        for left,right in zip(np.linspace(-np.pi,np.pi,17)[:-1],np.linspace(-np.pi,np.pi,17)[1:]):
            q=box.copy();q[0]=left,right;add(q,r)
    while heap:
        lo,_,q,r=heappop(heap)
        pending=[x for x in budgets if x<best+SLACK]
        if not pending:finished=True;heappush(heap,(lo,next(serial),q,r));break
        target=max(pending)
        if lo>target+SLACK:
            discard=min(discard,lo);finished=True;heappush(heap,(lo,next(serial),q,r));break
        if work+2>max_boxes:heappush(heap,(lo,next(serial),q,r));break
        # Bisect the coordinate contributing most to the displacement bound.
        h=(q[:,1]-q[:,0])*.5;influence=h*np.array([b.radius*q[1,1],b.radius,1.,1.]);k=int(np.argmax(influence));m=q[k].mean()
        if m==q[k,0] or m==q[k,1]:heappush(heap,(lo,next(serial),q,r));break
        q1=q.copy();q2=q.copy();q1[k,1]=m;q2[k,0]=m;add(q1,r);add(q2,r)
    if not heap:finished=True
    interior=min(discard,heap[0][0] if heap else float('inf'));lower=min(best,f,interior)
    absent_max=interior>f+SLACK
    return result(best,best_t,lower,budgets,work,not finished,absent_max)


def result(best,t,lower,budgets,work,truncated,absent_max):
    if t is None:raise ValueError('no feasible transform witness')
    if lower>best+SLACK:raise ValueError('inconsistent bound')
    status={str(x):'exists' if best<=x-SLACK else 'absent' if lower>x+SLACK or absent_max else 'unknown' for x in budgets}
    return {'lower':float(lower),'upper':float(best),'transform':t.tolist(),'budgets':status,'boxes':work,'search_truncated':truncated,'domain_max_absent':bool(absent_max),'scope':'native area, numerical enclosure; not perceptual similarity'}
