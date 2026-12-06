"""Preregistered conventional-outline fixed-registration self comparisons."""
import argparse
import json
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import time
import numpy as np
import shapely as S
from shapely import affinity as A
from scipy.spatial.distance import pdist
from native_backbone import describe,reduce
from outline_controls import CH,NAMES,load_font
from route import compress,compare

ROOT=Path(__file__).resolve().parents[1]
SELECT='abceijmopqrstvwx01689'


def graph(shape,angle=0):
    p=reduce(describe(shape,.35),.7)
    if p['status']!='ok':raise ValueError(p['reason'])
    x=p['points']
    if angle:
        theta=np.deg2rad(angle);c,s=np.cos(theta),np.sin(theta);x=x@np.array([[c,-s],[s,c]])
    return compress(x,p['edges'])


def run(job):
    name,ch,p,tol=job;start=time.monotonic();rows={}
    try:
        d=float(pdist(S.get_coordinates(p.convex_hull.exterior)[:-1]).max());a=graph(p);b=graph(A.rotate(p,37,origin=(0,0)),37)
        for condition,q in [('copy',a),('rot37',b)]:
            try:rows[condition]=compare(a,q,tol*d,max_states=15000,max_routes=2000,time_limit=2.)
            except Exception as e:rows[condition]={'status':'error','reason':type(e).__name__+': '+str(e)}
    except Exception as e:rows['build']={'status':'error','reason':type(e).__name__+': '+str(e)}
    return {'font':name,'glyph':ch,'tolerance':tol,'conditions':rows,'seconds':time.monotonic()-start}


def main():
    p=argparse.ArgumentParser();p.add_argument('--tolerance',type=float,default=.025);p.add_argument('--first',type=int,default=63);a=p.parse_args();jobs=[];fonts={}
    for name in NAMES:
        shapes,meta=load_font(name);fonts[name]=meta;jobs.extend((name,ch,p,a.tolerance) for ch,p in zip(CH,shapes) if ch in SELECT)
    # Interleave font families to avoid inspecting only one in a bounded prefix.
    jobs=sorted(jobs,key=lambda j:(SELECT.index(j[1]),NAMES.index(j[0])))[:a.first]
    dest=ROOT/'.ci-output/phase110';dest.mkdir(parents=True,exist_ok=True);out=dest/f'native_routes_{a.tolerance}_{a.first}.json';rows=[]
    with ProcessPoolExecutor(max_workers=4) as pool:
        for r in pool.map(run,jobs):
            rows.append(r);print(r['font'],r['glyph'],[(k,v.get('status'),v.get('a',{}).get('unmatched_fraction'),v.get('b',{}).get('unmatched_fraction'),v.get('search_truncated')) for k,v in r['conditions'].items()],round(r['seconds'],2),flush=True)
    out.write_text(json.dumps({'fonts':fonts,'rows':rows,'scope':'fixed-registration self-copy geometry; finite route witnesses'},indent=2,allow_nan=False)+'\n')


if __name__=='__main__':main()
