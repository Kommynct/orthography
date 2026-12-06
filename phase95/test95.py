"""Evaluate negative fixture and fresh exports; independent reference tests untouched."""
import json,sys
from pathlib import Path
import numpy as np
import synth95 as M
Q=M.Q
from regress import load,nuisance,conditioned

def audit(path):
    a=load(path);f=[M.features(x) for x in a];d,_,_=M.matrices(f);v=d[:,Q.I,Q.J];z=v/Q.FLOORS[:,None];hs=np.array([len(x[-4]) for x in f]);both=(hs[Q.I]>0)&(hs[Q.J]>0);n=nuisance(a);co=conditioned(a)
    return {'path':str(path.resolve().relative_to(M.ROOT)),'counter_glyphs':int((hs>0).sum()),'counter_total':int(hs.sum()),'counter_pairs':int(both.sum()),'counter_pair_violations':int((both&(v[4]<Q.FLOORS[4])).sum()),'counter_glyph_ids':[c for c,h in zip(Q.CH,hs) if h],'channels':Q.CHANNELS,'floors':Q.FLOORS.tolist(),'minimums':v.min(1).tolist(),'violations_by_channel':(z<1).sum(1).tolist(),'violating_pairs':[(Q.CH[i]+Q.CH[j],v[:,k].tolist()) for k,(i,j) in enumerate(zip(Q.I,Q.J)) if z[:,k].min()<1-1e-6],'nuisance':n,'conditioned':co}
if __name__=='__main__':
    old=M.ROOT/'phase94/94008/alphabet94.json';r=audit(old);assert r['counter_pairs']>=100 and r['counter_pair_violations']>=45,r;assert r['nuisance']['position']['wrong']==21,r['nuisance']['position'];out={'negative':r}
    if len(sys.argv)>1:out['candidate']=audit(Path(sys.argv[1]))
    dst=Path(sys.argv[1]).parent/'test95.json' if len(sys.argv)>1 else M.ROOT/'phase95/negative95.json';dst.write_text(json.dumps(out,indent=2));print([(k,v['counter_glyphs'],v['counter_pair_violations'],v['violations_by_channel'],v['nuisance']['position']['wrong']) for k,v in out.items()])
