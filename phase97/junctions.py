"""Shared local skeletal relations, allowing unmatched arms without a purity gate."""
import itertools
import numpy as np
from scipy.ndimage import gaussian_filter
from scipy.spatial.distance import cdist
from scipy.sparse.csgraph import shortest_path
from latent import normal,graph

def stars(mask):
    p,g,deg=graph(mask);total=g.sum()/2
    if total<5:return np.empty((0,3)),np.empty(0),np.empty((0,6)),np.empty(0)
    ds,prev=shortest_path(g,directed=False,return_predecessors=True);two=[];tw=[];three=[];th=[]
    # At every skeleton location examine paths emanating into separate
    # directions. Scale is relative to total visible skeleton length.
    for i in range(len(p)):
        if deg[i]<2:continue
        arms={}
        for j in range(len(p)):
            d=ds[i,j]
            if not np.isfinite(d) or not max(3.2,.10*total)<=d<=max(7.,.60*total):continue
            k=j;seen=0
            while prev[i,k]!=i:
                k=int(prev[i,k]);seen+=1
                if k<0 or seen>len(p):break
            if k<0 or seen>len(p):continue
            # Sample at relative scales and retain endpoint/junctions.
            if deg[j]!=2 or min(abs(d-total*t) for t in (.12,.22,.35,.48,.60))<.85:
                v=p[j]-p[i];L=np.linalg.norm(v)
                if L<2.3:continue
                arms.setdefault(k,[]).append((v/L,d,L/d))
        for n in (2,3):
            for branches in itertools.combinations(arms,n):
                for xs in itertools.product(*(arms[k] for k in branches)):
                    u=np.array([x[0] for x in xs]);l=np.array([x[1] for x in xs]);straight=np.array([x[2] for x in xs]);c=l.sum()/total
                    if c<.3 or c>1.1:continue
                    order=np.argsort(l);l=l[order];u=u[order];straight=straight[order]
                    angle=np.arccos(np.clip(u@u.T,-1,1))/np.pi;ang=angle[np.triu_indices(n,1)]
                    if n==2:
                        # Straight continuations alone are weak evidence for a
                        # repeated bend. Overall straightness is tested by the
                        # separate full-path channel.
                        salience=np.clip((1-ang[0])/.35,0,1)
                        if salience<.22:continue
                        two.append([l[0]/l.sum(),ang[0],straight.mean()]);tw.append(min(1,c)*salience)
                    else:
                        three.append([*list(l/l.sum()),*list(ang)]);th.append(min(1,c))
    def reduce(a,w,k):
        if not a:return np.empty((0,k),np.float32),np.empty(0,np.float32)
        a=np.asarray(a,np.float32);w=np.asarray(w,np.float32);key=np.round(a/.025).astype(np.int16);_,ids=np.unique(key,axis=0,return_inverse=True);ix=np.argsort(-w,kind='stable');_,first=np.unique(ids[ix],return_index=True);sel=ix[first];sel=sel[np.argsort(-w[sel])[:160]];return a[sel],w[sel]
    return (*reduce(two,tw,3),*reduce(three,th,6))

def describe(a):return stars(gaussian_filter(normal(a),.65)>.42)
def pair(a,b):
    out=[]
    for k in (0,2):
        p,w=a[k:k+2];q,v=b[k:k+2]
        if len(p) and len(q):
            d=cdist(p,q)/np.sqrt(p.shape[-1]);cov=np.sqrt(w[:,None]*v[None,:]);out.append(float(1-(np.exp(-.5*(d/.065)**2)*cov).max()))
        else:out.append(np.nan)
    return np.asarray(out)
CHANNELS=['shared_bend_relation','shared_three_arm_relation']
def matrices(f):
    out=np.zeros((2,len(f),len(f)))
    for i in range(len(f)):
        for j in range(i):out[:,i,j]=out[:,j,i]=pair(f[i],f[j])
    return out
