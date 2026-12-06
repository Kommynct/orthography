"""Replay stored near-support witnesses, without repeating global searches."""
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import json,multiprocessing as mp
from audit_general_graph import bank,CH,NAMES,HIST
from structural_admission import states,witness_detail
DEST=Path(__file__).resolve().parents[1]/'.ci-output/phase110'
D=None


def replay(row):
    a,b=map(CH.index,row['pair']);s=[]
    for t in row['result']['comparisons']:
        z=t['certificate']
        if z['status']!='witness':continue
        x,y=[next(v for v in D[i] if v.label==label) for i,label in zip((a,b),t['states'])]
        s.append({'states':t['states'],'mass':t['original_mass'],'matrix':z['matrix'],'detail':witness_detail(x,y,z)})
    return {'pair':row['pair'],'witnesses':s}


def main():
    global D
    for name in (*HIST,*NAMES):
        key=name.replace(' ','_');f=DEST/f'structural_guard_{key}.jsonl';rows=[r for r in map(json.loads,f.read_text().splitlines()) if r['result']['status']=='near'];D=[states(p) for p in bank(name)[0]];out=DEST/f'structural_witness_{key}.jsonl';seen={r['pair'] for r in map(json.loads,out.read_text().splitlines())} if out.exists() else set();need=[r for r in rows if r['pair'] not in seen]
        with ProcessPoolExecutor(max_workers=4,mp_context=mp.get_context('fork')) as pool,out.open('a') as f:
            for r in pool.map(replay,need,chunksize=1):f.write(json.dumps(r,allow_nan=False,default=lambda x:x.item(),separators=(',',':'))+'\n');f.flush()
        print(name,len(rows),flush=True)

if __name__=='__main__':main()
