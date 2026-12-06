"""Physical-scale motif evidence. No reference ranks, no pixel-cost compensation.
Separate matching of loop core, long/partial paths, complete silhouette and
feature persistence. Values are heuristic similarities, not probabilities.
"""
import numpy as np
from scipy.ndimage import gaussian_filter, label, distance_transform_edt, binary_fill_holes
from scipy.spatial.distance import cdist
from skimage.measure import find_contours
from skimage.morphology import skeletonize
from scipy.sparse.csgraph import shortest_path
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'phase97'))
import latent

SCALES=(0.0,0.6,1.2,2.5) # physical cell units, two samples per unit
LEVELS=(.35,.5,.65) # absolute contrast, not relative to peak
N=24
TRI=np.triu_indices(N,1)

def resample(p,n=N,closed=False):
    p=np.asarray(p,dtype=float)
    if closed:p=np.vstack((p,p[:1]))
    d=np.r_[0,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))]
    if d[-1]<1e-8:return np.repeat(p[:1],n,axis=0)
    return np.stack([np.interp(np.linspace(0,d[-1],n,endpoint=not closed),d,p[:,k]) for k in range(2)],1)

def normalized(p):
    p=p-p.mean(0);return p/max(np.sqrt(np.mean(np.sum(p*p,axis=1))),1e-8)

def curve_signature(p):
    p=normalized(resample(p,closed=True));d=cdist(p,p)
    # all cyclic origins and both traversal directions; pairwise distances
    # are invariant to rigid rotation/reflection, but preserve aspect ratio.
    ids=(np.arange(N)[:,None]+np.arange(N)[None,:])%N
    return np.stack([d[ix[:,None],ix[None,:]][TRI] for ix in np.vstack([ids,ids[:,::-1]])]).astype(np.float32)

def sample_points(mask,n=48):
    p=np.argwhere(mask).astype(float)
    if not len(p):return None
    p=normalized(p);ids=[int(np.argmax(np.sum(p*p,axis=1)))];dist=np.sum((p-p[ids[0]])**2,axis=1)
    for _ in range(min(n,len(p))-1):
        i=int(dist.argmax());ids.append(i);dist=np.minimum(dist,np.sum((p-p[i])**2,axis=1))
    return p[ids].astype(np.float32)

ANGLES=np.arange(24)*np.pi/12
ROT=np.array([[[np.cos(t),-np.sin(t)],[np.sin(t),np.cos(t)]] for t in ANGLES],np.float32)
def variants(p):
    if p is None:return None
    return np.concatenate((p[None]@ROT,(p*np.array([-1,1],np.float32))[None]@ROT))

def aligned(a,b):
    if a is None or b is None:return None
    d=np.sqrt(np.sum((a[None,:,None,:]-b[:,None,:,:])**2,axis=-1))
    # symmetrical, coverage-aware matching; no unmatched branch can hide
    # evidence in the separate path and loop channels.
    return float((.5*(d.min(1).mean(1)+d.min(2).mean(1))).min())

def loop_records(mask):
    # Each hole defines an enclosing ink band even in a decorated glyph.
    # Estimate local thickness from its adjacent ink, independent of arms.
    holes,n=label(binary_fill_holes(mask)&~mask)
    if not n:return []
    exterior=~binary_fill_holes(mask)
    if not exterior.any():return []
    exdist=distance_transform_edt(~exterior)
    ans=[]
    for i in range(1,n+1):
        h=holes==i
        if h.sum()<4:continue
        d=distance_transform_edt(~h);boundary=mask&(d<=1.5)
        if not boundary.any():continue
        width=max(1.5,float(np.median(exdist[boundary])))
        core=mask&(d<=width)
        contours=find_contours(h.astype(float),.5)
        if not contours:continue
        c=max(contours,key=len)
        if len(c)<5:continue
        # Enclosing structure, not just negative-space interior. Match
        # hole shape and enclosing band separately; preserve ink fraction.
        sig=curve_signature(c)
        p=sample_points(core)
        ans.append({'curve':sig,'core':p,'variants':variants(p),'mass':float(core.sum()/mask.sum()),'area':int(h.sum()),'center':np.argwhere(h).mean(0),'width':width})
    return ans

