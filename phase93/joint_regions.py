"""Joint graph + constructive region synthesis. No alphabet seed or glyph template."""
import copy,sys
import numpy as np
from scipy.ndimage import label,shift,gaussian_filter,distance_transform_edt
from shapely.geometry import Point,Polygon,box
from shapely.affinity import scale,rotate,translate
from shapely.ops import unary_union
from skimage.morphology import skeletonize
import cairocffi as cairo
import joint as J
from joint import W,B,S,A,P
old_fresh=J.fresh;old_proposal=J.proposal;old_valid=W.valid;old_raster=W.raster

def primitive(r):
    n=int(r.integers(3,9));theta=np.arange(n)*2*np.pi/n+r.uniform(-.25,.25,n);rad=r.uniform(.66,1.2,n)
    return {'kind':int(r.integers(3)),'center':r.uniform([3.5,5.],[A-3.5,P-5.]).tolist(),'size':r.uniform([2.3,2.7],[5.3,9.1]).tolist(),'angle':float(r.uniform(-180,180)),'round':float(r.uniform(.05,.85)),'vertices':(np.stack([np.cos(theta),np.sin(theta)],1)*rad[:,None]).tolist(),'subtract':False}

def poly(op):
    rx,ry=op['size'];kind=op['kind'];f=op['round']
    if kind==0:p=scale(Point(0,0).buffer(1,quad_segs=28),rx,ry)
    elif kind==1:
        t=min(rx,ry)*f;p=box(-rx+t,-ry+t,rx-t,ry-t).buffer(t,quad_segs=12)
    else:
        p=scale(Polygon(op['vertices']),rx,ry);t=min(rx,ry)*f*.5;p=p.buffer(-t,join_style=1).buffer(t,quad_segs=12)
    if p.is_empty:return p
    return translate(rotate(p,op['angle'],origin=(0,0)),*op['center'])

def shape(g):
    z=W.shapes(g) if g.get('edges') else None
    if g.get('edges') and z is None:return None
    a=unary_union([p for part in z for p in part]) if z else Polygon()
    for op in g.get('regions',[]):
        p=poly(op)
        if not p.is_valid or p.is_empty:return None
        a=a.difference(p) if op['subtract'] else a.union(p)
    return a

def parts(z):return [z] if z.geom_type=='Polygon' else list(z.geoms) if z.geom_type=='MultiPolygon' else []

def valid(g):
    if not g.get('regions'):return bool(g.get('edges')) and old_valid(g) and old_raster(g).sum()/4>=40
    if g.get('edges') and not old_valid(g,True):return False
    z=shape(g)
    if z is None or not z.is_valid or z.is_empty:return False
    q=parts(z);x,y,X,Y=z.bounds
    if not q or not 40<=z.area<=185 or x<.6 or X>A-.6 or y<2.1 or Y>P-2.1 or max(X-x,Y-y)<8:return False
    if any(p.area<7 or any(Polygon(h).area<6 for h in p.interiors) for p in q):return False
    # No narrow accidental component, bridge, or counter that collapses under modest erosion.
    for p in q:
        if len(parts(p.buffer(-.54)))!=1 or p.buffer(-.54).area<.27*p.area:return False
        if any(Polygon(h).buffer(-.5).is_empty for h in p.interiors):return False
    return len(q)<=4

def raster(g,A=A,scale=2):
    if not g.get('regions'):return old_raster(g,A,scale)
    w,h=round(A*scale),round(P*scale);s=cairo.ImageSurface(cairo.FORMAT_A8,w,h);c=cairo.Context(s);c.scale(scale,scale);c.set_source_rgba(1,1,1,1);c.set_fill_rule(cairo.FILL_RULE_EVEN_ODD);z=shape(g)
    if z is not None:
        for p in parts(z):
            for ring in [p.exterior,*p.interiors]:
                v=list(ring.coords);c.move_to(*v[0]);
                for q in v[1:]:c.line_to(*q)
                c.close_path()
        c.fill()
    s.flush();return np.frombuffer(s.get_data(),np.uint8).reshape(h,s.get_stride())[:,:w].copy().astype(np.float32)/255

def fresh(r):
    if r.random()<.54:return old_fresh(r)
    for _ in range(12):
        if r.random()<.50:
            g=old_fresh(r)
            if g is None:continue
        else:g={'points':[],'edges':[],'width':2.,'smooth':[],'filled':False,'marks':[]}
        g['regions']=[]
        if not g['edges']:
            p=primitive(r);p['center']=(np.array([A/2,P/2])+r.uniform([-.7,-2.],[.7,2.])).tolist();p['angle']=float(r.uniform(-35,35));g['regions'].append(p)
        for _ in range(int(r.integers(1,5))):
            p=primitive(r);p['subtract']=bool(r.random()<.62);q=copy.deepcopy(g);q['regions'].append(p)
            if valid(q):g=q
        if valid(g):return g
    return None

