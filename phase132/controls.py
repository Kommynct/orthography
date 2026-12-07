"""Fixed diagnostic comparisons; these geometries are never synthesis seeds."""
import sys,json,hashlib,zipfile,io,itertools,time
from pathlib import Path
import numpy as np
import shapely as S
from shapely.geometry import Point, Polygon, LineString
from shapely.affinity import translate,scale,rotate
from PIL import Image,ImageFont,ImageDraw
from observer import *

ROOT=Path(__file__).resolve().parents[1]

def fixture(c):
    cross=S.box(5.3,4,8.7,20).union(S.box(1.8,10.3,12.2,13.7))
    ring=scale(Point(7,12).buffer(6,quad_segs=32),1,1.35).difference(scale(Point(7,12).buffer(3,quad_segs=32),1,1.35))
    triangle=Polygon([(1.5,19),(7.3,3),(12.8,19)])
    crescent=scale(Point(6.6,12).buffer(6,quad_segs=32),1,1.25).difference(scale(Point(9.7,10.8).buffer(5.5,quad_segs=32),1,1.3))
    hook=LineString([(2.5,18),(2.5,7),(6,4),(11,7),(10,12),(7.1,15)]).buffer(1.45,quad_segs=24)
    disconnected=Point(4.5,5.3).buffer(2.2,quad_segs=24).union(Polygon([(3,20),(11.8,19),(9.5,9.5),(6.6,14.3)]))
    good=[cross,ring,triangle,crescent,hook,disconnected]
    # Same coherent object plus positional-only and weak-feature variations.
    moved=translate(cross,xoff=.5,yoff=1.2)
    weak=cross.union(Point(11.9,4.1).buffer(.38,quad_segs=20))
    # All fixtures fit domain, except deliberately transformed query uses re-registration.
    assert all(c.domain.covers(g) for g in [*good,moved,weak])
    return good,good[:1]+[moved]+good[2:],good[:1]+[weak]+good[2:]

def frozen(phase):
    p=ROOT/f'phase{phase}-evidence.zip';raw=p.read_bytes();expected={128:'81b4f1370dacb494b643250064716f380c48d646',129:'8e01232a3782de3acbad9865149eb92771d3b27c'}[phase]
    assert hashlib.sha1(f'blob {len(raw)}\0'.encode()+raw).hexdigest()==expected
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        rp=next(x for x in z.namelist() if x.endswith('regions.json'));fp=next(x for x in z.namelist() if x.endswith('field.npz'))
        gs=[S.from_geojson(g) for g in json.loads(z.read(rp))];f=np.load(io.BytesIO(z.read(fp)));return [gs[i] for i in f['labels'][:36]]

def font(c,p):
    # Same nominal pitch/advance convention as Phase129, approximate raster-derived control.
    s=4;f=ImageFont.truetype(p,round(s*c.w/.6));f=ImageFont.truetype(p,round(f.size*s*c.w/f.getlength('M')));out=[]
    for ch in 'abcdefghijklmnopqrstuvwxyz0123456789':
        im=Image.new('L',(s*c.w,s*c.h));ImageDraw.Draw(im).text((0,round(.79*s*c.h)),ch,font=f,anchor='ls',fill=255)
        a=np.asarray(im.resize((c.shape[1],c.shape[0]),Image.Resampling.BOX),float)/255
        out.append(c.region(a-.5))
    return out

def run(out,stage):
    c=Canvas();obs=SetObserver(c,n=32);empty=Polygon();res={}
    if stage=='mechanism':
        good,moved,weak=fixture(c)
        for name,gs in [('coherent',good),('translated_copy',moved),('satellite_copy',weak)]:
            m=obs.evaluate(gs+[empty]);res[name]=summarize(m,len(gs));print(name,{k:(round(v['worst'],5),v['wrong_rows']) for k,v in res[name].items()},flush=True)
        a=c.raster(good[0]);fade=[contour(a*v,c.scale,n=64) for v in [1,.8,.6,.4,.2]];blank=contour(a*0,c.scale,n=64)
        res['fade']={'levels':[1,.8,.6,.4,.2],'signal':[d.signal for d in fade],'distance_blank':[correspondence(d,blank) for d in fade]};print('fade',res['fade'],flush=True)
        # Crossover of two components; compare actual possible attenuated queries without choosing largest.
        templates=[Point(4,8).buffer(2,quad_segs=32).union(Point(10,16).buffer(2,quad_segs=32)),Point(4,8).buffer(2,quad_segs=32),Point(10,16).buffer(2,quad_segs=32).union(S.box(9,18,11,20))]
        tc=[observe(g,c,n=64,full=False,transforms=False).core for g in templates];rows=[]
        for e in [-.01,-.001,-.0001,.0001,.001,.01]:
            g=Point(4,8).buffer(2+e,quad_segs=32).union(Point(10,16).buffer(2-e,quad_segs=32));q=observe(g,c,n=64,transforms=False)
            v=min(correspondence(d,t)-correspondence(d,tc[0]) for _,_,d in q.groups for t in tc[1:]);rows.append([e,v])
        res['crossover']=rows;print('crossover',rows,flush=True)
        res['sequences']={k:sequence(g+[empty],c) for k,g in [('coherent',good),('satellite_copy',weak)]};print('sequence',res['sequences'],flush=True)
        # Transform duplicate: actual 180 degree rotated asymmetric hook versus independent crescent.
        x=good[4];y=rotate(x,180,origin=(c.w/2,c.h/2));q=obs.evaluate([x,y,good[3],empty]);res['orientation']={'ordinary':float(q[0,0,1]),'transform':float(q[5,0,1]),'unrelated_transform':float(q[5,0,2])};print('orientation',res['orientation'],flush=True)
    else:
        # Use bounded contour sample for the retrospective set comparison; independent 64-point checks below.
        obs=SetObserver(c,n=24)
        gs=frozen(int(stage)) if stage in ('128','129') else font(c,'/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf')
        m=obs.evaluate(gs+[empty]);res[stage]=summarize(m,36)
        for k,name in enumerate(FAMILIES):
            a=m[k,:36];v=a.min(1);res[stage][name]['weakest']=[['abcdefghijklmnopqrstuvwxyz0123456789'[i], 'abcdefghijklmnopqrstuvwxyz0123456789 '[int(a[i].argmin())],float(v[i])] for i in np.argsort(v)[:5]]
        np.save(out/f'matrix_{stage}.npy',m);print(stage,res[stage],flush=True)
    (out/f'{stage}.json').write_text(json.dumps(res,indent=2)+'\n')

if __name__=='__main__':
    out=Path(sys.argv[1]);out.mkdir(exist_ok=True,parents=True);run(out,sys.argv[2])
