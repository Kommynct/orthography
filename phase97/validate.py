import sys,json,time,subprocess
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'phase92'),str(ROOT/'orthography_phase85')]
from regress import load,CH
import physical85 as P
from latent import describe,matrices,CHANNELS
OUT=Path(__file__).parent;I,J=np.triu_indices(36,1)
fixtures={'93':('phase93/93005_vector/alphabet92.json','i61','pxy'),'94':('phase94/94008/alphabet94.json','adhiopqsvyz0578','gm14'),'95':('phase95/95005/alphabet94.json','jx4567','cdv')}
banks={k:load(ROOT/v[0]) for k,v in fixtures.items()}
for font in P.NAMES:
    family=subprocess.check_output(['fc-match','-f','%{family}',font],text=True);assert font in family;banks[font.replace(' ','_')]=P.control(font,58)
allm={}
for k,a in banks.items():
    t=time.monotonic();d=matrices([describe(x) for x in a]);allm[k]=d;np.savez_compressed(OUT/f'latent_{k}.npz',d=d);print(k,round(time.monotonic()-t,2),flush=True)
ref=np.concatenate([m[:,I,J] for k,m in allm.items() if 'Mono' in k],1);floor=np.nanquantile(ref,.1,axis=1);report={'channels':CHANNELS,'floor':floor.tolist(),'banks':{}};rng=np.random.default_rng(9701)
for k,m in allm.items():
    ranks=np.stack([np.where(np.isfinite(a),np.searchsorted(np.sort(b[np.isfinite(b)]),a)/np.isfinite(b).sum(),np.inf) for a,b in zip(m,ref)]);r=np.exp(-ranks/.2).max(0);np.fill_diagonal(r,0);row={'pairs_flagged':int((r[I,J]>np.exp(-.5)).sum()),'worst_load':float(r.sum(1).max()),'mean_risk':float(r[I,J].mean()),'groups':{}}
    for group in fixtures.get(k,('',))[1:]:
        ix=np.array([CH.index(x) for x in group]);i,j=np.triu_indices(len(ix),1);v=r[ix[i],ix[j]];random=np.array([rng.choice(36,len(ix),replace=False) for _ in range(10000)]);null=r[random[:,i],random[:,j]].mean(1);row['groups'][group]={'flagged':int((v>np.exp(-.5)).sum()),'total':len(v),'cohesion':float(v.mean()),'percentile':float((null<v.mean()).mean())}
    report['banks'][k]=row;print(k,row,flush=True)
(OUT/'validation.json').write_text(json.dumps(report,indent=2))
