import sys,json,itertools,multiprocessing as mp,subprocess
from pathlib import Path
import numpy as np
import common_structure as O
ROOT=O.ROOT
sys.path[:0]=[str(ROOT/'phase92'),str(ROOT/'orthography_phase85')]
from regress import load,CH
import physical85 as P
F=None
CASES={'93':('phase93/93005_vector/alphabet92.json',['i61','pxy']), '94':('phase94/94008/alphabet94.json',['adhiopqsvyz0578','gm14']), '95':('phase95/95005/alphabet94.json',['jx4567','cdv']), '99':('phase97/99001/alphabet94.json',['08','t9'])}
def worker(ij):
    i,j=ij;v,a=O.pair(F[i],F[j]);return i,j,v,a

def main():
    global F
    dest=Path(__file__).parent;data={k:load(ROOT/p) for k,(p,g) in CASES.items()}
    for k in P.NAMES:
        assert k in subprocess.check_output(['fc-match','-f','%{family}',k],text=True);data[k]=P.control(k,58)
    I,J=np.triu_indices(36,1);mat={};av={}
    for k,a in data.items():
        F=[O.describe(x) for x in a];s=np.zeros((3,36,36));v=np.zeros_like(s,bool)
        with mp.get_context('fork').Pool(4) as pool:
            for i,j,x,y in pool.imap_unordered(worker,itertools.combinations(range(36),2),chunksize=8):s[:,i,j]=s[:,j,i]=x;v[:,i,j]=v[:,j,i]=y
        mat[k]=s;av[k]=v;np.savez_compressed(dest/('matrix_'+k.replace(' ','_')+'.npz'),score=s,available=v);print(k,flush=True)
    old=json.loads((ROOT/'phase100/validation.json').read_text());out={}
    for k,s in mat.items():
        ref=np.concatenate([mat[f][:,I,J] for f in P.NAMES if f!=k],axis=1);t=np.array([np.quantile(x[x>0],.9) for x in ref]);flag=s>=t[:,None,None]
        z=np.load(ROOT/'phase100'/('matrix_'+k.replace(' ','_')+'.npz'));oldflags=z['score']>=np.array(old['banks'][k]['thresholds'])[:,None,None];combined=flag.any(0)|oldflags.any(0);groups={}
        for g in CASES.get(k,('',[]))[1]:
            ids=np.array([CH.index(x) for x in g]);i,j=np.triu_indices(len(ids),1);i,j=ids[i],ids[j];groups[g]={'n':len(i),'new_flags':int(flag[:,i,j].any(0).sum()),'old_flags':int(oldflags[:,i,j].any(0).sum()),'union_flags':int(combined[i,j].sum())}
        rings=np.flatnonzero(z['counts'][:,0,1]);i,j=np.triu_indices(len(rings),1);i,j=rings[i],rings[j];out[k]={'thresholds':t.tolist(),'new_flagged':int(flag[:,I,J].any(0).sum()),'old_flagged':int(oldflags[:,I,J].any(0).sum()),'union_flagged':int(combined[I,J].sum()),'ring_pairs':len(i),'cycle_observed':int(av[k][1,i,j].sum()),'ring_cycle_flagged':int(flag[1:,i,j].any(0).sum()),'groups':groups};print(k,out[k],flush=True)
    (dest/'structure_validation.json').write_text(json.dumps(out,indent=2))
if __name__=='__main__':main()
