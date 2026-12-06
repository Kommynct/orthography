"""Independent integration, known transforms, and native near-core families."""
import json,sys
from pathlib import Path
from itertools import combinations
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from scipy.optimize import least_squares
from path_fixtures import families
from path_registration import fit,fits,descriptor,compare,transform_points
from test_specificity import parts,historical,CH,NAMES,load_font
ROOT=Path(__file__).resolve().parents[1]
DEST=ROOT/'.ci-output/phase110'


def quadrature(p,n=20001):
    length=np.r_[0.,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))];t=np.linspace(0,length[-1],n)
    return np.column_stack([np.interp(t,length,p[:,i]) for i in range(2)])


def exact_oracles():
    rng=np.random.default_rng(110191);out=[]
    for k in range(40):
        a=rng.normal(size=(rng.integers(3,9),2)).cumsum(0);b=rng.normal(size=(rng.integers(3,9),2)).cumsum(0);reflect=bool(k%2);reverse=bool(k%3)
        z=fit(a,b,reverse,reflect);x=quadrature(a);y=quadrature(b[::-1] if reverse else b)
        if reflect:y[:,1]*=-1
        w=np.ones(len(x));w[[0,-1]]=.5;w=np.sqrt(w/w.sum())
        def residual(p):
            c,d,tx,ty=p;return ((x-y@np.array([[c,d],[-d,c]])-[tx,ty])*w[:,None]).ravel()
        opt=least_squares(residual,[1.,0.,0.,0.]);err=abs(float(np.linalg.norm(opt.fun))-z['rms'])
        assert err<1e-6,(k,err)
        d=np.linalg.norm(x-transform_points(quadrature(b[::-1] if reverse else b),z['matrix']),axis=1)
        assert d.max()<=z['maximum']+1e-9 and z['maximum']-d.max()<.002
        angle=rng.uniform(-np.pi,np.pi);s=rng.uniform(.3,2);c,d0=np.cos(angle)*s,np.sin(angle)*s;refl=-1 if k%2 else 1
        m=[c,-refl*d0,d0,refl*c,*rng.uniform(-8,8,2)];q=transform_points(a,m);q=np.vstack([v for i in range(len(q)-1) for v in (q[i],.23*q[i]+.77*q[i+1])]+[q[-1]])
        if reverse:q=q[::-1]
        best=min(fits(a,q),key=lambda v:v['rms']);assert best['maximum']<1e-10
        out.append({'case':k,'quadrature_error':err,'exact_transform_max':best['maximum'],'max_endpoint_gap':float(z['maximum']-d.max())})
    return out


def family_task(task):
    split,f=task;a=descriptor(f['a']);rows=[]
    for relation in ('near','attached','distinct','closed'):
        b=descriptor(f[relation]);z=compare(a,b,route=(relation=='near' or relation=='attached'))
        rows.append({'id':f['id'],'split':split,'relation':relation,'result':z,'known_transform':f['transform'],'widths':f['widths'],'native_areas':[f['a'].area,f[relation].area]})
    return rows


def control_pair(task):
    a,b,i,j=task
    return i,j,compare(a,b,graph=True)


def main():
    DEST.mkdir(parents=True,exist_ok=True);(DEST/'path_oracles.json').write_text(json.dumps(exact_oracles(),indent=2)+'\n')
    print('independent path oracles passed',flush=True)
    tasks=[(split,f) for split,seed in [('development',110171),('holdout',110181)] for f in families(seed)];rows=[]
    with ProcessPoolExecutor(max_workers=4) as pool:
        for a in pool.map(family_task,tasks,chunksize=1):
            rows.extend(a);print(a[0]['id'],[(r['relation'],r['result'].get('symmetric_rms'),r['result'].get('reason')) for r in a],flush=True)
    (DEST/'path_families.json').write_text(json.dumps(rows,separators=(',',':'),allow_nan=False)+'\n')
    for rel in ('near','attached','distinct','closed'):
        z=[r['result'] for r in rows if r['relation']==rel and r['result']['status']=='witness'];print(rel,len(z), 'rms range', [min(x['symmetric_rms'] for x in z),max(x['symmetric_rms'] for x in z)] if z else None,flush=True)
    banks=[]
    for name in NAMES:
        shapes,meta=load_font(name);banks.append((name,CH,shapes,meta))
    h=historical();banks.append(('109003-partial',''.join(h),list(h.values()),{}))
    out=[]
    for name,chars,shapes,meta in banks:
        for kind in ('full','core'):
            d=[descriptor(p if kind=='full' else parts(p)[0]) for p in shapes];valid=[i for i,x in enumerate(d) if x['status']=='ok'];pairs=[]
            with ProcessPoolExecutor(max_workers=4) as pool:
                tasks=((d[i],d[j],i,j) for i,j in combinations(valid,2))
                for i,j,z in pool.map(control_pair,tasks,chunksize=8):pairs.append({'pair':chars[i]+chars[j],'result':z,'component_mass':[parts(shapes[i])[0].area/shapes[i].area,parts(shapes[j])[0].area/shapes[j].area]})
            row={'name':name,'kind':kind,'font':meta,'valid':''.join(chars[i] for i in valid),'missing':[(chars[i],x['reason']) for i,x in enumerate(d) if x['status']!='ok'],'pairs':pairs};out.append(row)
            ranked=sorted(pairs,key=lambda x:x['result'].get('symmetric_rms',1));print(name,kind,'valid',len(valid),'pairs',len(pairs),'top',[(x['pair'],round(x['result']['symmetric_rms'],4),[round(y,2) for y in x['result']['principal_ink_share']]) for x in ranked[:10]],flush=True)
            (DEST/'path_controls.json').write_text(json.dumps(out,separators=(',',':'),allow_nan=False)+'\n')

if __name__=='__main__':main()
