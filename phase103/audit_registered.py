import sys,json,itertools,subprocess
from pathlib import Path
import numpy as np
import registered as W
ROOT=W.ROOT;sys.path[:0]=[str(ROOT/'phase92'),str(ROOT/'orthography_phase85')]
from regress import load,CH
import physical85 as P
CASES={'93':'phase93/93005_vector/alphabet92.json','94':'phase94/94008/alphabet94.json','95':'phase95/95005/alphabet94.json','99':'phase97/99001/alphabet94.json'}
def main():
    W.test();data={k:load(ROOT/p) for k,p in CASES.items()}
    for k in P.NAMES:
        assert k in subprocess.check_output(['fc-match','-f','%{family}',k],text=True);data[k]=P.control(k,58)
    I,J=np.triu_indices(36,1);mat={};av={};counts={};old={}
    for k,a in data.items():
        f=[W.describe(x) for x in a];s=np.zeros((4,36,36));v=np.zeros((36,36),bool)
        for i,j in itertools.combinations(range(36),2):s[:,i,j],v[i,j]=W.pair(f[i],f[j]);s[:,j,i]=s[:,i,j];v[j,i]=v[i,j]
        mat[k]=s;av[k]=v;counts[k]=[len(x[0]) for x in f];old[k]=np.load(ROOT/'phase100'/('matrix_'+k.replace(' ','_')+'.npz'));print(k,'tracked cycles',sum(counts[k]),flush=True)
    out={}
    for k,s in mat.items():
        refs=[f for f in P.NAMES if f!=k];ref=np.concatenate([mat[f][:,I,J][:,av[f][I,J]] for f in refs],axis=1);t=np.quantile(ref,.9,axis=1);flag=(s>=t[:,None,None])&av[k];old_s=old[k]['score'][3:5];oldref=np.concatenate([old[f]['score'][3:5][:,I,J][:,av[f][I,J]] for f in refs],axis=1);ot=np.quantile(oldref,.9,axis=1);of=(old_s>=ot[:,None,None])&av[k]
        rings=np.flatnonzero(old[k]['counts'][:,0,1]);i,j=np.triu_indices(len(rings),1);i,j=rings[i],rings[j]
        out[k]={'tracked_base_cycles':sum(counts[k]),'reference_cycle_pairs':ref.shape[1],'thresholds':t.tolist(),'old_thresholds':ot.tolist(),'observed_pairs':int(av[k][I,J].sum()),'flags':flag[:,I,J].sum(1).tolist(),'old_flags':of[:,I,J].sum(1).tolist(),'ring_pairs':len(i),'registered_ring_pairs':int(av[k][i,j].sum()),'ring_flags':flag[:,i,j].sum(1).tolist(),'old_ring_flags':of[:,i,j].sum(1).tolist()};print(k,out[k],flush=True)
    dest=Path(__file__).parent;np.savez_compressed(dest/'registered_matrices.npz',**mat);(dest/'registered_validation.json').write_text(json.dumps(out,indent=2))
if __name__=='__main__':main()
