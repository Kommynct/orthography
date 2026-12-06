"""Regression fixtures, geometry diagnostics, exact context formula parity."""
import json,sys
from pathlib import Path
import numpy as np
import synth94g as G
Q=G.Q
from regress import load
import context85 as C

def run(path=None):
    old=Q.ROOT/'phase93/93005_vector/alphabet92.json';a=load(old);ff=[Q.features(x) for x in a];d,_,_=Q.matrices(ff);ix={c:Q.CH.index(c) for c in Q.CH}
    pairs={x+y:float(d[2,ix[x],ix[y]]) for x,y in [('i','6'),('i','1'),('6','1')]};assert all(v<Q.FLOORS[2] for v in pairs.values()),pairs
    stats=np.stack([v[5] for v in ff]);assert np.isfinite(stats).all() and np.all((stats[:,4]>=0)&(stats[:,4]<=1)),stats
    p=np.zeros((58,30),np.float32);p[10:48,14:17]=1;f=Q.features(p);assert 0<=f[5][4]<=1 and np.isfinite(f[5]).all()
    # Match exactly the same sampled neighbor set in the independent Phase85 implementation.
    raw=a.reshape(36,29,2,15,2).mean((2,4));par=[]
    for i,s in enumerate((2.5,1.2)):
        op=C.Optics(raw,s);ids=np.r_[np.argsort(-op.diag[:36])[:6],36];x=np.array([(l,k,r) for l in ids for k in range(36) for r in ids]);vals=op.substitutions(x)[:,1,:36];m=np.full((36,36),np.inf);np.minimum.at(m,x[:,1],vals);err=float(np.max(np.abs(m-d[-2+i])));assert err<1e-5,err;par.append(err)
    p0=json.loads((old.parent/'programs.json').read_text())['mapping'];cuts={k:sum(x['subtract'] for x in p0[k].get('regions',[])) for k in 'pxy'};assert all(cuts.values())
    res={'i61_path_distances':pairs,'path_floor':float(Q.FLOORS[2]),'bounded_fill_range':stats[:,4].min().item(),'bounded_fill_max':stats[:,4].max().item(),'straight_stroke_stats':f[5].tolist(),'old_pxy_subtractive_operations':cuts,'context_formula_max_abs_error':par,'note':'Fixture and numerical tests, not human calibration. p/x/y are construction failures; no claim their pairwise recognition similarity alone explains them.'}
    if path:
        a=load(path);f=[Q.features(x) for x in a];d,_,_=Q.matrices(f);v=d[:,Q.I,Q.J];z=v/Q.FLOORS[:,None];res['exported_candidate']={'channels':Q.CHANNELS,'floors':Q.FLOORS.tolist(),'minimums':v.min(1).tolist(),'violations':[(Q.CH[i]+Q.CH[j],v[:,k].tolist()) for k,(i,j) in enumerate(zip(Q.I,Q.J)) if z[:,k].min()<1],'selected_pairs':{x+y:d[:,ix[x],ix[y]].tolist() for s in ('i61','pxy') for i,x in enumerate(s) for y in s[i+1:]}}
    print(json.dumps(res,indent=2));return res
if __name__=='__main__':
    p=Path(sys.argv[1]) if len(sys.argv)>1 else None;res=run(p);(p.parent/'test94.json' if p else Q.ROOT/'phase94/test94.json').write_text(json.dumps(res,indent=2))
