"""Cycle-phase oracles and independent native topology families."""
import json
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from general_graph import cycle_fits,shift_closed,descriptor,compare
from path_registration import transform_points
from general_graph_fixtures import families
from test_specificity import CH,NAMES,load_font,parts,historical
ROOT=Path(__file__).resolve().parents[1];DEST=ROOT/'.ci-output/phase110'


def cycle_oracles():
    rng=np.random.default_rng(110221);rows=[]
    for i in range(24):
        t=np.arange(7)*2*np.pi/7;r=rng.uniform(4,7,len(t));p=np.column_stack((r*np.cos(t),r*np.sin(t)));p=np.vstack((p,p[0]));theta=rng.uniform(-np.pi,np.pi);s=rng.uniform(.4,2);c,d=np.cos(theta)*s,np.sin(theta)*s;f=-1 if i%2 else 1;m=[c,-f*d,d,f*c,*rng.uniform(-10,10,2)];q=transform_points(p,m);phase=rng.random();q=shift_closed(q,phase)
        if i%3:q=q[::-1]
        q=np.vstack([z for a,b in zip(q[:-1],q[1:]) for z in (a,.37*a+.63*b)]+[q[-1]])
        z=min(cycle_fits(p,q),key=lambda v:v['rms']);assert z['maximum']<1e-6,(i,z);rows.append({'case':i,'phase':phase,'rms':z['rms'],'maximum':z['maximum'],'matrix':z['matrix']})
    return rows


def one(f):
    a=descriptor(f['a']);rows=[]
    for rel in ('near','attached','double','distinct','detached','exact'):
        b=descriptor(f[rel]);z=compare(a,b,route=rel in ('near','attached','exact'));rows.append({'id':f['id'],'relation':rel,'known_transform':f['transform'],'result':z})
    return rows


def main():
    DEST.mkdir(parents=True,exist_ok=True);(DEST/'cycle_oracles.json').write_text(json.dumps(cycle_oracles(),indent=2)+'\n');print('cycle oracles passed',flush=True)
    tasks=[f for seed in (110201,110211) for f in families(seed)];rows=[]
    with ProcessPoolExecutor(max_workers=4) as p:
        for z in p.map(one,tasks,chunksize=1):
            rows.extend(z);print(z[0]['id'],[(r['relation'],r['result'].get('proposal_rms'),r['result'].get('topology')) for r in z],flush=True)
    (DEST/'general_graph_families.json').write_text(json.dumps(rows,allow_nan=False,separators=(',',':'))+'\n')

if __name__=='__main__':main()
