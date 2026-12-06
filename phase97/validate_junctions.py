import sys,json,time,subprocess
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'phase92'),str(ROOT/'orthography_phase85')]
from regress import load,CH
import physical85 as P
from junctions import describe,matrices,CHANNELS
import combined as C
OUT=Path(__file__).parent;I,J=np.triu_indices(36,1)
fixtures={'93':('phase93/93005_vector/alphabet92.json','i61','pxy'),'94':('phase94/94008/alphabet94.json','adhiopqsvyz0578','gm14'),'95':('phase95/95005/alphabet94.json','jx4567','cdv')}
banks={k:load(ROOT/v[0]) for k,v in fixtures.items()}
for font in P.NAMES:
    assert font in subprocess.check_output(['fc-match','-f','%{family}',font],text=True);banks[font.replace(' ','_')]=P.control(font,58)
allm={}
for k,a in banks.items():
    t=time.monotonic();d=matrices([describe(x) for x in a]);allm[k]=d;np.savez_compressed(OUT/f'junctions_{k}.npz',d=d);print(k,round(time.monotonic()-t,2),flush=True)
ref=np.concatenate([m[:,I,J] for k,m in allm.items() if 'Mono' in k],1);refs=[np.sort(x[np.isfinite(x)]) for x in ref];rng=np.random.default_rng(9703);report={}
for k,m in allm.items():
    baseline=np.concatenate([np.load(ROOT/'phase96'/f'matrix_{k}.npz')['d'],np.load(OUT/f'latent_{k}.npz')['d']]);risk=C.risk(np.concatenate([baseline,m]),C.references()+refs);j=C.risk(m,refs);np.fill_diagonal(risk,0);np.fill_diagonal(j,0);row={'worst_load':float(risk.sum(1).max()),'mean_risk':float(risk[I,J].mean()),'flags':int((risk[I,J]>np.exp(-.5)).sum()),'groups':{}}
    for g in fixtures.get(k,('',))[1:]:
        ix=np.array([CH.index(x) for x in g]);i,l=np.triu_indices(len(ix),1);v=risk[ix[i],ix[l]];random=np.array([rng.choice(36,len(ix),replace=False) for _ in range(10000)]);null=risk[random[:,i],random[:,l]].mean(1);row['groups'][g]={'flagged':int((v>np.exp(-.5)).sum()),'junctions_only':int((j[ix[i],ix[l]]>np.exp(-.5)).sum()),'total':len(v),'cohesion':float(v.mean()),'percentile':float((null<v.mean()).mean())}
    report[k]=row;print(k,row,flush=True)
(OUT/'junction_validation.json').write_text(json.dumps(report,indent=2))
