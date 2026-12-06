"""Replacement structural observer: explicit correspondence and latent path evidence.
Conventional ranks are reference scales, not probabilities or human thresholds.
"""
from pathlib import Path
import sys
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'phase96'))
import observer
import latent
CHANNELS=observer.CHANNELS+latent.CHANNELS
I,J=np.triu_indices(36,1)
FONTS=('DejaVu_Sans_Mono','Liberation_Mono','Noto_Sans_Mono')
def references(exclude=()):
    a=np.concatenate([np.concatenate([np.load(ROOT/'phase96'/f'matrix_{k}.npz')['d'],np.load(ROOT/'phase97'/f'latent_{k}.npz')['d']])[:,I,J] for k in FONTS if k not in exclude],axis=1)
    return [np.sort(x[np.isfinite(x)]) for x in a]
def describe(a):return observer.describe(a),latent.describe(a)
def pair(a,b):return np.r_[np.fmin(observer.pair(a[0],b[0]),observer.pair(b[0],a[0])),latent.pair(a[1],b[1])]
RISK_VERSION='raw-lower-tail-v1'

def channel_risk(a,b):
    """Continuous reference rank, with raw-distance continuation below min.

    Zero is the natural origin of the nonnegative dissimilarity channels.
    For a positive reference minimum m, penalty at d=0 is 2, at d=m is 1.
    This is a cost scale, not a probability. No clipping to [0,1].
    """
    a=np.asarray(a,dtype=np.float64);b=np.asarray(b,dtype=np.float64)
    if b.ndim!=1 or not len(b) or not np.isfinite(b).all() or np.any(np.diff(b)<0):
        raise ValueError('reference distances must be nonempty, finite and sorted')
    knots,first,count=np.unique(b,return_index=True,return_counts=True)
    ranks=(first+(count-1)/2)/max(len(b)-1,1)
    ranks[0]=0.
    if len(knots)>1:ranks[-1]=1.
    m,M=knots[0],knots[-1]
    span=max(M-m,1e-6) if len(knots)>1 else max(abs(m),1.)
    # If m is zero, no valid nonnegative distance lies below the reference.
    # The span then handles tiny negative roundoff without division by zero.
    scale=m if m>0 else span
    valid=np.isfinite(a);x=np.where(valid,a,m)
    v=np.interp(x,knots,ranks)
    upper=np.maximum(x-M,0)/span
    central=np.exp(-(v+upper)/.2)
    lower=1+(m-x)/scale
    return np.where(valid,np.where(x<m,lower,central),0.)

def risk(d,refs):
    if len(d)!=len(refs) or not len(refs):
        raise ValueError('one reference per channel required')
    return np.max([channel_risk(a,b) for a,b in zip(d,refs)],axis=0)
