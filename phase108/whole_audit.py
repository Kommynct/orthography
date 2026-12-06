"""All-bank coherent whole-outline audit; no threshold fitting to rejected groups."""
import itertools,json,multiprocessing as mp,sys,time
from pathlib import Path
import numpy as np
from coherent import describe,compare,apply,inverse
ROOT=Path(__file__).resolve().parents[1];DEST=Path(__file__).parent
sys.path[:0]=[str(ROOT/'phase107'),str(ROOT/'phase106')]
from outline_controls import CH,NAMES,load_font,exported
from bank_audit import BANKS,GROUPS
CHANNELS=('dice','near','boundary_near','component','hole')
PAIRS=list(itertools.combinations(range(36),2));I,J=np.array(PAIRS).T
D=None

def worker(ij):
    i,j=ij;e=compare(D[i],D[j]);return i,j,e

def evaluate(names):
    global D
    for name in names:
        t=time.monotonic();path=DEST/('whole_'+name.replace(' ','_')+'.npz')
        if path.exists():continue
        shapes,meta=load_font(name) if name in NAMES else (exported(ROOT/BANKS[name]),{'source':BANKS[name],'curve_steps':24})
        with mp.get_context('fork').Pool(4) as pool:D=pool.map(describe,shapes)
        score=np.full((len(CHANNELS),36,36),np.nan);trans=np.full((36,36,5),np.nan);unmatched=np.full((36,36,4,2),np.nan);boundary=unmatched.copy();region=np.full((2,36,36,4),np.nan)
        with mp.get_context('fork').Pool(4) as pool:
            for i,j,e in pool.imap_unordered(worker,PAIRS,chunksize=4):
                vals=[e['dice'],e['near'],e['boundary_near'],e['component'][0],e['hole'][0]];score[:,i,j]=score[:,j,i]=[np.nan if v is None else v for v in vals];trans[i,j]=e['transform'];trans[j,i]=inverse(trans[i,j]);unmatched[i,j]=e['unmatched'];unmatched[j,i]=unmatched[i,j,:,::-1];boundary[i,j]=e['boundary_unmatched'];boundary[j,i]=boundary[i,j,:,::-1]
                for k,key in enumerate(('component','hole')):
                    region[k,i,j]=[np.nan if v is None else v for v in e[key]]
        n=[sum(len(x.interiors) for x in (p.geoms if p.geom_type=='MultiPolygon' else [p])) for p in shapes]
        np.savez_compressed(path,score=score,transforms=trans,unmatched=unmatched,boundary_unmatched=boundary,region_upper=region,holes=n,metadata=json.dumps(meta));print(name,round(time.monotonic()-t,2),'s',flush=True)

def common(anchor,others,tol):
    # One common region in the anchor's frame. Report support in every member,
    # so choosing a tiny anchor cannot inflate the minimum-family statistic.
    p=anchor
    for q,s in others:
        p=p.intersection(q if tol==0 else q.buffer(tol*np.sqrt(s),quad_segs=12))
        if p.is_empty:return 0.,0.
    anchor_fraction=p.area/anchor.area
    if tol==0:return float(anchor_fraction),float(p.area/max([anchor.area,*[q.area for q,_ in others]]))
    fractions=[anchor_fraction]
    for q,s in others:
        fractions.append(q.intersection(p.buffer(tol*np.sqrt(s),quad_segs=12)).area/q.area)
    return float(anchor_fraction),float(min(fractions))

def witness(shapes,t,score,i,members):
    rivals=[j for j in members if i!=j];others=[(apply(shapes[j],t[i,j]),t[i,j,1]) for j in rivals]
    ax,ex=common(shapes[i],others,0.);at,to=common(shapes[i],others,.05)
    return {'anchor':CH[i],'members':''.join(CH[j] for j in members),'pair_min':float(score[i,rivals].min()),'common_exact':ex,'common_tolerant':to,'anchor_exact':ax,'anchor_tolerant':at}

def family(shapes,t,score,group):
    return max((witness(shapes,t,score,i,group) for i in group),key=lambda x:(x['common_exact'],x['common_tolerant']))

def json_safe(x):
    if isinstance(x,dict):return {k:json_safe(v) for k,v in x.items()}
    if isinstance(x,list):return [json_safe(v) for v in x]
    if isinstance(x,float) and not np.isfinite(x):return None
    return x

def report(names=None):
    from coherent import canonical
    data={k:np.load(DEST/('whole_'+k.replace(' ','_')+'.npz')) for k in (*NAMES,*BANKS)};out={}
    for k,z in data.items():
        if names and k not in names:continue
        controls=np.concatenate([data[j]['score'][:,I,J] for j in NAMES if j!=k],axis=1);caps=np.nanquantile(controls,.9,axis=1);a=z['score'];flag=np.isfinite(a)&(a>=caps[:,None,None]);ring=np.flatnonzero(z['holes']);r,c=np.triu_indices(len(ring),1);r,c=ring[r],ring[c]
        row={'caps':caps.tolist(),'medians':np.nanmedian(a[:,I,J],axis=1).tolist(),'flags':flag[:,I,J].sum(1).tolist(),'ring_pairs':len(r),'ring_flags':flag[:,r,c].sum(1).tolist(),'groups':{},'family_stars':{}}
        ps=load_font(k)[0] if k in NAMES else exported(ROOT/BANKS[k]);ps=[canonical(p)[0] for p in ps];t=z['transforms']
        for group in GROUPS.get(k,[]):
            x,y=np.array([(CH.index(i),CH.index(j)) for i,j in itertools.combinations(group,2)]).T
            row['groups'][group]={'pairs':len(x),'flags':flag[:,x,y].sum(1).tolist(),'median':np.nanmedian(a[:,x,y],axis=1).tolist(),'whole_common':family(ps,t,a[1],[CH.index(ch) for ch in group])}
        if len(ring)>1:row['all_ring_family']=family(ps,t,a[1],ring.tolist())
        # Compare arbitrary same-sized groups, not only the supplied labels.
        for size in (3,4,6,10,15,18):
            best=None
            for i in range(36):
                v=np.nan_to_num(a[1,i],nan=-np.inf);ix=np.argsort(-v,kind='stable')[:size-1];members=[i,*ix.tolist()]
                x=witness(ps,t,a[1],i,members)
                if best is None or (x['common_exact'],x['common_tolerant'])>(best['common_exact'],best['common_tolerant']):best=x
            row['family_stars'][size]=best
        out[k]=row
        print(k,'family complete',flush=True)
        (DEST/('report_'+k.replace(' ','_')+'.json')).write_text(json.dumps(json_safe(row),indent=2,allow_nan=False)+'\n')
    result={'channels':CHANNELS,'scope':'approximate coherent whole-outline registration, exact polygon evidence at selected transform; conditional reference percentile, no human confusion calibration; family candidate search heuristic','banks':out,'qualified':False};(DEST/('audit.json' if not names else 'audit_subset.json')).write_text(json.dumps(json_safe(result),indent=2,allow_nan=False)+'\n');print(json.dumps(json_safe(result),indent=2,allow_nan=False))
if __name__=='__main__':
    if sys.argv[1:2]==['report']:report(sys.argv[2:])
    else:evaluate(sys.argv[1:] or (*NAMES,*BANKS))
