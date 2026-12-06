"""Joint multichoice structural search with independent stroke regions."""
import copy
import numpy as np
from scipy.ndimage import label, distance_transform_edt, convolve
from skimage.morphology import skeletonize
from shapely.geometry import LineString, Polygon
import joint_coherent as C
import joint_regions as R
import joint as J
from joint import W,B,S,A,P
oldpoly=R.poly;oldfresh=C.fresh;oldrelated=C.related;oldproposal=C.proposal;oldvalid=C.valid;oldfeatures=C.features;olddistances=C.distances

def poly(op):
    if op['kind']!=3:return oldpoly(op)
    p=np.asarray(op['vertices'])*np.asarray(op['size']);theta=np.deg2rad(op['angle']);M=np.array([[np.cos(theta),-np.sin(theta)],[np.sin(theta),np.cos(theta)]]);p=p@M.T+np.array(op['center']);pts=[]
    for i in range(len(p)-1):
        a,b=p[i:i+2];d=b-a;L=np.linalg.norm(d)
        if L<.5:return Polygon()
        if op.get('smooth_path'):
            u=b-p[max(0,i-1)];v=p[min(len(p)-1,i+2)]-a;u/=np.linalg.norm(u).clip(1e-9);v/=np.linalg.norm(v).clip(1e-9);q=np.array([a,a+u*L/3,b-v*L/3,b]);pts.extend(S.samples(q,18)[:-1])
        else:pts.append(a)
    pts.append(p[-1]);line=LineString(pts)
    if not line.is_simple:return Polygon()
    return line.buffer(op['stroke_width']/2,cap_style=op['cap_style'],join_style=op['join_style'],mitre_limit=2.1,quad_segs=16)

def stroke(r,g):
    # Generic path construction from a point, turn sequence and lengths. Anchor
    # to existing geometry for deliberate shared junctions rather than near overlaps.
    n=int(r.integers(2,6));t=float(r.choice([0,np.pi/2,np.pi/4,3*np.pi/4,r.uniform(0,np.pi)]));p=[np.zeros(2)]
    for i in range(n-1):
        if i:t+=float(r.choice([-np.pi/2,-np.pi/3,-np.pi/4,np.pi/4,np.pi/3,np.pi/2,r.uniform(-1.9,1.9)]))
        p.append(p[-1]+r.uniform(3.4,8.2)*np.array([np.cos(t),np.sin(t)]))
    p=np.array(p);p-=p.mean(0);size=np.ptp(p,axis=0).clip(1.);p/=size
    if g.get('regions') and r.random()<.78:
        op=g['regions'][int(r.integers(len(g['regions'])))];center=np.array(op['center'])+r.uniform(-1.,1.,2)*np.asarray(op['size'])*.42
    elif g.get('edges') and r.random()<.78:center=np.array(g['points'][int(r.integers(len(g['points'])))])
    else:center=np.array([A/2,P/2])+r.uniform([-1.,-3.],[1.,3.])
    if r.random()<.35:center-=p[0]*size
    return {'kind':3,'center':center.tolist(),'size':size.tolist(),'angle':0.,'round':.4,'vertices':p.tolist(),'subtract':False,'stroke_width':float(r.uniform(1.5,4.5)),'cap_style':int(r.integers(1,4)),'join_style':int(r.integers(1,4)),'smooth_path':bool(r.random()<.49)}

def related(r,g):
    if r.random()<.56:return stroke(r,g)
    q=oldrelated(r,g)
    # Subtraction of a stroked path remains a legitimate opening operation.
    return q

def fresh(r):
    if r.random()<.38:return oldfresh(r)
    for _ in range(10):
        g={'points':[],'edges':[],'width':2.,'smooth':[],'filled':False,'marks':[],'regions':[]}
        for _ in range(int(r.integers(2,9))):
            q=copy.deepcopy(g);q['regions'].append(stroke(r,q) if r.random()<.65 else related(r,q))
            if valid(q):g=q
            elif not g['regions']:
                # Permit incremental construction from a small first stroke.
                z=R.shape(q)
                if z is not None and z.is_valid and not z.is_empty:
                    x,y,X,Y=z.bounds
                    if .65<=x and X<=A-.65 and 2.15<=y and Y<=P-2.15 and z.area>=16:g=q
        if valid(g):return g
    return None

