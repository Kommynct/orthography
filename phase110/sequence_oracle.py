"""Exact finite trigram rivals in a linear optical render.

QR preserves the finite rendered-slot span. Blocked matrix comparisons exhaust
all rivals without high-dimensional tree search or an all-pairs allocation.
Neither optics nor distance constitutes a learned-reader model.
"""
import numpy as np
from scipy.spatial import cKDTree


def scenes(basis):
    b=np.asarray(basis,dtype=np.float64)
    if b.ndim!=3 or len(b)!=3 or b.shape[1]<2 or not np.isfinite(b).all():raise ValueError('bad slot basis')
    k=b.shape[1];labels=np.indices((k,k,k),dtype=np.int16).reshape(3,-1).T
    r=np.linalg.qr(b.reshape(3*k,-1).T,mode='r').T.reshape(3,k,-1)
    z=sum(r[i,labels[:,i]] for i in range(3));norm=np.linalg.norm(z,axis=1);live=norm>1e-14
    z[live]/=norm[live,None];z[~live]=0.
    return labels,z


def tree_nearest(labels,z,workers):
    n=len(z);tree=cKDTree(z);nearest=np.full((n,2),-1,int);distance=np.full((n,2),np.inf);todo=np.arange(n);k=min(n,4)
    while len(todo):
        d,ix=tree.query(z[todo],k=k,eps=0.,workers=workers);h=(labels[todo,None,:]!=labels[ix]).sum(2)
        for j,limit in enumerate((1,2)):
            valid=h>=limit;ok=valid.any(1)&(nearest[todo,j]<0);where=np.flatnonzero(ok);col=valid[ok].argmax(1);row=todo[where];nearest[row,j]=ix[where,col];distance[row,j]=d[where,col]**2
        todo=todo[np.any(nearest[todo]<0,axis=1)]
        if not len(todo) or k==n:break
        k=min(n,2*k)
    if np.any(nearest<0):raise ValueError('missing all-rival sequence comparison')
    return nearest,distance


def blocks(labels,z,block=256,start=0,stop=None):
    n=len(z);k=int(round(n**(1/3)));norm=np.einsum('ij,ij->i',z,z);stop=n if stop is None else min(n,stop)
    if k**3!=n or not 0<=start<=stop or block<1:raise ValueError('invalid block domain')
    all_values=np.arange(k);stride=(k*k,k,1)
    for begin in range(start,stop,block):
        end=min(stop,begin+block);idx=np.arange(begin,end);row=np.arange(len(idx));d=z[idx]@z.T;d*=-2;d+=norm[idx,None];d+=norm[None,:];d[row,idx]=np.inf
        nearest=np.empty((len(idx),2),int);distance=np.empty((len(idx),2));nearest[:,0]=d.argmin(1);distance[:,0]=d[row,nearest[:,0]]
        for i,f in enumerate(stride):
            rivals=idx[:,None]+f*(all_values[None,:]-labels[idx,i,None]);d[row[:,None],rivals]=np.inf
        nearest[:,1]=d.argmin(1);distance[:,1]=d[row,nearest[:,1]]
        if not np.isfinite(distance).all():raise ValueError('missing rival')
        # Replay the selected pair distance in QR coordinates. Numerical error
        # remains separate from the declared positive-margin guard.
        witness=np.sum((z[idx,None,:]-z[nearest])**2,axis=2)
        if np.max(abs(witness-distance))>1e-9:raise ValueError('distance replay mismatch')
        yield begin,end,nearest,np.maximum(0.,distance)


def nearest(basis,workers=1,block=256,force_blocks=False):
    labels,z=scenes(basis);n=len(z)
    if n<4096 and not force_blocks:rival,distance=tree_nearest(labels,z,workers)
    else:
        rival=np.empty((n,2),int);distance=np.empty((n,2))
        for l,r,j,d in blocks(labels,z,block):rival[l:r]=j;distance[l:r]=d
    return {'labels':labels,'rival':rival,'distance':distance}


def brute(basis):
    b=np.asarray(basis,float);k=b.shape[1];labels=np.indices((k,k,k)).reshape(3,-1).T;z=sum(b[i,labels[:,i]] for i in range(3));norm=np.linalg.norm(z,axis=1);live=norm>1e-14;z[live]/=norm[live,None];z[~live]=0.;d=((z[:,None]-z[None])**2).sum(2);h=(labels[:,None]!=labels[None]).sum(2)
    return np.column_stack([np.where(h>=i,d,np.inf).min(1) for i in (1,2)])
