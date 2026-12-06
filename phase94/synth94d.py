"""Optional exact alignment constraints and varied planar graph/region programs."""
import argparse
import numpy as np
from scipy.spatial import ConvexHull
import synth94c as C
Q=C.Q;B=C.B
previous_fresh=Q.fresh;previous_rewrite=Q.rewrite

def align(g,r):
    p=np.array(g['p']);n=len(p);ties=[]
    if n<3:return g
    # Discover/rewrite relations as continuous variables, not a fixed grid.
    for axis in (0,1):
        if r.random()<.8:
            order=np.argsort(p[:,axis]);d=np.diff(p[order,axis]);groups=[];a=0
            for k,dx in enumerate(d):
                if dx>r.uniform(.7,2.9):groups.append(order[a:k+1]);a=k+1
            groups.append(order[a:]);
            for ids in groups:
                if len(ids)>1:
                    p[ids,axis]=np.mean(p[ids,axis]);ties.append([axis,ids.tolist()])
    if len(np.unique(p.round(6),axis=0))!=n:return g
    g['p']=p.tolist();g['ties']=ties
    # Edges arise from the new embedding, and are allowed to form cycles.
    es=Q.planar(p)
    if not es:return None
    if g['e']:
        count=min(len(es),len(g['e']));g['e']=[list(es[int(i)]) for i in r.choice(len(es),count,replace=False)]
    return g

def fresh(r):
    g=previous_fresh(r)
    if g is None:return None
    if r.random()<.62:g=align(g,r)
    if g is None:return None
    # Intentional contrast may be constant over an entire path or vary coherently.
    if r.random()<.45:
        p=np.array(g['p']);ax=int(r.integers(2));v=p[:,ax];g['w']=(r.uniform(.95,2.5)+r.uniform(-.65,.65)*(v-v.mean())/max(np.ptp(v),1)).tolist()
    return g

def rewrite(g,r,rad,structural):
    if structural and r.random()<.24:return fresh(r)
    q=previous_rewrite(g,r,rad,structural)
    if q is None:return None
    p=np.array(q['p']);ties=q.get('ties',[])
    if structural and ties and r.random()<.13:ties.pop(int(r.integers(len(ties))))
    for ax,ids in ties:p[ids,ax]=p[ids,ax].mean()
    q['p']=p.tolist();return q
Q.fresh=fresh;Q.rewrite=rewrite
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--seed',type=int,default=94004);p.add_argument('--rounds',type=int,default=55);p.add_argument('--export',type=Q.Path);a=p.parse_args();Q.export(a.export) if a.export else Q.main(a.seed,a.rounds)
