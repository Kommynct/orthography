"""Development restoration of a frozen small-set failure; no historical synthesis seed.
Exact low/high resolution ownership tests must agree before a move is accepted.
"""
import sys,json
from pathlib import Path
import numpy as np
import shapely as S
from shapely.geometry import Polygon
from construct import Design
from observer import Canvas,SetObserver,summarize,parts,group_masks
from invariant import Equivalent

class VerifiedDesign(Design):
    def __init__(self,n,w,samples=20):
        super().__init__(n,w,samples);self.fine=SetObserver(Canvas(w,scale=4),n=64)
    def measure(self,gs):
        p,b,m=super().measure(gs);f=self.fine.evaluate([*gs,self.empty]);r=np.minimum(f[1,:self.n],f[3,:self.n]).min(1)
        return p,np.r_[b,r.min(),f[2,:self.n].min()],m
    def record(self,gs):
        a=super().record(gs);f=self.fine.evaluate([*gs,self.empty]);a['fine']=summarize(f,self.n);return a
    def restore(self,gs,birth_inv):
        p,b,m=self.measure(gs);f=self.fine.evaluate([*gs,self.empty]);n=self.n
        # Restore the failed structural decision margin before maximizing geometric separation.
        # A positive margin is just a correct template ranking, not a human threshold.
        def violation(x):return tuple(np.sort(np.minimum(x[[0,2]],0)))
        before=violation(b);active=set()
        for a in (m,f):
            r=np.minimum(a[1,:n],a[3,:n]);i,j=np.unravel_index(r.argmin(),r.shape);active.add(int(i));
            if j<n:active.add(int(j))
        best=None;trials=[]
        for i in sorted(active):
            g=gs[i];opts=[]
            # Exact morphological finite topology alternatives, from current geometry.
            for r in (.35,.7,1.1,1.6):
                opts.extend([(g.buffer(r).intersection(self.c.domain),'grow'),(g.buffer(-r),'shrink'),(g.buffer(r).buffer(-r).intersection(self.c.domain),'close'),(g.buffer(-r).buffer(r).intersection(self.c.domain),'open')])
            for radius in (.6,1.2):
                for core in parts(g.buffer(-radius)):
                    q=g.intersection(core.buffer(radius+.6));opts.append((q,'retain_core_region'))
            seen=set()
            for q,kind in opts:
                if q.is_empty or not q.is_valid or q.equals(g):continue
                key=S.to_wkb(q)
                if key in seen:continue
                seen.add(key);trial=list(gs);trial[i]=q
                if not self.valid(trial):continue
                v,bb,_=self.measure(trial);vv=violation(bb);ok=vv>before and v[0]>=birth_inv-1e-10 and min(bb[1],bb[3])>0
                trials.append({'identity':i,'kind':kind,'guards':bb.tolist(),'invariant':float(v[0]),'feasible_restoration':bool(ok)})
                if ok and (best is None or (vv,v)>best[0]):best=((vv,v),trial,i,kind,bb)
        if best is None:return gs,{'accepted':False,'before':self.record(gs),'trials':trials}
        _,q,i,kind,bb=best;return q,{'accepted':True,'identity':i,'kind':kind,'before':self.record(gs),'after':self.record(q),'trials':trials}

def main(out):
    j=json.loads((out/'design.json').read_text());gs=[S.from_geojson(x) for x in j['regions']];d=VerifiedDesign(len(gs),j['width']);v=d.record(gs);print('old state recheck',v['guards'],flush=True)
    # Previously accepted curve candidate must pass the same exact group hypotheses at both scales.
    sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'phase130'))
    from verify import geom
    c=json.loads((out/'curves_result.json').read_text());q=[geom([[[np.asarray(s) for s in ring] for ring in part] for part in glyph],.0005) for glyph in c['curves']]
    qscore=d.record(q);reject=not np.all(np.array(qscore['guards'])>=np.array(v['guards'])-1e-10);print('prior curve rejected by multires guard',reject,qscore['guards'],flush=True)
    repaired,trace=d.restore(gs,j['trace'][0]['after']['merit'][0]);print('restore',trace['accepted'],trace.get('after',{}).get('guards'),trace.get('kind'),flush=True)
    (out/'multires.json').write_text(json.dumps({'prior_polygon':v,'prior_curve':qscore,'prior_curve_rejected':bool(reject),'restore':trace,'restored_regions':[S.to_geojson(g) for g in repaired]},indent=2)+'\n')

if __name__=='__main__':main(Path(sys.argv[1]))
