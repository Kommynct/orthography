"""Remove cumulative terminal-Euler-count shortcut; numerical diagnostic only."""
import json,sys
from pathlib import Path
import numpy as np
import shapely as S
from shapely.geometry import Point
from shapely.affinity import translate,affine_transform
from scipy.ndimage import gaussian_filter1d
from events import EventObserver
from observer import Canvas
from controls import fixture

class LocalEvents(EventObserver):
    def distance(self,a,variants):
        # Smoothing in canonical spatial units, not a shape-specific rescaling.
        step=self.th[1]-self.th[0];extra=np.sqrt(max(0.,(.16/step)**2-.7**2))
        def derivative(v):
            if extra>0:v=gaussian_filter1d(v,extra,axis=-1,mode='nearest')
            return np.diff(v,axis=-1,prepend=0)
        a=derivative(a);b=derivative(variants)
        # Integrate signed change discrepancy in each direction; do not reward a
        # constant offset after the whole shape has been swept. Bound each direction.
        return np.minimum(1.,.5*np.abs(a[:,None]-b[None]).sum(-1)).mean(-1).min(1)

def tail(ev,g,h):
    _,(z,a,_)=ev.descriptor(g);_,(w,b,bv)=ev.descriptor(h)
    cost=np.minimum(abs(a[0,None]-bv),1.);k=int(cost.mean((1,2)).argmin());q=cost[k]
    def support(g):return (S.get_coordinates(g)@ev.directions.T).max(0)
    u=support(z);v=support(w);rev=(-np.arange(ev.angles))%ev.angles
    if k>=ev.angles:v=v[rev]
    v=np.roll(v,k%ev.angles);margin=3*.7*(ev.th[1]-ev.th[0]);mask=ev.th[None]>np.maximum(u,v)[:,None]+margin
    return {'distance':float(q.mean()),'tail_fraction':float(q[mask].sum()/max(q.sum(),1e-15)),'rotation_index':k,'tail_bins':int(mask.sum())}

def main(out):
    c=Canvas();gs,_,_=fixture(c);disk=Point(7,12).buffer(5,quad_segs=32);square=S.box(3,8,11,16)
    p=Path(__file__).resolve().parents[1];old=json.loads((p/'phase132/restored_curve/design.json').read_text());prior=[S.from_geojson(g) for g in old['regions']]
    new=json.loads((out/'design.json').read_text());current=[S.from_geojson(g) for g in new['regions']]
    ev=EventObserver();a=LocalEvents();b=LocalEvents(48,96)
    pairs={'affine_copy':(gs[0],affine_transform(gs[0],[.61,.42,-.23,1.13,2.7,-3.1])),'cross_ring':(gs[0],gs[1]),'cross_triangle':(gs[0],gs[2]),'triangle_disk':(gs[2],disk),'square_disk':(square,disk),'ring_crescent':(gs[1],gs[3]),'cross_weak_satellite':(gs[0],gs[0].union(Point(11.9,4.1).buffer(.38,quad_segs=20))),'cross_translate':(gs[0],translate(gs[0],.5,1.2)),'phase133_disconnected_vs_curve':(current[5],current[4])}
    r={'pairs':{}}
    for k,(g,h) in pairs.items():r['pairs'][k]={'cumulative':tail(ev,g,h),'local_nominal':a.pair(g,h)[0],'local_robust':min(a.pair(g,h)[1],a.pair(h,g)[1]),'fine_nominal':b.pair(g,h)[0],'fine_robust':min(b.pair(g,h)[1],b.pair(h,g)[1])}
    for k,g in [('coherent',gs),('prior',prior),('current',current)]:
        z=a.matrix(g);v=b.matrix(g);r[k]={'coarse_rows':z[1].min(1).tolist(),'fine_rows':v[1].min(1).tolist(),'coarse_min':float(z[1].min()),'fine_min':float(v[1].min()),'coarse_wrong_rows':int((z[1].min(1)<=0).sum()),'fine_wrong_rows':int((v[1].min(1)<=0).sum())}
    (out/'localized.json').write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(r,indent=2))
if __name__=='__main__':main(Path(sys.argv[1]))