def describe(a):
    a=np.asarray(a,float)
    if a.ndim!=2 or not np.isfinite(a).all() or a.min()<0 or a.max()>1.000001:raise ValueError('invalid coverage raster')
    views=[]
    for s in SCALES:
        z=gaussian_filter(np.pad(a,12),2*s)
        mask=z>.5
        p=sample_points(mask);sk=sample_points(skeletonize(mask)) if mask.any() else None
        paths=latent.path_features(mask) if mask.any() else (np.empty((0,55)),np.empty(0))
        levels=[loop_records(z>t) for t in LEVELS]
        views.append({'ink':float(z.max()),'points':p,'variants':variants(p),'sk':sk,'skvar':variants(sk),'paths':paths,'loops':levels})
    # Absolute physical feature survival. A lost counter is not automatically
    # bad (conventional counters also vanish); the survival vector is separate.
    counts=np.array([[len(x) for x in v['loops']] for v in views])
    return {'views':views,'counts':counts,'peak':np.array([v['ink'] for v in views])}

def path_match(a,b):
    p,w=a;q,v=b
    if not len(p) or not len(q):return None
    d=cdist(p,q)/np.sqrt(p.shape[1]);match=np.exp(-.5*(d/.055)**2)
    # Lower power on coverage retains evidence for an embedded common motif.
    # Both glyphs must actually contain a nontrivial matched portion.
    return float((match*np.sqrt(np.minimum(w[:,None],v[None,:]))).max())

def loop_match(a,b):
    # Shape variation is not automatically evidence of distinct identity.
    # Broad kernel plus separate band comparison, weighted by matched mass.
    d=np.sqrt(np.mean((a['curve'][0,None,:]-b['curve'])**2,axis=1)).min()
    band=aligned(a['core'],b['variants'])
    return float(np.sqrt(min(a['mass'],b['mass']))*(.55*np.exp(-.5*(d/.35)**2)+.45*np.exp(-.5*(band/.30)**2)))

CHANNELS=('whole_ink','whole_skeleton','shared_path','enclosing_core','shared_enclosure_mass')
def pair(a,b):
    values=[[],[],[],[],[]]
    for x,y in zip(a['views'],b['views']):
        for k,p,q in ((0,x['points'],y['variants']),(1,x['sk'],y['skvar'])):
            d=aligned(p,q)
            if d is not None:values[k].append(float(np.exp(-.5*(d/.23)**2)))
        v=path_match(x['paths'],y['paths'])
        if v is not None:values[2].append(v)
        for ll,rr in zip(x['loops'],y['loops']):
            if ll and rr:
                values[3].append(max(loop_match(i,j) for i in ll for j in rr))
                # Distinct channel: common dominant topological enclosure.
                # Avoid treating variation in its inside contour as sufficient.
                values[4].append(max(np.sqrt(min(i['mass'],j['mass'])) for i in ll for j in rr))
    # A missing observation is explicitly marked. Only a genuinely absent
    # shared motif gets zero *shared evidence*. Not a positive dissimilarity.
    # Full silhouette must be observable; blank/vanished shapes cannot pass.
    available=np.array([bool(v) for v in values]);score=np.array([max(v) if v else 0. for v in values])
    return score,available

def matrices(f):
    n=len(f);s=np.zeros((len(CHANNELS),n,n));v=np.zeros_like(s,dtype=bool)
    for i in range(n):
        for j in range(i):
            a,b=pair(f[i],f[j]);s[:,i,j]=s[:,j,i]=a;v[:,i,j]=v[:,j,i]=b
    return s,v

def risk(s,thresholds):
    # Noncompensatory raw channel residuals, no percentile clipping. Separate
    # family load and per-pair caps. Thresholds are explicit experimental inputs.
    t=np.asarray(thresholds,float)
    if np.any(t<=0) or len(t)!=len(s):raise ValueError('invalid threshold')
    return s/t[:,None,None]
