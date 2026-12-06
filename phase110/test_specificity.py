"""Independent native registration fixtures and descriptive control evidence."""
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256,sha1
from itertools import product
import json,sys,os
from pathlib import Path
import numpy as np
import shapely as S
from shapely import affinity as A
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'phase107'),str(ROOT/'phase106')]
from outline_controls import CH,NAMES,load_font,filled
from registration import describe,compare,apply,domain,enclosure,evaluate,loss,BUDGETS
from specificity_fixtures import families
from native_invariant import graph as intrinsic
from native_backbone import describe as graph_describe,reduce,polygon_topology,directed_bounds
from persistence import prune
from route import compress,compare as route_compare
from polygon_coverage import area_coverage
from attenuation import gaussian

SOURCE='571959f4d7b9e96ef04a51813f9f9c671bcf7ca8'
COUNTS={'5':[32,43,32],'9':[32,57,32],'f':[62],'l':[30]}


def historical():
    path=ROOT/'phase109/109003/alphabet109.json'
    if path.exists():
        data=path.read_bytes();assert sha1(b'blob '+str(len(data)).encode()+b'\0'+data).hexdigest()==SOURCE
        j=json.loads(data);d={}
        for c in COUNTS:
            rings=[]
            for r in j['mapping'][c]:
                z=np.asarray(r)*np.asarray(j['layout']);a=z[:,0];delta=np.roll(a,-1,axis=0)-a
                assert np.max(abs(z[:,1]-(a+delta/3)))<1e-8 and np.max(abs(z[:,2]-(a-np.roll(delta,1,axis=0)/3)))<1e-8;rings.append(a)
            d[c]=filled(rings,evenodd=True)
        return d
    data=(ROOT/'phase110/historical109003.coords').read_bytes();assert sha256(data).hexdigest()=='a8db34882ce36ddaaeb7dd551860c6a0d84e8bc03262d35307a1a90b2341aec8'
    x=np.frombuffer(data,dtype='<f8').reshape(-1,2);k=0;d={}
    for c,counts in COUNTS.items():
        rings=[]
        for n in counts:rings.append(x[k:k+n]);k+=n
        d[c]=filled(rings,evenodd=True)
    assert k==len(x);return d


