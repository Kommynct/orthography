"""Geometric coverage intervals for bounded raster-origin shifts.

For every translated pixel square in a rectangular phase neighborhood,
its intersection contains the inner rectangle and is contained in the
outer rectangle. A second bound uses pixel overlap with the nominal square.
Positive Gaussian convolution preserves these bounds (up to floating error).
This bounds pixel masks, not downstream skeleton similarities.
"""
import json
from pathlib import Path
import sys
import numpy as np
import shapely as S
from scipy.ndimage import gaussian_filter
from polygon_coverage import area_coverage
from envelope import Evaluator, ROOT, T


def coverage_bounds(shapes, cell, center=(0.,0.), halfwidth=(.0625,.0625), scale=2):
    w,h = (round(v*scale) for v in cell)
    side = 1/scale
    dx,dy = halfwidth
    if not (0<=dx<side/2 and 0<=dy<side/2):
        raise ValueError('invalid phase neighborhood')
    y,x = np.meshgrid(np.arange(h)/scale+center[1],np.arange(w)/scale+center[0],indexing='ij')
    inner = S.box(x+dx,y+dy,x+side-dx,y+side-dy)
    outer = S.box(x-dx,y-dy,x+side+dx,y+side+dy)
    base = area_coverage(shapes,cell,center,scale)
    # Max change in integrated ink is bounded by the one-sided square loss.
    delta=1-(1-dx/side)*(1-dy/side)
    lower,upper=[],[]
    for shape,a in zip(shapes,base):
        lo = S.area(S.intersection(shape,inner))*scale**2
        hi = S.area(S.intersection(shape,outer))*scale**2
        lower.append(np.clip(np.maximum(lo,a-delta)-1e-12,0,1))
        upper.append(np.clip(np.minimum(hi,a+delta)+1e-12,0,1))
    return np.stack(lower),np.stack(upper)

def blurred(a,sigma):
    return np.stack([gaussian_filter(np.pad(z,12),2*sigma) for z in a])

def audit():
    e=Evaluator(); e.native.assign(np.load(ROOT/'phase104/restored/native_checkpoint.npz')['parameters']); shapes,_=e.native.m.native(); cell=e.native.m.cell
    rows=[]; max_error=0.; checks=0
    for radius in (.01,.03125,.0625):
        lo,hi=coverage_bounds(shapes,cell,halfwidth=(radius,radius))
        levels=[(blurred(lo,s),blurred(hi,s)) for s in (0.,.6,1.2,2.5)]
        row={'halfwidth':radius,'ambiguous_pixels_per_identity':{}}
        for s,(l,u) in zip((0.,.6,1.2,2.5),levels):
            row['ambiguous_pixels_per_identity'][str(s)]=((l<=.5)&(u>.5)).sum((1,2)).tolist()
        # Deterministic independently evaluated grid points inside interval.
        for x in np.linspace(-radius,radius,5):
            for y in np.linspace(-radius,radius,5):
                a=area_coverage(shapes,cell,(float(x),float(y)))
                for s,(l,u) in zip((0.,.6,1.2,2.5),levels):
                    b=blurred(a,s); err=max(float((l-b).max()),float((b-u).max()),0.)
                    if err>1e-10: raise ValueError('coverage interval violated')
                    max_error=max(max_error,err);checks+=b.size
        rows.append(row)
    result={'scope':'polygon-area coverage, fixed 65-step native geometry','interval_formula':'intersection and union rectangles plus nominal square overlap','condition_checks':checks,'max_bound_violation':max_error,'rows':rows,'similarity_interval_certified':False,'qualification':False}
    (ROOT/'phase106/phase_bounds.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
if __name__=='__main__':
    T.set_num_threads(1)
    try: audit()
    except Exception as error:
        print('phase bounds: '+str(error).replace('\n',' '),file=sys.stderr);raise SystemExit(2)
