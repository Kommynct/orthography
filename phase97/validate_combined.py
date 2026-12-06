"""Reference-rank and nuisance checks; no human confusion ground truth."""
import sys,json,itertools,subprocess
from pathlib import Path
import numpy as np
from scipy.ndimage import shift,rotate,gaussian_filter
import combined as C
ROOT=C.ROOT;sys.path[:0]=[str(ROOT/'phase92'),str(ROOT/'orthography_phase85')]
from regress import load,CH
import physical85 as P
I,J=np.triu_indices(36,1);out=Path(__file__).parent;keys=['93','94','95',*C.FONTS];rng=np.random.default_rng(9702)
fixtures={'93':('phase93/93005_vector/alphabet92.json','i61','pxy'),'94':('phase94/94008/alphabet94.json','adhiopqsvyz0578','gm14'),'95':('phase95/95005/alphabet94.json','jx4567','cdv')}
def matrix(k):return np.concatenate([np.load(ROOT/'phase96'/f'matrix_{k}.npz')['d'],np.load(out/f'latent_{k}.npz')['d']])
def report(d,refs,groups=()):
    r=C.risk(d,refs);np.fill_diagonal(r,0);z={'pairs_above_reference_risk_0.60653':int((r[I,J]>np.exp(-.5)).sum()),'worst_load':float(r.sum(1).max()),'mean_risk':float(r[I,J].mean()),'closest_pairs':[(CH[I[i]]+CH[J[i]],float(r[I[i],J[i]])) for i in np.argsort(-r[I,J])[:20]],'groups':{}}
    for g in groups:
        ix=np.array([CH.index(x) for x in g]);i,j=np.triu_indices(len(ix),1);v=r[ix[i],ix[j]];random=np.array([rng.choice(36,len(ix),replace=False) for _ in range(20000)]);null=r[random[:,i],random[:,j]].mean(1);z['groups'][g]={'flagged':int((v>np.exp(-.5)).sum()),'total':len(v),'cohesion':float(v.mean()),'percentile':float((null<v.mean()).mean()),'pair_risks':{CH[a]+CH[b]:float(r[a,b]) for a,b in itertools.combinations(ix,2)}}
    return z
ref=C.references();res={'reference_pooled':{},'held_out_font':{},'nuisance':{}}
for k in keys:
    d=matrix(k);res['reference_pooled'][k]=report(d,ref,fixtures.get(k,('',))[1:]);print(k,res['reference_pooled'][k]['worst_load'],flush=True)
    if k in C.FONTS:res['held_out_font'][k]=report(d,C.references((k,)))
for k in ['95',*C.FONTS]:
    if k=='95':a=load(ROOT/fixtures[k][0])
    else:
        name=k.replace('_',' ');assert name in subprocess.check_output(['fc-match','-f','%{family}',name],text=True);a=P.control(name,58)
    f=[C.describe(x) for x in a];base=C.risk(matrix(k),ref);np.fill_diagonal(base,-np.inf);rows={}
    for mode in ('copy','shift','rotate','blur','reflect'):
        v=[];errors=0
        for i,x in enumerate(a):
            z=x if mode=='copy' else shift(x,(1.1,-.9),order=1) if mode=='shift' else rotate(x,11,reshape=True,order=1) if mode=='rotate' else gaussian_filter(x,1.0) if mode=='blur' else x[:,::-1]
            y=C.describe(z);own=float(C.risk(C.pair(f[i],y)[:,None,None],ref)[0,0]);v.append(own);errors+=own<=base[i].max()
        rows[mode]={'risk_q05_median':np.quantile(v,[.05,.5]).tolist(),'self_risk_not_above_max_untransformed_rival':int(errors)}
    res['nuisance'][k]=rows
(out/'combined_validation.json').write_text(json.dumps(res,indent=2));print('done',flush=True)
