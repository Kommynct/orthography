"""Exact provisional group feasibility restoration; no previously rejected shape seeds."""
from integrated import *
from observer import group_masks
from shapely.ops import nearest_points
import itertools

PATH=OUT/'provisional.json'

def snapshot(o,gs):
    m=o.evaluate([*gs,Polygon()]);rows=np.minimum(m[1,:N].min(1),m[3,:N].min(1))
    return {'rows':rows.tolist(),'merit':sorted(rows.tolist()),'native':float(m[2,:N].min()),'families':summarize(m,N)},m

def init():
    r=[x for p in sorted(OUT.glob('birth_*.json')) for x in json.loads(p.read_text()) if 'coarse' in x]
    b=max(r,key=lambda q:tuple(q['coarse']['merit']));b.update(verified=False,trace=[]);save(PATH,b);print('provisional',b['width'],b['idx'],b['coarse']['merit'],flush=True)

def options(gs,i,m,w,step):
    old=construction.Design(N,w);g=gs[i];dom=S.box(0,0,w,24);seen=set()
    def emit(q,name):
        if not q.is_valid or q.is_empty or not dom.covers(q) or q.equals(g) or q.geom_type not in ('Polygon','MultiPolygon'):return
        k=S.to_wkb(q)
        if k not in seen:seen.add(k);return q,name
    for q,name in old.options(gs,i,m[:N,:N],step):
        v=emit(q,name)
        if v:yield v
    ps=parts(g)
    for a,b in itertools.combinations(ps,2):
        ln=S.shortest_line(a,b)
        for radius in (.6,1.,1.6,2.1):
            q=emit(g.union(ln.buffer(radius)).intersection(dom),'bridge')
            if q:yield q
    for radius in (.6,1.2,1.8,2.4):
        q=emit(g.buffer(radius).buffer(-radius).intersection(dom),'close_extended')
        if q:yield q

def step():
    b=json.loads(PATH.read_text());gs=decode(b['regions']);w=b['width'];k=len(b['trace']);assert k<6
    o=SetObserver(Canvas(w),24,transforms=False);base,m=snapshot(o,gs);j=np.minimum(m[1,:N,:N],m[3,:N,:N]);i,l=np.unravel_index(j.argmin(),j.shape)
    active=sorted({int(i),int(l)});best=None;rows=[]
    for i in active:
        for q,name in options(gs,i,m[3,:N,:N],w,k):
            z=list(gs);z[i]=q
            try:p,_=snapshot(o,z)
            except (ValueError,S.errors.GEOSException) as e:rows.append({'identity':i,'kind':name,'error':str(e),'region':S.to_geojson(q)});continue
            ok=p['native']>0 and p['families']['structure']['worst']>0 and tuple(p['merit'])>tuple(base['merit'])
            r={'identity':i,'kind':name,'merit':p['merit'],'native':p['native'],'structure':p['families']['structure']['worst'],'region':S.to_geojson(q),'eligible':bool(ok)};rows.append(r)
            if ok and (best is None or tuple(p['merit'])>tuple(best[0]['merit'])):best=(p,z,r)
    trace={'active':active,'before':base['merit'],'trials':rows,'accepted_provisional':best is not None}
    if best:
        p,z,r=best;b.update(regions=encode(z),coarse=p);trace['selected']={k:v for k,v in r.items() if k!='region'}
    b['trace'].append(trace);save(PATH,b);print('step',k,'trials',len(rows),'provisional update',best is not None,'merit',b['coarse']['merit'],flush=True)

def verify():
    b=json.loads(PATH.read_text());assert b['coarse']['merit'][0]>0
    r=verify_one(b);save(OUT/'restored_verified.json',r);print('verified',r['verified'],r.get('reason'),r.get('guards'),r['fine']['merit'],flush=True)
    if r['verified']:
        save(OUT/'verify_restored.json',r);finish()

if __name__=='__main__':
    {'init':init,'step':step,'verify':verify}[sys.argv[1]]()
