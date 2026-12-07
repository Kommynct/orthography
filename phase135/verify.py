"""Independent multiresolution and structural stress, no human qualification."""
from pathlib import Path
import sys,json
import numpy as np
import shapely as S
from shapely.geometry import Polygon
from medial import ROOT,Canvas,SetObserver,summarize,sequence,whiten
from spatial_graph import Spatial
sys.path.insert(0,str(ROOT/'phase134'))
from persistence import Persistence
sys.path.insert(0,str(ROOT/'phase132'))
from invariant import Equivalent

def run(path):
 j=json.loads(path.read_text());gs=[S.from_geojson(g) for g in j['regions']];w=j['width'];out={}
 for scale,n in [(2,32),(4,64),(6,96)]:
    c=Canvas(w,scale=scale);o=SetObserver(c,n,transforms=False);m=o.evaluate(gs+[Polygon()]);out[str(scale)]=summarize(m,len(gs));print('physical',scale,{k:(round(v['worst'],6),v['wrong_rows']) for k,v in out[str(scale)].items()},flush=True)
    if len(gs)<=8:out[str(scale)]['sequence']=sequence(gs+[Polygon()],c)
    path.with_name('verification.json').write_text(json.dumps(out,indent=2)+'\n')
 eq=Equivalent().matrix([whiten(g) for g in gs]);out['affine']={'worst':float(eq.min()),'pair':list(map(int,np.unravel_index(eq.argmin(),eq.shape)))};print('affine',out['affine'],flush=True)
 for pixels,angles in [(72,72),(112,144)]:
    p=Persistence(pixels,angles);m=p.matrix(gs);v=m[1].min(1);out[f'persistence{pixels}']={'worst':float(v.min()),'wrong':int((v<=0).sum()),'rows':v.tolist(),'pair':list(map(int,np.unravel_index(m[1].argmin(),m[1].shape)))};print('persistence',pixels,out[f'persistence{pixels}'],flush=True);path.with_name('verification.json').write_text(json.dumps(out,indent=2)+'\n')
if __name__=='__main__':run(Path(sys.argv[1]))
