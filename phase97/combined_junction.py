"""Experimental extension with explicit partial junction correspondence."""
import numpy as np
import combined as C
import junctions as J
CHANNELS=C.CHANNELS+J.CHANNELS
risk=C.risk
RISK_VERSION=C.RISK_VERSION
ROOT=C.ROOT
def references():
    a=np.concatenate([np.load(ROOT/'phase97'/f'junctions_{k}.npz')['d'][:,C.I,C.J] for k in C.FONTS],axis=1)
    return C.references()+[np.sort(x[np.isfinite(x)]) for x in a]
def describe(a):return C.describe(a),J.describe(a)
def pair(a,b):return np.r_[C.pair(a[0],b[0]),J.pair(a[1],b[1])]
