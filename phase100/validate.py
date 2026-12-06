"""Frozen rejection fixtures and conventional controls. No synthesis."""
import sys,json,itertools,time,multiprocessing as mp
from pathlib import Path
import numpy as np
import observer as O
import context as C
ROOT=O.ROOT
sys.path[:0]=[str(ROOT/'phase92'),str(ROOT/'orthography_phase85')]
from regress import load,CH
import physical85 as P
import subprocess
F=None

def worker(ij):
    i,j=ij;v,a=O.pair(F[i],F[j]);return i,j,v,a

def matrix(a):
    global F
    F=[O.describe(x) for x in a];s=np.zeros((len(O.CHANNELS),len(a),len(a)));v=np.zeros_like(s,dtype=bool)
    with mp.get_context('fork').Pool(4) as pool:
        for i,j,x,y in pool.imap_unordered(worker,itertools.combinations(range(len(a)),2),chunksize=3):s[:,i,j]=s[:,j,i]=x;v[:,i,j]=v[:,j,i]=y
    counts=np.stack([x['counts'] for x in F]);peaks=np.stack([x['peak'] for x in F]);F=None;return s,v,counts,peaks

CASES={'93':('phase93/93005_vector/alphabet92.json',['i61','pxy']), '94':('phase94/94008/alphabet94.json',['adhiopqsvyz0578','gm14']), '95':('phase95/95005/alphabet94.json',['jx4567','cdv']), '99':('phase97/99001/alphabet94.json',['08','t9'])}
def main():
    dest=Path(__file__).parent;data={};groups={};out={};I,J=np.triu_indices(36,1)
    for k,(p,g) in CASES.items():data[k]=load(ROOT/p);groups[k]=g
    for k in P.NAMES:
        family=subprocess.check_output(['fc-match','-f','%{family}',k],text=True);assert k in family,(k,family)
        data[k]=P.control(k,58)
    for k,a in data.items():
        t=time.monotonic();path=dest/('matrix_'+k.replace(' ','_')+'.npz')
        if path.exists():
            z=np.load(path);s,v,counts,peaks=[z[x] for x in ('score','available','counts','peaks')]
        else:
            s,v,counts,peaks=matrix(a);np.savez_compressed(path,score=s,available=v,counts=counts,peaks=peaks)
        out[k]={'observed_pairs':v[:,I,J].sum(1).tolist(),'ring_count_at_half_contrast':(counts[:,:,1]>0).sum(0).tolist(),'median_peak':np.median(peaks,axis=0).tolist()}
        print(k,'seconds',round(time.monotonic()-t,2),out[k],flush=True)
    def read(k):return np.load(dest/('matrix_'+k.replace(' ','_')+'.npz'))
    controls=np.concatenate([read(k)['score'][:,I,J] for k in P.NAMES],axis=1)
    threshold=np.array([np.quantile(x[x>0],.9) for x in controls]);print('threshold',threshold,flush=True)
    for k,a in data.items():
        z=read(k);s=z['score'];v=z['available'];rings=np.flatnonzero(z['counts'][:,0,1]);ix,jx=np.triu_indices(len(rings),1);i,j=rings[ix],rings[jx]
        if k in P.NAMES:
            con=np.concatenate([read(f)['score'][:,I,J] for f in P.NAMES if f!=k],axis=1);t=np.array([np.quantile(x[x>0],.9) for x in con])
        else:t=threshold
        flags=s>=t[:,None,None];r=O.risk(s,t);loadrisk=np.sum(np.maximum(r,0)**4,axis=2);loadmax=loadrisk.max(axis=1);row=out[k];row.update(thresholds=t.tolist(),pair_flags_per_channel=flags[:,I,J].sum(1).tolist(),any_flags=int(flags[:,I,J].any(0).sum()),max_family_load=loadmax.tolist(),ring_pairs=len(i),ring_pairs_with_enclosure_evidence=int(v[4,i,j].sum()),ring_pairs_flagged=int(flags[3:,i,j].any(0).sum()),ring_pair_median_enclosure=float(np.median(s[4,i,j])) if len(i) else None,groups={})
        for g in groups.get(k,[]):
            p=[(CH.index(c),CH.index(d)) for c,d in itertools.combinations(g,2)];x,y=np.array(p).T;row['groups'][g]={'pairs':len(p),'flagged_any':int(flags[:,x,y].any(0).sum()),'flagged_by_channel':flags[:,x,y].sum(1).tolist(),'max_scores':s[:,x,y].max(1).tolist()}
        print(k,{x:row[x] for x in ('any_flags','ring_pairs','ring_pairs_flagged','max_family_load','groups')},flush=True)
    (dest/'validation.json').write_text(json.dumps({'channels':O.CHANNELS,'thresholds':threshold.tolist(),'banks':out,'note':'Experimental thresholds, no human confusion labels; conditional reference percentiles do not establish specificity. No glyphs generated.'},indent=2))
if __name__=='__main__':main()
