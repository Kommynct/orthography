"""Complete only missing pair witnesses after adaptive topology repair."""
import json,multiprocessing as mp
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
from audit_general_graph import bank,HIST,CH,parts
from general_graph import descriptor as original,compare
from interior_topology import descriptor
ROOT=Path(__file__).resolve().parents[1];DEST=ROOT/'.ci-output/phase110';D=None


def task(ij):
    i,j=ij;return i,j,compare(D[i],D[j])


def main():
    global D
    for name in HIST:
        shapes,meta=bank(name);core=[parts(p)[0] for p in shapes]
        for kind in ('full','core'):
            path=DEST/f'general_{name}_{kind}.json';old=json.loads(path.read_text());bad={m[0] for m in old['missing']};chosen=shapes if kind=='full' else core
            D=[descriptor(p) if c in bad else original(p) for c,p in zip(CH,chosen)];rows=[];need=[(CH.index(z['pair'][0]),CH.index(z['pair'][1])) for z in old['pairs'] if z['result']['status']!='witness']
            with ProcessPoolExecutor(max_workers=4,mp_context=mp.get_context('fork')) as pool:
                for i,j,z in pool.map(task,need,chunksize=4):rows.append({'pair':CH[i]+CH[j],'mass_shares':[core[i].area/shapes[i].area,core[j].area/shapes[j].area],'result':z})
            updated={r['pair']:r for r in rows};complete=[updated.get(r['pair'],r) for r in old['pairs']];assert len(complete)==630
            result={'name':name,'kind':kind,'source':meta,'scope':'adaptive missing-pair completion; unchanged original comparisons inherited by pair ID','replacements':rows,'unavailable':[r['pair'] for r in complete if r['result']['status']!='witness']}
            (DEST/f'adaptive_{name}_{kind}.json').write_text(json.dumps(result,separators=(',',':'),allow_nan=False)+'\n');print(name,kind,'replacements',len(rows),'unavailable',len(result['unavailable']),flush=True)

if __name__=='__main__':main()
