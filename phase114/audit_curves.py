"""Reproduce conversion/gradient/export diagnostics from frozen evidence."""
import argparse,hashlib,io,json,sys,zipfile
from pathlib import Path
import numpy as np
import shapely as S
import cairosvg
from PIL import Image
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'phase112'))
from signed_region import Native
from subpixel_topology import MultiNative,HOLD
from curve_regions import *


def native_export(curves,n,q):
    exact=n.render(q);out={}
    for scale in (1,8):
        png=cairosvg.svg2png(bytestring=svg(curves,n.w,n.h).encode(),output_width=n.w*scale,output_height=n.h*scale)
        alpha=np.asarray(Image.open(io.BytesIO(png)).convert('RGBA'))[:,:,3]/255.
        a=alpha.reshape(n.h,scale,n.w,scale).mean(axis=(1,3))
        out[str(scale)]={'max':float(abs(a-exact).max()),'rmse':float(np.sqrt(np.mean((a-exact)**2)))}
    return out


def oracle(n):
    # Fresh closed curved rings, a counter and detached mark; no glyph seed.
    g=S.orient_polygons(MultiPolygon([S.Point(6.1,10.8).buffer(4.2,quad_segs=64).difference(S.Point(6.7,11.3).buffer(1.65,quad_segs=64)),S.Point(11.9,19.7).buffer(.91,quad_segs=64)]))
    curves=fit_region(g,.025);ts=tessellate(curves,.005);p=region(curves,ts=ts)
    assert p.is_valid and topology(p)==(2,1)
    rng=np.random.default_rng(114001);w=rng.normal(size=n.render(p).shape)
    d=[[[rng.normal(size=(4,2)) for _ in ring] for ring in part] for part in curves]
    grad=gradient(n,curves,ts,w)
    expected=sum(float(np.sum(g*v)) for part,dp in zip(grad,d) for ring,dr in zip(part,dp) for g,v in zip(ring,dr))
    def value(step):return float(np.sum(n.render(region(displaced(curves,d,step),ts=ts))*w)/len(n.shifts))
    actual=(value(1e-6)-value(-1e-6))/2e-6
    if abs(actual-expected)>1e-6:raise ValueError(('gradient mismatch',actual,expected))
    # Actual curve motion must improve a known exact multishift recovery objective.
    target=n.render(g);before=n.loss(p,target);weight=2*(n.render(p)-target)
    q,after,accepted=curve_step(n,curves,lambda z:n.loss(z,target),weight,lambda old,new:topology(old)==topology(new) and n.domain.covers(new))
    return {'analytic':expected,'finite_difference':actual,'absolute_error':abs(actual-expected),'step_accepted':accepted,'before':before,'after':after}


def run(path,index):
    raw=Path(path).read_bytes();assert hashlib.sha256(raw).hexdigest()=='24ffc1754663a8d5c012265e95394df914935864bf72012fb1e1c0970a923497'
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        d=json.loads(z.read(f'subpixel-{index}.json'));final=d['after']
        for name in (f'compensated-edit-{index}.json',f'repeat-edit-{index}.json'):
            if name in z.namelist():final=json.loads(z.read(name))['after']
    p=S.from_wkt(final['wkt']);target=S.from_wkt(d['target_wkt']);n=MultiNative();hold=MultiNative(shifts=HOLD);native=Native();results=[]
    for tol in (.025,.05,.1,.2):
        curves=fit_region(p,tol);q=region(curves,.005);fine=region(curves,.00125)
        row={'tol':tol,'lines':sum(not c for part in curves for ring in part for c,_ in ring),'cubics':sum(c for part in curves for ring in part for c,_ in ring),'valid':bool(q.is_valid and fine.is_valid),'topology':topology(fine),'source_topology':topology(p),'svg':svg(curves,n.w,n.h)}
        if row['valid']:
            row.update(source_iou=float(fine.intersection(p).area/fine.union(p).area),target_iou=float(fine.intersection(target).area/fine.union(target).area),source_area_difference=float(fine.symmetric_difference(p).area),flatten_area_difference=float(q.symmetric_difference(fine).area),train_loss=n.loss(fine,n.render(p)),holdout_loss=hold.loss(fine,hold.render(p)),export=native_export(curves,native,fine))
        safe,attempts=safe_fit(p,tol);sq=region(safe,.00125)
        row['safe_fit']={'attempts':attempts,'lines':sum(not c for part in safe for ring in part for c,_ in ring),'cubics':sum(c for part in safe for ring in part for c,_ in ring),'topology':topology(sq),'source_iou':float(sq.intersection(p).area/sq.union(p).area),'source_area_difference':float(sq.symmetric_difference(p).area),'train_loss':n.loss(sq,n.render(p)),'holdout_loss':hold.loss(sq,hold.render(p)),'svg':svg(safe,n.w,n.h)}
        results.append(row)
    return {'index':index,'name':d['name'],'source_vertices':sum(len(r.coords)-1 for part in S.get_parts(p) for r in (part.exterior,*part.interiors)),'source_target_iou':final['iou'],'source_topology':topology(p),'target_topology':topology(target),'rows':results}

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('archive');p.add_argument('output');p.add_argument('indices',type=int,nargs='*');a=p.parse_args();out=Path(a.output);out.mkdir(parents=True,exist_ok=True)
    if not a.indices:
        r=oracle(MultiNative());(out/'oracle.json').write_text(json.dumps(r,indent=2)+'\n');print(r,flush=True)
    for i in a.indices:
        r=run(a.archive,i);(out/f'curve-{i}.json').write_text(json.dumps(r,indent=2,allow_nan=False)+'\n');print(i,r['name'],[(x['tol'],x['lines'],x['cubics'],x['valid'],x.get('source_iou')) for x in r['rows']],flush=True)
