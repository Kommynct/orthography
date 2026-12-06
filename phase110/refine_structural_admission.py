"""Refine only the three unresolved inherited held-out cases."""
import json
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from general_graph_fixtures import families
from structural_admission import states,compare
DEST=Path(__file__).resolve().parents[1]/'.ci-output/phase110'

def task(f):
    z=compare(states(f['a']),states(f['attached']),max_boxes=60000);return {'id':f['id'],'relation':'attached','result':z}

if __name__=='__main__':
    old=json.loads((DEST/'structural_admission_families.json').read_text());ids={x['id'] for x in old if x['expected']!=x['result']['status']};tasks=[f for s in (110291,110301) for f in families(s,n=8) if f['id'] in ids]
    with ProcessPoolExecutor(max_workers=3) as p:r=list(p.map(task,tasks))
    print([(x['id'],x['result']['status'],x['result']['comparisons'][0]['certificate']['boxes']) for x in r]);(DEST/'structural_admission_refinement.json').write_text(json.dumps(r,allow_nan=False,default=lambda x:x.item(),separators=(',',':'))+'\n')
