"""Direct graph synthesis with variable stroke mass and independent marks."""
import argparse,copy,json
from pathlib import Path
import numpy as np
from shapely.geometry import Polygon,Point,LineString
from shapely.ops import unary_union
import cairocffi as cairo
import search_v3 as V
import search as B
from search import A,P,S,CH,geometry,region

def shapes(g):
    p=np.array(g['points']);e=g['edges'];degree=np.bincount([i for a,b,k in e for i in (a,b)],minlength=len(p));out=[];junction={};cap=g.get('cap',0)
    for (i,j,k),q in zip(e,geometry(g)):
        z=S.samples(q,21);t=np.linspace(0,1,len(z));d=3*((1-t[:,None])**2*(q[1]-q[0])+2*t[:,None]*(1-t[:,None])*(q[2]-q[1])+t[:,None]**2*(q[3]-q[2]));d/=np.linalg.norm(d,axis=1,keepdims=True).clip(1e-8);normal=np.column_stack([-d[:,1],d[:,0]])
        w=g['width']*(1+g.get('contrast',0)*np.cos(2*(np.arctan2(d[:,1],d[:,0])-g.get('angle',0)))+g.get('taper',0)*(z[:,1]-P/2)/(P/2));r=np.clip(w/2,.65,3.15);zz=z.copy()
        if cap==2:
            if degree[i]==1:zz[0]-=d[0]*r[0]
            if degree[j]==1:zz[-1]+=d[-1]*r[-1]
        poly=Polygon(np.concatenate([zz+normal*r[:,None],(zz-normal*r[:,None])[::-1]]))
        if not poly.is_valid:return None
        out.append(poly)
        for k,rr in ((i,r[0]),(j,r[-1])):
            if degree[k]>1 or cap==0:junction[k]=max(junction.get(k,0),float(rr))
    disks=[Point(p[i]).buffer(r,quad_segs=12) for i,r in junction.items()];reg=region(g);fill=[]
    if reg:
        f=Polygon(np.concatenate([S.samples(q) for q in reg]));
        if not f.is_valid:return None
        fill.append(f)
    marks=[Point(x,y).buffer(r,quad_segs=16) for x,y,r in g.get('marks',[])]
    return out,disks,fill,marks

def raster(g,A=A,scale=2):
    z=shapes(g);w,h=round(A*scale),round(P*scale);s=cairo.ImageSurface(cairo.FORMAT_A8,w,h);c=cairo.Context(s);c.scale(scale,scale);c.set_source_rgba(1,1,1,1)
    if z:
        for poly in sum((list(x) for x in z),[]):
            p=np.asarray(poly.exterior.coords);c.move_to(*p[0]);
            for v in p[1:]:c.line_to(*v)
            c.close_path();c.fill()
    s.flush();return np.frombuffer(s.get_data(),np.uint8).reshape(h,s.get_stride())[:,:w].copy().astype(np.float32)/255

def valid(g,initial=False):
    if not g['edges'] or len(g['edges'])>15 or len(g['points'])>15:return False
    q=geometry(g);l=[LineString(S.samples(v,18)) for v in q];e=g['edges'];z=shapes(g)
    if z is None:return False
    out,disks,fill,marks=z
    for i,(a,b,k) in enumerate(e):
        if not l[i].is_simple or l[i].length<2.3:return False
        for j,(c,d,k) in enumerate(e[:i]):
            shared={a,b}&{c,d}
            if not shared:
                if out[i].distance(out[j])<.75:return False
            else:
                if len(shared)!=1 or l[i].crosses(l[j]):return False
                v=next(iter(shared));x=np.asarray(l[i].coords);y=np.asarray(l[j].coords);u=x[1]-x[0] if a==v else x[-2]-x[-1];t=y[1]-y[0] if c==v else y[-2]-y[-1];
                if u@t/max(np.linalg.norm(u)*np.linalg.norm(t),1e-8)>.85:return False
    body=unary_union(out+disks+fill)
    for i,m in enumerate(marks):
        if body.distance(m)<1.35 or any(m.distance(n)<1.35 for n in marks[:i]):return False
    ink=unary_union([body]+marks);x,y,X,Y=ink.bounds
    if x<.6 or X>A-.6 or y<2.1 or Y>P-2.1:return False
    if not (10 if initial else 36)<=ink.area<=185 or (not initial and (X-x<3 or Y-y<5)):return False
    parts=[ink] if ink.geom_type=='Polygon' else list(ink.geoms)
    return len(parts)<=4 and all(p.area>=6.5 and all(Polygon(h).area>=5.5 for h in p.interiors) for p in parts)

def addmark(g,r):
    for _ in range(8):
        q=copy.deepcopy(g);q.setdefault('marks',[]).append([*r.uniform([2.3,4.5],[A-2.3,P-4.5]),float(r.uniform(1.5,2.5))]);
        if valid(q,True):return q
    return g

