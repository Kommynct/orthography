"""Exact shared-neighbor optical margins as additional noncompensatory constraints."""
import argparse
import numpy as np
from scipy.ndimage import gaussian_filter
import synth94f as F
Q=F.Q
old_features=Q.features;old_matrices=Q.matrices
Q.FLOORS=np.r_[Q.FLOORS,.020,.035].astype(np.float32);Q.CHANNELS+=['sampled exact optical sigma 2.5','sampled exact optical sigma 1.2']

def features(a):
    raw=a.reshape(29,2,15,2).mean((1,3));out=[]
    for s in (2.5,1.2):
        r=int(4*s+.5);out.append(gaussian_filter(np.pad(raw,r),s,mode='constant',radius=r))
    return (*old_features(a),*out)

def optical(b):
    n=len(b);b=np.concatenate([b,np.zeros_like(b[:1])]);k=len(b);w=15
    flat=b.reshape(k,-1);g0=flat@flat.T;g1=b[:,:,w:].reshape(k,-1)@b[:,:,:-w].reshape(k,-1).T
    g2=b[:,:,2*w:].reshape(k,-1)@b[:,:,:-2*w].reshape(k,-1).T if b.shape[-1]>2*w else np.zeros((k,k),np.float32)
    diag=g0.diagonal();ids=np.r_[np.argsort(-diag[:Q.N])[:6],n];m=np.full((n,n),2.,np.float32)
    for l in ids:
        for r in ids:
            c=diag[l]+diag[r]+2*g2[l,r];v=g1[l,:n]+g1[:n,r];e=c+diag[:n]+2*v;d=2-2*(c+g0[:n,:n]+v[:,None]+v[None,:])/np.sqrt(np.maximum(e[:,None]*e[None,:],1e-12));m=np.minimum(m,d)
    return np.maximum(m,0)

def matrices(f):
    dd,cc,ink=old_matrices([x[:-2] for x in f]);b,c=map(np.stack,zip(*[x[-2:] for x in f]));return np.concatenate([dd,optical(b)[None],optical(c)[None]]),cc,ink
Q.features=features;Q.matrices=matrices
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--seed',type=int,default=94007);p.add_argument('--rounds',type=int,default=36);p.add_argument('--export',type=Q.Path);a=p.parse_args();Q.export(a.export) if a.export else Q.main(a.seed,a.rounds)
