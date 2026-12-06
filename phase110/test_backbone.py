"""Native reduction and distance-bound development tests."""
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import numpy as np
import shapely as S
from shapely import affinity as A
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial.distance import pdist
from native_backbone import describe,reduce,directed_bounds,polygon_topology
from outline_controls import CH,NAMES,load_font

ROOT=Path(__file__).resolve().parents[1]


def topology(d):
    e=d['edges'];n=len(d['points']);i,j=e.T
    g=csr_matrix((np.ones(2*len(e)),(np.r_[i,j],np.r_[j,i])),shape=(n,n));c=connected_components(g,directed=False,return_labels=False)
    return c,len(e)-n+c


def toy():
    a={'points':np.array([[0.,0.],[4.,0.]]),'edges':np.array([[0,1]])};b={'points':np.array([[0.,1.],[4.,1.]]),'edges':np.array([[0,1]])}
    v=directed_bounds(a,b,[.5,1.5],.1);assert v==[[1.,1.],[0.,0.]]
    # Exact nearest distance along x to a point-like segment at the end.
    c={'points':np.array([[0.,0.],[0.,1.]]),'edges':np.array([[0,1]])}
    w=directed_bounds(a,c,[1.,2.,3.],.1)
    for r,(lo,hi) in zip((1.,2.,3.),w):assert lo-1e-12<=1-r/4<=hi+1e-12
    return {'parallel':v,'perpendicular':w}


def run(job):
    font,ch,p=job;diam=pdist(S.get_coordinates(p.convex_hull.exterior)[:-1]).max();top=polygon_topology(p);tols=np.array([.025,.05,.10])*diam
    results={};ds={}
    for key,shape,spacing,rotation in [('fine',p,.175,0),('base',p,.35,0),('coarse',p,.7,0),('rot37',A.rotate(p,37,origin=(0,0)),.35,37)]:
        d=describe(shape,spacing);r=reduce(d,.7)
        if r['status']!='ok':results[key]={'status':'unavailable','reason':r['reason']};continue
        t=topology(r);assert t==top
        if rotation:
            theta=np.deg2rad(rotation);c,s=np.cos(theta),np.sin(theta);r['points']=r['points']@np.array([[c,-s],[s,c]])
        ds[key]=r;results[key]={'status':'ok','topology':list(t),'retained_length':r['retained_length'],'removed_length':r['removed_length'],'vertices':len(r['points']),'edges':len(r['edges'])}
    near={}
    for k in ('fine','coarse','rot37'):
        if k not in ds or 'base' not in ds:near[k]=None;continue
        near[k]=[directed_bounds(ds['base'],ds[k],tols,diam/300),directed_bounds(ds[k],ds['base'],tols,diam/300)]
    return {'font':font,'glyph':ch,'native_topology':list(top),'conditions':results,'proximity_bounds':near}


def main():
    tests=toy();jobs=[];fonts={}
    for name in NAMES:
        shapes,meta=load_font(name);fonts[name]=meta;jobs.extend((name,ch,p) for ch,p in zip(CH,shapes))
    with ProcessPoolExecutor(max_workers=4) as pool:rows=list(pool.map(run,jobs))
    summary={}
    for k in ('fine','coarse','rot37'):
        values=[];missing=[]
        for row in rows:
            v=row['proximity_bounds'][k]
            if v is None or any(x is None for x in v):missing.append(row['font']+':'+row['glyph']);continue
            values.append((max(v[0][0][1],v[1][0][1]),row['font']+':'+row['glyph']))
        summary[k]={'missing':missing,'worst_upper':sorted(values,reverse=True)[:5],'median_upper':float(np.median([x[0] for x in values]))}
    dest=ROOT/'.ci-output/phase110';dest.mkdir(parents=True,exist_ok=True)
    (dest/'backbone.json').write_text(json.dumps({'scope':'topology-preserving reduction and geometric distance only','toy':tests,'fonts':fonts,'summary':summary,'rows':rows},indent=2,allow_nan=False)+'\n')
    print(json.dumps(summary))


if __name__=='__main__':main()
