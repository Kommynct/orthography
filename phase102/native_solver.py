"""Joint native constraint restoration. Four-identity fixtures only.
No bank, population, individual accepted glyph proposals or alphabet output.
The legacy exact gate is unchanged and always checked.
"""
import sys,json
from pathlib import Path
import numpy as np
import torch as T
from scipy.optimize import linprog
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'phase101'),str(ROOT/'phase100')]
from continuation import ContinuationGraph
from gate import assess_model,compare
from test_overhaul import policy
from restoration import measure
from family import scan
import path_witness as W

class Native:
    def __init__(self,seed):
        self.m=ContinuationGraph(4,5,seed=seed);self.m.hard_feedback=True;self.p=policy(4);self.count=0
        assert all(x.is_empty for x in self.m.native()[0]);self.params=[self.m.xy,self.m.width,self.m.bend,self.m.angle,self.m.smooth,self.m.edge]
        self.sizes=[p.numel() for p in self.params];self.offset=np.cumsum([0]+self.sizes)
        # All four hard-empty identities receive their first activation together.
        # Latent adjacency ranks are random, not selected from prior geometry.
        with T.no_grad():self.m.edge.scatter_(1,self.m.edge.topk(3,dim=1).indices,1.)
    def pack(self):return T.cat([p.detach().flatten() for p in self.params]).numpy().copy()
    def assign(self,x):
        with T.no_grad():
            for i,p in enumerate(self.params):p.copy_(T.as_tensor(x[self.offset[i]:self.offset[i+1]]).reshape(p.shape))
    def eval(self,x):
        self.assign(x);self.count+=1
        try:o=assess_model(self.m,self.p)
        except ValueError:return None
        r=o['residuals'];a=o['raster'];f=[W.describe(z) for z in a];n=len(a);s=np.zeros((n,n));new=r.copy();c=2
        for i in range(n):
            for j in range(i+1,n):s[i,j]=s[j,i]=W.pair(f[i],f[j])[0][1];new[f'pair/shared_path/{i}/{j}']=s[i,j]/self.p.pair_caps[c]-1
        for i in range(n):new[f'load/shared_path/{i}']=(s[i]**4).sum()/self.p.load_caps[c]-1
        for k,(v,ids) in scan(s,tuple(self.p.cluster_caps[c])).items():new[f'cluster/shared_path/{k}']=v/self.p.cluster_caps[c][k]-1
        return r,new

def run(seed=102,rounds=8,checkpoint=None):
    n=Native(seed);x=n.pack();o=n.eval(x);assert o is not None;initial=o;keys=tuple(o[0]);rng=np.random.default_rng(seed);history=[];radius=1.4;start=x.copy()
    def vec(r):return np.array([r[k] for k in keys])
    def rank(o):return measure(vec(o[0]))
    def summary(o):return {'legacy_max':rank(o)[0],'legacy_violations':int((vec(o[0])>1e-8).sum()),'anchored_max':measure(vec(o[1]))[0],'anchored_violations':int((vec(o[1])>1e-8).sum()),'worst_legacy':sorted(o[0].items(),key=lambda q:-q[1])[:5]}
    if checkpoint is not None:
        np.savez_compressed(checkpoint,parameters=x,initial=vec(initial[0]),initial_anchored=vec(initial[1]),keys=np.array(keys),round=0,seed=seed)
    for it in range(rounds):
        # Form joint directions from exact finite differences. Each dense
        # direction perturbs all identities, with greater amplitude allocated
        # to the endpoints of violated native correspondence witnesses.
        weight=np.ones(4)
        for key,value in o[0].items():
            if value<=0:continue
            if key.startswith(('pair/','optical/')):
                for i in map(int,key.split('/')[-2:]):weight[i]+=value
        weight=np.sqrt(weight);weight/=weight.mean();a=vec(o[0]);B=[];J=[]
        for z in range(4):
            d=np.zeros_like(x)
            for k,p in enumerate(n.params[:5]):
                q=rng.choice([-1.,1.],size=p.shape)*weight.reshape((4,)+(1,)*(p.ndim-1));d[n.offset[k]:n.offset[k+1]]=q.ravel()
            d/=np.linalg.norm(d);eps=.65;l=n.eval(x-eps*d);r=n.eval(x+eps*d)
            if l is None or r is None:continue
            B.append(d);J.append((vec(r[0])-vec(l[0]))/(2*eps))
        if B:
            B=np.stack(B);J=np.stack(J,1);k=len(B);A=np.vstack((np.c_[J,-J,-np.ones(len(a))],np.r_[np.ones(2*k),0.]))
            sol=linprog(np.r_[np.zeros(2*k),1.],A_ub=A,b_ub=np.r_[-a,radius],bounds=[(0,None)]*(2*k+1),method='highs')
            if sol.success:
                d=(sol.x[:k]-sol.x[k:2*k])@B
                for frac in (1.,.5):
                    q=x+frac*d;r=n.eval(q)
                    if r is not None and rank(r)<rank(o):x,o=q,r;break
        # Discrete topology restoration is explicit. One coupled trial flips
        # one latent adjacency per identity. No isolated glyph is accepted.
        # Order of tested gates is a reproducible permutation of free variables.
        for attempt in range(3):
            q=x.copy();g=q[n.offset[-2]:].reshape(4,-1)
            for i in range(4):
                j=(it*3+attempt+i*3)%g.shape[1];g[i,j]=-1. if g[i,j]>=0 else 1.
                if not (g[i]>=0).any():g[i,j]=1.
            r=n.eval(q)
            if r is not None and rank(r)<rank(o):x,o=q,r;break
        row={'round':it+1,'evaluations':n.count,**summary(o)};history.append(row);print(json.dumps(row),flush=True)
        if checkpoint is not None:
            np.savez_compressed(checkpoint,parameters=x,initial=vec(initial[0]),initial_anchored=vec(initial[1]),keys=np.array(keys),round=it+1,seed=seed,current=vec(o[0]),current_anchored=vec(o[1]))
        if rank(o)[0]<=1e-8:break
        radius*=.95
    n.assign(x);out={'scope':'four synthetic graph identities, not alphabet synthesis','seed':seed,'initial':summary(initial),'final':summary(o),'native_evaluations':n.count,'history':history,'legacy_commit':compare(initial[0],o[0]),'anchored_comparison':compare(initial[1],o[1]),'coordinate_changes_per_identity':np.linalg.norm((x-start)[:n.sizes[0]].reshape(4,-1),axis=1).tolist(),'active_edges':(n.m.edge.detach()>=0).sum(1).tolist(),'release_qualified':False}
    return out
if __name__=='__main__':
    import argparse
    ap=argparse.ArgumentParser();ap.add_argument('--rounds',type=int,default=8);ap.add_argument('--seed',type=int,default=102);args=ap.parse_args();T.set_num_threads(1);dest=Path(__file__).parent;r=run(args.seed,args.rounds,dest/'native_checkpoint.npz');(dest/'native_validation.json').write_text(json.dumps(r,indent=2));print(json.dumps(r,indent=2))
