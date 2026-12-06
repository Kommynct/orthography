"""Sparse native constraint linearization, combined atomic steps only.
Four synthetic identities. No production synthesis or policy changes."""
import sys,json,time
from pathlib import Path
import numpy as np
from scipy.optimize import linprog
from cache import shared_paths,Native,T
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'phase101'))
from restoration import measure
from gate import compare

def run(rounds=4):
    T.set_num_threads(1);n=Native(102);x=n.pack();rng=np.random.default_rng(103);initial=n.eval(x);o=initial;keys=tuple(o[0]);start=x.copy();history=[];dest=Path(__file__).parent
    def vec(o):return np.array([o[0][k] for k in keys])
    def rank(o):return measure(vec(o))
    radius=1.8
    # Each block is differentiated locally, then ALL directions enter the
    # same exact-residual linear program. No block move is committed alone.
    with shared_paths() as c:
        for it in range(rounds):
            a=vec(o);B=[];J=[];eps=.45
            for i in range(4):
                for _ in range(2):
                    d=np.zeros_like(x)
                    for k,p in enumerate(n.params[:5]):
                        q=d[n.offset[k]:n.offset[k+1]].reshape(p.shape);q[i]=rng.choice([-1.,1.],size=q[i].shape)
                    d/=np.linalg.norm(d);l=n.eval(x-eps*d);r=n.eval(x+eps*d)
                    if l is None or r is None:continue
                    B.append(d);J.append((vec(r)-vec(l))/(2*eps))
            accepted=False
            if B:
                B=np.stack(B);J=np.stack(J,1);k=len(B)
                A=np.vstack((np.c_[J,-J,-np.ones(len(a))],np.r_[np.ones(2*k),0.]))
                sol=linprog(np.r_[np.zeros(2*k),1.],A_ub=A,b_ub=np.r_[-a,radius],bounds=[(0,None)]*(2*k+1),method='highs')
                if sol.success:
                    step=(sol.x[:k]-sol.x[k:2*k])@B
                    for f in (1.,.5,.25):
                        q=x+f*step;r=n.eval(q)
                        if r is not None and rank(r)<rank(o):x,o=q,r;accepted=True;break
            # Conflict-targeted hard graph flips; all active conflicting
            # identities may change in the same trial. No bank or population.
            weights=np.zeros(4)
            for key,v in o[0].items():
                if v>0 and key.startswith(('pair/','optical/')):
                    for i in map(int,key.split('/')[-2:]):weights[i]+=v
            active=np.flatnonzero(weights>0)
            if len(active)<2:active=np.arange(4)
            for _ in range(3):
                q=x.copy();g=q[n.offset[-2]:].reshape(4,-1)
                for i in active:
                    j=rng.integers(g.shape[1]);g[i,j]=1. if g[i,j]<0 else -1.
                    if not (g[i]>=0).any():g[i,j]=1.
                r=n.eval(q)
                if r is not None and rank(r)<rank(o):x,o=q,r;accepted=True;break
            row={'round':it+1,'native_evaluations':n.count,'maximum':rank(o)[0],'sum_squared':rank(o)[1],'violations':int((vec(o)>1e-8).sum()),'anchored_maximum':measure(np.array(list(o[1].values())))[0],'strict_commit':compare(initial[0],o[0])['accepted'],'cache':c.cache_info()._asdict()};history.append(row);print(json.dumps(row),flush=True)
            np.savez_compressed(dest/'native_checkpoint.npz',parameters=x,keys=np.array(keys),initial=vec(initial),current=vec(o),round=it+1,seed=102)
            out={'scope':'four synthetic identities only','initial':rank(initial),'final':rank(o),'history':history,'strict_commit':compare(initial[0],o[0]),'feasible':rank(o)[0]<=1e-8,'coordinates_changed':np.linalg.norm((x-start)[:n.sizes[0]].reshape(4,-1),axis=1).tolist(),'release_qualified':False};(dest/'native_validation.json').write_text(json.dumps(out,indent=2))
            if rank(o)[0]<=1e-8:break
            radius*=1.05 if accepted else .6
    return out
if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser();p.add_argument('--rounds',type=int,default=4);a=p.parse_args();run(a.rounds)
