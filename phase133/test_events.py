"""Fixed independent geometry controls, never generation seeds."""
import json,sys
from pathlib import Path
import numpy as np
import shapely as S
from shapely.geometry import Point, Polygon, LineString
from shapely.affinity import affine_transform,rotate,scale,translate
from events import EventObserver,moments,whiten,euler
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'phase132'))
from observer import Canvas,parts,SetObserver,summarize
from controls import fixture,frozen  # resolved from phase132 when imported from separate driver


def run(out):
    c=Canvas();gs,_,_=fixture(c);ev=EventObserver();finer=EventObserver(48,96)
    disk=Point(7,12).buffer(5,quad_segs=32);square=S.box(3,8,11,16)
    # Clip parity at noncritical thresholds; original, holed and disconnected polygons.
    rng=np.random.default_rng(133001);test=[*gs,disk,square];err=0;count=0
    for g in test:
        z=whiten(g);angles=rng.uniform(0,2*np.pi,5);d=np.stack((np.cos(angles),np.sin(angles)),1);th=np.linspace(-3.2,3.2,21)+.000123
        actual=euler(z,d,th)
        for i,a in enumerate(angles):
            h=rotate(z,-np.degrees(a),origin=(0,0));expected=[]
            for t in th:
                q=h.intersection(S.box(-100,-100,t,100));expected.append(sum(1-len(p.interiors) for p in parts(q)))
            err=max(err,int(np.max(abs(actual[i]-expected))));count+=len(th)
    assert err==0
    # Rotation, shear, scale and translated affine copies: same canonical geometry.
    affine=affine_transform(gs[0],[.61,.42,-.23,1.13,2.7,-3.1])
    pairs={'affine_copy':(gs[0],affine),'cross_ring':(gs[0],gs[1]),'cross_triangle':(gs[0],gs[2]),'triangle_disk':(gs[2],disk),'square_disk':(square,disk),'ring_crescent':(gs[1],gs[3]),'cross_weak_satellite':(gs[0],gs[0].union(Point(11.9,4.1).buffer(.38,quad_segs=20))),'cross_translate':(gs[0],translate(gs[0],.5,1.2))}
    r={'clip_count':count,'clip_max_error':err,'pairs':{}}
    for k,(g,h) in pairs.items():
        r['pairs'][k]={'nominal':ev.pair(g,h)[0],'robust':min(ev.pair(g,h)[1],ev.pair(h,g)[1]),'fine_nominal':finer.pair(g,h)[0],'fine_robust':min(finer.pair(g,h)[1],finer.pair(h,g)[1]),'affine_overlap_distance':float(ev.affine_overlap([g,h])[0,1])}
    # All frozen controls are descriptive, not fresh validation.
    prior=json.loads((Path(__file__).resolve().parents[1]/'phase132/restored_curve/design.json').read_text());prior=[S.from_geojson(g) for g in prior['regions']]
    def rec(a):
        m=ev.matrix(a);f=finer.matrix(a);w=ev.affine_overlap(a)
        return {'nominal_min':float(m[0].min()),'robust_min':float(m[1].min()),'robust_wrong_rows':int((m[1].min(1)<=0).sum()),'fine_nominal_min':float(f[0].min()),'fine_robust_min':float(f[1].min()),'fine_wrong_rows':int((f[1].min(1)<=0).sum()),'affine_overlap_min':float(w.min()),'affine_pair':list(map(int,np.unravel_index(w.argmin(),w.shape)))}
    r['coherent']=rec(gs);r['prior']=rec(prior)
    (out/'controls.json').write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(r,indent=2))

if __name__=='__main__':
    out=Path(sys.argv[1]);out.mkdir(exist_ok=True,parents=True);run(out)
