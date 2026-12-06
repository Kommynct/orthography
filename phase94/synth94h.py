"""Topology-first graph construction; direct curves with variable-radius swept outlines."""
import argparse,copy
import numpy as np
from shapely.geometry import Polygon,Point
from shapely.ops import unary_union
import synth94g as G
Q=G.Q;F=G.F;old_shape=Q.shape;old_targeted=Q.targeted

def fresh(r):
    n=int(r.integers(2,9));cycle=n>=3 and r.random()<.46;faces=[];e=[]
    if cycle:
        t=np.arange(n)*2*np.pi/n+r.uniform(0,2*np.pi)+r.uniform(-.22,.22,n);rad=r.uniform(.7,1.3,n);p=np.stack([np.cos(t),np.sin(t)],1)*rad[:,None]*5
        if r.random()<.65:faces=[{'ids':list(range(n)),'round':0.,'smooth':float(r.uniform(.05,.5)),'wall':float(r.uniform(1.3,2.4)) if r.random()<.77 else 0.,'tension':float(r.choice([0.,r.uniform(.65,1.5)]))}]
        else:e=[[i,(i+1)%n] for i in range(n)]
    else:
        p=[np.zeros(2)];angle=r.uniform(0,2*np.pi)
        for k in range(1,n):
            j=k-1 if r.random()<.72 else int(r.integers(k));angle+=float(r.choice([0.,np.pi/2,-np.pi/2,np.pi/3,-np.pi/3,r.uniform(-2.,2.)]));p.append(p[j]+r.uniform(3.,8.)*np.array([np.cos(angle),np.sin(angle)]));e.append([j,k])
        p=np.array(p)
    # Rewrite the abstract graph before embedding. Attach additional arms or
    # connect existing vertices, allowing multiple independently sized cycles.
    for _ in range(int(r.integers(0,4))):
        n=len(p);j=int(r.integers(n));mode=int(r.integers(3))
        if mode==0 and n>=3:
            k=int(r.integers(n));pair=tuple(sorted((j,k)))
            if j!=k and pair not in {tuple(sorted(x)) for x in e}:e.append(list(pair))
        elif n<11:
            t=float(r.choice([r.uniform(0,2*np.pi),r.integers(8)*np.pi/4]));v=p[j]+r.uniform(4.5,9.)*np.array([np.cos(t),np.sin(t)]);p=np.vstack([p,v]);e.append([j,n])
    # Continuous embedding with optional exact alignment, never a fixed lattice.
    p=p-(p.min(0)+p.max(0))/2;size=r.uniform([4.,9.],[11.,21.]);p=p/np.maximum(np.ptp(p,axis=0),1.)*size+np.array([Q.A/2,Q.P/2])+r.uniform([-.65,-1.2],[.65,1.2]);n=len(p)
    w=np.clip(r.uniform(.95,2.3)+r.uniform(-.8,.8)*(p[:,1]-p[:,1].mean())/max(np.ptp(p[:,1]),1)+r.uniform(-.3,.3,n),.85,2.8);g={'p':p.tolist(),'w':w.tolist(),'e':e,'faces':faces,'round':float(r.uniform(0,.45)),'cap':int(r.integers(2)),'curved':True,'bend':{f'{min(a,b)}:{max(a,b)}':float(r.choice([0.,0.,r.uniform(-.39,.39)])) for a,b in e},'smooth':[bool(r.random()<.70) for _ in p]}
    return g

def shape(g):
    if not g.get('curved'):return old_shape(g)
    p=np.asarray(g['p']);w=np.asarray(g['w']);es=sorted({tuple(sorted(e)) for e in g['e']});adj=[[] for _ in p]
    for i,j in es:adj[i].append(j);adj[j].append(i)
    out=[];t=np.linspace(0,1,25)[:,None];bend=g['bend'];smooth=g['smooth']
    for i,j in es:
        a,b=p[i],p[j];d=b-a;L=np.linalg.norm(d)
        if L<.3:return None
        u=d/L;v=np.array([-u[1],u[0]]);k=bend.get(f'{i}:{j}',0.)
        def tangent(m):
            if len(adj[m])==2 and smooth[m]:
                z=F.unit(p[adj[m][1]]-p[adj[m][0]]);return z if z@u>=0 else -z
            return None
        ti=tangent(i);tj=tangent(j);c1=a+d/3+k*L*v if ti is None else a+ti*L/3;c2=b-d/3+k*L*v if tj is None else b-tj*L/3
        z=(1-t)**3*a+3*(1-t)**2*t*c1+3*(1-t)*t*t*c2+t**3*b;dv=3*(1-t)**2*(c1-a)+6*(1-t)*t*(c2-c1)+3*t*t*(b-c2);norm=np.linalg.norm(dv,axis=1)
        if norm.min()<1e-7:return None
        n=np.stack([-dv[:,1],dv[:,0]],1)/norm[:,None];ww=w[i]+(w[j]-w[i])*(3*t[:,0]**2-2*t[:,0]**3);a=z+n*ww[:,None];b=z-n*ww[:,None];poly=Polygon(np.concatenate([a,b[::-1]]))
        if not poly.is_valid:return None
        out.append(poly)
    for i,near in enumerate(adj):
        if near and (g['cap'] or len(near)>1):out.append(Point(p[i]).buffer(w[i],quad_segs=16))
    for f in g['faces']:
        q=old_shape(dict(g,e=[],faces=[f]))
        if q is None:return None
        out.append(q)
    if not out:return None
    z=unary_union(out);return z if z.is_valid and Q.parts(z) else None

def targeted(g,r,rad,structural,ch):
    if structural and r.random()<.37:return fresh(r)
    q=old_targeted(g,r,rad,structural,ch)
    if q is None:return None
    return F.fill_curves(q,r)
Q.fresh=fresh;Q.shape=shape;Q.targeted=targeted
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--seed',type=int,default=94008);p.add_argument('--rounds',type=int,default=35);p.add_argument('--export',type=Q.Path);a=p.parse_args();Q.export(a.export) if a.export else Q.main(a.seed,a.rounds)