def valid(g):
    if not oldvalid(g):return False
    # Reject poorly resolved connections and near-touching accidental fragments;
    # genuine disconnected components can be deliberately constructed.
    z=R.shape(g);parts=R.parts(z)
    for i,p in enumerate(parts):
        if p.buffer(-.40).is_empty:return False
        if any(p.distance(q)<.9 for q in parts[:i]):return False
    return True

def proposal(g,r,rad,structural):
    if structural and r.random()<.28:return fresh(r)
    if structural and r.random()<.36:
        q=copy.deepcopy(g);q.setdefault('regions',[]).append(related(r,q));return q
    if g.get('regions') and r.random()<.22:
        q=copy.deepcopy(g);p=q['regions'][int(r.integers(len(q['regions'])))];
        if p['kind']==3:
            mode=int(r.integers(4))
            if mode==0:p['stroke_width']=float(np.clip(p['stroke_width']+r.normal(0,.35*rad),1.3,5.5))
            elif mode==1:
                v=np.array(p['vertices']);v[int(r.integers(len(v)))]+=r.normal(0,.06*rad,2);p['vertices']=v.tolist()
            elif mode==2 and structural:p['smooth_path']=not p['smooth_path']
            elif structural:p['cap_style']=int(r.integers(1,4))
            return q
    return oldproposal(g,r,rad,structural)

def features(a):
    f=oldfeatures(a);lab,k=label(a>.4);mass=np.bincount(lab.ravel());mass[0]=0;core=S.normalized(a*(lab==mass.argmax()));sk=skeletonize(core>.42);yx=np.argwhere(sk);cov=np.cov(yx.T) if len(yx)>2 else np.eye(2);ev,vec=np.linalg.eigh(cov);v=vec[:,-1];theta=np.degrees(np.arctan2(v[0],v[1]));
    # Principal-axis normalization catches rotated copies missed by discrete views.
    # Both signs and reflections are included; aspect and topology still matter.
    can=S.transform(core,-theta);vs=np.stack([can,can[::-1],can[:,::-1],can[::-1,::-1],S.transform(core,theta),S.transform(core,theta)[::-1],S.transform(core,theta)[:,::-1],S.transform(core,theta)[::-1,::-1]])
    cf=S.feat(vs);m=[];t=[]
    for z in vs:
        s=skeletonize(z>.42);m.append(s.ravel()/max(s.sum(),1));t.append(distance_transform_edt(~s).ravel()/10)
    return (*f,cf,np.asarray(m,np.float32),np.asarray(t,np.float32))

def distances(f):
    d,cross,ink=olddistances([x[:-3] for x in f]);c,m,t=map(np.stack,zip(*[x[-3:] for x in f]));n=len(f)
    def mat(x,y):return (x.reshape(-1,x.shape[-1])@y[:,0].T).reshape(n,x.shape[1],n)
    u=(1-mat(c,c)).min(1);u=np.minimum(u,u.T);z=(.5*(mat(m,t)+mat(t,m))).min(1);z=np.minimum(z,z.T)
    canonical=.72*u+.28*np.minimum(1,2.3*z)
    # Canonical resemblance is a supporting structural constraint; it never
    # treats a rotation or shared topology alone as an automatic rejection.
    d=np.minimum(d,.48*d+.52*(canonical+.09))
    return d,cross,ink

R.poly=poly;C.related=related;J.fresh=fresh;J.proposal=proposal;J.valid=valid;J.features=features;J.distances=distances;J.WORST=.22;J.VIS_WEIGHT=.10;J.VIS_TARGET=83.;J.OPTIONS=2
if __name__=='__main__':J.main()
