"""Native intrinsic sampling metamorphic tests, raw graph support bounds."""
import json
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
import numpy as np
import shapely as S
from shapely import affinity as A
from scipy.spatial.distance import pdist
from native_invariant import graph,sample_ring
from native_backbone import describe,directed_bounds,polygon_topology
from outline_controls import CH,NAMES,load_font

ROOT=Path(__file__).resolve().parents[1]


def subdiv_ring(r):
    p=S.get_coordinates(r)[:-1];q=np.empty((len(p)*2,2));q[::2]=p;q[1::2]=(p+np.roll(p,-1,axis=0))*.5;return q


def subdivide(p):
    if p.geom_type=='MultiPolygon':return S.MultiPolygon([subdivide(q) for q in p.geoms])
    return S.Polygon(subdiv_ring(p.exterior),[subdiv_ring(r) for r in p.interiors])


def run(job):
    font,ch,p=job;diam=float(pdist(S.get_coordinates(p.convex_hull.exterior)[:-1]).max());tol=np.array([.025,.05,.10])*diam;top=polygon_topology(p)
    theta=np.deg2rad(23);c,s=np.cos(theta),np.sin(theta);inv=np.array([[c,-s],[s,c]])
    sub=subdivide(p);assert sub.symmetric_difference(p).area<1e-8
    cases=[('base',p,.35,lambda x:x),('subdivision',sub,.35,lambda x:x),('rot23',A.rotate(p,23,origin=(0,0)),.35,lambda x:x@inv),('reflection',A.translate(A.scale(p,xfact=-1,yfact=1,origin=(0,0)),17,-9),.35,lambda x:(x-[17,-9])*[-1,1]),('fine',p,.175,lambda x:x),('coarse',p,.7,lambda x:x)]
    data={};base=None
    for key,shape,spacing,undo in cases:
        try:d=describe(shape,spacing,extractor=graph)
        except Exception as e:data[key]={'status':'error','reason':type(e).__name__+': '+str(e)};continue
        if d['status']!='ok':data[key]=d;continue
        d['points']=undo(d['points']);row={'status':'ok','topology':list(d['topology']),'meta':d['meta']}
        if key=='base':base=d
        elif base is not None:
            row['bounds']=[directed_bounds(base,d,tol,diam/300),directed_bounds(d,base,tol,diam/300)]
            row['length_change']=float(abs(d['length'].sum()-base['length'].sum())/max(base['length'].sum(),1e-12))
            row['site_change']=d['meta']['sites']-base['meta']['sites']
        data[key]=row
    return {'font':font,'glyph':ch,'native_topology':list(top),'conditions':data}


def main():
    jobs=[];fonts={}
    for name in NAMES:
        shapes,meta=load_font(name);fonts[name]=meta;jobs.extend((name,ch,p) for ch,p in zip(CH,shapes))
    dest=ROOT/'.ci-output/phase110';dest.mkdir(parents=True,exist_ok=True);rows=[]
    with ProcessPoolExecutor(max_workers=4) as pool:
        for row in pool.map(run,jobs):rows.append(row)
    summary={}
    for key in ('base','subdivision','rot23','reflection','fine','coarse'):
        good=[];bad=[];sites=[];length=[]
        for r in rows:
            q=r['conditions'][key];name=r['font']+':'+r['glyph']
            if q['status']!='ok':bad.append((name,q.get('reason')));continue
            if key!='base':
                sites.append(abs(q.get('site_change',0)));length.append(q.get('length_change',0.));v=q.get('bounds')
                if v is not None and all(x is not None for x in v):good.append((max(v[0][0][1],v[1][0][1]),name))
        summary[key]={'failures':bad,'max_site_change':max(sites,default=0),'max_length_change':max(length,default=0.),'worst_upper':sorted(good,reverse=True)[:5]}
    out={'scope':'raw native graph topology and directional geometric support','fonts':fonts,'summary':summary,'rows':rows}
    (dest/'invariant.json').write_text(json.dumps(out,indent=2,allow_nan=False)+'\n');print(json.dumps(summary))


if __name__=='__main__':main()
