"""Independent geometric equivalence screen under continuous rigid transformations.
Not a human observer. Uses exact normalized polygon overlap with angle search.
"""
import numpy as np
import shapely as S
from shapely.affinity import translate,scale,rotate
from scipy.optimize import minimize_scalar


def normalized(g):
    if g.is_empty:return g
    c=g.centroid;z=translate(g,-c.x,-c.y);r=np.sqrt(z.area)
    return scale(z,1/r,1/r,origin=(0,0))

class Equivalent:
    def __init__(self):self.cache={};self.pairs={};self.rotations={}
    def key(self,g):
        k=S.to_wkb(g)
        if k not in self.cache:self.cache[k]=normalized(g)
        return k,self.cache[k]
    def pair(self,g,h):
        kg,g=self.key(g);kh,h=self.key(h);key=tuple(sorted((kg,kh)))
        if kg>kh:kg,kh,g,h=kh,kg,h,g
        if key in self.pairs:return self.pairs[key]
        if g.is_empty or h.is_empty:return 1. if g.is_empty!=h.is_empty else 0.
        # Exact area overlap after each transform. Search all angles and locally
        # refine the strongest sampled maxima; not a global angle certificate.
        max_overlap=0.;step=15.
        ang=np.arange(0,360,step)
        if kh not in self.rotations:
            bs=[h,scale(h,-1,1,origin=(0,0))]
            self.rotations[kh]=[(b,np.array([rotate(b,a,origin=(0,0)) for a in ang],dtype=object)) for b in bs]
        for b,rots in self.rotations[kh]:
            def f(a):return float(g.intersection(rotate(b,a,origin=(0,0))).area)
            v=S.area(S.intersection(g,rots));max_overlap=max(max_overlap,v.max())
            for j in np.argsort(v)[-2:]:
                r=minimize_scalar(lambda a:-f(a),bounds=(ang[j]-step,ang[j]+step),method='bounded',options={'xatol':.06})
                max_overlap=max(max_overlap,-r.fun)
        d=max(0.,1-max_overlap/(2-max_overlap));self.pairs[key]=d;return d
    def matrix(self,gs):
        n=len(gs);m=np.full((n,n),np.inf)
        for i in range(n):
            for j in range(i):m[i,j]=m[j,i]=self.pair(gs[i],gs[j])
        return m
