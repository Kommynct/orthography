"""Checkpoint coarse alternatives and separately verify exact complete-set transactions."""
from pathlib import Path
import json,sys
import numpy as np
from construct import Design,decode,encode,save

def propose(out):
    v=json.loads((out/'design.json').read_text());gs=decode(v['regions']);d=Design(v['count'],v['width']);_,m=d.event(gs);_,f=d.event(gs,True);active=np.argsort(np.minimum(m.min(1),f.min(1)))[:2];trials=[];short=[]
    for i in active:
        for q,kind in d.options(gs,int(i),m,len(v['trace'])):
            z=list(gs);z[i]=q
            if not d.valid(z):continue
            try:p,_=d.event(z)
            except ValueError:continue
            r={'identity':int(i),'kind':kind,'merit':list(p),'region':encode([q])[0]};trials.append(r)
            if p[0]>=v['result']['merit'][0]-1e-10:short.append(r)
    short.sort(key=lambda x:x['merit'],reverse=True);save(out/'edit_candidates.json',{'base':v['regions'],'trials':trials,'shortlist':short[:12]});print('options',len(trials),'shortlist',[(r['identity'],r['kind'],r['merit'][0]) for r in short[:12]],flush=True)

def verify(out,k):
    v=json.loads((out/'design.json').read_text());p=json.loads((out/'edit_candidates.json').read_text());assert p['base']==v['regions'];gs=decode(v['regions']);d=Design(v['count'],v['width']);r=p['shortlist'][k];gs[r['identity']]=decode([r['region']])[0];a=d.assess(gs);valid=a is not None and tuple(a['merit'])>tuple(v['result']['merit']) and np.all(np.array(a['guards'])>=np.array(v['guard'])-1e-10);save(out/f'edit_verified_{k}.json',{'candidate':r,'result':a,'accepted':bool(valid)});print(k,r['identity'],r['kind'],a and a['merit'][0],a and a['guards'],valid,flush=True)

def finish(out):
    v=json.loads((out/'design.json').read_text());r=[json.loads(p.read_text()) for p in sorted(out.glob('edit_verified_*.json'))];good=[a for a in r if a['accepted']];v['trace'].append({'verified':r,'accepted':bool(good)});
    if good:
        a=max(good,key=lambda z:z['result']['merit']);v['regions'][a['candidate']['identity']]=a['candidate']['region'];v['result']=a['result'];v['trace'][-1]['selected']=a
    save(out/'design.json',v);print('final',v['result']['merit'],len(good),flush=True)
if __name__=='__main__':
    out=Path(sys.argv[1]);stage=sys.argv[2];propose(out) if stage=='propose' else verify(out,int(sys.argv[3])) if stage=='verify' else finish(out)
