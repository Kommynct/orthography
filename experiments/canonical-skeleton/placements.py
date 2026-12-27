"""Reuse complete primary measurements only within one frozen invocation."""
import numpy as np

from feasibility_observations import extend, j, q, t
from response_audit import check, save


class Placements:
    def __init__(self):
        self.observations = {}
        self.grid = (tuple(t.PHASES),q.c.CFG["analysis_px"],q.v.FINE_TOL,tuple(q.sr.SIZES))

    def key(self,slot,state):
        check((tuple(t.PHASES),q.c.CFG["analysis_px"],q.v.FINE_TOL,tuple(q.sr.SIZES))==self.grid,
              "observer changed")
        path = q.v.path(state.region(q.v.FINE_TOL))
        return slot,t.wire([dict(state=q.serial(state),path=path)])

    def retain(self,states):
        # Explicitly discard every hidden variant before materializing proposals.
        keys = [self.key(i,z) for i,z in enumerate(states)]
        self.observations = {key:self.observations[key] for key in keys}

    def item(self,slot,state,identity,name):
        key = self.key(slot,state)
        hit = key in self.observations
        if not hit:
            z = j.w.materialize(state,slot,0,name)
            check(len(z.get("phases",[]))==5,"missing extraction")
            extend([z])
            self.observations[key] = z
        stored = self.observations[key]
        check(t.snapshot([stored])==key[1] and stored["record"]["identity"]==slot and
              len(stored["phases"])==33 and t.f.wire(q.serial(stored["s"]))==t.f.wire(q.serial(state)),
              "stale export")
        rec = dict(stored["record"],identity=identity,operation=name)
        return dict(stored,s=state,record=rec,phases=list(stored["phases"])),33*int(hit)

    def export(self,states,name,out,slots=range(4)):
        group = []
        hits = 0
        for i,(slot,state) in enumerate(zip(slots,states,strict=True)):
            item,n = self.item(slot,state,i,name)
            hits += n
            group.append(item)
        check(len(group)==4,"group size")
        save(out/(name+".json"),[z["record"] for z in group])
        five = [dict(z,phases=z["phases"][:5]) for z in group]
        np.savez_compressed(out/(name+"-pixels.npz"),**j.raster_arrays(five))
        j.r.phase_charts(five,out,name,j.r.PHASES)
        return group,hits
