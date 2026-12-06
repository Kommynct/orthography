"""Component-aware graph synthesis; no connectivity or component-count quota per identity."""
import argparse,copy,json
from pathlib import Path
import numpy as np
from scipy.ndimage import label,gaussian_filter
import search_v4 as V
import search as B
from search import A,P,S,CH

# Generate more varied connected structure before attaching optional components.
def fresh(r):
    p=r.uniform([4,7],[A-4,P-7]);t=r.uniform(0,2*np.pi);d=r.uniform(4,12)*np.array([np.cos(t),np.sin(t)]);g={'points':[(p-d/2).tolist(),(p+d/2).tolist()],'edges':[[0,1,float(r.uniform(-.65,.65)) if r.random()<.6 else 0.]],'width':float(r.uniform(1.9,5.1)),'smooth':[],'filled':False,'cap':int(r.integers(3)),'contrast':float(r.uniform(-.65,.65)),'angle':float(r.uniform(0,np.pi)),'taper':float(r.uniform(-.8,.8)),'marks':[]}
    if r.random()<.55:
        n=int(r.integers(3,8));t=np.arange(n)*2*np.pi/n+r.uniform(0,2*np.pi)+r.uniform(-.22,.22,n);rad=r.uniform([2.8,3.5],[4.7,8.2])*r.uniform(.72,1.22,(n,1));p=np.array([A/2,r.uniform(10,P-10)])+rad*np.stack([np.cos(t),np.sin(t)],1);g['points']=p.tolist();g['edges']=[[i,(i+1)%n,0.] for i in range(n)];g['smooth']=[i for i in range(n) if r.random()<.70];g['filled']=bool(r.random()<.48)
    if not V.valid(g,True):return None
    for _ in range(int(r.integers(3,9))):
        for k in range(7):
            q=V.rewrite(g,r,int(r.choice([0,0,1,2,2,3,5,6,8,10,11,12,13,14,16,19,23])));
            if V.valid(q,True):g=q;break
    if r.random()<.3:g=V.addmark(g,r)
    return g if valid(g) else None

def valid(g):
    if not V.valid(g):return False
    a=V.raster(g)
    return a.sum()/4>=49

def features(a):
    n=S.normalized(a);f=V.features(a);lab,k=label(a>.4);mass=np.bincount(lab.ravel());mass[0]=0;core=(lab==mass.argmax());main=a*core;coref=S.feat(S.normalized(main)[None])[0]
    views=[S.normalized(a*(.45+.55*core)),S.normalized(a*(1-.45*core))] if k>1 else [n,n]
    atten=S.feat(np.stack(views));own=atten@f[0][0];frac=float(main.sum()/a.sum());return f,coref,atten,own,frac

def distances(f,bank):
    if not bank:return np.empty(0)
    z,core,atten,own,frac=f;bs=[b[0] for b in bank];d=V.distances(z,bs);full=np.stack([b[0][0][0] for b in bank]);cores=np.stack([b[1] for b in bank]);ats=np.stack([b[2] for b in bank]);owns=np.stack([b[3] for b in bank]);fracs=np.array([b[4] for b in bank]);
    # Recognition remains stable under a reduction, not total removal, of either component class.
    m1=(own[:,None]-atten@full.T).min(0);m2=(owns-np.einsum('nvd,d->nv',ats,z[0][0])).min(1)
    # Main shapes carry information as well: avoid a catalog of repeated cores with incidental dots.
    # A soft structural contribution, not a required distinct core or a categorical ban on marks.
    c=1-cores@core;core_evidence=.62*d+.38*c
    return np.minimum.reduce([d,core_evidence,m1+.055,m2+.055])

def rewrite(g,r,op=None):return V.rewrite(g,r,op)

def main():
    p=argparse.ArgumentParser();p.add_argument('--seed',type=int,default=92007);p.add_argument('--attempts',type=int,default=55);p.add_argument('--steps',type=int,default=90);args=p.parse_args();g,a,meta=B.search(args.seed,args.attempts,args.steps);out=Path(__file__).parent/str(args.seed);out.mkdir(exist_ok=True);(out/'checkpoint.json').write_text(json.dumps({'g':g,'meta':meta}));import assign;g,arr,am=assign.assign(g,a);meta['assignment']=am;B.export(g,out,meta)
B.fresh=fresh;B.valid=valid;B.rewrite=rewrite;B.features=features;B.distances=distances
if __name__=='__main__':main()
