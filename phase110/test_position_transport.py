"""Independent dense shifts and targeted previously unresolved controls."""
import argparse,json,sys
from pathlib import Path
from itertools import product
from concurrent.futures import ProcessPoolExecutor
import numpy as np
import shapely as S
from shapely import affinity as A
from identity_margin import coefficients,worst
from position_transport import enclosure,adaptive
from test_native_attenuation import cover,OFFSETS,CELL
from test_specificity import CH,NAMES,load_font
ROOT=Path(__file__).resolve().parents[1];DEST=ROOT/'.ci-output/phase110'


def oracle():
    rows=[]
    for split,seed in [('development',110231),('holdout',110241)]:
        rng=np.random.default_rng(seed)
        for k in range(40):
            scale=int(rng.choice((1,2)));offset=OFFSETS[k%len(OFFSETS)];half=rng.uniform(.02,.25,2);a=rng.uniform(4,8,2);b=a+rng.uniform(1,5,2);p=S.box(*a,*b)
            if k%2:p=A.rotate(p,float(rng.uniform(0,180)))
            q=cover([p],scale,offset)[0];c=rng.normal(size=(3,*q.shape));budget=float(rng.choice((0.,.025,.1,.5,1.))*q.sum());lo,hi=enclosure(p,c,budget,half,scale,offset);z=[worst(q,v,budget)[0] for v in c];assert np.allclose(z,hi,atol=1e-9)
            exact0,up0=enclosure(p,c,budget,(0.,0.),scale,offset);assert np.allclose(exact0,hi,atol=1e-9)
            samples=[]
            for dx,dy in [*product(*[(-x,0.,x) for x in half]),*rng.uniform(-half,half,(12,2))]:
                v=cover([A.translate(p,dx,dy)],scale,offset)[0];m=np.array([worst(v,t,budget)[0] for t in c]);assert np.all(m>=lo-1e-8),(split,k,m,lo);samples.append(m.tolist())
            rows.append({'split':split,'case':k,'scale':scale,'half':half.tolist(),'budget':budget,'lower':lo.tolist(),'center':hi.tolist(),'sample_min':np.min(samples,axis=0).tolist()})
    # A 1x1 pixel crossing, coefficient 1 on left and -1 on right; no deletion.
    p=S.box(6.5,7.,7.5,8.);q=cover([p],1)[0];c=np.zeros_like(q);c[7,6]=1.;c[7,7]=-1.;lo,hi=enclosure(p,c[None],0.,(.25,0.),1);assert abs(hi[0])<1e-9 and abs(lo[0]+.5)<1e-9
    return rows


def task(t):
    row,shapes=t;scale=row['scale'];offset=tuple(row['offset']);templates=cover(shapes,scale,offset);v={s:coefficients(templates,s*scale) for s in (.6,1.2)};out=[]
    for r in row['rows']:
        i=CH.index(r['query']);old=np.array(r['continuous_lower'])[:,2];sample=np.array(r['sample_min'])[:,2];ids=np.flatnonzero((old<=0)&(sample>0));
        if not len(ids):continue
        rivals=[CH.index(r['rivals'][j]) for j in ids];f=v[r['sigma']];c=f[i]-f[rivals];b=.025*templates[i].sum();z=adaptive(shapes[i],c,b,scale,offset,limit=128)
        lo=np.maximum(z['lower'],old[ids]);up=np.minimum(z['upper'],sample[ids]);assert np.all(lo<=up+1e-8);out.append({'query':r['query'],'sigma':r['sigma'],'rivals':''.join(CH[j] for j in rivals),'old_lower':old[ids].tolist(),'old_sample':sample[ids].tolist(),'lower':lo.tolist(),'upper':up.tolist(),'sample_at':z['sample_at'],'cells':z['cells']})
    return {'bank':row['bank'],'scale':scale,'offset':offset,'rows':out}


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--font');x=ap.parse_args();DEST.mkdir(parents=True,exist_ok=True)
    if not x.font:(DEST/'position_transport_oracles.json').write_text(json.dumps(oracle(),separators=(',',':'))+'\n');print('80 independent box oracles passed',flush=True);return
    shapes=[A.translate(p,2,3) for p in load_font(x.font)[0]];rows=[json.loads(s) for s in (DEST/'identity_margin.jsonl').open() if f'"bank": "{x.font}"' in s];assert len(rows)==14,len(rows)
    out=[]
    with ProcessPoolExecutor(max_workers=4) as pool:
        for r in pool.map(task,[(row,shapes) for row in rows]):
            out.append(r);n=sum(len(z['rivals']) for z in r['rows']);unknown=sum(sum(a<=0<b for a,b in zip(z['lower'],z['upper'])) for z in r['rows']);negative=sum(sum(b<=0 for b in z['upper']) for z in r['rows']);print(r['bank'],r['scale'],r['offset'],n,'unknown',unknown,'negative',negative,flush=True)
    path=DEST/f'position_transport_{x.font.replace(" ","_")}.json';path.write_text(json.dumps(out,separators=(',',':'),allow_nan=False)+'\n')

if __name__=='__main__':main()
