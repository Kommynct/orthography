"""Canonical graph variables and relation-preserving continuous embeddings."""
import argparse,copy
import numpy as np
import synth95c as C
Q=C.Q;M=C.M;B=C.B;F=M.F
base_record=Q.record;base_target=Q.targeted;base_fresh=Q.fresh

def canonical(g):
    if g is None:return None
    active=sorted({i for e in g['e'] for i in e}|{i for f in g['faces'] for i in f['ids']});n=len(g['p']);
    if not active:return None
    if len(active)==n:return g
    k={i:j for j,i in enumerate(active)};g['p']=[g['p'][i] for i in active];g['w']=[g['w'][i] for i in active];g['smooth']=[g['smooth'][i] for i in active]
    g['e']=[[k[i],k[j]] for i,j in g['e']];g['bend']={f'{k[i]}:{k[j]}':v for key,v in g['bend'].items() for i,j in [map(int,key.split(':'))] if i in k and j in k};
    for f in g['faces']:f['ids']=[k[i] for i in f['ids']]
    g['ties']=[[ax,[k[i] for i in ids if i in k]] for ax,ids in g.get('ties',[]) if sum(i in k for i in ids)>1];g['mirror']=[[k[i],k[j],ax] for i,j,ax in g.get('mirror',[]) if i in k and j in k];return g

def fresh(r):
    if r.random()<.35:return base_fresh(r)
    # Grow generic graph relations in a shared continuous frame. Nodes,
    # adjacency, faces, orientations, sizes and stroke widths are synthesized,
    # not catalogued. The frame may be aligned to the reading axes.
    n=int(r.integers(2,9));p=[np.zeros(2)];e=[];faces=[];theta=float(r.choice([0.,0.,0.,r.uniform(-.3,.3),r.uniform(0,np.pi/2)]));angles=theta+np.arange(8)*np.pi/4
    for k in range(1,n):
        j=k-1 if r.random()<.48 else int(r.integers(k));t=float(r.choice(angles)) if r.random()<.85 else r.uniform(0,2*np.pi);p.append(p[j]+r.uniform(3.5,10.)*np.array([np.cos(t),np.sin(t)]));e.append([j,k])
    p=np.array(p);p-=.5*(p.max(0)+p.min(0));size=np.ptp(p,axis=0);p*=min(r.uniform(7.,11.)/max(size[0],1),r.uniform(13.,22.)/max(size[1],1));p+=np.array([Q.A/2,Q.P/2])+r.uniform([-.6,-1.4],[.6,1.4]);
    if n>=3 and r.random()<.30:
        ids=np.argsort(np.arctan2(*(p-p.mean(0))[:,::-1].T)).tolist();faces=[{'ids':ids,'round':0.,'smooth':float(r.uniform(0,.35)),'wall':float(r.uniform(1.25,2.2)) if r.random()<.42 else 0.,'tension':float(r.choice([0.,r.uniform(.6,1.2)]))}];e=[] if r.random()<.78 else e[:int(r.integers(1,3))]
    elif n>3:
        if r.random()<.2:e.pop(int(r.integers(len(e))))
        elif r.random()<.3:
            es=[x for x in Q.planar(p) if tuple(sorted(x)) not in {tuple(sorted(y)) for y in e}]
            if es:e.append(list(es[int(r.integers(len(es)))]))
    w=np.clip(r.uniform(.95,2.55)+r.uniform(-.7,.7)*(p[:,1]-p[:,1].mean())/max(np.ptp(p[:,1]),1)+r.uniform(-.12,.12,n),.85,2.8)
    g=F.fill_curves({'p':p.tolist(),'w':w.tolist(),'e':e,'faces':faces,'round':0.,'cap':int(r.integers(2)),'curved':True},r)
    if r.random()<.7:g['bend']={k:0. for k in g['bend']};g['smooth']=[False]*n
    return canonical(g)

def record(g):
    return base_record(canonical(g))

def target(g,r,rad,structural,ch):
    if structural and r.random()<.42:return fresh(r)
    if r.random()<.15:
        # Whole-program continuous size/position change, retaining geometric
        # relations rather than introducing pointwise noise.
        q=copy.deepcopy(g);p=np.array(q['p']);z=Q.shape(q);a,b,c,d=z.bounds;center=np.array([(a+c)/2,(b+d)/2]);scale=float(np.exp(r.normal(.015,.09*rad)));p=center+(p-center)*scale+r.normal(0,.45*rad,2);q['p']=p.tolist();q['w']=(np.array(q['w'])*scale).clip(.85,2.8).tolist();return q
    return base_target(g,r,rad,structural,ch)
Q.fresh=fresh;Q.record=record;Q.targeted=target
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--seed',type=int,default=95004);p.add_argument('--rounds',type=int,default=24);p.add_argument('--export',type=Q.Path);a=p.parse_args();Q.export(a.export) if a.export else Q.main(a.seed,a.rounds)
