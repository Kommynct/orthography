"""Record physical development probes. No audit information enters the search."""
import numpy as np

import autonomous_free_geometry as q
from development_table import Table

a = q.a
PHASES = ((0.,0.),(24/112/3,-24/112/4),(-24/112/3,24/112/4))


class Journal:
    def __init__(self):
        self.items = []
        self.table = Table()
        self.frames = []
        self.trace = []
        self.budget = 0

    def group(self,tags):
        return [self.items[i] for i in tags]

    def project(self,states,label,indices=None):
        tags = []
        if indices is None:
            indices = range(len(states))
        for state,i in zip(states,indices,strict=True):
            k = len(self.items)
            z = q.materialize(state,i,k,label)
            self.items.append(z)
            self.budget += 1
            if z["d"] is None:
                raise ValueError("unmeasurable development probe")
            z["phases"] = [z["d"]]
            z["physical"] = z["record"]["physical"]
            self.table.register(k,z["phases"])
            tags.append(k)
        self.frames.append((label,tags,0))
        return tuple(tags)

    def extend(self,tags,phase,label):
        for k in tags:
            z = self.items[k]
            assert phase==len(z["phases"])
            delta = PHASES[phase]
            s = q.translated(z["s"],np.asarray(delta))
            desc = q.visible_description(s.region(q.v.FINE_TOL))
            z["phases"].append(desc)
            self.table.register_offset(k,phase,desc)
            self.budget += 1
        self.frames.append((label,tags,phase))

    def local(self,k):
        z = self.items[k]
        if z.get("width")==len(z["phases"]):
            return z["local"]
        g = z["s"].graph
        degree = np.bincount(np.ravel(g.edges),minlength=len(g.nodes))
        sites = g.nodes[degree>=3,:2]
        target = (1,len(g.edges)-len(g.nodes)+1)
        misses = []
        for h,d in enumerate(z["phases"]):
            for j,(size,views) in enumerate(zip(q.sr.SIZES,d["stages"],strict=True)):
                frame = a.vc.inverse_frame(d["ink"],size)
                for k0,mask in enumerate(views):
                    points = set(map(tuple,np.argwhere(mask)))
                    valence = {p:len(q.sr.sk._neighbors(p,points)) for p in points}
                    hubs = [frame(p)-PHASES[h] for p,m in valence.items() if m>=3]
                    linked = len(hubs)==len(sites) and all(
                        any(np.linalg.norm(x-y)<=1. for y in sites) for x in hubs) and all(
                        any(np.linalg.norm(x-y)<=1. for y in hubs) for x in sites)
                    if (not linked or sum(n==1 for n in valence.values())!=(degree==1).sum()
                            or 0 in valence.values() or q.sr.sk.topology(mask)!=target):
                        misses.append([h,j,k0])
        bad = list(z["physical"]["bad"])+list(z["physical"]["legacy"])
        res = dict(bad=bad,missing=misses,axis=g.serial(),score=[len(bad),len(misses)])
        z.update(local=res,width=len(z["phases"]))
        return res

    def score(self,tags):
        return np.array([value for i,j in q.PAIRS for value in
            self.table.cross(tags[i],tags[j],len(self.items[tags[i]]["phases"]),
                             len(self.items[tags[j]]["phases"]))])

    def pixels(self):
        records = [d for item in self.items for d in item["phases"]]
        assert len(records)==self.budget<=36
        return dict(ink=np.stack([d["ink"] for d in records]),
                    **{f"masks_{s}": np.stack([d["stages"][k] for d in records])
                       for k,s in enumerate(q.sr.SIZES)})

    def export(self):
        return dict(phases=PHASES,cost=self.budget,frames=self.frames,
            items=[dict(export=z["record"],phases=len(z["phases"]),local=z.get("local"),
                        paths=[q.v.path(d["region"]) for d in z["phases"]]) for z in self.items],
            table=self.table.serialize(),events=self.trace)
