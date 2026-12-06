"""All-bank outline audit and held-out conventional-family comparisons."""
from pathlib import Path
import json,time,itertools
import numpy as np
import multiprocessing as mp
from outline_controls import CH,NAMES,load_font,exported
from branches import describe as branch,compare as branch_pair
from boundary_medial import describe,pair
from medial_cycles import describe_cycles,compare
ROOT=Path(__file__).resolve().parents[1];DEST=Path(__file__).parent
BANKS={'93':'phase93/93005_vector/alphabet92.json','94':'phase94/94008/alphabet94.json','95':'phase95/95005/alphabet94.json','99':'phase97/99001/alphabet94.json'}
GROUPS={'93':['i61','pxy'],'94':['adhiopqsvyz0578','gm14'],'95':['jx4567','cdv'],'99':['08','t9']}
CHANNELS=['open','cycle_shape','branch_supported','branch_shape']
D=None

def descriptor(s):return (describe(s,.3),describe_cycles(s,.3),branch(s,.3))
def worker(ij):
    i,j=ij;a,b=D[i],D[j];u=pair(a[0],b[0]);v=compare(a[1],b[1]);r,z,w=branch_pair(a[2],b[2]);return i,j,[u['score'],v['shape_similarity'],r,z]

def evaluate():
    global D
    for name in [*NAMES,*BANKS]:
        t=time.monotonic();p=DEST/('matrix_'+name.replace(' ','_')+'.npz')
        if p.exists():continue
        if name in BANKS:shapes=exported(ROOT/BANKS[name]);meta={'source':BANKS[name],'export_curve_steps':24}
        else:shapes,meta=load_font(name)
        with mp.get_context('fork').Pool(4) as pool:D=pool.map(descriptor,shapes)
        a=np.full((len(CHANNELS),36,36),np.nan)
        with mp.get_context('fork').Pool(4) as pool:
            for i,j,v in pool.imap_unordered(worker,itertools.combinations(range(36),2),chunksize=2):a[:,i,j]=a[:,j,i]=[np.nan if x is None else x for x in v]
        count=[sum(len(p.interiors) for p in (s.geoms if s.geom_type=='MultiPolygon' else [s])) for s in shapes]
        nc=[len(x[1]) for x in D];nb=[len(x[2]['mass']) for x in D];np.savez_compressed(p,score=a,holes=count,registered=nc,branch_count=nb,metadata=json.dumps(meta))
        print(name,round(time.monotonic()-t,2),'available',np.isfinite(a[:,np.triu_indices(36,1)[0],np.triu_indices(36,1)[1]]).sum(1).tolist(),'holes',sum(count),'registered',sum(nc),'branch candidates',sum(nb),flush=True)

def report():
    data={k:np.load(DEST/('matrix_'+k.replace(' ','_')+'.npz')) for k in [*BANKS,*NAMES]};I,J=np.triu_indices(36,1);out={}
    for k,z in data.items():
        controls=np.concatenate([data[j]['score'][:,I,J] for j in NAMES if j!=k],axis=1);caps=np.nanquantile(controls,.9,axis=1);s=z['score'];available=np.isfinite(s);flag=available&(s>=caps[:,None,None]);rings=np.flatnonzero(z['holes']);rr,cc=np.triu_indices(len(rings),1);r,c=rings[rr],rings[cc];row={'caps':caps.tolist(),'available':available[:,I,J].sum(1).tolist(),'flags':flag[:,I,J].sum(1).tolist(),'union_flags':int(flag[:,I,J].any(0).sum()),'native_holes':int(z['holes'].sum()),'registered_holes':int(z['registered'].sum()),'ring_pairs':len(r),'ring_pair_flags':flag[:,r,c].sum(1).tolist(),'groups':{}}
        for group in GROUPS.get(k,[]):
            x,y=np.array([(CH.index(i),CH.index(j)) for i,j in itertools.combinations(group,2)]).T;row['groups'][group]={'pairs':len(x),'flags':flag[:,x,y].sum(1).tolist(),'union_flags':int(flag[:,x,y].any(0).sum()),'available':available[:,x,y].sum(1).tolist()}
        out[k]=row
    result={'channels':CHANNELS,'scope':'exported cubic outlines and exact conventional font families, 90th conditional control percentile, leave-one-font-out on controls; not human calibration','banks':out,'qualified':False};(DEST/'audit.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
if __name__=='__main__':
    from boundary_medial import T
    T.set_num_threads(1);evaluate();report()
