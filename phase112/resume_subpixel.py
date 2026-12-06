"""Checkpoint the otherwise identical long subpixel control in short chunks."""
import json,sys,time
from pathlib import Path
import shapely as S
from signed_region import Native
from subpixel_topology import MultiNative,initial,HOLD
from test_subpixel_topology import metrics,oracle,topology

HERE=Path(__file__).resolve().parent

def main(index,steps):
    seed=(111001,111011)[index//6];row=json.loads((HERE/f'evidence-{seed}-{index%6}.json').read_text())['rows'][0]
    p=S.from_wkt(row['target_wkt']);g=S.from_wkt(row['output_wkt']);name=str(seed)+'-'+row['name']
    n=MultiNative();hold=MultiNative(shifts=HOLD);native=Native();train=n.render(p);other=hold.render(p)
    checkpoint=HERE/f'subpixel-{index}.checkpoint.json'
    if checkpoint.exists(): saved=json.loads(checkpoint.read_text());state=saved['state'];elapsed=saved['elapsed']
    else: state=initial(g);elapsed=0.
    start=time.monotonic();q,state=n.solve(train,state,steps=min(steps,8-state['iteration']));elapsed+=time.monotonic()-start
    tmp=checkpoint.with_suffix('.tmp');tmp.write_text(json.dumps({'state':state,'elapsed':elapsed},allow_nan=False));tmp.replace(checkpoint)
    print(name,state['iteration'],state['terminated'],elapsed,flush=True)
    if state['iteration']==8 or state['terminated']:
        before=metrics(n,hold,native,p,g,train,other);after=metrics(n,hold,native,p,q,train,other)
        assert after['train_loss']<=before['train_loss']+1e-12 and q.is_valid
        result={'index':index,'name':name,'target_wkt':p.wkt,'target_topology':topology(p),'before':before,'after':after,'checkpoint':state,'seconds':elapsed,'oracle':oracle(),'chunked':True}
        (HERE/f'subpixel-{index}.json').write_text(json.dumps(result,indent=2,allow_nan=False)+'\n')
        print(name,before['topology'],after['topology'],before['iou'],after['iou'],before['holdout_loss'],after['holdout_loss'],flush=True)
if __name__=='__main__':main(*map(int,sys.argv[1:]))
