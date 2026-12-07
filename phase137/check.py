"""Frozen regression tests; never use test shapes as construction seeds."""
from pathlib import Path
import sys,json,hashlib,zipfile
import numpy as np
import shapely as S
from shapely.geometry import Point,Polygon
from contrast import old,contour,edge_field,observe,SetObserver,Canvas,correspondence,summarize
from controls import fixture,frozen,font
ROOT=Path(__file__).resolve().parents[1]
HERE=Path(__file__).resolve().parent

def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def blob(b):return hashlib.sha1(f'blob {len(b)}\0'.encode()+b).hexdigest()
def witness(scale,n):
    raw=(ROOT/'phase135-evidence.zip').read_bytes()
    assert blob(raw)=='894071c460679d12fd670eaafa7b7a047e48c1a9'
    assert blob((ROOT/'phase132/observer.py').read_bytes())=='d6bf0b07260f1e5f48bbdc759866cea1279ac906'
    with zipfile.ZipFile(ROOT/'phase135-evidence.zip') as z:w=json.loads(z.read('collision/witness.json'))
    gs=[S.from_geojson(w[k]) for k in ('target','rival')];c=Canvas(15,scale=scale)
    out={}
    for name,fn in [('old',old.observe),('continuous',observe)]:
        v=[fn(g,c,n,transforms=False) for g in gs];rows=[]
        for i,t in enumerate(v):
            r=v[1-i];items=[('intact',t.image,t.core),*t.variants,*t.groups]
            for j,(k,x,q) in enumerate(items):
                rows.append({'target':i,'index':j,'condition':k,'signal':q.signal,'margin':correspondence(q,r.core)-correspondence(q,t.core)})
        z=min((r for r in rows if r['condition']!='lost_group'),key=lambda x:x['margin']);out[name]={'worst':z,'rows':rows}
    if (scale,n)==(2,20):assert abs(out['old']['worst']['margin']-w['worst_physical'])<1e-9
    i=out['old']['worst'];out['same_witness_new']=next(r for r in out['continuous']['rows'] if (r['target'],r['index'])==(i['target'],i['index']))
    print('witness',scale,n,{k:v['worst'] for k,v in out.items() if 'worst' in v},'same query',out['same_witness_new'],flush=True)
    return out

def fade(scale,n):
    c=Canvas(15,scale=scale);g=Point(4,7).buffer(2,quad_segs=32);h=Point(11,17).buffer(2.6,quad_segs=32)
    a=c.raster(g);b=c.raster(h);levels=[1,.8,.6,.5,.4,.2,.05,.01,0.];rows=[]
    d0=contour(a,scale,n)
    for v in levels:
        d=contour(v*a,scale,n);assert np.isclose(d.signal,v*d0.signal,rtol=1e-12,atol=1e-13)
        if v:assert np.max(abs(d.hist-d0.hist))<1e-10 and np.max(abs(d.points-d0.points))<1e-9
        q=b+v*a;mass,pad=edge_field(q,scale);m=mass[pad:pad+a.shape[0],pad:pad+a.shape[1]];yy,xx=np.indices(a.shape);region=(xx/scale-4)**2+(yy/scale-7)**2<4**2
        rows.append({'contrast':v,'old_isolated':old.contour(a*v,scale,n).signal,'new_isolated':d.signal,'new_local_gradient_mass':float(m[region].sum()),'combined_signal':contour(q,scale,n).signal})
    blur=[{'sigma':s,'old':old.contour(a*.5,scale,n,s).signal,'new':contour(a*.5,scale,n,s).signal} for s in (.35,.55,.95,1.4,2.)]
    assert all(x['new']>0 for x in blur)
    assert all(rows[i]['new_local_gradient_mass']>rows[i+1]['new_local_gradient_mass'] for i in range(len(rows)-1))
    print('fade',scale,n,'half',rows[3], 'one percent',rows[-2],flush=True)
    return {'rows':rows,'blur':blur}

def set_test(stage,scale,n):
    c=Canvas(scale=scale);good,moved,weak=fixture(c)
    if stage=='controls':sets={'coherent':good,'moved':moved,'weak':weak}
    elif stage in ('128','129'):sets={stage:frozen(int(stage))}
    else:sets={'font':font(c,'/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf')}
    result={}
    for label,gs in sets.items():
        result[label]={}
        for name,cls in [('old',old.SetObserver),('continuous',SetObserver)]:
            m=cls(c,n=n,transforms=False).evaluate(gs+[Polygon()]);r=summarize(m,len(gs));result[label][name]=r
            print(label,name,{k:(round(v['worst'],6),v['wrong_rows']) for k,v in r.items()},flush=True)
    return result

if __name__=='__main__':
    stage=sys.argv[1];scale=int(sys.argv[2]);n=int(sys.argv[3]);out=HERE/'results';out.mkdir(exist_ok=True)
    if stage=='witness':r=witness(scale,n)
    elif stage=='fade':r=fade(scale,n)
    else:r=set_test(stage,scale,n)
    (out/f'{stage}_{scale}_{n}.json').write_text(json.dumps(r,indent=2)+'\n')
