"""Phase134 recognition-first small-set diagnostic, not production synthesis."""
import sys,json,time
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
import numpy as np
import shapely as S
from shapely.geometry import Polygon
from persistence import Persistence,ROOT
from observer import Canvas,SetObserver,summarize,sequence,parts
import importlib.util
spec=importlib.util.spec_from_file_location("phase133_construct",ROOT/"phase133"/"construct.py")
construction=importlib.util.module_from_spec(spec);spec.loader.exec_module(construction)
spectral=construction.spectral

OUT=Path(__file__).parent/'integrated'
N=6

def encode(gs):return [S.to_geojson(g) for g in gs]
def decode(gs):return [S.from_geojson(g) for g in gs]
def save(p,x):p.write_text(json.dumps(x,indent=2)+'\n')

def physical(gs,w,scale,n):
    o=SetObserver(Canvas(w,scale=scale),n,transforms=False)
    m=o.evaluate([*gs,Polygon()]);rows=np.minimum(m[1,:N].min(1),m[3,:N].min(1))
    return {'rows':rows.tolist(),'merit':sorted(rows.tolist()),'native':float(m[2,:N].min()),'families':summarize(m,N)}

def valid(gs,w):
    b=S.box(0,0,w,24)
    return len(gs)==N and all(g.is_valid and not g.is_empty and b.covers(g) and g.geom_type in ('Polygon','MultiPolygon') for g in gs)

def coarse_one(task):
    i,w,gs,meta=task;gs=decode(gs)
    try:
        p=physical(gs,w,2,24);return dict(meta,idx=i,width=w,regions=encode(gs),coarse=p)
    except (ValueError,S.errors.GEOSException) as e:return dict(meta,idx=i,width=w,error=str(e))

def birth(w):
    c=Canvas(w);empty=[Polygon() for _ in range(N)];assert all(g.is_empty for g in empty)
    y,x=np.meshgrid((np.arange(c.shape[0])+.5)/c.shape[0]*2-1,(np.arange(c.shape[1])+.5)/c.shape[1]*2-1,indexing='ij');bar=2.2*(x**8+y**8)
    tasks=[]
    for mode in (2,3,4,5):
        for phase in (11,12,13):
            f=spectral(c,N,mode,phase)
            for threshold in (.12,.40):
                try:gs=[c.region(z-bar-threshold) for z in f]
                except ValueError:continue
                if valid(gs,w):tasks.append((len(tasks),w,encode(gs),{'mode':mode,'phase':phase,'threshold':threshold}))
    with ProcessPoolExecutor(max_workers=4) as pool:r=list(pool.map(coarse_one,tasks))
    save(OUT/f'birth_{w}.json',r)
    good=[x for x in r if 'coarse' in x and min(x['coarse']['merit'][0],x['coarse']['native'])>0]
    print('width',w,'proposals',len(r),'positive',len(good),'best',max((x['coarse']['merit'][0] for x in r if 'coarse' in x),default=None),flush=True)

def verify_one(r):
    gs=decode(r['regions']);w=r['width'];p=r['coarse'];q=physical(gs,w,4,64)
    result=dict(r,fine=q,verified=False)
    if min(q['merit'][0],q['native'])<=0:
        result['reason']='fine physical';return result
    ev=[];stats=[]
    for o in (Persistence(),Persistence(112,144)):
        m=o.matrix(gs);v=m[1].min(1);ev.append(v.tolist());stats.append(max(st['overflow'] for g in gs for st in o.descriptor(g)[1][2]))
    inv=Persistence().affine_overlap(gs)
    result.update(persistence=ev,overflow=stats,affine=float(inv.min()),merit=sorted(np.minimum(p['rows'],q['rows']).tolist()))
    if min(min(x) for x in ev)<=0 or max(stats)>1e-9 or inv.min()<=0:
        result['reason']='persistence or affine';return result
    result['verified']=True
    result['guards']=[p['native'],q['native'],p['merit'][0],q['merit'][0],min(ev[0]),min(ev[1]),float(inv.min())]
    result['topology']=[[len(parts(g)),sum(len(p.interiors) for p in parts(g))] for g in gs]
    return result

def shortlist():
    r=[x for p in sorted(OUT.glob('birth_*.json')) for x in json.loads(p.read_text()) if 'coarse' in x and min(x['coarse']['merit'][0],x['coarse']['native'])>0]
    r.sort(key=lambda x:tuple(x['coarse']['merit']),reverse=True);save(OUT/'shortlist.json',r[:8]);print('shortlist',[(x['width'],x['idx'],x['coarse']['merit'][0]) for x in r[:8]],flush=True)

def verify(i):
    r=json.loads((OUT/'shortlist.json').read_text())[i];q=verify_one(r);save(OUT/f'verify_{i}.json',q);print('verified',i,q['verified'],q.get('reason'),q.get('guards'),flush=True)

def finish():
    r=[json.loads(p.read_text()) for p in sorted(OUT.glob('verify_*.json'))];good=[x for x in r if x['verified']]
    if not good:print('no feasible birth',flush=True);return
    b=max(good,key=lambda x:tuple(x['merit']));save(OUT/'design.json',b)
    gs=decode(b['regions']);w=b['width'];q=sequence([*gs,Polygon()],Canvas(w));save(OUT/'sequences.json',q);print('selected',b['width'],b['merit'],b['guards'],'seq',q,flush=True)
    from PIL import Image,ImageDraw,ImageFont
    c=Canvas(w,scale=5);s=c.scale;im=Image.new('RGB',(N*(w*s+20)+20,24*s+48),(20,20,20));d=ImageDraw.Draw(im)
    for i,g in enumerate(gs):
        a=(c.raster(g)*255).astype(np.uint8);p=Image.fromarray(a,'L');im.paste((255,255,255),(20+i*(w*s+20),8,20+i*(w*s+20)+w*s,8+24*s),p);d.text((20+i*(w*s+20)+w*s//2,24*s+17),str(i),fill='white')
    im.save(OUT/'preview.png')

if __name__=='__main__':
    OUT.mkdir(exist_ok=True);stage=sys.argv[1]
    if stage=='birth':birth(int(sys.argv[2]))
    elif stage=='shortlist':shortlist()
    elif stage=='verify':verify(int(sys.argv[2]))
    elif stage=='finish':finish()
