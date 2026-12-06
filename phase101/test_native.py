"""Four-identity native solver fixture only. No alphabet generation."""
import sys,json
from pathlib import Path
import numpy as np
import torch as T
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'phase100'))
from joint_graph import GraphBatch,residuals
from gate import assess_model,compare
from test_overhaul import policy
from relaxed_structure import residuals as structure
from restoration import restore
import witness

def main():
    T.set_num_threads(1);m=GraphBatch(4,4,seed=7);p=policy(4)
    # Arbitrary activated graph fixture, not design seeds for synthesis.
    with T.no_grad():m.edge[:,0]=5.;m.edge[:,3]=5.;m.smooth.fill_(-5.)
    params=[m.xy,m.width,m.bend,m.angle];x=T.cat([z.detach().flatten() for z in params]).numpy().copy();cache={}
    def assign(x):
        off=0
        with T.no_grad():
            for z in params:n=z.numel();z.copy_(T.as_tensor(x[off:off+n]).reshape(z.shape));off+=n
    def eval(x):
        key=x.tobytes()
        if key not in cache:
            assign(x);cache[key]=assess_model(m,p)
        return cache[key]['residuals']
    def directions(x,r):
        assign(x);a=m.raster(hard=True);optical=[k for k,v in sorted(r.items(),key=lambda x:-x[1]) if k.startswith(('optical/','blank/'))][:6];q=witness.residuals(a,p,cache[x.tobytes()]['witnesses'],optical)
        s=structure(m);o=residuals(a);out=[]
        for val in [q[0],q.clamp_min(0).square().sum(),s.clamp_min(0).square().sum(),o.clamp_min(0).square().sum(),a.mean()]:
            grad=T.autograd.grad(val,params,retain_graph=True,allow_unused=True);v=T.cat([T.zeros_like(z).flatten() if g is None else g.flatten() for z,g in zip(params,grad)]).detach().numpy()
            if np.linalg.norm(v)>1e-10:out.append(v)
        return out
    y,r=restore(x,eval,directions,radius=1.0,epsilon=.4,iterations=8)
    r['native_evaluations']=len(cache);r['witness_parity']=witness.parity();r['changed_identities']=int(np.count_nonzero(np.linalg.norm((y-x)[:m.xy.numel()].reshape(4,-1),axis=1)>1e-8));r['release_qualified']=False
    (Path(__file__).parent/'native_validation.json').write_text(json.dumps(r,indent=2));print(json.dumps(r,indent=2))
if __name__=='__main__':main()