def rewrite(g,r,op=None):
    op=int(r.integers(25)) if op is None else op
    if op<17:return V.rewrite(g,r,op)
    q=copy.deepcopy(g)
    if op==17:return addmark(q,r)
    if op==18:
        if q.get('marks'):q['marks'].pop(int(r.integers(len(q['marks']))))
    elif op==19:q['cap']=int(r.integers(3))
    elif op==20:q['contrast']=float(np.clip(q.get('contrast',0)+r.normal(0,.22),-.68,.68))
    elif op==21:q['taper']=float(np.clip(q.get('taper',0)+r.normal(0,.3),-.9,.9))
    elif op==22:q['angle']=float(q.get('angle',0)+r.normal(0,.6))
    elif op==23:q['width']=float(np.clip(q['width']+r.normal(0,.65),1.6,5.5))
    elif q.get('marks'):
        j=int(r.integers(len(q['marks'])));q['marks'][j]=(np.array(q['marks'][j])+r.normal(0,[.8,.8,.18])).tolist();q['marks'][j][2]=float(np.clip(q['marks'][j][2],1.5,2.7))
    return q

def fresh(r):
    p=r.uniform([4,7],[A-4,P-7]);t=r.uniform(0,2*np.pi);d=r.uniform(3.5,10)*np.array([np.cos(t),np.sin(t)]);g={'points':[(p-d/2).tolist(),(p+d/2).tolist()],'edges':[[0,1,float(r.uniform(-.45,.45)) if r.random()<.3 else 0.]],'width':float(r.uniform(1.8,5.1)),'smooth':[],'filled':False,'cap':int(r.integers(3)),'contrast':float(r.uniform(-.65,.65)),'angle':float(r.uniform(0,np.pi)),'taper':float(r.uniform(-.8,.8)),'marks':[]}
    if r.random()<.45:
        n=int(r.integers(3,7));t=np.arange(n)*2*np.pi/n+r.uniform(0,2*np.pi);rad=r.uniform([2.5,2.8],[4.7,7]);p=np.array([A/2,r.uniform(8,P-8)])+rad*np.stack([np.cos(t),np.sin(t)],1);g['points']=p.tolist();g['edges']=[[i,(i+1)%n,0.] for i in range(n)];g['smooth']=list(range(n)) if r.random()<.6 else [];g['filled']=bool(r.random()<.48)
    if not valid(g,True):return None
    for _ in range(int(r.integers(1,6))):
        for k in range(4):
            q=rewrite(g,r,int(r.choice([0,0,1,2,5,10,10,11,12,14,15,16,17,17,19,23])));
            if valid(q,True):g=q;break
    if r.random()<.38:g=addmark(g,r)
    if r.random()<.18:g=addmark(g,r)
    return g if valid(g) else None

def features(a):return V.features(a)
def distances(f,bank):
    if not bank:return np.empty(0)
    v,p,(m,t,l)=f;vs=np.stack([b[0] for b in bank]);ps=np.stack([b[1] for b in bank]);pen=V.PEN.copy();pen[8]=.14
    a=(1-v@vs[:,0].T+pen[:,None]).min(0);b=(1-np.einsum('nvd,d->nv',vs,v[0])+pen).min(1);opt=np.minimum(a,b)
    ms,ts,ls=(np.stack([b[2][i] for b in bank]) for i in range(3));ch1=.5*(m@ts[:,0].T+t@ms[:,0].T);ch2=.5*(np.einsum('nvd,d->nv',ms,t[0])+np.einsum('nvd,d->nv',ts,m[0]));ch=np.minimum((ch1+pen[:,None]).min(0),(ch2+pen).min(1));lm1=(1-l@ls[:,0].T+pen[:,None]).min(0);lm2=(1-np.einsum('nvd,d->nv',ls,l[0])+pen).min(1)
    struct=np.minimum(1.45*ch,np.minimum(lm1,lm2)*1.4);return np.minimum.reduce([opt,1-ps@p,.60*opt+.40*struct])

def main():
    p=argparse.ArgumentParser();p.add_argument('--seed',type=int,default=92006);p.add_argument('--attempts',type=int,default=40);p.add_argument('--steps',type=int,default=65);args=p.parse_args();g,a,meta=B.search(args.seed,args.attempts,args.steps);out=Path(__file__).parent/str(args.seed);out.mkdir(exist_ok=True);(out/'checkpoint.json').write_text(json.dumps({'g':g,'meta':meta}));import assign;g,arr,am=assign.assign(g,a);meta['assignment']=am;B.export(g,out,meta)
B.fresh=fresh;B.valid=valid;B.rewrite=rewrite;B.features=features;B.distances=distances;B.raster=raster;S.raster=raster
if __name__=='__main__':main()
