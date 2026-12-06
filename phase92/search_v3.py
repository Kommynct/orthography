"""Counterexample-directed structural construction with expanded graph operations."""
import sys,copy,math,json,argparse
from pathlib import Path
import numpy as np
from shapely.geometry import LineString,Polygon
from shapely.ops import unary_union
from scipy.ndimage import label
import search as B
from search import A,P,CH,S,geometry,raster,region,structural
oldrewrite=B.rewrite

def graph_valid(g,A=A):
    e=g['edges'];r=g.get('width',2)/2
    if not e or len(g['points'])>15 or len(e)>17:return False
    q=geometry(g);z=[S.samples(v,25) for v in q];p=np.concatenate(z);l=[LineString(v) for v in z]
    if np.any(p.min(0)<[r+.55,r+2.4]) or np.any(p.max(0)>[A-r-.55,P-r-2.4]):return False
    if any(np.linalg.norm(v[0]-v[-1])<2.75 or not t.is_simple for v,t in zip(z,l)):return False
    for i,(a,b,k) in enumerate(e):
        for j,(c,d,k) in enumerate(e[:i]):
            shared={a,b}&{c,d}
            if not shared:
                if l[i].distance(l[j])<2*r+.45:return False
            else:
                if len(shared)!=1:return False
                v=next(iter(shared));u=z[i][1]-z[i][0] if a==v else z[i][-2]-z[i][-1];t=z[j][1]-z[j][0] if c==v else z[j][-2]-z[j][-1]
                if u@t/max(np.linalg.norm(u)*np.linalg.norm(t),1e-9)>.81:return False
                v=l[i].intersection(l[j]);
                if v.geom_type!='Point' or v.distance(LineString([g['points'][a],g['points'][b]]))>1e-6:return False
    ink=unary_union([v.buffer(r,quad_segs=8) for v in l]);parts=[ink] if ink.geom_type=='Polygon' else list(ink.geoms)
    return all(q.area>=7 and all(Polygon(h).area>=5 for h in q.interiors) for q in parts)
S.valid=graph_valid

def valid(g):
    if not graph_valid(g):return False
    reg=region(g)
    if reg and not Polygon(np.concatenate([S.samples(q) for q in reg])).is_valid:return False
    a=raster(g);y,x=np.where(a>.5);return 65<=a.sum()/4<=165 and np.ptp(x)>=12 and np.ptp(y)>=14

def rewrite(g,r,op=None):
    op=int(r.integers(17)) if op is None else op
    if op<12:return oldrewrite(g,r,op)
    g=copy.deepcopy(g);p=g['points'];e=g['edges'];n=len(p);degree=np.bincount([v for i,j,k in e for v in (i,j)],minlength=n)
    if op in (12,13):
        # Split then branch: explicit shared node, no overlaid duplicate strokes.
        k=int(r.integers(len(e)));i,j,_=e.pop(k);a,b=np.array(p[i]),np.array(p[j]);q=(a+b)/2;v=b-a;v=np.array([-v[1],v[0]])/np.linalg.norm(v);tip=q+v*r.choice([-1,1])*r.uniform(3.4,7.5);p.extend([q.tolist(),tip.tolist()]);e.extend([[i,n,0.],[n,j,0.],[n,n+1,0.]])
    elif op in (14,15):
        # Attach a cycle at an existing node, or construct a separate cycle.
        attach=op==14;ids=np.where((degree>0)&(degree<=2))[0];
        if attach and not len(ids):return g
        i=int(r.choice(ids)) if attach else None;k=int(r.integers(3,6));t=np.arange(k)*2*np.pi/k+r.uniform(0,2*np.pi);rad=r.uniform([2.7,3],[4.5,5.1]);q=rad*np.stack([np.cos(t),np.sin(t)],1)
        if attach:q+=np.array(p[i])-q[0];nodes=[i]+list(range(n,n+k-1));p.extend(q[1:].tolist())
        else:q+=r.uniform([4.2,7],[10.8,22]);nodes=list(range(n,n+k));p.extend(q.tolist())
        e.extend([[a,b,0.] for a,b in zip(nodes,nodes[1:]+nodes[:1])]);
        if r.random()<.65:g['smooth'].extend(nodes)
    else:
        # Shorten or extend a terminal edge without disturbing shared junction.
        ids=np.where(degree==1)[0]
        if len(ids):
            i=int(r.choice(ids));j=next(b if a==i else a for a,b,k in e if i in (a,b));p[i]=(np.array(p[j])+(np.array(p[i])-p[j])*r.uniform(.65,1.5)).tolist()
    return g

