"""Experimental shape correspondence, independent of generator topology."""
import numpy as np
from scipy.ndimage import gaussian_filter,zoom,label
from scipy.spatial.distance import cdist
from scipy.sparse.csgraph import shortest_path
from scipy.optimize import linear_sum_assignment
from skimage.morphology import skeletonize
from skimage.measure import find_contours
N=40
ANGLES=np.arange(0,360,15)*np.pi/180
ROT=np.array([[[np.cos(t),-np.sin(t)],[np.sin(t),np.cos(t)]] for t in ANGLES])
TRI=np.triu_indices(15,1)
def normalize(a):
    y,x=np.where(a>.35)
    if not len(x):return np.zeros((N,N),np.float32)
    b=a[y.min():y.max()+1,x.min():x.max()+1];z=zoom(b,32/max(b.shape),order=1)
    out=np.zeros((N,N),np.float32);i,j=(N-np.array(z.shape))//2;out[i:i+z.shape[0],j:j+z.shape[1]]=z
    return out
def points(p,n=24):
    if len(p)<2:return np.zeros((1,2),np.float32)
    p=np.asarray(p,float);p-=p.mean(0);p/=max(np.sqrt((p*p).sum(1).mean()),1e-6)
    idx=[int(np.argmax((p*p).sum(1)))];d=((p-p[idx[0]])**2).sum(1)
    while len(idx)<min(n,len(p)):
        k=int(d.argmax());idx.append(k);d=np.minimum(d,((p-p[k])**2).sum(1))
    return p[idx].astype(np.float32)
def rotations(p):return np.concatenate([p[None]@ROT,(p*np.array([-1,1]))[None]@ROT]).astype(np.float32)
def paths(sk):
    p=np.argwhere(sk);n=len(p)
    if n<3:return np.empty((0,len(TRI[0])),np.float32),np.empty(0,np.float32)
    e=cdist(p,p);g=np.where((e>0)&(e<1.43),e,0);loc={tuple(q) for q in p}
    for i,j in zip(*np.where(g>1.1)):
        a,b=p[i],p[j]
        if (a[0],b[1]) in loc or (b[0],a[1]) in loc:g[i,j]=0
    ds,prev=shortest_path(g,directed=False,return_predecessors=True);total=g.sum()/2;v=[];w=[]
    ids=np.unique(np.r_[np.flatnonzero((g>0).sum(1)!=2),np.arange(0,n,max(1,n//10))])
    for i in ids:
        for j in ids[ids>i]:
            length=ds[i,j]
            if not np.isfinite(length) or length<max(4.,.37*total):continue
            seq=[j]
            while seq[-1]!=i:
                k=int(prev[i,seq[-1]])
                if k<0 or len(seq)>n:break
                seq.append(k)
            if seq[-1]!=i:continue
            q=p[seq];t=np.r_[0,np.cumsum(np.linalg.norm(np.diff(q,axis=0),axis=1))];z=np.stack([np.interp(np.linspace(0,t[-1],15),t,q[:,k]) for k in range(2)],1);d=cdist(z,z)/max(t[-1],1e-6)
            v.extend([d[TRI],d[::-1,::-1][TRI]]);w.extend([length/total]*2)
    return np.array(v,np.float32).reshape(-1,len(TRI[0])),np.array(w,np.float32)
def context(p):
    # Log-polar context oriented to each point's radial direction. Shape-context
    # inspired, not a reproduction of the original TPS algorithm.
    delta=p[None,:,:]-p[:,None,:];rad=np.linalg.norm(delta,axis=2)
    ang=np.arctan2(delta[:,:,1],delta[:,:,0])-np.arctan2(p[:,1],p[:,0])[:,None]
    r=np.clip(np.searchsorted([.18,.4,.8,1.5,2.8],rad),0,5)
    t=np.floor(np.mod(ang,2*np.pi)/(2*np.pi)*8).astype(int)%8
    h=np.zeros((len(p),48),np.float32)
    i,j=np.where(rad>1e-6);np.add.at(h,(i,r[i,j]*8+t[i,j]),1)
    h/=np.maximum(h.sum(1,keepdims=True),1)
    return h

def context_dist(a,b):
    def dist(a,b):
        d=.5*((a[:,None,:]-b[None,:,:])**2/np.maximum(a[:,None,:]+b[None,:,:],1e-7)).sum(2)
        i,j=linear_sum_assignment(d);return float(d[i,j].mean()+.5*abs(len(a)-len(b))/max(len(a),len(b)))
    return min(dist(a,b),dist(a,b.reshape(len(b),6,8)[:,:,::-1].reshape(len(b),48)))

def counters(mask):
    l,n=label(~np.pad(mask,1,constant_values=False));outer=l[0,0];out=[]
    for k in range(1,n+1):
        if k==outer:continue
        q=np.argwhere(l==k)
        if len(q)<4:continue
        # Filled negative space is compared regardless of surrounding ink.
        p=points(q);out.append((p,rotations(p)))
    return out

def describe(a):
    b=normalize(a);mask=gaussian_filter(b,.4)>.4;sk=skeletonize(mask);p=points(np.argwhere(sk));cs=find_contours(b,.4);c=points(np.concatenate(cs) if cs else np.zeros((1,2)))
    return p,rotations(p),c,rotations(c),paths(sk),b.ravel(),context(p),counters(mask)
def match(p,q,qr,assignment=False):
    d=((p[None,:,None,:]-qr[:,None,:,:])**2).sum(-1);a=np.sqrt(d.min(2));b=np.sqrt(d.min(1));ch=.5*(a.mean(1)+b.mean(1));val=float(ch.min());ass=None
    if assignment:
        vals=[]
        for k in np.argsort(ch)[:3]:
            z=np.sqrt(d[k]);i,j=linear_sum_assignment(z);vals.append(float(z[i,j].mean()+.5*abs(len(p)-len(q))/max(len(p),len(q))))
        ass=min(vals)
    return val,ass
def pair(a,b):
    sk,ass=match(a[0],b[0],b[1],True);co,_=match(a[2],b[2],b[3]);p,w=a[4];q,v=b[4];path=np.nan
    if len(p) and len(q):
        d=cdist(p,q,'euclidean')/np.sqrt(p.shape[1]);coverage=np.minimum(w[:,None],v[None,:]);path=float(np.min(d+.20*(1-coverage)))
    x,y=a[5],b[5];pixel=float(1-x@y/max(np.linalg.norm(x)*np.linalg.norm(y),1e-8))
    counter=np.nan
    if a[7] and b[7]:counter=min(match(p,q,qr)[0] for p,pr in a[7] for q,qr in b[7])
    return [pixel,sk,ass,co,path,context_dist(a[6],b[6]),counter]
CHANNELS=['pixel','skeleton_chamfer','skeleton_assignment','contour_chamfer','long_subpath','skeletal_shape_context','counter_correspondence']
def matrices(features):
    n=len(features);out=np.zeros((len(CHANNELS),n,n))
    for i in range(n):
        for j in range(i):out[:,i,j]=out[:,j,i]=np.minimum(pair(features[i],features[j]),pair(features[j],features[i]))
    return out
