"""Fresh known weak-feature and strong-attachment native controls."""
import numpy as np
import shapely as S
from shapely import affinity as A


def families(seed,n=12):
    r=np.random.default_rng(seed)
    for i in range(n):
        p=np.column_stack((np.linspace(0,18,7),np.cumsum(r.uniform(-.9,.9,7))));width=float(r.uniform(.7,1.1));wide=width*float(r.uniform(1.3,1.65));a=S.LineString(p).buffer(width,quad_segs=12);core=S.LineString(p).buffer(wide,quad_segs=12);k=int(r.integers(2,5));line=S.LineString([p[k],p[k]+[r.uniform(-.5,.5),r.uniform(5.5,7.5)]]);thin=line.buffer(.009*core.area/(2*line.length),quad_segs=12);b=core.union(thin);strong=core.union(line.buffer(wide,quad_segs=12));v=p.copy();v[3:,1]+=np.array([4.,9.,6.,1.])*r.uniform(.9,1.15);different=S.LineString(v).buffer(wide,quad_segs=12);s=float(r.uniform(.8,1.3));angle=float(r.uniform(-np.pi,np.pi));f=int(r.choice([-1,1]));c,d=s*np.cos(angle),s*np.sin(angle);m=[c,-f*d,d,f*c,*r.uniform(-3,3,2)]
        yield {'id':f'{seed}-{i:02d}','a':a,'thin':A.affine_transform(b,m),'strong':A.affine_transform(strong,m),'distinct':A.affine_transform(different,m),'thin_mass':float(b.difference(core).area/b.area),'strong_mass':float(strong.difference(core).area/strong.area),'matrix':m}
