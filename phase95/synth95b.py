"""Phase 95 scale-correct feasibility, intentional relations and feature contribution."""
import argparse,copy,inspect
import numpy as np
import synth95 as M
Q=M.Q;F=M.F;H=M.H
old_fresh=Q.fresh;old_clean=M.clean;old_targeted=Q.targeted
Q.SCALES=Q.FLOORS.copy();Q.SCALES[9:11]=.16

def fresh(r):
    if r.random()<.45:return old_fresh(r)
    # Construct relationships before coordinates. Parallel/orthogonal/aligned
    # edges are exactly related by a common continuous frame, when selected.
    n=int(r.integers(2,9));p=[np.zeros(2)];e=[];faces=[];theta=r.uniform(0,2*np.pi);angles=theta+np.arange(8)*np.pi/4
    for k in range(1,n):
        j=k-1 if r.random()<.42 else int(r.integers(k));t=float(r.choice(angles)) if r.random()<.82 else r.uniform(0,2*np.pi);p.append(p[j]+r.uniform(3.5,9.)*np.array([np.cos(t),np.sin(t)]));e.append([j,k])
    p=np.array(p);p-=.5*(p.max(0)+p.min(0));size=np.ptp(p,axis=0);p*=min(r.uniform(7.,11.)/max(size[0],1),r.uniform(13.,22.)/max(size[1],1));p+=np.array([Q.A/2,Q.P/2])+r.uniform([-.8,-2.2],[.8,2.2]);
    if n>=3 and r.random()<.26:
        ids=np.argsort(np.arctan2(*(p-p.mean(0))[:,::-1].T)).tolist();faces=[{'ids':ids,'round':0.,'smooth':float(r.uniform(0,.4)),'wall':float(r.uniform(1.4,2.3)) if r.random()<.35 else 0.,'tension':float(r.choice([0.,r.uniform(.55,1.4)]))}];e=[] if r.random()<.7 else e[:int(r.integers(1,3))]
    if not faces and n>3 and r.random()<.28:
        # Disconnection is a real graph rewrite, not a predefined mark type.
        e.pop(int(r.integers(len(e))))
    w=np.clip(r.uniform(.95,2.45)+r.uniform(-.9,.9)*(p[:,1]-p[:,1].mean())/max(np.ptp(p[:,1]),1)+r.uniform(-.10,.10,n),.85,2.8)
    g=F.fill_curves({'p':p.tolist(),'w':w.tolist(),'e':e,'faces':faces,'round':0.,'cap':int(r.integers(2)),'curved':True},r)
    # Optional truly straight edges instead of compulsory bends at every joint.
    if r.random()<.6:g['bend']={k:0. for k in g['bend']};g['smooth']=[False]*n
    return g

def record(g):
    if g is None or not old_clean(g):return None
    try:
        z=Q.shape(g)
        if not Q.valid(z):return None
        # Every edge must make a visible contribution, not just pile more ink
        # onto a ring or junction. Redundant short overlapping primitives are
        # invalid constructions, not a restriction on silhouettes.
        if len(g['e'])>=3 or (g['faces'] and g['e']):
            for k,e in enumerate(g['e']):
                q=dict(g,e=g['e'][:k]+g['e'][k+1:]);other=Q.shape(q)
                if other is None:continue
                if z.difference(other).area<1.8:return None
        return Q.features(Q.raster(z))
    except (Q.GEOSException,ValueError):return None

def targeted(g,r,rad,structural,ch):
    if structural and r.random()<.45:return fresh(r)
    return old_targeted(g,r,rad,structural,ch)
Q.fresh=fresh;Q.targeted=targeted;Q.record=record
# Identical feasibility boundary, different numerical residual conditioning.
s=M.source.replace('dd[:,p[I],p[J]]/FLOORS[:,None]','1+(dd[:,p[I],p[J]]-FLOORS[:,None])/SCALES[:,None]').replace('dd[:,I,J]/FLOORS[:,None]','1+(dd[:,I,J]-FLOORS[:,None])/SCALES[:,None]').replace('dd/FLOORS[:,None,None]','1+(dd-FLOORS[:,None,None])/SCALES[:,None,None]')
exec(s,Q.__dict__)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--seed',type=int,default=95002);p.add_argument('--rounds',type=int,default=28);p.add_argument('--export',type=Q.Path);a=p.parse_args();Q.export(a.export) if a.export else Q.main(a.seed,a.rounds)
