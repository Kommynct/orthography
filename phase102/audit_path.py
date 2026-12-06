import sys,json,itertools,multiprocessing as mp
from pathlib import Path
import numpy as np
import path_witness as W
ROOT=W.ROOT;sys.path[:0]=[str(ROOT/'phase92'),str(ROOT/'orthography_phase85')]
from regress import load,CH
import physical85 as P
CASES={'93':('phase93/93005_vector/alphabet92.json',['i61','pxy']), '94':('phase94/94008/alphabet94.json',['adhiopqsvyz0578','gm14']), '95':('phase95/95005/alphabet94.json',['jx4567','cdv']), '99':('phase97/99001/alphabet94.json',['08','t9'])}
F=None
def worker(ij):
    i,j=ij;v,_=W.pair(F[i],F[j]);return i,j,v
def main():
    global F
    W.test();data={k:load(ROOT/p) for k,(p,g) in CASES.items()};data.update({k:P.control(k,58) for k in P.NAMES});I,J=np.triu_indices(36,1);mat={};out={}
    for name,a in data.items():
        F=[W.describe(x) for x in a];s=np.zeros((4,36,36))
        with mp.get_context('fork').Pool(4) as pool:
            for i,j,v in pool.imap_unordered(worker,itertools.combinations(range(36),2),chunksize=12):s[:,i,j]=s[:,j,i]=v
        mat[name]=s;print(name,flush=True)
    for name,s in mat.items():
        ref=np.concatenate([mat[k][:,I,J] for k in P.NAMES if k!=name],axis=1);t=np.quantile(ref,.9,axis=1);flags=s>=t[:,None,None];groups={}
        for g in CASES.get(name,('',[]))[1]:
            ids=[CH.index(x) for x in g];i,j=np.triu_indices(len(ids),1);i,j=np.array(ids)[i],np.array(ids)[j];groups[g]={'pairs':len(i),'flags':flags[:,i,j].sum(1).tolist()}
        old=np.load(ROOT/'phase100'/('matrix_'+name.replace(' ','_')+'.npz'))['score'][2];err=float(np.max(abs(old-s[0])));out[name]={'thresholds':t.tolist(),'flags':flags[:,I,J].sum(1).tolist(),'decreased_by_anchoring':int((s[0,I,J]-s[1,I,J]>1e-6).sum()),'raw_exact_ones':int((s[0,I,J]>=1-1e-8).sum()),'anchored_exact_ones':int((s[1,I,J]>=1-1e-8).sum()),'old_channel_parity_error':err,'groups':groups};print(name,out[name],flush=True)
    p=Path(__file__).parent;np.savez_compressed(p/'path_matrices.npz',**mat);(p/'path_validation.json').write_text(json.dumps(out,indent=2))
if __name__=='__main__':main()
