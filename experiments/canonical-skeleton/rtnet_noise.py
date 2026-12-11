"""Development-only clean MNIST prior and approximate stored-noise recognition."""
import numpy as np
from scipy.ndimage import gaussian_filter
from scipy.spatial.distance import cdist
from rtnet_choice import K

SEED=186202
N=1200
RANGES=(.82,.88)

def pool(x):
    x=np.asarray(x,dtype=np.float32)
    if x.ndim!=3 or x.shape[1:]!=(84,84) or not np.isfinite(x).all():
        raise ValueError("expected registered 84px fields")
    return x.reshape(len(x),28,3,28,3).mean(axis=(2,4))

def background(flat):
    # F orientation not needed for moments: select exterior of center square.
    x=np.asarray(flat)
    if x.ndim!=2 or x.shape[1]!=65536 or x.dtype!=np.uint8:
        raise ValueError("unexpected full raster")
    x=x.reshape(-1,256,256)
    surround=np.concatenate((x[:,:80,:].reshape(len(x),-1),
                             x[:,176:,:].reshape(len(x),-1)),axis=1)
    low=surround.min(axis=1)/255.
    high=surround.max(axis=1)/255.
    mean=surround.mean(axis=1)/255.
    sd=surround.std(axis=1)/255.
    span=high-low
    if np.any(span<=0): raise ValueError("degenerate surround")
    diag=np.stack((low,high,mean,sd,sd/span,(surround==255).mean(axis=1)),axis=1)
    return mean,span,diag

def recover(x,mean,span):
    x=np.asarray(x,dtype=np.float32)
    return (x-np.asarray(mean,dtype=np.float32)[:,None,None])/np.maximum(
        1-np.asarray(span,dtype=np.float32)[:,None,None],.05)

def unit(x):
    x=x.reshape(len(x),-1)
    x=x-x.mean(axis=1,keepdims=True)
    return x/np.maximum(np.linalg.norm(x,axis=1,keepdims=True),1e-6)

def positive(x):
    return np.maximum(gaussian_filter(x,(0,.7,.7)),0)

def bank(images,labels,n=N):
    rng=np.random.default_rng(SEED)
    ids=np.concatenate([rng.choice(np.flatnonzero(labels==k+1),n,replace=False) for k in range(K)])
    return images[ids].astype(np.float32)/255.,labels[ids].astype(int)-1

def simulate(clean,span,rng):
    # Pooled independent uniform noise, NOT a reconstruction of MATLAB imresize.
    noise=np.zeros_like(clean,dtype=np.float32)
    for _ in range(9): noise+=rng.random(clean.shape,dtype=np.float32)
    return (clean*(1-span)+noise*(span/9)).astype(np.float32)

def shift(x,dy,dx):
    out=np.zeros_like(x)
    h,w=x.shape[1:]
    a,b=max(0,dy),min(h,h+dy)
    c,d=max(0,dx),min(w,w+dx)
    out[:,a:b,c:d]=x[:,a-dy:b-dy,c-dx:d-dx]
    return out

def exemplar(train,y,query,shifts=False):
    # No query labels. Bounded memory, all classes evaluated identically.
    a=unit(train)
    offsets=((0,0),(-1,0),(1,0),(0,-1),(0,1)) if shifts else ((0,0),)
    q=[unit(shift(query,dy,dx)) for dy,dx in offsets]
    cols=[]
    for k in range(K):
        ak=a[y==k]
        ds=np.minimum.reduce([cdist(z,ak,"sqeuclidean") for z in q])
        cols.append(-np.partition(ds,15,axis=1)[:,:16].mean(axis=1))
    return np.stack(cols,axis=1)

def raw_features(x):
    return unit(gaussian_filter(x,(0,.7,.7)).reshape(len(x),14,2,14,2).mean(axis=(2,4)))

def structural_features(x):
    z=positive(x)
    # Normalize overall gain but retain coarse signal/edge layout.
    gx=np.diff(z,axis=2,append=z[:,:,-1:])
    gy=np.diff(z,axis=1,append=z[:,-1:,:])
    def block(a,n):
        w=28//n
        return a.reshape(len(a),n,w,n,w).mean(axis=(2,4)).reshape(len(a),-1)
    channels=[block(z,14),*[block(a,7) for a in (np.maximum(gx,0),np.maximum(-gx,0),
                                                 np.maximum(gy,0),np.maximum(-gy,0))]]
    a=np.concatenate(channels,axis=1)
    return a/np.maximum(np.linalg.norm(a,axis=1,keepdims=True),1e-6)

def ridge(train,y,query,structural=False):
    features=structural_features if structural else raw_features
    a,b=features(train),features(query)
    if structural:
        rng=np.random.default_rng(186203)
        W=rng.normal(0,2,(a.shape[1],384)).astype(np.float32)
        bias=rng.uniform(-1,1,384).astype(np.float32)
        a=np.concatenate((a,np.tanh(a@W+bias)/np.sqrt(384)),axis=1)
        b=np.concatenate((b,np.tanh(b@W+bias)/np.sqrt(384)),axis=1)
    a,b=a.astype(float),b.astype(float)
    m=a.mean(axis=0)
    a-=m; b-=m
    coeff=np.linalg.solve(a.T@a+10*np.eye(a.shape[1]),a.T@(np.eye(K)[y]-1/K))
    return b@coeff

def scores(clean,y,query,mean,span):
    q=pool(query)
    qr=recover(q,mean,span)
    c=unit(clean)
    centers=np.stack([c[y==k].mean(axis=0) for k in range(K)])
    out={"clean_centroid":-cdist(unit(q),centers,"sqeuclidean"),
         "clean_exemplar":exemplar(clean,y,q),
         "recovered_exemplar":exemplar(positive(clean),y,positive(qr)),
         "deformation_exemplar":exemplar(positive(clean),y,positive(qr),True),
         "clean_ridge":ridge(clean,y,q)}
    rng=np.random.default_rng(SEED)
    simulated=np.concatenate([recover(simulate(clean,a,rng),np.full(len(clean),a/2),
                                    np.full(len(clean),a)) for a in RANGES])
    sy=np.tile(y,len(RANGES))
    out["noise_ridge"]=ridge(simulated,sy,qr)
    out["noise_structural_ridge"]=ridge(simulated,sy,qr,True)
    out["permuted_structural"]=out["noise_structural_ridge"][:,np.random.default_rng(186203).permutation(K)]
    if any(z.shape!=(len(q),K) or not np.isfinite(z).all() for z in out.values()):
        raise ValueError("invalid visual evidence")
    return out
