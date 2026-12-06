"""Exact worst directed linear-template margin under fractional ink deletion.

This is a recognition diagnostic, not a learned perceptual classifier. The
query's template and rival are fixed; the adversary may delete ink, not add it.
"""
import numpy as np
from scipy.ndimage import gaussian_filter


def coefficients(templates, sigma):
    v=np.asarray(templates,dtype=float)
    if v.ndim!=3 or not np.isfinite(v).all() or np.any(v<0) or sigma<0:raise ValueError('invalid templates')
    def blur(x):return gaussian_filter(x,(0,sigma,sigma),mode='constant',cval=0.) if sigma else x.copy()
    r=blur(v);n=np.linalg.norm(r.reshape(len(r),-1),axis=1)
    if np.any(n<=0):raise ValueError('empty template')
    return blur(r/n[:,None,None])


def worst(q,c,budget):
    q,c=np.asarray(q,float),np.asarray(c,float)
    if q.shape!=c.shape or np.any(q<0) or not np.isfinite(q).all() or not np.isfinite(c).all() or not np.isfinite(budget) or budget<0:raise ValueError('invalid margin problem')
    a=q.ravel();b=c.ravel();ids=np.flatnonzero((b>0)&(a>0));ids=ids[np.argsort(-b[ids],kind='stable')]
    x=a[ids];d=np.zeros_like(a);d[ids]=np.clip(budget-(np.cumsum(x)-x),0.,x)
    return float(b@(a-d)),d.reshape(q.shape)


def curves(queries,c,budgets):
    """Same fixed coefficient vectors, multiple positions; no repeated sorts."""
    q=np.asarray(queries,float).reshape(len(queries),-1);v=np.asarray(c,float).reshape(len(c),-1);B=np.asarray(budgets,float)
    if q.shape[1]!=v.shape[1] or B.shape[0]!=len(q) or np.any(q<0) or np.any(B<0) or not np.isfinite(q).all() or not np.isfinite(v).all() or not np.isfinite(B).all():raise ValueError('invalid curves')
    ids=np.flatnonzero(np.any(q>0,axis=0));q=q[:,ids];v=v[:,ids]
    order=np.argsort(-v,axis=1,kind='stable');weights=np.maximum(np.take_along_axis(v,order,axis=1),0.)
    out=np.empty((len(q),len(v),B.shape[1]));raw=q@v.T
    for k,a in enumerate(q):
        x=a[order];prior=np.cumsum(x,axis=1)-x
        for i,b in enumerate(B[k]):out[k,:,i]=raw[k]-(np.clip(b-prior,0.,x)*weights).sum(axis=1)
    return out


def local_lower(margins,c,delta):
    """Fixed-budget local shift bound, componentwise coverage displacement.

    Clip a feasible deletion to changed capacity. The remaining query changes
    by at most the change of original coverage in each pixel. Reverse the
    argument to get a two-sided value bound. Budget must stay fixed.
    """
    v=np.asarray(c,float).reshape(len(c),-1);d=np.asarray(delta,float).reshape(-1)
    if np.any(d<0) or not np.isfinite(d).all():raise ValueError('invalid displacement')
    return np.asarray(margins)-((np.abs(v)@d)[:,None])
