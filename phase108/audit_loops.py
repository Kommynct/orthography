import itertools,json,multiprocessing as mp,sys,time
from pathlib import Path
import numpy as np
from loop_alignment import describe,compare
from coherent import apply,inverse
from outline_controls import CH,NAMES,load_font,exported
from bank_audit import BANKS,GROUPS
ROOT=Path(__file__).resolve().parents[1];DEST=Path(__file__).parent;D=None
CHANNELS=('loop_exact','loop_near','loop_support','whole_dice')

def worker(ij):
    i,j=ij;return i,j,compare(D[i],D[j])

def evaluate(names):
    global D
    for name in names:
        t=time.monotonic();path=DEST/('loop_'+name.replace(' ','_')+'.npz')
        if path.exists():continue
        shapes=load_font(name)[0] if name in NAMES else exported(ROOT/BANKS[name]);
        with mp.get_context('fork').Pool(4) as pool:D=pool.map(describe,shapes)
        indices=[i for i,x in enumerate(D) if x['loops']];pairs=list(itertools.combinations(indices,2));score=np.full((len(CHANNELS),36,36),np.nan);trans=np.full((36,36,5),np.nan);rows=[]
        with mp.get_context('fork').Pool(4) as pool:
            for i,j,e in pool.imap_unordered(worker,pairs,chunksize=2):
                score[:,i,j]=score[:,j,i]=[e[k] for k in CHANNELS];trans[i,j]=e['transform'];trans[j,i]=inverse(trans[i,j]);rows.append(dict(pair=CH[i]+CH[j],**e))
        rows.sort(key=lambda x:x['pair']);holes=[d['holes'] for d in D];missing=[d['missing'] for d in D];np.savez_compressed(path,score=score,transforms=trans,holes=holes,missing=missing)
        (DEST/('loop_witness_'+name.replace(' ','_')+'.json')).write_text(json.dumps(rows,indent=2,allow_nan=False)+'\n')
        print(name,'loops',sum(holes)-sum(missing),'/',sum(holes),'pairs',len(rows),'seconds',round(time.monotonic()-t,2),flush=True)

def report():
    data={name:np.load(DEST/('loop_'+name.replace(' ','_')+'.npz')) for name in (*NAMES,*BANKS)};I,J=np.triu_indices(36,1);out={}
    for k,z in data.items():
        controls=np.concatenate([data[j]['score'][:,I,J] for j in NAMES if j!=k],axis=1);caps=np.nanquantile(controls,.9,axis=1);s=z['score'];ok=np.isfinite(s);flag=ok&(s>=caps[:,None,None]);r=np.flatnonzero(z['holes']);row={'holes':int(z['holes'].sum()),'missing':int(z['missing'].sum()),'ring_pairs':len(r)*(len(r)-1)//2,'available':ok[:,I,J].sum(1).tolist(),'flags':flag[:,I,J].sum(1).tolist(),'caps':caps.tolist(),'medians':np.nanmedian(s[:,I,J],axis=1).tolist()};out[k]=row
    result={'channels':CHANNELS,'banks':out,'qualified':False,'scope':'native cycle-anchored coherent registration; reference percentiles conditional on available loops, not human calibration'};(DEST/'loop_audit.json').write_text(json.dumps(result,indent=2,allow_nan=False)+'\n');print(json.dumps(result,indent=2))
if __name__=='__main__':
    if sys.argv[1:]==['report']:report()
    else:evaluate(sys.argv[1:] or (*NAMES,*BANKS))
