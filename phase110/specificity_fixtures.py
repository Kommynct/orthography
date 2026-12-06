"""Source-disjoint native registration controls; never synthesis seeds."""
import numpy as np
import shapely as S
from shapely import affinity as A
from shapely.ops import unary_union


def families(seed,count=16):
    rng=np.random.default_rng(seed)
    for i in range(count):
        kind=i%4;w=float(rng.uniform(.65,.9));r=float(rng.uniform(.18,.23));j=rng.uniform(-.5,.5,(4,2))
        x=np.array([[4,5],[9,8],[6,16],[11,22]],float)+j
        p=S.LineString(x).buffer(w,quad_segs=8);dot=S.Point(14,6).buffer(r,quad_segs=8)
        if kind==0:
            a=p.union(dot);b=a;relation='whole_copy'
        elif kind==1:
            if i%8==1:a=p.union(dot);b=p.union(A.translate(dot,-1.5,3));relation='small_moved_mark'
            else:
                end=x[1];tip=end+np.array([1.5,.2]);tiny=S.LineString([end,tip]).buffer(.12,quad_segs=8);a=p;b=p.union(tiny);relation='small_attached_mark'
        elif kind==2:
            u,v=np.array([[6,6],[10,8]],float)+rng.uniform(-.65,.65,(2,2));shared=S.LineString([u,v]).buffer(w,quad_segs=8)
            a=shared.union(S.LineString([u,np.array([4,15])+rng.uniform(-1,1,2),np.array([12,21])+rng.uniform(-1,1,2)]).buffer(w,quad_segs=8));b=shared.union(S.LineString([v,* (np.array([[12,15],[12,21],[5,21]],float)+rng.uniform(-1,1,(3,2)))]).buffer(w,quad_segs=8));relation='benign_attached_motif'
        else:
            ring=S.Point(8,14).buffer(5+w,quad_segs=16).difference(S.Point(8,14).buffer(5-w,quad_segs=16));a=p.union(dot);b=ring.union(dot);relation='benign_detached_dot'
        angle=float(rng.uniform(-179,179));scale=float(rng.uniform(.7,1.4));reflect=int(rng.choice((-1,1)));dx,dy=rng.uniform(-20,20,2)
        t=A.translate(A.rotate(A.scale(b,xfact=reflect*scale,yfact=scale,origin=(0,0)),angle,origin=(0,0)),dx,dy)
        yield {'id':f'{seed}-{i:02d}','relation':relation,'a':a,'b':t,'untransformed_b':b,'transform':[angle,scale,reflect,float(dx),float(dy)]}
