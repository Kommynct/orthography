"""Test monotonicity, earlier fixtures and real simultaneous solver."""
from pathlib import Path
import json
import numpy as np
import joint99 as J
from solver_worst import solve
C=J.C;refs=J.G.C.references();I,K=np.triu_indices(36,1);ch='abcdefghijklmnopqrstuvwxyz0123456789'
R=J.ROOT
rng=np.random.default_rng(99001)
res={'alpha':J.ALPHA,'worst_pair_weight':8,'data':{},'monotonic':{}}
for name in ['93','94','95',*C.FONTS,'97002','97003','98001']:
    if name.isdigit() and len(name)==5:
        d=np.load(R/'phase97'/name/'native_structural.npz')['d']
    else:
        d=np.concatenate([np.load(R/'phase96'/f'matrix_{name}.npz')['d'],np.load(R/'phase97'/f'latent_{name}.npz')['d'],np.load(R/'phase97'/f'junctions_{name}.npz')['d']])
    a=d[:,I,K];old=C.risk(a,refs);new=J.risk(a,refs);r=J.channel_cost(a,refs);tested=hidden=visible=0
    for k,b in enumerate(refs):
        # Improve only one finite non-dominant channel, holding all other evidence fixed.
        sel=np.isfinite(a[k])&(r[k]<old-1e-8)&(r[k]>1e-8)
        p=a[:,sel].copy();p[k]+=max(float(np.quantile(b,.1)),1e-6)*.1
        v=C.risk(p,refs);w=J.risk(p,refs)
        tested+=int(sel.sum());hidden+=int(np.isclose(v,old[sel],rtol=0,atol=1e-12).sum());visible+=int((w<new[sel]-1e-13).sum())
    assert tested==hidden==visible,(name,tested,hidden,visible)
    row={'pairs':630,'old_mean':float(old.mean()),'new_mean':float(new.mean()),'old_worst':float(old.max()),'new_worst':float(new.max()),'tested_nondominant_improvements':tested,'old_hidden':hidden,'new_visible':visible}
    res['data'][name]=row
# All non-dominant improvements in a 36-way coupled rewrite were previously invisible.
n=36;owners=np.repeat(np.arange(n),2);base=np.arange(0,2*n,2);d=np.zeros((2,2*n,2*n));b=refs[0];m=b[0]
for i in range(n):
    for j in range(i):
        v=np.array([[[.5,.4],[.4,.5]],[[.7,.7],[.7,.9]]])*m
        d[:,2*i:2*i+2,2*j:2*j+2]=v;d[:,2*j:2*j+2,2*i:2*i+2]=v.transpose(0,2,1)
old=C.risk(d,[b,b]);new=J.risk(d,[b,b]);np.fill_diagonal(old,0);np.fill_diagonal(new,0)
opt=np.ones((2,2*n,2*n));ctx=np.zeros_like(old)
p,o=solve(old,opt,ctx,owners,base,seconds=10,gap=0);q,w=solve(new,opt,ctx,owners,base,seconds=10,gap=0,guard=old)
assert o['changed']==0 and w['changed']==36
res['solver']={'old':o,'new':w}
(R/'phase99'/'aggregation_test.json').write_text(json.dumps(res,indent=2)+'\n');print(json.dumps({k:v['new_visible'] for k,v in res['data'].items()},indent=2));print('36-way weak-channel change:',o['changed'],w['changed'])
