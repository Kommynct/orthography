"""Independent exported geometry fixture audit. No fixture used as generation seed."""
import json,sys,subprocess
from pathlib import Path
import numpy as np
from scipy.ndimage import zoom
import synth94 as Q
from regress import load
import physical85 as P

def inspect(a):
    f=[Q.features(x) for x in a];d,_,_=Q.matrices(f);tri=Q.I,Q.J;z=d[:,tri[0],tri[1]];ratio=z/Q.FLOORS[:,None];order=np.argsort(ratio.min(0));return {'min':z.min(1).tolist(),'violations':int((ratio.min(0)<1).sum()),'worst':[(Q.CH[tri[0][i]]+Q.CH[tri[1][i]],z[:,i].tolist()) for i in order[:15]],'selected':{x+y:d[:,Q.CH.index(x),Q.CH.index(y)].tolist() for g in ('i61','pxy','mu4','kx') for i,x in enumerate(g) for y in g[i+1:]},'stats':dict(zip(Q.CH,[v[5].tolist() for v in f]))}
if __name__=='__main__':
    p=Path(sys.argv[1]);r={'floors':Q.FLOORS.tolist(),'previous':inspect(load(Q.ROOT/'phase93/93005_vector/alphabet92.json'))};
    if p.exists():r['candidate']=inspect(load(p))
    for n in P.NAMES:
        a=P.control(n,58);out=np.zeros((36,58,30),np.float32)
        for i,x in enumerate(a):
            if x.shape[1]>30:out[i]=zoom(x,(1,30/x.shape[1]),order=1)
            else:out[i,:, (30-x.shape[1])//2:(30-x.shape[1])//2+x.shape[1]]=x
        r[n]=inspect(out)
    for n,v in r.items():
        if isinstance(v,dict):print(n,v['violations'],v['min'],v['selected'],flush=True)
    (p.parent/'fixture94.json' if p.exists() else Q.ROOT/'phase94/fixture_pre.json').write_text(json.dumps(r,indent=2))
