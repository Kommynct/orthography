"""Complete structural guard replay; reuse previously computed transforms."""
from concurrent.futures import ProcessPoolExecutor
from itertools import combinations
from pathlib import Path
import argparse,json,multiprocessing as mp,time
from audit_general_graph import bank,CH,NAMES,HIST
from structural_admission import states,compare
DEST=Path(__file__).resolve().parents[1]/'.ci-output/phase110';D=None;P=None


def task(ij):
    i,j=ij;pair=CH[i]+CH[j];p=P[pair];z=compare(D[i],D[j],p,max_boxes=5000,detail=False);return {'pair':pair,'result':z}


def audit(name):
    global D,P
    t=time.monotonic();sh,meta=bank(name);D=[states(p) for p in sh];key=name.replace(' ','_');m={}
    for kind in ('full','core'):
        d=json.loads((DEST/f'general_{key}_{kind}.json').read_text());x=DEST/f'adaptive_{key}_{kind}.json';extra={r['pair']:r for r in json.loads(x.read_text())['replacements']} if x.exists() else {};m[kind]={r['pair']:extra.get(r['pair'],r)['result']['matrix'] for r in d['pairs'] if extra.get(r['pair'],r)['result']['status']=='witness'}
    P={}
    for i,j in combinations(range(len(D)),2):
        pair=CH[i]+CH[j];p={}
        for a in D[i]:
            for b in D[j]:
                # Both inherited matrices are useful initial witnesses, including
                # cross-state comparisons. The exact support check verifies them.
                p[a.label,b.label]=[x[pair] for x in m.values() if pair in x]
        P[pair]=p
    path=DEST/f'structural_guard_{key}.jsonl';old={r['pair']:r for r in map(json.loads,path.read_text().splitlines())} if path.exists() else {};need=[(i,j) for i,j in combinations(range(len(D)),2) if CH[i]+CH[j] not in old];rows=list(old.values());print(name,'remaining',len(need),'states',sum(map(len,D)),flush=True)
    with path.open('a') as f,ProcessPoolExecutor(max_workers=4,mp_context=mp.get_context('fork')) as pool:
        for r in pool.map(task,need,chunksize=2):
            rows.append(r);f.write(json.dumps(r,allow_nan=False,default=lambda x:x.item(),separators=(',',':'))+'\n');f.flush()
            if len(rows)%100==0:print(name,len(rows),round(time.monotonic()-t,1),flush=True)
    print(name,len(rows),{k:sum(r['result']['status']==k for r in rows) for k in ('near','unresolved','separated')},'seconds',round(time.monotonic()-t,1),flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('name');a=p.parse_args();audit(a.name)