def registration(a,b,boxes=2000):
    z=compare(a,b,max_boxes=boxes)
    # A wide-budget uncertain search need not repeat its full domain to resolve
    # a smaller budget. Necessary-domain restriction is mathematically exact.
    unresolved=[f for f in BUDGETS[:-1] if z['budgets'][str(f)]=='unknown']
    if unresolved:
        f=max(unresolved);v=compare(a,b,budgets=tuple(x for x in BUDGETS if x<=f),max_boxes=boxes//2,refine=False)
        z['nested']=v;z['lower']=max(z['lower'],v['lower'])
        if v['upper']<z['upper']:z['upper']=v['upper'];z['transform']=v['transform']
        for x in BUDGETS:
            if str(x) in v['budgets'] and z['budgets'][str(x)]=='unknown':z['budgets'][str(x)]=v['budgets'][str(x)]
    assert abs(evaluate(a,b,z['transform'])[0]-z['upper'])<1e-9
    assert z['lower']<=z['upper']+1e-9
    return z


def parts(p):return sorted(list(p.geoms) if p.geom_type=='MultiPolygon' else [p],key=lambda q:-q.area)


def full_transform(ca,cb,t,pa,pb):
    # Recover the *same* native similarity witness from normalized component
    # coordinates, then apply it to the entire original target glyph.
    angle,s,r,x,y=t;s*=ca.diameter/cb.diameter
    c=np.cos(angle)*s;d=np.sin(angle)*s;mat=np.array([[r*c,-d],[r*d,c]])
    ac=np.array([pa.centroid.x,pa.centroid.y]);bc=np.array([pb.centroid.x,pb.centroid.y]);translation=ac+ca.diameter*np.array([x,y])-mat@bc
    return [angle,s,r,*translation.tolist()]


def components(a,b,whole):
    pa,pb=parts(a),parts(b);da,db=[describe(p) for p in pa],[describe(p) for p in pb];rows=[]
    for i,j in product(range(len(pa)),range(len(pb))):
        z=whole if len(pa)==len(pb)==1 else registration(da[i],db[j],boxes=1000)
        t=full_transform(da[i],db[j],z['transform'],pa[i],pb[j]);q=apply(b,t);x=pa[i].intersection(apply(pb[j],t)).area
        rows.append({'a':i,'b':j,'mass_share_a':pa[i].area/a.area,'mass_share_b':pb[j].area/b.area,'shared_native_mass_a':x/a.area,'shared_native_mass_b':x/q.area,'component':z,'coherent_full_loss':loss(a,q),'native_transform':t})
    return rows


def graph_evidence(a,b):
    graphs=[]
    for p in (a,b):
        d=graph_describe(p,.025,extractor=intrinsic)
        if d['status']!='ok':return {'status':'unavailable','reason':d['reason'],'meta':d.get('meta')}
        q=prune(d,.025);q['raw_length']=float(d['length'].sum());q['topology']=d['topology'];graphs.append(q)
    a,b=graphs;r=route_compare(compress(a['points'],a['edges']),compress(b['points'],b['edges']),.025,max_states=5000,max_routes=1000,time_limit=.25)
    r['geometric_bounds']=[directed_bounds(a,b,[.025],.00625),directed_bounds(b,a,[.025],.00625)]
    r['retained_lengths']=[float(x['retained_length']) for x in graphs];r['raw_lengths']=[x['raw_length'] for x in graphs];r['pruned_geodesic_bounds']=[x['max_removed_distance'] for x in graphs];r['topology']=[x['topology'] for x in graphs]
    return r


def attenuation_pair(a,b):
    bounds=np.array([a.bounds,b.bounds]);lo=bounds[:,:2].min(0);hi=bounds[:,2:].max(0);cell=tuple(np.ceil(hi-lo+6).astype(int));a=A.translate(a,*(3-lo));b=A.translate(b,*(3-lo));v=area_coverage([a,b],cell,scale=2)
    for p,x in zip((a,b),v):assert abs(p.area-x.sum()/4)<1e-8*max(1.,p.area)
    out=[]
    for f in (0.,.025,.05,.10):
        for direction in ('a','b','both'):
            x,y=v;z,_,_=gaussian(x,y,f*x.sum() if direction!='b' else 0.,f*y.sum() if direction!='a' else 0.,1.2,max_iter=100,abs_gap=1e-7,rel_gap=1e-4);out.append(dict(fraction=f,direction=direction,**z))
    return out


def run(task):
    meta,a,b,known=task;da,db=describe(a),describe(b);z=registration(da,db);aligned=apply(db.p,z['transform']);g=graph_evidence(da.p,aligned)
    row=dict(meta,whole=z,components=components(a,b,z),graph=g,topology=[polygon_topology(a),polygon_topology(b)],aligned_attenuation=attenuation_pair(a,apply(b,full_transform(da,db,z['transform'],a,b))))
    if meta['split'] in ('conventional','historical'):row['upright_attenuation']=attenuation_pair(a,b)
    if known is not None:
        row['known_upper']=loss(a,known);row['reverse']=registration(db,da,boxes=1000)
        assert row['reverse']['lower']<=z['upper']+1e-8 and z['lower']<=row['reverse']['upper']+1e-8
        if meta['relation']=='whole_copy':assert z['upper']<1e-8 and row['reverse']['upper']<1e-8
    return row


def independent_enclosures():
    rng=np.random.default_rng(110091);rows=[]
    for f in list(families(110071))[:4]:
        a,b=describe(f['a']),describe(f['b']);base=domain(a,b,.10)
        for i in range(12):
            q=np.sort(rng.uniform(base[:,0],base[:,1],size=(2,4)),axis=0).T;r=int(rng.choice((-1,1)));lower,witness,t,delta=enclosure(a,b,q,r);sample=[]
            for x in [*product(*q),*rng.uniform(q[:,0],q[:,1],size=(16,4))]:
                v=evaluate(a,b,[x[0],x[1],r,x[2],x[3]])[0];assert lower<=v+1e-8;sample.append(v)
            rows.append({'id':f['id'],'box':q.tolist(),'reflection':r,'lower':lower,'witness':witness,'min_sample':min(sample),'delta':delta})
    return rows


def main():
    dest=ROOT/'.ci-output/phase110';dest.mkdir(parents=True,exist_ok=True);(dest/'registration_enclosures.json').write_text(json.dumps(independent_enclosures(),indent=2)+'\n');tasks=[];fonts={}
    for split,seed in [('development',110071),('holdout',110081)]:
        for f in families(seed):tasks.append(({'split':split,'id':f['id'],'relation':f['relation'],'known_transform':f['transform']},f['a'],f['b'],f['untransformed_b']))
    for name in NAMES:
        shapes,fonts[name]=load_font(name)
        for pair in ('bd','pq','bq','nu','69','hn','co','ij','mn','vw','ft','ec','mx','a7','28','q5'):tasks.append(({'split':'conventional','font':name,'pair':pair},*(shapes[CH.index(c)] for c in pair),None))
    h=historical()
    for pair in ('59','fl'):tasks.append(({'split':'historical','bank':'109003','pair':pair,'source_blob':SOURCE},*(h[c] for c in pair),None))
    (dest/'specificity_fonts.json').write_text(json.dumps(fonts,indent=2)+'\n')
    with ProcessPoolExecutor(max_workers=min(4,os.cpu_count() or 1)) as pool:
        with (dest/'specificity.jsonl').open('w') as out:
            for i,r in enumerate(pool.map(run,tasks)):
                out.write(json.dumps(r,allow_nan=False)+'\n');out.flush();z=r['whole'];print(i+1,len(tasks),r['split'],r.get('id',r.get('font',r.get('bank'))),r.get('relation',r.get('pair')),round(z['lower'],5),round(z['upper'],5),z['budgets'],flush=True)


if __name__=='__main__':main()
