"""Conservative structural guard at an existing canonical display scale.

This is a sufficient engineering guard, not a perceptual classifier. Near
support, unavailable evidence and incomplete search cannot authorize synthesis.
"""
from dataclasses import dataclass
from itertools import product
import numpy as np
from shapely import affinity as A
from interior_topology import descriptor,parts
from support_certificate import Support,interval
from support_batch import compare as certify
from general_graph import compare as register,component_ink,scale_of
from path_registration import transform_points
from route import compress,attempt as route_attempt

DELTA=np.sqrt(2)/16

@dataclass
class State:
    label:str
    mass:float
    shape:object
    description:dict
    support:object


def states(p):
    selected=[('full',1.,p)]
    for q in parts(p):
        m=q.area/p.area
        if .5<m<1.:selected.append(('majority',m,q))
    out=[]
    for name,m,q in selected:
        d=descriptor(q);s=Support(d['graph']) if d['status']=='ok' else None;out.append(State(name,m,q,d,s))
    return out


def witness_detail(x,y,z):
    """Replay one existing constructive witness in the original canonical frame."""
    m=z['matrix'];s=scale_of(m);l=np.asarray(m[:4]).reshape(2,2);t=l@y.support.center+np.asarray(m[4:])-x.support.center
    lo,hi=interval(x.support,y.support,l,t)
    if hi/min(1.,s)>DELTA+1e-9:raise ValueError('support witness did not replay')
    g=x.description['graph'];h=y.description['graph'];v=transform_points(h['points'],m);pa=x.description['canonical'].p;pb=A.affine_transform(y.description['canonical'].p,m)
    ga,gb=compress(g['points'],g['edges']),compress(v,h['edges'])
    # Explicit deterministic work bound. Graph support witnesses remain valid
    # independently of whether detailed route attribution can be completed.
    ca=sum(len(p) for _,_,p in ga.paths);cb=sum(len(p) for _,_,p in gb.paths)
    route=route_attempt(ga,gb,float(DELTA)*min(1.,s),512,128,0.,'none') if ca*cb<=12000 and ga.paths and gb.paths else {'status':'unavailable','reason':'deterministic route complexity limit or point-only support','vertices':[ca,cb]}
    return {'replayed_support_interval' :[lo/min(1.,s),hi/min(1.,s)],'topology':[x.description['raw']['topology'],y.description['raw']['topology']],
            'routes':route,
            'component_ink':component_ink(pa,pb),'ink_loss':float(1-pa.intersection(pb).area/max(pa.area,pb.area))}


def compare(a,b,proposals=(),max_boxes=3000,detail=True):
    out=[]
    for x,y in product(a,b):
        if x.support is None or y.support is None:z={'status':'unknown','reason':'native graph unavailable'}
        else:
            p=proposals.get((x.label,y.label),[]) if isinstance(proposals,dict) else proposals
            # A local registration only provides a witness. Absence always
            # requires the independent continuous-domain certificate.
            if not len(p):
                r=register(x.description,y.description);p=[r['matrix']] if r['status']=='witness' else []
            z=certify(x.support,y.support,float(DELTA),p,max_boxes)
            if z['status']=='witness' and detail:z.update(witness_detail(x,y,z))
        out.append({'states':[x.label,y.label],'original_mass':[x.mass,y.mass],'certificate':z})
    verdict='near' if any(x['certificate']['status']=='witness' for x in out) else 'unresolved' if any(x['certificate']['status']=='unknown' for x in out) else 'separated'
    return {'status':verdict,'comparisons':out,'tolerance':float(DELTA)}
