"""Same-anchor motif family diagnostic; not an acceptance policy.
Every rival must match the *same* anchor witness. Missingness stays unknown.
The diagnostic is existential: one such common-anchor star suffices to expose
repetition, not to certify the absence of any possible common cause.
"""
import itertools,json
from pathlib import Path
import numpy as np
from scipy.spatial.distance import cdist
from outline_controls import CH,NAMES,load_font,exported
from bank_audit import BANKS,GROUPS
from branches import describe as branch
from cycles import describe as cycle
from medial_cycles import TRI
ROOT=Path(__file__).resolve().parents[1];DEST=Path(__file__).parent
SIZES=(3,4,6,10,12,15,18)

def per_anchor(a,b,kind):
    if kind=='branch':
        if not len(a['mass']) or not len(b['mass']):return np.full(len(a['mass']),np.nan)
        B=b['signature'].reshape(-1,45);out=[]
        for start in range(0,len(a['mass']),32):
            stop=min(start+32,len(a['mass']));d=cdist(a['signature'][start:stop,0],B).reshape(stop-start,-1,6).min(2)/np.sqrt(45)
            out.extend((np.exp(-.5*(d/.055)**2)*np.sqrt(np.minimum(a['mass'][start:stop,None],b['mass'][None,:]))).max(1))
        return np.array(out)
    A,B=a['cycles'],b['cycles'];out=np.full(len(A),np.nan)
    for i,x in enumerate(A):
        if B:out[i]=max(np.exp(-.5*(cdist(x['signature'][:1],y['signature']).min()/np.sqrt(len(TRI[0]))/.055)**2)*np.sqrt(min(x['ink_fraction'],y['ink_fraction'])) for y in B)
    return out

def scan(desc,kind,groups=()):
    best={k:None for k in SIZES};specific={g:None for g in groups};all_rows=[]
    for i,a in enumerate(desc):
        size=len(a['mass']) if kind=='branch' else len(a['cycles']);m=np.full((size,len(desc)),np.nan)
        for j,b in enumerate(desc):
            if i!=j:m[:,j]=per_anchor(a,b,kind)
        all_rows.append(m)
        for w,row in enumerate(m):
            valid=np.flatnonzero(np.isfinite(row));rank=valid[np.argsort(-row[valid],kind='stable')]
            for k in SIZES:
                if len(rank)<k-1:continue
                r=rank[:k-1];s=float(row[r].min());item={'minimum':s,'mean':float(row[r].mean()),'anchor':CH[i],'witness':w,'rivals':''.join(CH[j] for j in r)}
                if best[k] is None or (s,item['mean'])>(best[k]['minimum'],best[k]['mean']):best[k]=item
            for group in groups:
                if CH[i] not in group:continue
                rivals=[CH.index(c) for c in group if c!=CH[i]]
                if not np.isfinite(row[rivals]).all():continue
                s=float(row[rivals].min());item={'minimum':s,'mean':float(row[rivals].mean()),'anchor':CH[i],'witness':w,'rivals':''.join(CH[j] for j in rivals)}
                if specific[group] is None or (s,item['mean'])>(specific[group]['minimum'],specific[group]['mean']):specific[group]=item
    return {'max_minimum_star':best,'known_groups':specific},all_rows

def main():
    out={}
    for k in [*NAMES,*BANKS]:
        shapes=load_font(k)[0] if k in NAMES else exported(ROOT/BANKS[k]);row={};arrays={}
        for kind,fun in [('branch',branch),('cycle',cycle)]:
            d=[fun(s) for s in shapes];r,m=scan(d,kind,GROUPS.get(k,()));row[kind]=r
            for i,x in enumerate(m):arrays[f'{kind}_{CH[i]}']=x
        out[k]=row;np.savez_compressed(DEST/('family_'+k.replace(' ','_')+'.npz'),**arrays)
        print(k, {kind:{size:None if v is None else round(v['minimum'],3) for size,v in r['max_minimum_star'].items()} for kind,r in row.items()},flush=True)
    (DEST/'family.json').write_text(json.dumps({'scope':'one shared anchor witness, maximum minimum score over observed rivals, no human-calibrated cap','banks':out,'qualified':False},indent=2)+'\n')
if __name__=='__main__':main()
