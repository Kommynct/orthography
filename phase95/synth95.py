"""Joint graph synthesis: ungated motifs, nuisance margins and clean junctions."""
import argparse,copy,inspect,sys
from pathlib import Path
import numpy as np
from scipy.ndimage import label,gaussian_filter,shift
from scipy.spatial import distance
from skimage.measure import find_contours
from skimage.morphology import skeletonize
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'phase94'))
import synth94h as H
Q=H.Q;S=Q.S;F=H.F
old_fresh=Q.fresh;old_targeted=Q.targeted;old_valid=Q.valid;old_features=Q.features;old_matrices=Q.matrices
T=np.triu_indices(16,1)
Q.FLOORS=np.r_[Q.FLOORS,.075,.012,.012,.018].astype(np.float32)
Q.CHANNELS+=['ungated skeleton silhouette','position recognition margin','physical offset margin','relative path correspondence'];Q.CHANNELS[4]='all-counter chord correspondence'
def holes(a):
    mask=np.pad(gaussian_filter(S.normalized(a),.45)>.39,1);lab,k=label(~mask);out=[]
    for i in range(1,k+1):
        if i==lab[0,0]:continue
        cs=find_contours((lab==i).astype(float),.5)
        if not cs:continue
        p=max(cs,key=len);t=np.r_[0,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))];u=np.arange(16)*t[-1]/16
        v=np.stack([np.interp(u,t,p[:,j]) for j in range(2)],1);d=distance.cdist(v,v)/max(t[-1],1e-6);sig=[]
        for j in range(16):
            z=np.roll(np.roll(d,j,axis=0),j,axis=1);sig.extend([z[T],z[::-1,::-1][T]])
        out.append(np.asarray(sig,dtype=np.float32))
    return out
def features(a):
    f=old_features(a);n=S.normalized(a);p=S.cell(a);sk=skeletonize(gaussian_filter(n,.45)>.39).astype(np.float32)
    rot=np.stack([S.transform(sk,t) for t in Q.ANGLES]+[S.transform(sk[:,::-1],t) for t in Q.ANGLES]);off=[(0,0),(2,-2),(-2,2),(2,2),(-2,-2),(1.3,0),(-1.3,0),(0,1.3),(0,-1.3)]
    return (*f,holes(a),S.feat(rot),S.feat(np.stack([shift(n,t,order=1) for t in off])),S.feat(np.stack([shift(p,t,order=1) for t in off])))
def all_counter(h):
    n=len(h);d=np.full((n,n),Q.FLOORS[4],dtype=np.float32);owner=np.repeat(np.arange(n),[len(x) for x in h]);
    if not len(owner):return d
    v=np.stack([x for y in h for x in y]);k=len(v);u=np.sqrt(np.maximum(distance.cdist(v.reshape(-1,v.shape[-1]),v[:,0],'sqeuclidean'),0)/v.shape[-1]).reshape(k,32,k).min(1);u=np.minimum(u,u.T);d[np.ix_(np.unique(owner),np.unique(owner))]=np.inf;np.minimum.at(d,(owner[:,None],owner[None,:]),u);return d
def matrices(f):
    dd,cc,ink=old_matrices([x[:-4] for x in f]);sk,v,w=map(np.stack,zip(*[x[-3:] for x in f]));n=len(f);dd[4]=all_counter([x[-4] for x in f])
    def dist(x):
        d=(1-(x.reshape(-1,x.shape[-1])@x[:,0].T).reshape(n,x.shape[1],n)).min(1);return np.maximum(0,np.minimum(d,d.T))
    def margin(x):
        z=(x.reshape(-1,x.shape[-1])@x[:,0].T).reshape(n,x.shape[1],n);own=z[np.arange(n),:,np.arange(n)];m=(own[:,:,None]-z).min(1);return np.minimum(m,m.T)
    p,rev,stat=map(np.stack,zip(*[x[3:6] for x in f]));d=np.sqrt(np.minimum(distance.cdist(p,p,'sqeuclidean'),distance.cdist(p,rev,'sqeuclidean'))/p.shape[-1]);d=np.minimum(d,d.T)
    d+=.012*np.abs(stat[:,0,None]-stat[None,:,0])+.018*np.abs(stat[:,1,None]-stat[None,:,1])+.018*np.minimum(1,np.abs(stat[:,2,None]-stat[None,:,2]))+.035*np.abs(stat[:,3,None]-stat[None,:,3])
    return np.concatenate([dd,dist(sk)[None],margin(v)[None],margin(w)[None],d[None]]),cc,ink
