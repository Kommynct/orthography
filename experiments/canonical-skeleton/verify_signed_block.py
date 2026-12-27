"""Independent verification of both signed effects and two small radius perturbations."""
import resource
from time import perf_counter

import numpy as np

from feasibility_observations import a, extend, j, q, t
from response_audit import read, save
from verify_mixed_access import prescribed, shapes
from verify_recovery import effects


def original(plan,item):
    prescribed(dict(plan,slots=plan["slots"][:1]),[item],0)
    evidence = effects(item)
    assert min(map(min,evidence))>0
    return evidence


def certify(out,plan):
    start = perf_counter()
    folder = out/"response"
    ref = out/"reference"
    records = read(folder/"probes.json")
    source = read(ref/"00.json")[0]
    state = t.f.restore(source["state"])
    base = dict(s=state,d={"region":state.region(q.v.FINE_TOL)})
    signs = original(plan,base)
    assert q.v.path(base["d"]["region"])==source["path"]
    report = []
    with (np.load(folder/"pixels.npz",allow_pickle=False) as probe,
          np.load(ref/"00-audit-pixels.npz",allow_pickle=False) as master):
        for i,record in enumerate(records):
            trial = t.f.restore(record["state"])
            prescribed(dict(plan,slots=plan["slots"][:1]),[dict(s=trial)],i+1)
            restored = j.w.materialize(trial,0,0,"response")
            assert t.f.wire(restored["record"]["state"])==t.f.wire(record["state"])
            assert restored["record"]["path"]==record["path"]
            extend([restored])
            rebuild = j.raster_arrays([restored])
            assert set(rebuild)==set(probe.files)==set(master.files)
            changed = {}
            for key,values in rebuild.items():
                old,new = master[key][0],probe[key][i]
                assert old.shape==new.shape==values[0].shape and len(old)==33
                assert old.dtype==new.dtype==values.dtype and values[0].tobytes()==new.tobytes()
                changed[key] = [k for k in range(33) if old[k].tobytes()!=new[k].tobytes()]
            assert a.axis_points(state.graph).tobytes()==a.axis_points(trial.graph).tobytes()
            delta = [x.symmetric_difference(y).area for x,y in zip(shapes(base),shapes(restored),strict=True)]
            report.append(dict(area_delta=delta,changed=changed,physical=min(delta)>0,
                               unchanged=not any(changed.values())))
    assert len(report)==2
    result = dict(verified=True,flat=all(r["physical"] and r["unchanged"] for r in report),
                  signed=signs,probes=report,seconds=perf_counter()-start,
                  peak_KiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
    save(folder/"verification.json",result)
    return result
