"""Native visible states after bounded thin-feature removal."""
from dataclasses import dataclass
import numpy as np
from structural_admission import State,states,compare
from interior_topology import descriptor
from support_certificate import Support
from registration import describe as canonical

RADII=(.0001,.001,.0025,.005,.01,.025)
BUDGET=.025


def opening(p):
    """Largest declared native opening within the fixed area budget."""
    d=canonical(p).diameter;attempts=[];chosen=None
    for r in RADII:
        q=p.buffer(-d*r,quad_segs=16).buffer(d*r,quad_segs=16).intersection(p)
        if q.is_empty or not q.is_valid or q.geom_type not in ('Polygon','MultiPolygon'):
            attempts.append({'radius':r,'status':'unavailable'});continue
        removed=float(p.difference(q).area/p.area)
        if q.difference(p).area>1e-10*p.area:raise ValueError('opening added ink')
        row={'radius':r,'removed':removed,'status':'within' if removed<=BUDGET else 'over'};attempts.append(row)
        if 1e-9<removed<=BUDGET:chosen=(q,row)
    return chosen,attempts


def stressed(p):
    base=states(p);extra=[];meta={}
    for x in base:
        z,attempts=opening(x.shape);meta[x.label]={'attempts':attempts,'selected':None}
        if z is None:continue
        q,row=z;label='opened-'+x.label;d=descriptor(q);s=Support(d['graph']) if d['status']=='ok' else None
        extra.append(State(label,q.area/p.area,q,d,s));meta[x.label]['selected']=row|{'label':label,'original_mass':q.area/p.area,'topology_status':d['status']}
    return base+extra,meta
