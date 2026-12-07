"""Frozen geometry falsification; no control becomes a synthesis seed."""
from pathlib import Path
import sys,json,time
import numpy as np
import shapely as S
from shapely.geometry import Point, Polygon
from shapely.affinity import affine_transform,translate
from persistence import Persistence,partition,whiten,ROOT,RADII
# persistence imports phase133/events, which resolves phase132 controls separately.
from observer import Canvas
import importlib.util
spec=importlib.util.spec_from_file_location('old_controls',ROOT/'phase132/controls.py')
old=importlib.util.module_from_spec(spec);spec.loader.exec_module(old)


def rec(o,gs):
    m=o.matrix(gs);r=m[1].min(1);i,j=np.unravel_index(np.argmin(m[1]),m[1].shape)
    return {'nominal_min':float(m[0].min()),'robust_min':float(r.min()),'wrong_rows':int((r<=0).sum()),'rows':r.tolist(),'weakest':[int(i),int(j)],'pair_detail':o.pair(gs[i],gs[j]),'max_mass_error':max(abs(v) for g in gs for st in o.descriptor(g)[1][2] for v in st['mass_error']),'max_overflow':max(st['overflow'] for g in gs for st in o.descriptor(g)[1][2]),'max_nesting_correction':max(st['nesting'] for g in gs for st in o.descriptor(g)[1][2]),'max_excluded_gap':max(st.get('excluded_gap',0) for g in gs for st in o.descriptor(g)[1][2])}


def load(p):
    return [S.from_geojson(x) for x in json.loads(p.read_text())['regions']]


def main(out):
    out.mkdir(exist_ok=True,parents=True);t=time.monotonic();c=Canvas();g,_,_=old.fixture(c)
    a,b=Persistence(),Persistence(112,144)
    disk=Point(7,12).buffer(5,quad_segs=64);sq=S.box(3,8,11,16)
    copy=affine_transform(g[0],[.61,.42,-.23,1.13,2.7,-3.1]);weak=g[0].union(Point(11.9,4.1).buffer(.38,quad_segs=20))
    pairs={'affine_copy':(g[0],copy),'translated':(g[0],translate(g[0],.5,1.2)),'satellite':(g[0],weak),'square_disk':(sq,disk),'ring_crescent':(g[1],g[3]),'cross_ring':(g[0],g[1]),'triangle_disk':(g[2],disk)}
    result={}
    # Check polar rotation FFT against explicit cyclic squared distances, at grid rotations.
    f,_=a.field(g[0]);h=np.roll(f,7,axis=-1);z=np.sum(np.fft.rfft(f,axis=-1).conj()*np.fft.rfft(h,axis=-1),axis=(0,1,2));corr=np.fft.irfft(z,n=a.angles)
    err=max(abs((np.square(f).sum()+np.square(h).sum()-2*corr[i])-np.square(f-np.roll(h,-i,axis=-1)).sum()) for i in range(a.angles))
    assert err<2e-5,err
    result['fft_grid_max_error']=float(err);result['pairs']={}
    for k,(x,y) in pairs.items():
        result['pairs'][k]={'coarse':[a.pair(x,y),a.pair(y,x)],'fine':[b.pair(x,y),b.pair(y,x)],'affine_overlap':float(a.affine_overlap([x,y])[0,1])}
        print(k,result['pairs'][k],flush=True)
    result['sets']={}
    for k,gs in [('coherent',g),('phase132',load(ROOT/'phase132/restored_curve/design.json')),('phase133',load(ROOT/'phase133/design/after_edit1.json'))]:
        result['sets'][k]={'coarse':rec(a,gs),'fine':rec(b,gs)}
        print(k,result['sets'][k],flush=True)
    result['seconds']=time.monotonic()-t
    (out/'controls.json').write_text(json.dumps(result,indent=2)+'\n')
if __name__=='__main__':main(Path(sys.argv[1]))