def proposal(g,r,rad,structural):
    if structural and r.random()<.25:return fresh(r)
    if not g.get('regions') and (not structural or r.random()<.75):return old_proposal(g,r,rad,structural)
    q=copy.deepcopy(g);ops=q.setdefault('regions',[])
    if structural and (not ops or r.random()<.28):
        p=primitive(r);p['subtract']=bool(r.random()<.60);ops.append(p);return q
    if structural and ops and r.random()<.16:ops.pop(int(r.integers(len(ops))));return q
    if q.get('edges') and r.random()<.35:return old_proposal(q,r,rad,structural)
    if not ops:return q
    p=ops[int(r.integers(len(ops)))];mode=int(r.integers(5))
    if mode==0:p['center']=(np.array(p['center'])+r.normal(0,rad,2)).tolist()
    elif mode==1:p['size']=np.clip(np.array(p['size'])*np.exp(r.normal(0,.12*rad,2)),1.1,11.).tolist()
    elif mode==2:p['angle']+=float(r.normal(0,10*rad))
    elif mode==3:p['round']=float(np.clip(p['round']+r.normal(0,.12*rad),.03,.94))
    elif p['kind']==2:
        v=np.array(p['vertices']);v[int(r.integers(len(v)))]+=r.normal(0,.12*rad,2);p['vertices']=v.tolist()
    else:p['size']=np.clip(np.array(p['size'])+r.normal(0,.4*rad,2),1.1,11.).tolist()
    return q

# Extended transformation support prevents rotation and incidental width from making
# otherwise matching stroke programs appear falsely different.
angles=[-15,15,-35,35,-60,60,-90,90,180]
PEN=np.array([0]+[.01 if abs(a)==15 else .035 if abs(a)==35 else .060 if abs(a)==60 else .08 for a in angles]+[.07,.07,.012,.012],np.float32)
def features(a):
    n=S.normalized(a);p=S.cell(a);lab,k=label(a>.4);mass=np.bincount(lab.ravel());mass[0]=0;mask=lab==mass.argmax();core=S.normalized(a*mask)
    def views(x):return np.stack([x,*[S.transform(x,t) for t in angles],x[:,::-1],x[::-1],S.transform(x,0,.76,1.25),S.transform(x,0,1.25,.76)])
    v=views(n);cv=views(core);at=S.feat(np.stack([S.normalized(a*(.4+.6*mask)),S.normalized(a*(1-.5*mask))]) if k>1 else np.stack([n,n]));f=S.feat(v);m=[];t=[]
    for x in cv:
        sk=skeletonize(x>.42);m.append(sk.ravel()/max(sk.sum(),1));t.append(distance_transform_edt(~sk).ravel()/10)
    ph=S.feat(np.stack([p,shift(p,(0,1),order=1),shift(p,(0,-1),order=1),shift(p,(1,0),order=1),shift(p,(-1,0),order=1)]));raw=a.reshape(29,2,15,2).mean((1,3));pad=gaussian_filter(np.pad(raw,((0,0),(15,15))),2.5);norm=np.linalg.norm(pad).clip(1e-8)
    return f,S.feat(cv),at,at@f[0],ph,np.asarray(m,np.float32),np.asarray(t,np.float32),pad[:,:30].ravel()/norm,pad[:,15:].ravel()/norm,float(a.sum()/4)

def distances(f):
    v,c,at,own,p,m,t,l,r,ink=map(np.stack,zip(*f));n=len(f)
    def mat(x,y):return (x.reshape(-1,x.shape[-1])@y[:,0].T).reshape(n,x.shape[1],n)
    def sym(z):return np.minimum(z,z.T)
    def sim(x,pen):return sym((1-mat(x,x)+pen[None,:,None]).min(1))
    full=sim(v,PEN);core=sim(c,PEN);physical=sim(p,np.zeros(5));atten=sym((own[:,:,None]-mat(at,v)).min(1));sk=sym((.5*(mat(m,t)+mat(t,m))+PEN[None,:,None]).min(1));rel=.67*core+.33*np.minimum(1,2.2*sk)
    return np.minimum.reduce([full,physical+.025,atten+.055,.18*full+.82*rel]),r@l.T,ink

J.fresh=fresh;J.proposal=proposal;J.valid=valid;J.features=features;J.distances=distances;J.WORST=.16;W.raster=raster;B.raster=raster;S.raster=raster
if __name__=='__main__':J.main()
