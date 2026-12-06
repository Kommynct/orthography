"""Clearance-aware incremental graph growth; no glyph seeds or fixed families."""
import argparse,copy
import numpy as np
from shapely.geometry import LineString
import synth95d as D
Q=D.Q;M=D.M;F=M.F
basefresh=Q.fresh;basetarget=Q.targeted

def bounded(z):
    if z is None or not z.is_valid:return False
    x,y,X,Y=z.bounds
    if x<.65 or X>Q.A-.65 or y<2.1 or Y>Q.P-2.1 or z.area>205:return False
    ps=Q.parts(z)
    if not ps:return False
    for j,p in enumerate(ps):
        if p.area<8 or any(p.distance(q)<1.1 for q in ps[:j]):return False
        core=p.buffer(-.5)
        if len(Q.parts(core))!=1 or core.area<.26*p.area:return False
        for h in p.interiors:
            from shapely.geometry import Polygon
            q=Polygon(h)
            if q.area<7 or q.buffer(-.65).is_empty:return False
    return True

def fresh(r):
    if r.random()<.37:return basefresh(r)
    # Build in physical cell units; all new strokes must occupy meaningful,
    # available space. An operation can add a branch, extend a path, close a
    # cycle, add a separate component, or fill an enclosed face.
    w=float(r.uniform(1.05,2.25));theta=float(r.choice([0.,0.,r.uniform(-.25,.25),r.uniform(0,np.pi/2)]));angles=theta+np.arange(8)*np.pi/4
    for _ in range(10):
        p0=r.uniform([3.1,6.],[Q.A-3.1,Q.P-6.]);a=float(r.choice(angles));p1=p0+r.uniform(7.,14.)*np.array([np.cos(a),np.sin(a)]);g={'p':[p0.tolist(),p1.tolist()],'w':[w,w],'e':[[0,1]],'faces':[],'round':0.,'cap':int(r.integers(2)),'curved':True,'bend':{'0:1':float(r.choice([0.,0.,r.uniform(-.28,.28)]))},'smooth':[False,False]};z=Q.shape(g)
        if bounded(z):break
    else:return basefresh(r)
    # Requested complexity is a proposal parameter, not a final quota.
    steps=int(r.integers(1,7))
    for step in range(steps):
        for _ in range(9):
            q=copy.deepcopy(g);p=np.array(q['p']);n=len(p);mode=int(r.choice([0,0,0,0,1,1,2,3]));j=int(r.integers(n))
            if mode==0 and n<12:
                a=float(r.choice(angles)) if r.random()<.84 else r.uniform(0,2*np.pi);v=p[j]+r.uniform(4.3,12.)*np.array([np.cos(a),np.sin(a)]);q['p'].append(v.tolist());q['w'].append(float(np.clip(q['w'][j]+r.normal(0,.32),.95,2.6)));q['e'].append([j,n]);q['smooth'].append(False);q['bend'][f'{j}:{n}']=float(r.choice([0.,0.,0.,r.uniform(-.25,.25)]))
            elif mode==1 and n>=3:
                k=int(r.integers(n));e=tuple(sorted([j,k]));
                if j==k or e in {tuple(sorted(x)) for x in q['e']} or np.linalg.norm(p[j]-p[k])<4.:continue
                q['e'].append(list(e));q['bend'][f'{e[0]}:{e[1]}']=0.
            elif mode==2 and n<10:
                a=r.uniform([2.8,5.],[Q.A-2.8,Q.P-5.]);t=float(r.choice(angles));b=a+r.uniform(3.5,8.)*np.array([np.cos(t),np.sin(t)]);ww=float(r.uniform(.95,2.0));q['p'] += [a.tolist(),b.tolist()];q['w'] += [ww,ww];q['e'].append([n,n+1]);q['smooth'] += [False,False];q['bend'][f'{n}:{n+1}']=0.
            elif mode==3 and n>=3:
                # Construct a direct filled face from a connected subset of
                # vertices, replace redundant boundary strokes.
                ids=np.argsort(np.arctan2(*(p-p.mean(0))[:,::-1].T)).tolist();q['faces']=[{'ids':ids,'round':0.,'smooth':float(r.uniform(0,.35)),'wall':float(r.uniform(1.25,2.3)) if r.random()<.32 else 0.,'tension':float(r.choice([0.,r.uniform(.6,1.2)]))}];q['e']=[] if r.random()<.75 else q['e'][:1]
            else:continue
            try:new=Q.shape(q)
            except (Q.GEOSException,ValueError):continue
            if not bounded(new):continue
            if new.symmetric_difference(z).area<max(5.,.07*z.area):continue
            if mode in (0,1,2) and new.difference(z).area<5.:continue
            g,z=q,new;break
    return D.canonical(g)

def targeted(g,r,rad,structural,ch):
    if structural and r.random()<.5:return fresh(r)
    return basetarget(g,r,rad,structural,ch)
Q.fresh=fresh;Q.targeted=targeted
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--seed',type=int,default=95005);p.add_argument('--rounds',type=int,default=18);p.add_argument('--export',type=Q.Path);a=p.parse_args();Q.export(a.export) if a.export else Q.main(a.seed,a.rounds)
