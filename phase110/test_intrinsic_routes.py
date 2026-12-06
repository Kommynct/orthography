"""Causal retest of native route counterexamples and partial-support witness."""
import json
from pathlib import Path
import numpy as np
import shapely as S
from shapely import affinity as A
from scipy.spatial.distance import pdist
from native_invariant import graph as intrinsic
from native_backbone import describe,reduce,directed_bounds
from persistence import prune
from test_persistence import validate
from route import compress,compare,segment_graph
from outline_controls import CH,load_font

ROOT=Path(__file__).resolve().parents[1]
CASES=[('Noto Sans Mono','7'),('Noto Sans Mono','4'),('Noto Sans Mono','f'),('Liberation Mono','a'),('DejaVu Sans Mono','0')]


def extract(p,spacing,eps,extractor=None):
    d=describe(p,spacing,extractor=extractor) if extractor is not None else describe(p,spacing)
    if d['status']!='ok':raise ValueError(d['reason'])
    r=reduce(d,.7);q=prune(r,eps);validate(r,q,eps);return q


def score(a,b,eps):
    ga,gb=compress(a['points'],a['edges']),compress(b['points'],b['edges']);r=compare(ga,gb,eps,max_states=15000,max_routes=2000,time_limit=1.)
    if r['status']=='witness':
        sa,sb=segment_graph(ga),segment_graph(gb);bounds=[directed_bounds(sa,sb,[eps],eps/4),directed_bounds(sb,sa,[eps],eps/4)];r['geometric_unmatched_bounds']=bounds
        for name,v in zip(('a','b'),bounds):assert r[name]['unmatched_fraction']+1e-8>=v[0][0]
    return r


def main():
    rows=[];fonts={};cache={}
    for name,ch in CASES:
        if name not in cache:cache[name],fonts[name]=load_font(name)
        p=cache[name][CH.index(ch)];diam=pdist(S.get_coordinates(p.convex_hull.exterior)[:-1]).max();eps=.025*diam
        a=extract(p,.35,eps,intrinsic);results={}
        for angle in (17,23):
            b=extract(A.rotate(p,angle,origin=(0,0)),.35,eps,intrinsic);theta=np.deg2rad(angle);c,s=np.cos(theta),np.sin(theta);b['points']=b['points']@np.array([[c,-s],[s,c]])
            results[f'rot{angle}']=score(a,b,eps)
        for spacing in (.175,.7):results[f'spacing{spacing}']=score(a,extract(p,spacing,eps,intrinsic),eps)
        # Original extractor, specific historical failure only, not a rerun of the full holdout.
        if name=='Noto Sans Mono':
            old=extract(p,.35,eps);b=extract(A.rotate(p,17,origin=(0,0)),.35,eps);theta=np.deg2rad(17);c,s=np.cos(theta),np.sin(theta);b['points']=b['points']@np.array([[c,-s],[s,c]]);results['old_rot17']=score(old,b,eps)
        rows.append({'font':name,'glyph':ch,'conditions':results})
        print(name,ch,[(k,round(v['a']['unmatched_fraction'],4),round(v['b']['unmatched_fraction'],4),v['mode'],v['search_truncated']) for k,v in results.items() if v['status']=='witness'],flush=True)
    dest=ROOT/'.ci-output/phase110';dest.mkdir(parents=True,exist_ok=True);(dest/'intrinsic_routes.json').write_text(json.dumps({'fonts':fonts,'rows':rows,'scope':'fixed registration counterexample retest'},indent=2,allow_nan=False)+'\n')


if __name__=='__main__':main()
