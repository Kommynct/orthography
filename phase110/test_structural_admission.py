"""Held-out native guard tests, not a production qualification."""
import json
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
from structural_admission import states,compare
from general_graph_fixtures import families as loops
from path_fixtures import families as trees

DEST=Path(__file__).resolve().parents[1]/'.ci-output/phase110'


def test(t):
    kind,f=t;a=states(f['a']);out=[]
    relations=('near','attached','distinct','closed') if kind=='tree' else ('near','attached','double','distinct','detached','exact')
    for rel in relations:
        b=states(f[rel]);z=compare(a,b,max_boxes=5000);expected='near' if rel in ('near','detached','exact') else 'separated';out.append({'family':kind,'id':f['id'],'relation':rel,'expected':expected,'result':z})
    return out


def main():
    tasks=[(k,f) for s in (110291,110301) for k,gen in (('tree',trees),('loop',loops)) for f in gen(s,n=8)];rows=[]
    with ProcessPoolExecutor(max_workers=4) as p:
        for r in p.map(test,tasks,chunksize=1):
            rows+=r
            if any(x['expected']!=x['result']['status'] for x in r):print('mismatch',[(x['id'],x['relation'],x['result']['status']) for x in r if x['expected']!=x['result']['status']],flush=True)
    print('relations',len(rows),'correct',sum(x['expected']==x['result']['status'] for x in rows),flush=True);(DEST/'structural_admission_families.json').write_text(json.dumps(rows,allow_nan=False,default=lambda x:x.item(),separators=(',',':'))+'\n')

if __name__=='__main__':main()
