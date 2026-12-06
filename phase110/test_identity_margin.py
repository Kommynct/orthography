"""Independent LP oracle and native all-rival diagnostic."""
from pathlib import Path
from itertools import product
from concurrent.futures import ProcessPoolExecutor
import json,os,sys
import numpy as np
from scipy.optimize import linprog
import shapely as S
from shapely import affinity as A
from identity_margin import coefficients,worst,curves,local_lower
from test_native_attenuation import cover,OFFSETS,FRACTIONS,local_displacement_bound
from test_specificity import historical,CH,NAMES,load_font,parts
ROOT=Path(__file__).resolve().parents[1]
SHIFTS=list(product((-.25,0.,.25),repeat=2));RAD=np.sqrt(2)*.125


def oracle():
    rng=np.random.default_rng(110101);rows=[]
    for i in range(80):
        n=int(rng.integers(2,13));K=rng.normal(size=(n,n));a,b=rng.uniform(0,1,(2,n));t=K@a;t/=np.linalg.norm(t);r=K@b;r/=np.linalg.norm(r);c=K.T@(t-r);budget=float(rng.choice((0.,.025,.1,.5,1.))*a.sum());m,d=worst(a,c,budget);lp=linprog(-c,A_ub=np.ones((1,n)),b_ub=[budget],bounds=list(zip(np.zeros(n),a)),method='highs');assert lp.success
        ref=float(c@a+lp.fun);assert abs(m-ref)<1e-9 and d.sum()<=budget+1e-9 and np.all(d>=0) and np.all(d<=a+1e-9)
        bat=curves(a.reshape(1,1,-1),c.reshape(1,1,-1),[[budget]])[0,0,0];assert abs(m-bat)<1e-9
        assert abs(worst(2*a,c,2*budget)[0]-2*m)<1e-9
        assert abs(worst(a,c,0.)[0]-c@a)<1e-9 and worst(a,c,a.sum())[0]<=1e-9
        rows.append({'i':i,'n':n,'budget':budget,'margin':m,'oracle':ref,'batch':float(bat),'removed':float(d.sum())})
    # A signed renderer may leave negative evidence; all-delete is feasible,
    # not necessarily the worst. Test ties and negative coefficients directly.
    assert worst(np.ones(3),np.zeros(3),3.)[0]==0.
    assert worst(np.ones(3),-np.ones(3),3.)[0]==-3.
    return rows


def native(task):
    name,chars,shapes,meta,scale,offset=task;shapes=[A.translate(p,2,3) for p in shapes];n=len(shapes)
    templates=cover(shapes,scale,offset);position=np.stack([cover([A.translate(p,dx,dy) for p in shapes],scale,offset) for dx,dy in SHIFTS],axis=1)
    cores=[parts(p)[0] for p in shapes];core=cover(cores,scale,offset);half=(core+templates)/2;mass=templates.sum((1,2));budgets=np.tile(np.asarray(FRACTIONS),(len(SHIFTS),1));rows=[]
    deltas=np.stack([[local_displacement_bound(A.translate(p,dx,dy),RAD,scale,offset,0.) for dx,dy in SHIFTS] for p in shapes]);
    for sigma in (.6,1.2):
        v=coefficients(templates,sigma*scale)
        for i in range(n):
            rivals=np.array([j for j in range(n) if j!=i]);c=v[i]-v[rivals];q=position[i];B=mass[i]*budgets;m=curves(q,c,B);bound=np.stack([local_lower(x,c,d) for x,d in zip(m,deltas[i])]);sample=m.min(axis=0);lower=bound.min(axis=0)
            assert np.all(lower<=sample+1e-9) and np.all(np.diff(sample,axis=1)<=1e-8)
            # Independently evaluate the center sample and a fine midpoint in
            # each glyph's first cell. Fixed mass budget across all shifts.
            j=0;f=3;z,_=worst(q[4],c[j],B[4,f]);assert abs(z-m[4,j,f])<1e-8
            midpoint=cover([A.translate(shapes[i],-.125,-.125)],scale,offset)[0];assert np.all(abs(midpoint-q[0])<=deltas[i,0]+1e-8);z,_=worst(midpoint,c[j],B[0,f]);assert bound[0,j,f]<=z+1e-8
            component=(c.reshape(len(c),-1)@core[i].ravel());half_margin=c.reshape(len(c),-1)@half[i].ravel()
            rows.append({'query':chars[i],'rivals':''.join(chars[j] for j in rivals),'sigma':sigma,'sample_min':sample.tolist(),'continuous_lower':lower.tolist(),'upright':m[4].tolist(),'core_margin':component.tolist(),'half_margin':half_margin.tolist(),'core_mass_share':float(core[i].sum()/mass[i]),'worst_shift_indices':m.argmin(axis=0).tolist()})
    return {'bank':name,'meta':meta,'scale':scale,'offset':offset,'characters':chars,'rows':rows}


def main():
    dest=ROOT/'.ci-output/phase110';dest.mkdir(parents=True,exist_ok=True);(dest/'identity_margin_oracle.json').write_text(json.dumps(oracle())+'\n');banks=[]
    for name in NAMES:
        shapes,meta=load_font(name);banks.append((name,CH,shapes,meta))
    h=historical();banks.append(('109003-partial',''.join(h),list(h.values()),{'scope':'only four exact transferred historical glyphs; not full-bank sensitivity'}))
    tasks=[(*b,scale,offset) for b in banks for scale in (1,2) for offset in OFFSETS]
    with ProcessPoolExecutor(max_workers=min(4,os.cpu_count() or 1)) as pool:
        with (dest/'identity_margin.jsonl').open('w') as f:
            for i,r in enumerate(pool.map(native,tasks)):
                f.write(json.dumps(r,allow_nan=False)+'\n');f.flush();print(i+1,len(tasks),r['bank'],r['scale'],r['offset'],flush=True)


if __name__=='__main__':main()
