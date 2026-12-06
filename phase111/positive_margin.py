"""Positive physical decision-distance diagnostic, not human calibration."""
import json,sys
from pathlib import Path
from itertools import product,permutations
import numpy as np
import shapely as S
from shapely import affinity as A
from scipy.ndimage import gaussian_filter
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'phase110'))
from topology_access import targets,filled
from identity_margin import coefficients,worst
from polygon_coverage import area_coverage


def projection_oracle():
    rng=np.random.default_rng(111021);error=0.
    for _ in range(80):
        u,v=rng.normal(size=(2,64));u/=np.linalg.norm(u);v/=np.linalg.norm(v);n=u-v;y=u+rng.normal(0,.01,64);m=y@n;d=m/np.linalg.norm(n);z=y-m*n/(n@n);error=max(error,abs(z@n),abs(np.linalg.norm(z-y)-abs(d)));assert d>0
    assert error<1e-12
    return error


def center(q):
    p=A.scale(q,xfact=(55/q.area)**.5,yfact=(55/q.area)**.5,origin='centroid');return A.translate(p,20-p.centroid.x,20-p.centroid.y)


def audit(shapes,mode):
    q=[A.translate(x,10,5) for x in shapes] if mode=='physical' else [center(x) for x in shapes]
    rows=[]
    for scale,sigma in product((1,2),(.6,1.2)):
        a=area_coverage(q,(40,40),scale=scale);assert all(abs(x.sum()/scale**2-y.area)<1e-8 for x,y in zip(a,q));v=gaussian_filter(a,(0,sigma*scale,sigma*scale),mode='constant');v=v/np.linalg.norm(v.reshape(len(q),-1),axis=1)[:,None,None];c=coefficients(a,sigma*scale)
        for i,j in permutations(range(len(q)),2):
            normal=np.linalg.norm(v[i]-v[j]);d=[]
            for f in (0,.025,.1):
                m,_=worst(a[i],c[i]-c[j],f*a[i].sum());d.append(m/(normal*scale) if normal>1e-12 else 0.)
            rows.append({'scale':scale,'sigma':sigma,'i':i,'j':j,'distance':d})
    return rows


def main():
    raw=json.loads((ROOT/'.ci-output/phase110/contour-four-native.json').read_text());shapes=[filled([np.array(r) for r in q],evenodd=True) for q in raw['rings']];banks={'phase110-four':shapes,'analytic-111001':targets(111001),'analytic-111011':targets(111011)}
    # One common compact shape and a nearly identical competitor versus a
    # distinct cross, all matched in centroid and mass by audit().
    p=S.box(-3,-6,3,6);q=S.Polygon([(-3,-6),(3,-6),(3.02,6),(-3,6)]);x=targets(111031)[0];banks['near-and-cross']=[A.translate(p,7.5,14.5),A.translate(q,7.5,14.5),x];banks['exact-tie']=[x,x]
    out={'projection_max_error':projection_oracle(),'results':{}}
    for k,shapes in banks.items():out['results'][k]={m:audit(shapes,m) for m in ('physical','centered-equal-area')}
    # The near-copy comparison must remain weak in each render condition.
    z=out['results']['near-and-cross']['centered-equal-area']
    for scale,sigma in product((1,2),(.6,1.2)):
        rows=[r for r in z if r['scale']==scale and r['sigma']==sigma];near=[r['distance'][0] for r in rows if max(r['i'],r['j'])==1];far=[r['distance'][0] for r in rows if max(r['i'],r['j'])==2];assert max(near)<min(far)
    assert all(r['distance']==[0.,0.,0.] for v in out['results']['exact-tie'].values() for r in v)
    print(json.dumps(out,allow_nan=False))

if __name__=='__main__':main()
