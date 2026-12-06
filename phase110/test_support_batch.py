"""Differential verification of sparse/batched global certificates."""
import json,time
from pathlib import Path
import numpy as np
from support_certificate import Support,compare as scalar,domain,enclosure
from support_batch import compare,representatives,batch_enclosure
from support_certificate_fixtures import families,graph
from test_support_certificate import known
DEST=Path(__file__).resolve().parents[1]/'.ci-output/phase110'


def main():
    rows=[];old=json.loads((DEST/'support_certificate_oracles.json').read_text());expected={(x['id'],x['relation']):x['result']['status'] for x in old['families']}
    for seed in (110251,110261):
        for f in families(seed):
            for rel in ('near','distinct'):
                a,b=Support(f['a']),Support(f[rel]);z=compare(a,b,.05,[f['inverse']]);assert z['status']==expected[f['id'],rel],(f['id'],rel,z);rows.append({'id':f['id'],'relation':rel,'status':z['status'],'boxes':z['boxes']})
    rng=np.random.default_rng(110311);boxes_checked=0
    # If the full-sample scalar cannot prune a box, sparse-only pruning must
    # not claim a larger lower bound. Batch may be more conservative.
    for i in range(20):
        x=rng.uniform(-.5,.5,(6,2));y=rng.uniform(-.5,.5,(6,2));a,b=Support(graph(x,[[0,1],[1,2],[2,3],[4,5]])),Support(graph(y,[[0,1],[1,2],[2,3],[4,5]]));d=domain(a,b,.08838834764831845)
        q=[];r=[]
        for j in range(16):
            z=np.sort(rng.uniform(d[:,0],d[:,1],(2,4)),axis=0).T;q.append(z);r.append(int(rng.choice([-1,1])))
        # Run one box at a time so surviving records can be mapped exactly.
        for z,f in zip(q,r):
            p=enclosure(a,b,z,f,.08838834764831845);v=batch_enclosure(a,b,[z],[f],.08838834764831845,representatives(a.samples),representatives(b.samples));
            if p is not None and p[1]<=p[3]+1e-10:assert v,('unsafe batch pruning',i,z.tolist(),f,p)
            if p is not None and v:assert v[0][2]<=p[1]+1e-9,('unsafe sparse lower',i,p[1],v[0][2])
            boxes_checked+=1
    print('inherited relation parity',len(rows),'scalar interval differential',boxes_checked);(DEST/'support_batch_parity.json').write_text(json.dumps({'relations':rows,'interval_boxes':boxes_checked},indent=2)+'\n')

if __name__=='__main__':main()
