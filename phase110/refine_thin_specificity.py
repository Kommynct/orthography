"""Refine only unresolved opened-state comparisons; original states unchanged."""
import argparse,json,time
from concurrent.futures import ProcessPoolExecutor
from test_thin_specificity import DEST,bank,CH,stressed,compare
D=None


def task(row):
    p=row['pair'];a,b=[D[ch] for ch in p];out=[]
    for z in row['new']:
        if z['certificate']['status']!='unknown':continue
        x,y=z['states'];u=next(s for s in a if s.label==x);v=next(s for s in b if s.label==y);r=compare([u],[v],proposals=[z['certificate']['matrix']] if 'matrix' in z['certificate'] else [],max_boxes=50000,detail=True);out.append({'original':z,'refinement':r})
    return {'pair':p,'refinements':out,'status':'near' if any(z['refinement']['status']=='near' for z in out) else 'unresolved' if any(z['refinement']['status']=='unresolved' for z in out) else 'separated'}


def run(name):
    global D
    key=name.replace(' ','_');rows=[r for r in map(json.loads,(DEST/f'thin-specificity-{key}.jsonl').read_text().splitlines()) if r['status']=='unresolved'];sh,_=bank(name);D={ch:stressed(sh[CH.index(ch)])[0] for ch in sorted(set(''.join(r['pair'] for r in rows)))};t=time.monotonic();p=DEST/f'thin-specificity-refined-{key}.jsonl';done={json.loads(x)['pair'] for x in p.read_text().splitlines()} if p.exists() else set()
    with p.open('a') as f,ProcessPoolExecutor(max_workers=3) as pool:
        for r in pool.map(task,[r for r in rows if r['pair'] not in done]):f.write(json.dumps(r,allow_nan=False,default=lambda x:x.item(),separators=(',',':'))+'\n');f.flush();print(name,r['pair'],r['status'],[(z['refinement']['comparisons'][0]['certificate'].get('boxes'),z['refinement']['comparisons'][0]['certificate'].get('remaining')) for z in r['refinements']],round(time.monotonic()-t,2),flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('name');run(p.parse_args().name)
