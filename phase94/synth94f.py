"""Native cubic edges and periodic smooth contours, with shared tangents."""
import argparse,copy
import numpy as np
from shapely.geometry import Polygon,Point
from shapely.ops import unary_union
import synth94e as E
Q=E.Q;old_shape=Q.shape;old_fresh=Q.fresh;old_targeted=Q.targeted

def unit(v):return v/max(np.linalg.norm(v),1e-9)
def shape(g):
    if not g.get('curved'):return old_shape(g)
    p=np.asarray(g['p']);w=np.asarray(g['w']);es=sorted({tuple(sorted(e)) for e in g['e']});adj=[[] for _ in p]
    for i,j in es:adj[i].append(j);adj[j].append(i)
    out=[];bend=g['bend'];smooth=g['smooth'];ts=np.linspace(0,1,17)[:,None]
    for i,j in es:
        a,b=p[i],p[j];d=b-a;L=np.linalg.norm(d)
        if L<1e-6:return None
        u=d/L;v=np.array([-u[1],u[0]]);k=bend.get(f'{i}:{j}',0.)
        def tangent(m):
            if len(adj[m])==2 and smooth[m]:
                z=unit(p[adj[m][1]]-p[adj[m][0]]);return z if z@u>=0 else -z
            return None
        ti=tangent(i);tj=tangent(j);c1=a+d/3+k*L*v if ti is None else a+ti*L/3;c2=b-d/3+k*L*v if tj is None else b-tj*L/3
        t=ts;z=(1-t)**3*a+3*(1-t)**2*t*c1+3*(1-t)*t*t*c2+t**3*b
        ww=w[i]+(w[j]-w[i])*(3*t[:,0]**2-2*t[:,0]**3)
        for k in range(len(z)-1):
            aa,bb=z[k:k+2];vv=unit(bb-aa);nn=np.array([-vv[1],vv[0]]);out.append(Polygon([aa+nn*ww[k],bb+nn*ww[k+1],bb-nn*ww[k+1],aa-nn*ww[k]]))
        for k,(x,rr) in enumerate(zip(z,ww)):
            if 0<k<len(z)-1 or g['cap'] or len(adj[i if k==0 else j])>1:out.append(Point(x).buffer(rr,quad_segs=8))
    for f in g['faces']:
        if 'tension' not in f:
            z=old_shape(dict(g,e=[],curved=False,faces=[f]));
            if z is None:return None
        else:
            a=p[f['ids']];pts=[];t=ts;strength=f['tension']
            for i in range(len(a)):
                b=a[(i+1)%len(a)];c1=a[i]+strength*(b-a[i-1])/6;c2=b-strength*(a[(i+2)%len(a)]-a[i])/6;pts.extend(((1-t)**3*a[i]+3*(1-t)**2*t*c1+3*(1-t)*t*t*c2+t**3*b)[:-1])
            z=Polygon(pts)
            if not z.is_valid or z.is_empty:return None
            if f['wall']:
                h=z.buffer(-f['wall']);
                if len(Q.parts(h))!=1:return None
                z=z.difference(h)
        out.append(z)
    if not out:return None
    z=unary_union(out);return z if z.is_valid and Q.parts(z) else None

def fill_curves(g,r):
    if g is None:return None
    n=len(g['p']);g.setdefault('curved',bool(r.random()<.68));g.setdefault('bend',{});g.setdefault('smooth',[])
    while len(g['smooth'])<n:g['smooth'].append(bool(r.random()<.6))
    if g['curved']:
        for i,j in sorted({tuple(sorted(e)) for e in g['e']}):
            k=f'{i}:{j}'
            if k not in g['bend']:g['bend'][k]=float(r.choice([0.,r.uniform(-.43,.43),r.uniform(-.43,.43)]))
        for f in g['faces']:
            if 'tension' not in f and r.random()<.72:f['tension']=float(r.uniform(.55,1.6))
    return g

def fresh(r):return fill_curves(old_fresh(r),r)
def targeted(g,r,rad,structural,ch):
    if r.random()<.19 and g.get('curved'):
        q=copy.deepcopy(g)
        if q['bend'] and r.random()<.6:
            k=list(q['bend'])[int(r.integers(len(q['bend'])))];q['bend'][k]=float(np.clip(q['bend'][k]+r.normal(0,.12*rad),-.52,.52))
        elif q['faces']:
            f=q['faces'][int(r.integers(len(q['faces'])))];f['tension']=float(np.clip(f.get('tension',1)+r.normal(0,.25*rad),0,1.8))
        else:q['smooth'][int(r.integers(len(q['smooth'])))]=not q['smooth'][int(r.integers(len(q['smooth'])))]
        return q
    return fill_curves(old_targeted(g,r,rad,structural,ch),r)
Q.shape=shape;Q.fresh=fresh;Q.targeted=targeted
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--seed',type=int,default=94006);p.add_argument('--rounds',type=int,default=38);p.add_argument('--export',type=Q.Path);a=p.parse_args();Q.export(a.export) if a.export else Q.main(a.seed,a.rounds)
