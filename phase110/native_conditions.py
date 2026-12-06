"""Complete independent native conditions for contour solver development.

Physical translation/attenuation, every finite known-flank context, and all
fixed-render trigram rivals are separate residuals. Unknown fails closed.
"""
from itertools import product,combinations
import numpy as np
from shapely import affinity as A
from polygon_coverage import area_coverage
from position_transport import dual,partition
from identity_margin import coefficients
from test_native_attenuation import OFFSETS
from sequence_oracle import nearest
import context as contexts

SCALES=(1,2)
SIGMAS=(.6,1.2)
CONTEXT_SIGMAS=(1.2,2.5)
FRACTION=.025
EPS=1e-9


def cover(p,cell,scale,offset):
    q=area_coverage(p,cell,offset,scale)
    for a,b in zip(p,q):
        if abs(float(b.sum())/scale**2-a.area)>1e-8*max(1.,a.area):raise ValueError('coverage mass mismatch')
    return q


def enclosure(p,cell,c,budget,half,scale,offset):
    q=cover([p],cell,scale,offset)[0];v=np.asarray(c,float).reshape(-1,q.size);hi,lam=dual(q,v,budget);mass,idx=partition(p,q,*half,scale,offset);lo=-lam*budget
    for a,j in zip(mass,idx):lo+=np.minimum(v[:,j].min(1),lam[:,None])@a
    if np.any(lo>hi+1e-8):raise ValueError('invalid continuous bound')
    return np.minimum(lo,hi),hi


def position(p,cell,c,budget,scale,offset,limit=128):
    n=len(c);upper=np.full(n,np.inf);lower=np.full(n,np.inf);locations=np.zeros((n,2));stack=[(0.,0.,.25,.25,np.arange(n))];count=0
    while stack:
        x,y,hx,hy,ids=stack.pop();lo,hi=enclosure(A.translate(p,x,y),cell,c[ids],budget,(hx,hy),scale,offset);count+=1
        better=hi<upper[ids];upper[ids[better]]=hi[better];locations[ids[better]]=[x,y]
        done=(lo>EPS)|(upper[ids]<=EPS)|(count+len(stack)+2>limit);lower[ids[done]]=np.minimum(lower[ids[done]],lo[done]);ids=ids[~done]
        if len(ids):
            if hx>=hy:hx/=2;stack.extend(((x-hx,y,hx,hy,ids),(x+hx,y,hx,hy,ids)))
            else:hy/=2;stack.extend(((x,y-hy,hx,hy,ids),(x,y+hy,hx,hy,ids)))
    if not np.isfinite(lower).all() or not np.isfinite(upper).all() or np.any(lower>upper+1e-8):raise ValueError('incomplete continuous enclosure')
    return lower,upper,locations,count


def condition_keys(c):
    n=c.identities
    for i in range(n):
        for key in ('valid','area-low','area-high','cell','contact'):yield f'{key}/{i}'
    for i,j in combinations(range(n),2):yield f'structure/{i}/{j}'
    for scale,k,sig,i,j in product(SCALES,range(len(OFFSETS)),SIGMAS,range(n),range(n)):
        if i!=j:yield f'position/{scale}/{k}/{sig}/{i}/{j}'
    for scale,k,sig,i,mode,j in product(SCALES,range(len(OFFSETS)),CONTEXT_SIGMAS,range(n+1),('global','center'),range(n+1)):
        if i!=j:yield f'context/{scale}/{k}/{sig}/{mode}/{i}/{j}'
    for scale,k,sig in product(SCALES,range(len(OFFSETS)),CONTEXT_SIGMAS):
        for i in range((n+1)**3):
            for j in range(2):yield f'trigram/{scale}/{k}/{sig}/{i}/{j}'
        if n==36:
            for i in range(10**3):
                for j in range(2):yield f'digits/{scale}/{k}/{sig}/{i}/{j}'


def feasible(residuals,c):
    return set(residuals)==set(condition_keys(c)) and all(v is not None and np.isfinite(v) and v<=0 for v in residuals.values())


def optical_conditions(p,c,res,workers=1):
    """Exhaustive finite render conditions; position box on isolated query.

    Contextual displacements are finite sampled states, not continuous
    context certificates. Full trigram rivals at equal fixed registration.
    """
    n=len(p);evidence=[];cell=(c.width+16,c.height+16);pad=[A.translate(x,8,8) for x in p]
    for scale,k in product(SCALES,range(len(OFFSETS))):
        offset=OFFSETS[k];a=cover(pad,cell,scale,offset);v=[coefficients(a,s*scale) for s in SIGMAS]
        for i in range(n):
            rivals=[j for j in range(n) if j!=i];coeff=np.concatenate([q[i]-q[rivals] for q in v]);b=FRACTION*a[i].sum();lo,hi,at,cells=position(pad[i],cell,coeff,b,scale,offset,limit=c.position_boxes)
            for l,(sig,j) in enumerate(product(SIGMAS,rivals)):
                key=f'position/{scale}/{k}/{sig}/{i}/{j}';res[key]=float(EPS-lo[l]) if lo[l]>EPS or hi[l]<=EPS else None
                evidence.append({'key':key,'lower':float(lo[l]),'upper':float(hi[l]),'position':at[l].tolist(),'cells':cells})
        raw=cover(p,(c.width,c.height),scale,offset);offsets=tuple((y*scale,x*scale) for y,x in contexts.OFFSETS)
        for sig in CONTEXT_SIGMAS:
            z=contexts.audit(raw,sig*scale,offsets=offsets)
            for mode,(d,w) in z.items():
                for i,j in product(range(n+1),repeat=2):
                    if i!=j:
                        key=f'context/{scale}/{k}/{sig}/{mode}/{i}/{j}';res[key]=float(EPS-d[i,j]);evidence.append({'key':key,'distance':float(d[i,j]),'witness':w[i,j].tolist()})
            base=contexts.basis(raw,sig*scale,offsets=((0.,0.),))[0]
            seq=nearest(base,workers)
            for kind,r in [('trigram',seq)]+([('digits',nearest(base[:,26:36],workers))] if n==36 else []):
                for i,j in product(range(len(r['distance'])),range(2)):
                    key=f'{kind}/{scale}/{k}/{sig}/{i}/{j}';res[key]=float(EPS-r['distance'][i,j]);evidence.append({'key':key,'distance':float(r['distance'][i,j]),'rival':int(r['rival'][i,j])})
    return evidence
