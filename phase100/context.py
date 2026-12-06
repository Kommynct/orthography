"""Exhaustive known-flank, finite-position-uncertainty recognition.
All 37^2 left/right contexts, all directed target/rival pairs (blank included).
No language model; no sampled flanker set. Gaussian blur and finite translations
are optical stress proxies, not biological crowding or learned reading.
"""
import numpy as np
from scipy.ndimage import gaussian_filter, shift

OFFSETS=((0.,0.),)+tuple((y,x) for y in (-1.5,0.,1.5) for x in (-1.5,0.,1.5) if (y,x)!=(0.,0.))

def basis(a,sigma,offsets=OFFSETS):
    a=np.asarray(a,dtype=np.float64)
    n,h,w=a.shape;a=np.concatenate([a,np.zeros_like(a[:1])]);n+=1
    pad=int(np.ceil(4*sigma+max(abs(x) for p in offsets for x in p)*2+3))
    b=np.zeros((3,n,h+2*pad,3*w+2*pad))
    for k in range(3):b[k,:,pad:pad+h,pad+k*w:pad+(k+1)*w]=a
    b=gaussian_filter(b,(0,0,sigma,sigma),mode='constant')
    variants=[shift(b,(0,0,*o),order=1,mode='constant',prefilter=False).reshape(3,n,-1) if o!=(0.,0.) else b.reshape(3,n,-1) for o in offsets]
    return variants

def gram(a,b):
    n=a.shape[1];return (a.reshape(3*n,-1)@b.reshape(3*n,-1).T).reshape(3,n,3,n)

def distances(a,b,chunk=128,grams=None):
    """a,b: slot x identity x pixel. All scene-pair distances using exact Gram algebra."""
    n=a.shape[1];g,ga,gb=(gram(a,b),gram(a,a),gram(b,b)) if grams is None else grams
    ids=np.arange(n);L,R=np.indices((n,n)).reshape(2,-1)
    out=np.full((n,n),np.inf);witness=np.full((n,n,2),-1,int)
    def energies(g,l,r):
        f=g[0,l,0,l]+g[2,r,2,r]+2*g[0,l,2,r]
        return f[:,None]+g[1,ids,1,ids][None]+2*(g[0,l,1,:]+g[2,r,1,:])
    for start in range(0,len(L),chunk):
        l,r=L[start:start+chunk],R[start:start+chunk]
        fa=g[0,l,0,l]+g[0,l,2,r]+g[2,r,0,l]+g[2,r,2,r]
        ta=g[1,:,0,l]+g[1,:,2,r] # advanced indices first, shape context,target
        rb=g[0,l,1,:]+g[2,r,1,:]
        dot=fa[:,None,None]+ta[:,:,None]+rb[:,None,:]+g[1,:,1,:][None]
        ea=energies(ga,l,r);eb=energies(gb,l,r)
        den=np.sqrt(np.maximum(ea[:,:,None]*eb[:,None,:],0))
        d=2-2*np.divide(dot,den,out=np.zeros_like(dot),where=den>1e-14)
        d=np.where((ea[:,:,None]<=1e-14)^(eb[:,None,:]<=1e-14),1.,d)
        d=np.where((ea[:,:,None]<=1e-14)&(eb[:,None,:]<=1e-14),0.,d)
        d=np.maximum(0,d);k=d.argmin(0);v=d.min(0);better=v<out
        witness[better]=np.stack((l[k],r[k]),-1)[better];out=np.minimum(out,v)
    return out,witness

def audit(a,sigma=2.5,offsets=OFFSETS):
    b=basis(a,sigma,offsets);n=b[0].shape[1]
    # The center may move relative to its flanks, or the entire scene may
    # translate. Both hypotheses have equal access to nuisance parameters.
    center=[]
    for z in b:
        c=b[0].copy();c[1]=z[1];center.append(c)
    result={}
    for mode,states in [('global',b),('center',center)]:
        out=np.full((n,n),np.inf);wit=np.full((n,n,4),-1,int)
        self_grams=[gram(z,z) for z in states]
        for i in range(len(states)):
            for j in range(i,len(states)):
                d,w=distances(states[i],states[j],grams=(gram(states[i],states[j]),self_grams[i],self_grams[j]));m=d<out
                wit[m]=np.concatenate([w,np.broadcast_to([i,j],(n,n,2))],axis=-1)[m];out=np.minimum(out,d)
                m=d.T<out;wit[m]=np.concatenate([w.transpose(1,0,2),np.broadcast_to([j,i],(n,n,2))],axis=-1)[m];out=np.minimum(out,d.T)
        np.fill_diagonal(out,np.inf);result[mode]=(out,wit)
    return result

def parity():
    r=np.random.default_rng(100);a=r.random((4,7,5));b=basis(a,1.2,((0.,0.),(.5,-1.5)))
    d,w=distances(*b);n=len(a)+1;err=0.
    for t in range(n):
        for u in range(n):
            v=[]
            for l in range(n):
                for rr in range(n):
                    x=b[0][np.arange(3),[l,t,rr]].sum(0);y=b[1][np.arange(3),[l,u,rr]].sum(0)
                    x=x/max(np.linalg.norm(x),1e-15);y=y/max(np.linalg.norm(y),1e-15);v.append(np.sum((x-y)**2))
            err=max(err,abs(min(v)-d[t,u]))
    assert err<1e-10,err
    return err
if __name__=='__main__':print('parity',parity())
