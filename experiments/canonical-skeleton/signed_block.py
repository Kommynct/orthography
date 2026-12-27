"""Signed challenge only. No code or probe values from here enter construction."""
from time import perf_counter
import resource

import numpy as np

from feasibility_observations import a, extend, j, q, t
import mixed_access as signed
import opportunity_program as program
from response_audit import check, read, save


def change(plan,states,*indices,reverse=False):
    """Keep both signed overlays unless the affected path is opened."""
    affected = 0 in indices
    if affected and not reverse:
        stripped = signed.clear(states[0])
        check(t.f.wire(q.serial(signed.signed(stripped)))==t.f.wire(q.serial(states[0])),
              "stale layers")
        states = stripped,*states[1:]
    result = program.change(plan,states,*indices,reverse=reverse)
    if affected and reverse:
        result = signed.signed(result[0]),*result[1:]
    return result


def probes(out,step):
    """Two response probes at the signed start. No staged replacements."""
    begin = perf_counter()
    folder = out/"response"
    folder.mkdir()
    source = read(out/"reference/00.json")[0]
    start = t.f.restore(source["state"])
    panels,rows,images = [],[],[]
    for k in (-1,1):
        state = signed.radius(start,k*step)
        z = j.w.materialize(state,0,0,"response")
        extend([z])
        panels.append(z)
        rows.append(z["record"])
        images.append(("negative" if k<0 else "positive",[state.graph],[z["d"]]))
    save(folder/"probes.json",rows)
    np.savez_compressed(folder/"pixels.npz",**j.raster_arrays(panels))
    a.charts(images,folder)
    j.r.phase_charts(panels,folder,"response",range(33))
    names = ["controls","generated-axes","raw-controls","minimized-controls",
             "response-filled","response-raw","response-minimized"]
    (folder/"GALLERY.md").write_text("# Initial radius response\n\n"
        "Negative and positive steps on the signed member alone. Placement columns use "
        "that order. No alternative submission or replacement. [Probe record](probes.json)\n\n"+
        "\n\n".join(f"![{n}]({n}.png)" for n in names)+"\n")
    with (out/"GALLERY.md").open("a") as log:
        log.write("\n[Initial radius response](response/GALLERY.md)\n")
    save(folder/"primary-cost.json",dict(seconds=perf_counter()-begin,
         peak_KiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss))
