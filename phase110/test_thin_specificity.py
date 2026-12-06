"""Predeclared opening-state diagnostic and geometry equivariance."""
import argparse,json,time
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
from itertools import product
import numpy as np
from shapely import affinity as A
from audit_general_graph import bank,CH,NAMES
from thin_feature import stressed,opening
from thin_feature_fixtures import families
from structural_admission import compare
DEST=Path(__file__).resolve().parents[1]/'.ci-output/phase110'
D=None;ROWS=None


def selected(rows):
    z={r['pair']:r for r in rows if r['result']['status']=='separated'}
    def score(r):return min((x['certificate'].get('upper',float('inf')) for x in r['result']['comparisons']),default=float('inf'))
    pairs=[r['pair'] for r in sorted(z.values(),key=lambda r:(score(r),r['pair']))[:10]]
    for p in ('co','ef','hn','il','nm'):
        p=''.join(sorted(p,key=CH.index))
        if p in z and p not in pairs:pairs.append(p)
    return pairs,z


def check(pair):
    a,b=[D[ch] for ch in pair];out=[];old=ROWS[pair]['result']['comparisons']
    for x,y in product(a,b):
        if not (x.label.startswith('opened') or y.label.startswith('opened')):continue
        z=compare([x],[y],max_boxes=5000,detail=True);out.extend(z['comparisons'])
    return {'pair':pair,'original':old,'new':out,'status':'near' if any(z['certificate']['status']=='witness' for z in out) else 'unresolved' if any(z['certificate']['status']=='unknown' for z in out) else 'separated'}


def conventional(name,start,count):
    global D,ROWS
    t=time.monotonic();key=name.replace(' ','_');rows=[json.loads(x) for x in (DEST/f'structural_guard_{key}.jsonl').read_text().splitlines()];pairs,ROWS=selected(rows);selected_pairs=pairs[start:start+count];sh,meta=bank(name);D={ch:stressed(sh[CH.index(ch)])[0] for ch in sorted(set(''.join(selected_pairs)))};p=DEST/f'thin-specificity-{key}.jsonl';done={json.loads(x)['pair'] for x in p.read_text().splitlines()} if p.exists() else set();print(name,'selected',pairs,'batch',selected_pairs,flush=True)
    with p.open('a') as f, ProcessPoolExecutor(max_workers=4) as pool:
        for r in pool.map(check,[x for x in selected_pairs if x not in done]):
            f.write(json.dumps(r,allow_nan=False,default=lambda x:x.item(),separators=(',',':'))+'\n');f.flush();print(r['pair'],r['status'],round(time.monotonic()-t,2),flush=True)


def equivariance():
    out=[]
    for i,f in enumerate(families(110421)):
        angle=0.13+0.37*i;s=0.65+0.11*i;c=np.cos(angle)*s;d=np.sin(angle)*s;l=np.array([[c,d],[d,-c]]);t=np.array([3.7,-2.1]);m=[*l.ravel(),*t];li=np.linalg.inv(l);inv=[*li.ravel(),*(-li@t)]
        for rel in ('a','thin','strong','distinct'):
            p=f[rel];q=A.affine_transform(p,m);a,aa=opening(p);b,bb=opening(q);row={'id':f['id'],'relation':rel,'attempts':[aa,bb],'radius':[a[1]['radius'] if a else None,b[1]['radius'] if b else None]}
            if a and b:
                back=A.affine_transform(b[0],inv);row.update(relative_symmetric_difference=float(a[0].symmetric_difference(back).area/p.area),removed_mass_difference=abs(a[1]['removed']-b[1]['removed']),subset_error=max(a[0].difference(p).area/p.area,b[0].difference(q).area/q.area))
            out.append(row)
    (DEST/'thin-equivariance.json').write_text(json.dumps(out,allow_nan=False,separators=(',',':'))+'\n');print('cases',len(out),'radius_mismatch',sum(x['radius'][0]!=x['radius'][1] for x in out),'max_relative_difference',max(x.get('relative_symmetric_difference',0) for x in out),'mass_difference',max(x.get('removed_mass_difference',0) for x in out),'subset_error',max(x.get('subset_error',0) for x in out),flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('name');p.add_argument('start',type=int,nargs='?',default=0);p.add_argument('count',type=int,nargs='?',default=4);a=p.parse_args();equivariance() if a.name=='equivariance' else conventional(a.name,a.start,a.count)