def fresh(r):
    p=r.uniform([3.5,6],[11.5,23]);t=r.uniform(0,2*np.pi);d=r.uniform(4.5,10)*np.array([np.cos(t),np.sin(t)]);g={'points':[p.tolist(),(p+d).tolist()],'edges':[[0,1,0.]],'width':float(r.uniform(2.,3.1)),'smooth':[],'filled':False}
    if r.random()<.4:
        k=int(r.integers(3,7));t=np.arange(k)*2*np.pi/k+r.uniform(0,2*np.pi);rad=r.uniform([3,3],[5.2,6.5]);p=np.array([A/2,r.uniform(8,21)])+rad*np.stack([np.cos(t),np.sin(t)],1);g['points']=p.tolist();g['edges']=[[i,(i+1)%k,0.] for i in range(k)];g['smooth']=list(range(k)) if r.random()<.6 else [];g['filled']=bool(r.random()<.15)
    if not graph_valid(g):return None
    for _ in range(int(r.integers(2,10))):
        for k in range(10):
            q=rewrite(g,r,int(r.choice([0,0,1,2,5,10,11,12,13,14,15,16])));
            if graph_valid(q):g=q;break
    p=np.array(g['points']);p+=np.array([A/2,P/2])-(p.min(0)+p.max(0))/2;g['points']=p.tolist();return g

# Partial loss is a within-identity recognition inequality, not just separation
# between the damaged glyph and other undamaged glyphs.
PEN=np.array([0,0,0,0,0,.07,.07,.07,.04,.04,.04,.075,.075])
def features(a):
    n=S.normalized(a);phys=S.cell(a);lab,k=label(a>.4);m=np.bincount(lab.ravel());m[0]=0;core=S.normalized(a*(lab==m.argmax()));views=np.stack([n,S.transform(n,-18),S.transform(n,18),S.transform(n,0,.83,1.12),S.transform(n,0,1.13,.86),n[:,::-1],n[::-1],n[::-1,::-1],core,S.transform(n,-45),S.transform(n,45),np.rot90(n),np.rot90(n,-1)]);return S.feat(views),S.feat(phys[None])[0],structural(views)

def distances(f,bank):
    if not bank:return np.empty(0)
    v,p,(m,t,l)=f;vs=np.stack([b[0] for b in bank]);ps=np.stack([b[1] for b in bank]);a=(1-v@vs[:,0].T+PEN[:,None]).min(0);b=(1-np.einsum('nvd,d->nv',vs,v[0])+PEN).min(1)
    ms,ts,ls=(np.stack([b[2][i] for b in bank]) for i in range(3));ch1=.5*(m@ts[:,0].T+t@ms[:,0].T);ch2=.5*(np.einsum('nvd,d->nv',ms,t[0])+np.einsum('nvd,d->nv',ts,m[0]));ch=np.minimum((ch1+PEN[:,None]).min(0),(ch2+PEN).min(1));lm1=(1-l@ls[:,0].T+PEN[:,None]).min(0);lm2=(1-np.einsum('nvd,d->nv',ls,l[0])+PEN).min(1)
    core=np.minimum(v[8]@v[0]-vs[:,0]@v[8],np.einsum('nd,nd->n',vs[:,8],vs[:,0])-vs[:,8]@v[0]);return np.minimum.reduce([a,b,1-ps@p,1.45*ch,np.minimum(lm1,lm2)*1.4,core+.04])

# Install only generation-time overrides. Export remains exact same route.
B.fresh=fresh;B.valid=valid;B.rewrite=rewrite;B.features=features;B.distances=distances
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--seed',type=int,default=92005);p.add_argument('--attempts',type=int,default=100);p.add_argument('--steps',type=int,default=150);args=p.parse_args();g,a,meta=B.search(args.seed,args.attempts,args.steps);out=Path(__file__).parent/str(args.seed);out.mkdir(exist_ok=True);(out/'checkpoint.json').write_text(json.dumps({'g':g,'meta':meta}));B.export(g,out,meta)
