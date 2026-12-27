"""Sparse construction tables on actual optical point clouds, before commitment."""
import numpy as np

import autonomous_free_geometry as q

a = q.a


class Table:
    """One cache per joint construction. Keys refer to immutable measurements."""

    def __init__(self,limit=1295):
        self.limit = limit
        self.units = 0
        self.points = {}
        self.cache = {}
        self.forward = {}
        self.records = []
        self.transforms = 0

    def register(self,tag,views):
        for c,name in enumerate(a.CHANNELS):
            for h,d in enumerate(views if c else views[:1]):
                key = (tag,c,h)
                if key in self.points:
                    raise ValueError("duplicate measurement")
                self.points[key] = np.array(d["points"][name],np.float64,copy=True)

    def register_offset(self,tag,h,d):
        for c,name in enumerate(a.CHANNELS[1:],start=1):
            key = (tag,c,h)
            if key in self.points:
                raise ValueError("repeated displacement")
            self.points[key] = np.array(d["points"][name],np.float64,copy=True)

    def field(self,k):
        if k not in self.cache:
            cloud = self.points[k]
            ref = a.old.point_vectors(cloud,[a.ID],dtype=np.float64)[0]
            maps = a.old.point_vectors(cloud,a.old.FINE,dtype=np.float64)
            if maps.shape!=(1200,1024) or not np.isfinite(maps).all():
                raise ValueError("construction field")
            self.transforms += len(maps)
            self.cache[k] = (ref,maps)
        return self.cache[k]

    def retain(self,active):
        self.cache = {k:v for k,v in self.cache.items() if k[0] in active}

    def compare(self,p,r):
        if p==r or p[1]!=r[1]:
            raise ValueError("unmatched views")
        if (p,r) not in self.forward:
            if self.units>=self.limit:
                raise ValueError("unbudgeted request")
            x,X = self.field(p)
            y,Y = self.field(r)
            record = dict(left=p,right=r,maxima=[],transforms=[],ties=[])
            for key,z in (((p,r),X@y),((r,p),Y@x)):
                best = float(z.max())
                self.forward[key] = best
                record["maxima"].append(best)
                record["transforms"].append(int(z.argmax()))
                record["ties"].append([int((z==best).sum()),int((best-z<=1e-12).sum())])
            self.records.append(record)
            self.units += 1
        return max(self.forward[p,r],self.forward[r,p])

    def rows(self,i,j,width=1):
        return self.cross(i,j,width,width)

    def cross(self,i,j,m,n):
        return np.array([self.compare((i,c,u),(j,c,v)) for c in range(len(a.CHANNELS))
                         for u in range(m if c else 1) for v in range(n if c else 1)])

    def serialize(self):
        return dict(units=self.units,directed_scores=self.units*2400,
                    transformed_clouds=self.transforms,records=self.records)
