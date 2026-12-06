"""Native polygon area, directional attenuation, and position envelopes."""
from concurrent.futures import ProcessPoolExecutor
import json,os,sys
from itertools import product
from pathlib import Path
import numpy as np
import shapely as S
from shapely import affinity as A
from scipy.ndimage import gaussian_filter
from attenuation import gaussian,native_l1,continuous_minimum
from attenuation_fixtures import families
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'phase106'),str(ROOT/'phase107')]
from polygon_coverage import area_coverage,pixels
from outline_controls import CH,NAMES,load_font

CELL=(24,36)
FRACTIONS=(0.,.01,.025,.05,.1,.2)
OFFSETS=((0.,0.),(.125,0.),(0.,.125),(.125,.125),(-.125,-.125),(.25,0.),(0.,.25))


def cover(shapes,scale,offset=(0.,0.)):
    v=area_coverage(shapes,CELL,offset=offset,scale=scale)
    for p,x in zip(shapes,v):
        assert abs(x.sum()/scale**2-p.area)<1e-8*max(1.,p.area),('coverage mass',p.bounds,x.sum()/scale**2,p.area)
    return v


def score(a,b,fraction,direction,scale,sigma):
    ba=fraction*a.sum() if direction!='b' else 0.;bb=fraction*b.sum() if direction!='a' else 0.
    q,_,_=gaussian(a,b,ba,bb,sigma*scale,max_iter=100,abs_gap=1e-7,rel_gap=1e-4)
    return q


def curves(task):
    meta,p,q=task;rows=[];intersection=p.intersection(q).area
    meta=dict(meta,area_a=p.area,area_b=q.area,intersection=intersection,excess_a=(p.area-intersection)/p.area,excess_b=(q.area-intersection)/q.area)
    for scale in (1,2):
        a,b=cover([p,q],scale)
        for sigma in (0.,.6):
            for direction in ('a','b','both'):
                previous=None
                for fraction in FRACTIONS:
                    r=score(a,b,fraction,direction,scale,sigma)
                    if previous is not None:assert r['lower']<=previous['upper']+1e-7
                    previous=r
                    ba=fraction*p.area if direction!='b' else 0.;bb=fraction*q.area if direction!='a' else 0.
                    native=native_l1(p.area,q.area,intersection,ba,bb)
                    assert native>1e-8 or r['upper']<1e-8,('native identical feasible but coverage not',meta,r)
                    rows.append(dict(scale=scale,sigma=sigma,direction=direction,fraction=fraction,native_l1=native,**r))
    return dict(meta,rows=rows)


def local_displacement_bound(p,radius,scale,offset,sigma):
    # A swept-boundary BV inequality: integrate |normal displacement| over
    # boundary points that could enter the pixel, bounding the swept area.
    g=pixels(CELL,offset,scale);lo=S.bounds(g);expanded=S.box(lo[...,0]-radius,lo[...,1]-radius,lo[...,2]+radius,lo[...,3]+radius)
    v=np.minimum(1.,scale**2*radius*S.length(S.intersection(expanded,p.boundary)))
    return v if sigma==0 else gaussian_filter(v,sigma*scale,mode='constant',cval=0.)


def position(task):
    meta,p,q=task;rows=[];scale=2;sigma=.6;fraction=.025;direction='both';rad=np.sqrt(2)*.125
    for offset in OFFSETS:
        a=cover([p],scale,offset)[0];coarse=[];fine=[]
        for dx,dy in product(np.linspace(-.25,.25,5),repeat=2):
            b=cover([A.translate(q,dx,dy)],scale,offset)[0];z=score(a,b,fraction,direction,scale,sigma);z.update(dx=float(dx),dy=float(dy));fine.append(z)
            if dx in (-.25,0.,.25) and dy in (-.25,0.,.25):coarse.append(z)
        lower=[];uncertainties=[]
        for r in coarse:
            shifted=A.translate(q,r['dx'],r['dy']);bound=local_displacement_bound(shifted,rad,scale,offset,sigma);d=float(np.linalg.norm(bound));uncertainties.append(d)
            lower.append(max(0.,np.sqrt(r['lower'])-d)**2)
            v=cover([shifted],scale,offset)[0]
            for sx,sy in ((.125,.125),(-.125,.125),(.125,-.125),(-.125,-.125)):
                if abs(r['dx']+sx)>.25 or abs(r['dy']+sy)>.25:continue
                w=cover([A.translate(shifted,sx,sy)],scale,offset)[0]
                diff=gaussian_filter(abs(v-w),sigma*scale,mode='constant',cval=0.)
                assert np.all(diff<=bound+1e-9),('local translation bound',meta,offset,r['dx'],r['dy'])
        z={'lower':min(lower),'upper':min(r['upper'] for r in coarse),'norm_uncertainties':uncertainties}
        global_bound=continuous_minimum(coarse,rad,0.,q.length,scale)
        assert z['lower']<=min(r['upper'] for r in fine)+1e-8
        rows.append({'offset':offset,'local_continuous':z,'global_continuous':global_bound,'fine_samples':fine})
    return dict(meta,rows=rows)


def main():
    tasks=[];positions=[];fonts={}
    for split,seed in [('development',110051),('holdout',110061)]:
        for i,f in enumerate(families(seed)):
            for strength in ('weak','strong'):
                task=({'split':split,'id':f['id'],'kind':f['kind'],'strength':strength},f['base'],f[strength]);tasks.append(task)
                if i==0:positions.append(task)
    for name in NAMES:
        shapes,fonts[name]=load_font(name);shapes=[A.translate(p,2,3) for p in shapes]
        for pair in ('co','il','bd','0o','69','mx','cw','a7','28','fo','q5'):
            task=({'font':name,'pair':pair,'split':'descriptive_control'},*(shapes[CH.index(c)] for c in pair));tasks.append(task)
            if pair in ('co','mx'):positions.append(task)
    dest=ROOT/'.ci-output/phase110';dest.mkdir(parents=True,exist_ok=True);path=dest/'native_attenuation.jsonl';pos=dest/'position_attenuation.jsonl';workers=min(4,os.cpu_count() or 1)
    with ProcessPoolExecutor(max_workers=workers) as pool:
        with path.open('w') as f:
            for i,r in enumerate(pool.map(curves,tasks)):
                f.write(json.dumps(r,allow_nan=False)+'\n');f.flush()
                if i%8==7 or i+1==len(tasks):print('curves',i+1,len(tasks),flush=True)
        with pos.open('w') as f:
            for i,r in enumerate(pool.map(position,positions)):
                f.write(json.dumps(r,allow_nan=False)+'\n');f.flush();print('position',i+1,len(positions),flush=True)
    (dest/'native_attenuation_fonts.json').write_text(json.dumps(fonts,indent=2)+'\n')


if __name__=='__main__':main()
