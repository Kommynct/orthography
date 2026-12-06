import sys,json,time
from pathlib import Path
import numpy as np
import context as C
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'phase92'),str(ROOT/'orthography_phase85')]
from regress import load,CH
import physical85 as P
from context85 import Optics

def main():
    path=Path(__file__).parent;out={'parity':C.parity(),'offsets':C.OFFSETS,'banks':{}};ch=CH+' ';I,J=np.triu_indices(36,1)
    banks={'99':load(ROOT/'phase97/99001/alphabet94.json'),**{n:P.control(n,58) for n in P.NAMES}}
    for name,a in banks.items():
        h,w=a.shape[1:];a=a[:,:h//2*2,:w//2*2].reshape(36,h//2,2,w//2,2).mean((2,4));row={};t=time.monotonic()
        for sigma in (1.2,2.5):
            old=Optics(a,sigma).stress();b=C.basis(a,sigma,((0.,0.),))[0];d,_=C.distances(b,b);np.fill_diagonal(d,np.inf);mask=np.isfinite(old);err=float(np.max(abs(old[mask]-d[mask])));assert err<1e-10,err
            r=C.audit(a,sigma);row[str(sigma)]={'aligned':float(old[I,J].min()),'aligned_parity':err}
            for mode,(d,wit) in r.items():
                ix=int(d[I,J].argmin());i,j=I[ix],J[ix];row[str(sigma)][mode]={'minimum':float(d[i,j]),'blank_minimum':float(d[:36,36].min()),'pair':ch[i]+ch[j],'witness':wit[i,j].tolist(),'pairs_below_aligned_minimum':int((d[I,J]<old[I,J].min()-1e-12).sum())}
                assert np.all(d[mask]<=old[mask]+1e-10)
                np.savez_compressed(path/f'context_{name.replace(" ","_")}_{sigma}_{mode}.npz',margin=d,witness=wit)
        out['banks'][name]=row;print(name,round(time.monotonic()-t,2),row,flush=True);(path/'context_validation.json').write_text(json.dumps(out,indent=2))
if __name__=='__main__':main()
