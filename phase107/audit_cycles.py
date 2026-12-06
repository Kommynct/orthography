from pathlib import Path
import itertools,json,time
import numpy as np
from outline_controls import CH,NAMES,load_font,exported
from bank_audit import BANKS
from cycles import describe,compare
from shapely.geometry import Point,box
from shapely.affinity import translate,rotate,scale
ROOT=Path(__file__).resolve().parents[1];DEST=Path(__file__).parent

def main():
    scores={};rows={};I,J=np.triu_indices(36,1)
    for k in [*NAMES,*BANKS]:
        t=time.monotonic();shapes=(load_font(k)[0] if k in NAMES else exported(ROOT/BANKS[k]));ds=[describe(s) for s in shapes];a=np.full((3,36,36),np.nan)
        for i,j in zip(I,J):
            r,z,m=compare(ds[i],ds[j]);
            if r is not None:a[:,i,j]=a[:,j,i]=r[0],z[1],m[2]
        scores[k]=a;rows[k]={'holes':sum(d['holes'] for d in ds),'registered':sum(len(d['cycles']) for d in ds),'missing':{c:d['missing'] for c,d in zip(CH,ds) if d['missing']},'support_median':float(np.median([q['ink_fraction'] for d in ds for q in d['cycles']]))}
        np.savez_compressed(DEST/('cycles_'+k.replace(' ','_')+'.npz'),score=a,holes=[d['holes'] for d in ds],registered=[len(d['cycles']) for d in ds]);print(k,rows[k],round(time.monotonic()-t,2),flush=True)
    for k,a in scores.items():
        con=np.concatenate([scores[j][:,I,J] for j in NAMES if j!=k],axis=1);caps=np.nanquantile(con,.9,axis=1);v=a[:,I,J];rows[k].update(caps=caps.tolist(),available=np.isfinite(v).sum(1).tolist(),flags=(v>=caps[:,None]).sum(1).tolist(),medians=np.nanmedian(v,axis=1).tolist())
    ring=Point(0,0).buffer(5,quad_segs=64).difference(Point(0,0).buffer(3,quad_segs=64));decorated=ring.union(box(4,-.5,8,.5));two=ring.union(translate(ring,0,9)).union(box(-1,4,1,5));fixtures=[]
    for spacing in (.6,.3,.15):
        x,y,z=[describe(s,spacing) for s in (ring,decorated,two)];fixtures.append({'spacing':spacing,'ring_holes':x['holes'],'ring_registered':len(x['cycles']),'decorated_registered':len(y['cycles']),'two_holes':z['holes'],'two_registered':len(z['cycles']),'shape_support_mass':compare(x,y),'ring_support':x['cycles'][0]['ink_fraction'],'decorated_support':y['cycles'][0]['ink_fraction']})
    out={'channels':['cycle_shape','cycle_supported','cycle_ink_fraction_match'],'banks':rows,'fixtures':fixtures,'qualified':False,'scope':'planar face cycles, approximate union of medial disks, matched reference percentiles not human-calibrated'};(DEST/'cycles.json').write_text(json.dumps(out,indent=2)+'\n');print(json.dumps(out,indent=2))
if __name__=='__main__':main()
