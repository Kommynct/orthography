"""Registered visible-state identity margin; separate from physical recognition.

Each identity owns full and largest-positive-area-component hypotheses. Each
query uses its own matching visible-state template, compared with *every*
rival visible-state template. Do not conflate self-full mismatch with rival
ambiguity. Retain the earlier full-template diagnostic separately.
"""
import numpy as np
from identity_margin import coefficients,curves
from test_native_attenuation import cover,FRACTIONS
from test_canonical_margin import canonical
from test_specificity import parts


def compare(shapes,scale,sigma):
    n=len(shapes);full=[canonical(p) for p in shapes];core=[canonical(parts(p)[0]) for p in shapes];r=cover(full+core,scale);v=coefficients(r,sigma*scale);out=[]
    for i,p in enumerate(r):
        identity=i%n;rivals=[j for j in range(2*n) if j%n!=identity];c=v[i]-v[rivals];m=curves(p[None],c,[np.asarray(FRACTIONS)*p.sum()])[0]
        out.append({'identity':identity,'query_state':i//n,'rivals':rivals,'margin':m.tolist(),'native_core_share':parts(shapes[identity])[0].area/shapes[identity].area})
    return out
