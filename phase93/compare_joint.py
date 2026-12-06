"""Common latest objective observer on exported generated shapes, including negatives."""
import json,sys
from pathlib import Path
import numpy as np
import joint_motif as M
from joint import CH,J,I,S,ROOT

def main():
    files=[ROOT/'phase92'/k/'alphabet92.json' for k in ('92006','92009')]+[ROOT/'phase93'/k/'alphabet92.json' for k in ('93001','93002','93003','93004','93005')];out={}
    for p in files:
        z=json.loads(p.read_text());w,h=map(round,z['layout']);a=np.stack([S.O.raster([np.array(q) for q in z['mapping'][c]],w*2,h*2,ss=4) for c in CH]);f=[M.features(x) for x in a];d,ctx,ink=M.distances(f);v=d[I,J];order=np.argsort(v);out[p.parent.name]={'min':float(v.min()),'q10':float(np.quantile(v,.1)),'mean':float(v.mean()),'nearest':[[CH[I[k]]+CH[J[k]],float(v[k])] for k in order[:15]],'matrix':d.tolist()};print(p.parent.name,out[p.parent.name]['min'],out[p.parent.name]['q10'],out[p.parent.name]['nearest'][:4],flush=True)
    (ROOT/'phase93'/'common_objective_pairs.json').write_text(json.dumps({'order':CH,'note':'Latest synthesis observer on exported rasters. Not independent or human-validated.','runs':out},indent=2))
if __name__=='__main__':main()
