"""Preregistered native weak/strong area-contrast families, not synthesis seeds."""
import numpy as np
import shapely as S
from shapely import affinity as A
from shapely.ops import unary_union


def families(seed,count=16):
    rng=np.random.default_rng(seed)
    for i in range(count):
        kind=i%4;dx,dy=rng.uniform(-.35,.35,2);width=float(rng.uniform(.85,1.1))
        if kind==0:
            p=S.LineString([(4,7),(8,7),(10,13),(6,20),(11,23)]).buffer(width);dot=S.Point(14,5).buffer(.26);large=S.LineString([(14,7),(14,15),(12,21)]).buffer(width)
            base=p;weak=p.union(dot);strong=p.union(large);relation='detached_addition'
        elif kind==1:
            p=S.LineString([(5,6),(9,10),(7,17),(10,23)]).buffer(width);tiny=S.LineString([(7,17),(5.75,17.6)]).buffer(.12);large=S.LineString([(7,17),(3,17),(3,8)]).buffer(width)
            base=p;weak=p.union(tiny);strong=p.union(large);relation='attached_addition'
        elif kind==2:
            shell=S.box(3,5,13,24).buffer(.25);small=S.Point(5,8).buffer(.35);large=S.box(6,11,11,21).buffer(.25);base=shell.difference(unary_union([small,large]));weak=base.union(small);strong=base.union(large);relation='counter_fill'
        else:
            p=S.LineString([(4,6),(8,8),(5,17),(8,24)]).buffer(width);q=S.LineString([(13,7),(13,16),(11,22)]).buffer(width*.7);dot=S.Point(3,24).buffer(.25);base=unary_union([p,q,dot]);weak=unary_union([p,q,A.translate(dot,1.1,-.4)]);strong=unary_union([p,A.translate(q,-1.9,-3.5),dot]);relation='rearrangement'
        # Random common affine orientation-preserving variation makes source
        # families geometrically disjoint without altering the known contrast.
        angle=float(rng.uniform(-8,8));scale=float(rng.uniform(.9,1.05))
        def transform(q):return A.translate(A.scale(A.rotate(q,angle,origin=(9,15)),xfact=scale,yfact=scale,origin=(9,15)),dx,dy)
        yield {'id':f'{seed}-{i:02d}','kind':relation,'base':transform(base),'weak':transform(weak),'strong':transform(strong)}
