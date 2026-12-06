"""Refine only unavailable native route attribution; original audits retained."""
from pathlib import Path
import argparse,json,time
from audit_general_graph import bank,CH,HIST,NAMES
from structural_admission import states,witness_detail

DEST=Path(__file__).resolve().parents[1]/'.ci-output/phase110'


def run(limit):
    done=0;t=time.monotonic()
    for name in (*HIST,*NAMES):
        key=name.replace(' ','_');src=DEST/f'structural_witness_{key}.jsonl';dest=DEST/f'bounded_routes_{key}.jsonl';seen={(r['pair'],r['index']) for r in map(json.loads,dest.read_text().splitlines())} if dest.exists() else set();todo=[(r,i,w) for r in map(json.loads,src.read_text().splitlines()) for i,w in enumerate(r['witnesses']) if w['detail']['routes']['status']=='unavailable' and (r['pair'],i) not in seen]
        if not todo:continue
        shapes=bank(name)[0];cache={}
        def desc(i,label):
            if i not in cache:cache[i]=states(shapes[i])
            return next(x for x in cache[i] if x.label==label)
        with dest.open('a') as f:
            for r,i,w in todo:
                a,b=[desc(CH.index(c),label) for c,label in zip(r['pair'],w['states'])];z=witness_detail(a,b,{'matrix':w['matrix']});row={'pair':r['pair'],'index':i,'states':w['states'],'previous':w['detail']['routes'],'detail':z};f.write(json.dumps(row,allow_nan=False,default=lambda x:x.item(),separators=(',',':'))+'\n');f.flush();done+=1
                if done>=limit:print('replayed',done,'seconds',round(time.monotonic()-t,3),flush=True);return
    print('replayed',done,'seconds',round(time.monotonic()-t,3),flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--limit',type=int,default=20);run(p.parse_args().limit)
