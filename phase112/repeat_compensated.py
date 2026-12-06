"""Bounded repeated topology transactions, persistent development checkpoints."""
import json,sys,time
from pathlib import Path
import shapely as S
from signed_region import Native
from subpixel_topology import MultiNative,HOLD
from test_subpixel_topology import metrics,topology
from local_edit import compensated
HERE=Path(__file__).resolve().parent

def run(index,count):
    d=json.loads((HERE/f'subpixel-{index}.json').read_text());p=S.from_wkt(d['target_wkt']);g=S.from_wkt(d['after']['wkt'])
    if index in (4,10):g=S.from_wkt(json.loads((HERE/f'compensated-edit-{index}.json').read_text())['after']['wkt'])
    n=MultiNative();hold=MultiNative(shifts=HOLD);native=Native();t=n.render(p);h=hold.render(p)
    path=HERE/f'repeat-edit-{index}.json'
    if path.exists():r=json.loads(path.read_text());q=S.from_wkt(r['after']['wkt'])
    else:
        a=metrics(n,hold,native,p,g,t,h);q=g;r={'index':index,'name':d['name'],'target_topology':d['target_topology'],'before':a,'after':a,'rounds':[],'terminated':False}
    for _ in range(min(count,6-len(r['rounds']))):
        if r['terminated']:break
        before=n.loss(q,t);start=time.monotonic();z,value,rows=compensated(n,q,t)
        assert value<=before+1e-12 and z.is_valid
        r['rounds'].append({'before_loss':before,'after_loss':value,'logs':rows,'seconds':time.monotonic()-start})
        r['terminated']=value>=before-1e-12 or len(r['rounds'])==6;q=z
        r['after']=metrics(n,hold,native,p,q,t,h)
        tmp=path.with_suffix('.tmp');tmp.write_text(json.dumps(r,indent=2,allow_nan=False)+'\n');tmp.replace(path)
        print(index,len(r['rounds']),r['terminated'],topology(q),value,r['after']['holdout_loss'],flush=True)
if __name__=='__main__':run(*map(int,sys.argv[1:]))
