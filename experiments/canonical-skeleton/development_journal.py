"""Record physical development probes. No audit information enters the search."""
import numpy as np

import autonomous_free_geometry as q
from development_table import Table
import adaptive_support as support

a = q.a
PHASES = ((0.,0.),(24/112/3,-24/112/4),(-24/112/3,24/112/4))


class Journal:
    def __init__(self,*,stability=False):
        self.stability = stability
        self.items = []
        self.table = Table()
        self.table.track = stability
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
        """Trace path survival from each probe, without importing the challenge."""
        z = self.items[k]
        g = z["s"].graph
        if "local" not in z:
            bad = list(z["physical"]["bad"])+list(z["physical"]["legacy"])
            if z["d"]["region"].geom_type!="Polygon":
                raise ValueError("unsupported development domain")
            tree,ax = support.facts(z,False)
            z["support"] = tree,ax
            z["local"] = dict(axis=g.serial(),bad=bad,unresolved=ax["uncertified"],
                              key=ax["key"],missing=[],margins=[],losses=[],
                              cavities=ax["holes"],optical=[])
        result = z["local"]
        tree,ax = z["support"]
        for h in range(len(result["margins"]),len(z["phases"])):
            desc = z["phases"][h]
            delta = PHASES[h]
            spans = []
            images = [] if self.stability else None
            rows,kept = support.observe({"phases":[desc]},tree,ax,[delta],spans=spans,images=images)
            result["missing"].extend([[h,int(j),int(c)] for j,c in np.argwhere(~kept[0])])
            margin = 1.
            for j,row in enumerate(rows):
                # Copy the existing observations only. They have no independent
                # weight in the decision and cost no additional projection.
                result["optical"].append(dict(phase=h,size=row["size"],span=spans[j],topology=row["values"],
                    spaces=[row["probes"][f"space{i}"]["values"] for i in range(len(ax["holes"]))],
                    junctions=[z["junction_pixels"] for z in row["extraction"]],
                    incidence=[z["incidence"] for z in row["extraction"]],
                    linked=[z["link"]["linked"] for z in row["extraction"]]))
                if row["losses"]:
                    result["losses"].append([h,j,row["losses"]])
                frame = a.vc.inverse_frame(desc["ink"],q.sr.SIZES[j])
                if self.stability:
                    from development_stability import capture
                    result.setdefault("stability",[]).append(
                        capture(row,h,images[j],desc["stages"][j],frame,ax["sites"],spans[j]))
                for mask,obs in zip(desc["stages"][j],row["extraction"],strict=True):
                    xy = frame(np.argwhere(mask))-delta
                    for p,want in ax["probes"].values():
                        d = np.linalg.norm(xy-p,axis=1).min()
                        margin = min(margin,1.-d if want else d-1.)
                    for x in ax["sites"]:
                        margin = min(margin,1.-min((np.linalg.norm(x-y)
                                      for y in obs["junction_pixels"]),default=2.))
                    margin = min([margin,*obs["link"].get("depths",[])])
            result["margins"].append(float(margin))
        result["score"] = [len(result[key]) for key in ("bad","unresolved","missing")]
        return result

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
