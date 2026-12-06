import json,sys,itertools,time,subprocess
from pathlib import Path
import numpy as np
from scipy.ndimage import shift,rotate
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'phase92'),str(ROOT/'orthography_phase85')]
from regress import load,CH
import physical85 as P
from observer import describe,matrices,pair,CHANNELS
I,J=np.triu_indices(36,1)
fixtures={'93':('phase93/93005_vector/alphabet92.json','i61','pxy'),'94':('phase94/94008/alphabet94.json','adhiopqsvyz0578','gm14'),'95':('phase95/95005/alphabet94.json','jx4567','cdv')}
banks={};groups={}
for k,(f,*g) in fixtures.items():banks[k]=load(ROOT/f);groups[k]=g
for font in P.NAMES:
    family=subprocess.check_output(['fc-match','-f','%{family}',font],text=True);assert font in family,(font,family);banks[font]=P.control(font,58)
report={};controls=[];out=Path(__file__).parent
for k,a in banks.items():
    t=time.monotonic();f=[describe(x) for x in a];d=matrices(f);np.savez_compressed(out/f'matrix_{k.replace(" ","_")}.npz',d=d)
    if k in P.NAMES:controls.append(d[:,I,J])
    report[k]={'min':np.nanmin(d[:,I,J],1).tolist(),'q10':np.nanquantile(d[:,I,J],.1,axis=1).tolist(),'median':np.nanmedian(d[:,I,J],1).tolist(),'groups':{}}
    for group in groups.get(k,[]):
        rows=[]
        for x,y in itertools.combinations(group,2):rows.append({'pair':x+y,'distances':[None if not np.isfinite(z) else float(z) for z in d[:,CH.index(x),CH.index(y)]]})
        report[k]['groups'][group]=rows
    results=[]
    for i,x in enumerate(a):
        for name,y in [('copy',x),('shift',shift(x,(1.3,-.8),order=1)),('rotation',rotate(x,12,reshape=True,order=1))]:results.append((name,pair(f[i],describe(y))))
    report[k]['nuisance']={name:np.nanquantile(np.array([p for n,p in results if n==name]),[.5,.95],axis=0).tolist() for name in ('copy','shift','rotation')}
    print(k,round(time.monotonic()-t,2),flush=True)
controls=np.concatenate(controls,1);floor=np.nanquantile(controls,.1,axis=1);report['reference_floor']=floor.tolist();report['channels']=CHANNELS
for k in fixtures:
    d=np.load(out/f'matrix_{k}.npz')['d'];report[k]['pairs_below_reference_10pct']=(d[:,I,J]<floor[:,None]).sum(1).tolist()
    for group,rows in report[k]['groups'].items():
        for r in rows:r['flags']=[CHANNELS[i] for i,v in enumerate(r['distances']) if v is not None and v<floor[i]]
(out/'validation.json').write_text(json.dumps(report,indent=2,allow_nan=True))
print('floor',floor,flush=True)
for k in fixtures:
    for group,rows in report[k]['groups'].items():print(k,group,'flagged',sum(bool(r['flags']) for r in rows),'/',len(rows),flush=True)
