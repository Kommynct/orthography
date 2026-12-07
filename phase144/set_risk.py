"""Whole-state shadow interface for signed topology and free curve transactions.
Engineering margins remain separate; this is not acceptance-v1 or an admitted
human objective. Use existing exact rasterizer and independent guard families.
"""
import hashlib
import numpy as np
from scipy.ndimage import gaussian_filter,shift
if __package__:
    from .observer import extract,distances,set_weights
    from .boundary import support,boundary_distance
else:
    from observer import extract,distances,set_weights
    from boundary import support,boundary_distance

class SetRisk:
    def __init__(self,canvas):
        self.canvas=canvas;self.cache={};self.pairs={}
    def obs(self,image):
        a=np.ascontiguousarray(image,dtype=float);k=hashlib.sha256(a.tobytes()).digest()
        if k not in self.cache:self.cache[k]=(extract(a,self.canvas.scale,self.canvas.h),support(a,self.canvas.scale,self.canvas.h))
        return k,self.cache[k]
    def compare(self,a,b):
        i,(u,x)=self.obs(a);j,(v,y)=self.obs(b)
        if (i,j) not in self.pairs:self.pairs[i,j]=np.r_[distances(u,v)[:2],boundary_distance(x,y)]
        return self.pairs[i,j]
    def evaluate(self,regions,extra=None):
        c=self.canvas;refs=[c.raster(g) for g in regions]+[np.zeros(c.shape)];obs=[self.obs(a)[1][0] for a in refs];w=set_weights(obs);rows={}
        for i,a in enumerate(refs[:-1]):
            variants={'intact':a,'uniform-fade':.5*a,'blur':gaussian_filter(a,.75*c.scale),'shift':shift(a,(0,.5*c.scale),order=1,mode='constant')}
            if extra is not None:variants.update(extra(i,regions[i],a))
            for name,q in variants.items():
                v=[];qa=self.obs(q)[1][0]
                for j,b in enumerate(refs):
                    v.append(np.r_[np.mean((q-b)**2),self.compare(q,b),distances(qa,obs[j],w[j])[-1]])
                v=np.array(v)
                for j in range(len(refs)):
                    if j!=i:rows[(i,j,name)]=v[j]-v[i]
        return rows


def shadow(base,proposal,observers,extra=None):
    """Exact whole-block evaluation, never commit based on unadmitted scores.
    Recompute rival-conditioned weights for every proposal. Report all rows,
    including blank. Do not average physical and model evidence into a scalar.
    """
    if len(base)!=len(proposal):raise ValueError('identity count changed')
    out={}
    for o in observers:
        a=o.evaluate(base,extra);b=o.evaluate(proposal,extra)
        if set(a)!=set(b):raise ValueError('incomplete row identities')
        A=np.stack(list(a.values()));B=np.stack([b[k] for k in a]);out[str(o.canvas.scale)]={'before_min':A.min(0).tolist(),'after_min':B.min(0).tolist(),'before_wrong':(A<=0).sum(0).tolist(),'after_wrong':(B<=0).sum(0).tolist(),'worsened':(B<A-1e-10).sum(0).tolist(),'n':len(A)}
    return out
