"""Reconstruct rejected native programs and characterize the new observer."""
import json,sys
from pathlib import Path
import numpy as np
from shapely.geometry import Point,box
from shapely.affinity import translate
from boundary_medial import ROOT,T,describe,pair
from medial_cycles import describe_cycles,compare
sys.path[:0]=[str(ROOT/'phase95'),str(ROOT/'phase94')]
import synth95e as old

def stats(v):
    a=np.array([x for x in v if x is not None],float)
    return {'available':len(a),'median':float(np.median(a)) if len(a) else None,'minimum':float(a.min()) if len(a) else None,'maximum':float(a.max()) if len(a) else None}

def main():
    ring=Point(0,0).buffer(5,quad_segs=64).difference(Point(0,0).buffer(3,quad_segs=64));decorated=ring.union(box(4,-.5,8,.5))
    fixture=[]
    for spacing in (.6,.3,.15):
        a,b=describe_cycles(ring,spacing),describe_cycles(decorated,spacing)
        assert len(a)==len(b)==1
        fixture.append({'spacing':spacing,'closed':compare(a,b),'open':pair(describe(ring,spacing),describe(decorated,spacing)), 'translated':compare(describe_cycles(translate(ring,.125,.25),spacing),describe_cycles(translate(decorated,.125,.25),spacing))})
    rows={}
    for bank,path,group in [('95','phase95/95005/programs.json','jx4567'),('99','phase97/99001/programs.json',None)]:
        p=json.loads((ROOT/path).read_text());letters=list(p['mapping']);shapes=[old.Q.shape(p['mapping'][c]) for c in letters]
        if any(s is None or s.is_empty or not s.is_valid for s in shapes):raise ValueError('invalid historical reconstruction')
        if group is None:group=''.join(c for c,s in zip(letters,shapes) if sum(len(x.interiors) for x in (s.geoms if s.geom_type=='MultiPolygon' else [s]))>0)
        ds=[describe(s,.3) for s in shapes];cs=[describe_cycles(s,.3) for s in shapes]
        scores=[]
        for i in range(len(letters)):
            for j in range(i+1,len(letters)):
                a,b=letters[i],letters[j];scores.append({'pair':a+b,'group':a in group and b in group,'open':pair(ds[i],ds[j]),'closed':compare(cs[i],cs[j])})
        rows[bank]={'group':group,'cycle_rank':{c:len(s) for c,s in zip(letters,cs)},'pair_count':len(scores),'scores':scores,
                    'group_open':stats([q['open']['score'] for q in scores if q['group']]),'outside_open':stats([q['open']['score'] for q in scores if not q['group']]),'group_closed_shape':stats([q['closed']['shape_similarity'] for q in scores if q['group']]),'outside_closed_shape':stats([q['closed']['shape_similarity'] for q in scores if not q['group']])}
        print(bank, {k:v for k,v in rows[bank].items() if k!='scores'},flush=True)
    result={'scope':'native program reconstruction, heuristic boundary ridge observer, no human labels or calibrated caps','ring_fixture':fixture,'banks':rows,'qualified':False}
    (ROOT/'phase106/medial_regression.json').write_text(json.dumps(result,indent=2)+'\n')
if __name__=='__main__':
    T.set_num_threads(1)
    try:main()
    except Exception as error:
        print('medial regression: '+str(error).replace('\n',' '),file=sys.stderr);raise SystemExit(2)
