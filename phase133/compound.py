"""Paired growth and signed cut alternatives, exact whole-set validation."""
import sys,json
from pathlib import Path
import numpy as np
import shapely as S
from scipy.ndimage import distance_transform_edt,gaussian_filter
from construct import Design,decode,encode,save
from observer import parts

def propose(out):
    v=json.loads((out/'design.json').read_text());gs=decode(v['regions']);d=Design(v['count'],v['width']);_,m=d.event(gs);_,f=d.event(gs,True);a=np.minimum(m,f);i,j=np.unravel_index(a.argmin(),a.shape);print('active',i,j,flush=True);trials=[];short=[]
    for idx in sorted(set((int(i),int(j)))):
        g=gs[idx];rival=d.c.raster(d.aligned(g,gs[j if idx==i else i]));seen=set()
        for radius in (.6,1.1,1.7,2.2):
            h=g.buffer(radius,quad_segs=12).intersection(d.c.domain);im=d.c.raster(h)
            ins=gaussian_filter(distance_transform_edt(im>.5)/d.c.scale,.4*d.c.scale)
            for direction in (ins,ins*(.4+.6*rival)):
                for frac in (.45,.60,.74,.86):
                    try:p=d.c.region(direction-direction.max()*frac)
                    except ValueError:continue
                    for patch in parts(p):
                        q=h.difference(patch);z=list(gs);z[idx]=q
                        if not d.valid(z) or q.equals(g):continue
                        key=S.to_wkb(q)
                        if key in seen:continue
                        seen.add(key)
                        try:p0,_=d.event(z)
                        except ValueError:continue
                        r={'identity':idx,'kind':'compound_grow_cut','radius':radius,'fraction':frac,'merit':list(p0),'region':encode([q])[0]};trials.append(r)
                        if p0[0]>=v['result']['merit'][0]-1e-10:short.append(r)
    short.sort(key=lambda r:r['merit'],reverse=True);save(out/'compound_candidates.json',{'base':v['regions'],'trials':trials,'shortlist':short[:8]});print('compound options',len(trials),'shortlist',[(r['identity'],r['radius'],r['fraction'],r['merit'][0]) for r in short[:8]],flush=True)

def verify(out,k):
    v=json.loads((out/'design.json').read_text());p=json.loads((out/'compound_candidates.json').read_text());assert p['base']==v['regions'];gs=decode(v['regions']);d=Design(v['count'],v['width']);r=p['shortlist'][k];gs[r['identity']]=decode([r['region']])[0];a=d.assess(gs);ok=a is not None and tuple(a['merit'])>tuple(v['result']['merit']) and np.all(np.array(a['guards'])>=np.array(v['guard'])-1e-10);save(out/f'compound_verified_{k}.json',{'candidate':r,'result':a,'accepted':bool(ok)});print(k,r['identity'],a and a['merit'][0],a and a['guards'],ok,flush=True)
def finish(out):
    v=json.loads((out/'design.json').read_text());r=[json.loads(p.read_text()) for p in sorted(out.glob('compound_verified_*.json'))];good=[a for a in r if a['accepted']];v['trace'].append({'verified':r,'accepted':bool(good)});
    if good:
        a=max(good,key=lambda z:z['result']['merit']);v['regions'][a['candidate']['identity']]=a['candidate']['region'];v['result']=a['result'];v['trace'][-1]['selected']=a
    save(out/'design.json',v);print('final',v['result']['merit'],len(good),flush=True)
if __name__=='__main__':
    out=Path(sys.argv[1]);stage=sys.argv[2];propose(out) if stage=='propose' else verify(out,int(sys.argv[3])) if stage=='verify' else finish(out)