def clean(g):
    p=np.asarray(g['p']);w=np.asarray(g['w'])
    for a,b in g['e']:
        L=np.linalg.norm(p[a]-p[b]);
        if L<2.2 or abs(w[a]-w[b])>.42*L:return False
    return True
def valid(z):
    if not old_valid(z):return False
    raw=Q.raster(z,2).reshape(29,2,15,2).mean((1,3));blur=gaussian_filter(raw,1.2)
    if np.max(blur)<.50 or np.linalg.norm(gaussian_filter(raw,2.5))<2.4:return False
    closed=z.buffer(.72).buffer(-.72)
    return closed.difference(z).area<=max(3.0,.065*z.area)
def fresh(r):
    if r.random()<.40:return old_fresh(r)
    n=int(r.integers(2,8));p=[np.zeros(2)];e=[];faces=[];angle=r.uniform(0,2*np.pi)
    for k in range(1,n):
        j=k-1 if r.random()<.5 else int(r.integers(k));angle+=float(r.choice([0.,np.pi/2,-np.pi/2,r.uniform(-2,2)]));p.append(p[j]+r.uniform(4.,9.)*np.array([np.cos(angle),np.sin(angle)]))
        if k!=2 or r.random()>.14:e.append([j,k])
    p=np.array(p);p=(p-(p.min(0)+p.max(0))/2)/np.maximum(np.ptp(p,axis=0),1.)*r.uniform([4.,10.],[11.,22.])+np.array([Q.A/2,Q.P/2]);
    if n>=3 and r.random()<.40:
        ids=np.argsort(np.arctan2(*(p-p.mean(0))[:,::-1].T)).tolist();faces=[{'ids':ids,'round':0.,'smooth':float(r.uniform(0,.45)),'wall':float(r.uniform(1.4,2.4)) if r.random()<.35 else 0.,'tension':float(r.uniform(0,1.2))}]
        if r.random()<.55:e=[]
    w=np.clip(r.uniform(1.,2.6)+r.uniform(-.7,.7)*(p[:,1]-p[:,1].mean())/max(np.ptp(p[:,1]),1)+r.uniform(-.16,.16,n),.85,2.8)
    return F.fill_curves({'p':p.tolist(),'w':w.tolist(),'e':e,'faces':faces,'round':float(r.uniform(0,.35)),'cap':int(r.integers(2)),'curved':True},r)
def targeted(g,r,rad,structural,ch):
    if structural and r.random()<.42:return fresh(r)
    if structural and ch in (4,8,11) and r.random()<.4:
        q=copy.deepcopy(g)
        if q['faces']:
            f=q['faces'][int(r.integers(len(q['faces'])))];ids=f['ids']
            if f['wall'] and r.random()<.5:f['wall']=0.;return q
            q['faces'].remove(f);k=int(r.integers(len(ids)));seq=ids[k:]+ids[:k];q['e'] += [list(x) for x in zip(seq[:-1],seq[1:])];return F.fill_curves(q,r)
        if q['e']:q['e'].pop(int(r.integers(len(q['e']))));return q
    return old_targeted(g,r,rad,structural,ch)
def record(g):
    if g is None or not clean(g):return None
    try:
        z=Q.shape(g)
        if not Q.valid(z):return None
        return Q.features(Q.raster(z))
    except (Q.GEOSException,ValueError):return None
Q.fresh=fresh;Q.targeted=targeted;Q.valid=valid;Q.features=features;Q.matrices=matrices;Q.record=record
# Never reward skipped structural comparisons as evidence of distinctiveness.
source=inspect.getsource(Q.main).replace('-.025*np.minimum(z,3).mean()','-.012*np.minimum(z[[0,6,7,9,10]],3).mean()').replace('budget=2+int(np.ceil(5*min(pressure[i],1)))','budget=3+int(np.ceil(6*min(pressure[i],1)))').replace('for _ in range(3):','for _ in range(4):').replace('if step%5==0 or step==rounds-1:', 'if step%2==0 or step==rounds-1:').replace('Path(__file__).parent/str(seed)','ROOT/"phase95"/str(seed)')
exec(source,Q.__dict__)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--seed',type=int,default=95001);p.add_argument('--rounds',type=int,default=40);p.add_argument('--export',type=Path);a=p.parse_args();Q.export(a.export) if a.export else Q.main(a.seed,a.rounds)
