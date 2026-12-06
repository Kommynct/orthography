"""Test local moves on frozen zero-step and wrong-topology fixtures."""
import json,sys,time
from pathlib import Path
import shapely as S
from signed_region import Native
from subpixel_topology import MultiNative,HOLD
from test_subpixel_topology import metrics,topology
from local_edit import local_step,compensated
HERE=Path(__file__).resolve().parent

def run(index,mode):
    d=json.loads((HERE/f'subpixel-{index}.json').read_text());p=S.from_wkt(d['target_wkt']);g=S.from_wkt(d['after']['wkt']);n=MultiNative();hold=MultiNative(shifts=HOLD);native=Native();t=n.render(p);h=hold.render(p)
    before=metrics(n,hold,native,p,g,t,h);start=time.monotonic()
    if mode=='local':q,value,rows=local_step(n,g,t)
    else:q,value,rows=compensated(n,g,t)
    after=metrics(n,hold,native,p,q,t,h)
    assert q.is_valid and after['train_loss']<=before['train_loss']+1e-12
    result={'index':index,'name':d['name'],'mode':mode,'target_topology':d['target_topology'],'before':before,'after':after,'logs':rows,'seconds':time.monotonic()-start}
    (HERE/f'{mode}-edit-{index}.json').write_text(json.dumps(result,indent=2,allow_nan=False)+'\n')
    print(mode,d['name'],topology(g),topology(q),before['train_loss'],after['train_loss'],result['seconds'],flush=True)
if __name__=='__main__':run(int(sys.argv[1]),sys.argv[2])
