"""Keep prior structural regression evidence independent, with frozen cutoffs.
Combining flags is diagnostic only, not a human-calibrated release decision."""
import sys,json,itertools
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'phase97'))
import combined as C
CH='abcdefghijklmnopqrstuvwxyz0123456789';I,J=np.triu_indices(36,1);dest=Path(__file__).parent
new=json.loads((dest/'structure_validation.json').read_text());old=json.loads((ROOT/'phase100/validation.json').read_text());out={}
for k in ('93','94','95',*C.FONTS):
    label=k.replace('_',' ');a=np.load(ROOT/'phase96'/f'matrix_{k}.npz')['d'];b=np.load(ROOT/'phase97'/f'latent_{k}.npz')['d'];risk=C.risk(np.concatenate([a,b]),C.references((k,)) if k in C.FONTS else C.references());legacy=risk>np.exp(-.5)
    x=np.load(ROOT/'phase100'/f'matrix_{k}.npz')['score'];y=np.load(dest/f'matrix_{k}.npz')['score'];cur=(x>=np.array(old['banks'][label]['thresholds'])[:,None,None]).any(0)|(y>=np.array(new[label]['thresholds'])[:,None,None]).any(0);both=legacy|cur;groups={}
    for g in new[label]['groups']:
        ids=np.array([CH.index(x) for x in g]);i,j=np.triu_indices(len(ids),1);i,j=ids[i],ids[j];groups[g]={'pairs':len(i),'legacy':int(legacy[i,j].sum()),'current':int(cur[i,j].sum()),'union':int(both[i,j].sum())}
    out[label]={'legacy':int(legacy[I,J].sum()),'current':int(cur[I,J].sum()),'union':int(both[I,J].sum()),'groups':groups}
(dest/'legacy_validation.json').write_text(json.dumps(out,indent=2));print(json.dumps(out,indent=2))
