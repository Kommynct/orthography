"""Coherent region operations and component-aware joint constraints."""
import copy
import numpy as np
from scipy.ndimage import label
import joint_regions as R
import joint as J
from joint import W,B,S,A,P
previous_fresh=R.fresh;previous_proposal=R.proposal;previous_valid=R.valid;graph_fresh=R.old_fresh;previous_features=R.features

def valid(g):
    if not previous_valid(g):return False
    if g.get('regions'):
        # Subtractive geometry must preserve existing component grouping. Separate
        # components remain allowed through explicit additive operations.
        q=copy.deepcopy(g);q['regions']=[];z=R.shape(q)
        for op in g['regions']:
            old=z;reg=R.poly(op);z=z.difference(reg) if op['subtract'] else z.union(reg)
            if op['subtract'] and len(R.parts(z))>len(R.parts(old)):return False
    a=R.raster(g);y,x=np.where(a>.45);return a.sum()/4>=44 and max(np.ptp(x),np.ptp(y))>=17

def related(r,g):
    # Construct a cut or attachment in the same coordinate frame as an existing region.
    ops=[p for p in g.get('regions',[]) if not p['subtract']];p=R.primitive(r)
    if ops:
        parent=ops[int(r.integers(len(ops)))];c=np.array(parent['center']);s=np.array(parent['size']);t=np.deg2rad(parent['angle']);M=np.array([[np.cos(t),-np.sin(t)],[np.sin(t),np.cos(t)]])
        if r.random()<.54:
            p=copy.deepcopy(parent);p['subtract']=True;p['size']=(s*r.uniform(.35,.66,2)).tolist();p['center']=(c+M@(r.uniform(-.12,.12,2)*s)).tolist();p['round']=float(np.clip(parent['round']+r.normal(0,.08),.04,.94));return p
        p['angle']=parent['angle']+float(r.choice([0,0,90,180]));p['center']=(c+M@(s*r.uniform(-1.0,1.0,2))).tolist();p['size']=(s*r.uniform(.45,1.1,2)).clip(1.3,8.).tolist();p['subtract']=bool(r.random()<.60)
    else:
        p['subtract']=bool(r.random()<.42)
        if g['edges']:
            c=np.array(g['points'][int(r.integers(len(g['points'])))]);p['center']=(c+r.uniform(-1.5,1.5,2)).tolist();p['size']=np.array(p['size']).clip(1.8,5.).tolist()
    return p

def fresh(r):
    if r.random()<.44:
        q=graph_fresh(r);return q if q is not None and valid(q) else None
    for _ in range(10):
        if r.random()<.36:
            g=graph_fresh(r)
            if g is None:continue
            g['regions']=[]
        else:
            p=R.primitive(r);p['center']=(np.array([A/2,P/2])+r.uniform([-.5,-1.3],[.5,1.3])).tolist();p['size']=r.uniform([3.6,4.8],[5.9,9.2]).tolist();p['angle']=float(r.choice([0,0,0,90,r.uniform(-45,45)]));g={'points':[],'edges':[],'width':2.,'smooth':[],'filled':False,'marks':[],'regions':[p]}
        for _ in range(int(r.integers(2,7))):
            q=copy.deepcopy(g);q['regions'].append(related(r,q))
            if valid(q):g=q
        if valid(g):return g
    return None

def proposal(g,r,rad,structural):
    if structural and r.random()<.30:return fresh(r)
    if structural and r.random()<.38:
        q=copy.deepcopy(g);q.setdefault('regions',[]).append(related(r,q));return q
    return previous_proposal(g,r,rad,structural)

def features(a):
    f=previous_features(a);lab,k=label(a>.4);mass=np.bincount(lab.ravel());mass[0]=0;core=a*(lab==mass.argmax());frac=float(core.sum()/a.sum());return (*f,frac)

def distances(f):
    d,cross,ink=R.distances([x[:-1] for x in f]);v,c,at,own,p,m,t,l,r,_,frac=map(np.stack,zip(*f));n=len(f)
    # Dominant structure correspondence uses a self-relative recognition margin.
    # Strong coequal components can supply genuine independent evidence, while a
    # small mark cannot make an otherwise repeated large shape arbitrarily distinct.
    cf=c[:,0];vf=v[:,0];owncore=np.sum(cf*vf,axis=1);margin=owncore[:,None]-cf@vf.T;confidence=np.clip((frac-.45)/.5,0,1);margin=margin+.09+.14*(1-confidence[:,None]);d=np.minimum(d,np.minimum(margin,margin.T))
    return d,cross,ink

J.fresh=fresh;J.proposal=proposal;J.valid=valid;J.features=features;J.distances=distances;J.WORST=.24;J.VIS_WEIGHT=.11;J.VIS_TARGET=83.
if __name__=='__main__':J.main()
