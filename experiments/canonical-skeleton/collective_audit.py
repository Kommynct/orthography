"""Post-seal evidence for a single submission. No construction data written back."""
from pathlib import Path
import resource
import sys
from time import perf_counter

import numpy as np

from adaptive_support import guards
from placement_evidence import first_losses
from sampling_check import assess
from feasibility_observations import extend,j,d,q,t
from response_audit import PAIRS,check,read,save


def measure(folder):
    begin = perf_counter()
    name = folder.name
    root = folder.parent
    reply = read(folder/"search/response.json")
    check(len(reply["final"])==4,"submission")
    states = [t.f.restore(s) for s in reply["final"]]
    group = j.export(states,name,folder)
    extend(group)
    np.savez_compressed(folder/(name+"-audit-pixels.npz"),**j.raster_arrays(group))
    j.r.phase_charts(group,folder,name+"-audit",range(33))
    rendered = perf_counter()
    intro = ["# "+name+" from empty","",
        "[Ordered development views](search/GALLERY.md) · [All guards]("+name+"-guards.json) · "
        "[Independent verification](restart.json) · [Indexed rows](../index.json)","",
        "Slots 0–3. Sizes 14, 18 and 24 px in each triplet. Measurements include rejected sets. "
        "Every pair is shown at its worst visible row on each grid. Blue transformed onto orange.",""]
    try:
        record = guards(group)
        save(folder/(name+"-guards.json"),record)
        intro.extend(first_losses(group,record,folder))
        sample = assess(group)
        np.savez_compressed(folder/"density.npz",scores=np.stack([z.pop("scores") for z in sample]))
        tested = perf_counter()
        maps = read(root/"transfer.json")["matrices"]
        panels = {}
        work = d.work([group])
        for stem,grid in (("full",None),("supplement",maps)):
            start = perf_counter()
            filename = stem+".npz"
            j.measure([group],t.PHASES,folder/filename,within=True,directions=True,
                      separate_start=True,extra_grid=grid)
            charts = {}
            intro.extend(["## "+stem,""])
            for pair in [None,*PAIRS]:
                base = "witnesses" if pair is None else f"pair-{pair[0]}-{pair[1]}"
                title = base if grid is None else "held-"+base
                charts[base] = d.witness_chart([group],folder,[name],filename=filename,phase_count=33,
                                    pair=pair,chart=title+".png",extra_grid=grid)[0]
                if title!="witnesses":
                    intro.extend([f"![{title}]({title}.png)",""])
            panels[stem] = dict(seconds=perf_counter()-start,witnesses=charts,
                scores=work["directed_transform_scores"]//1200*(len(grid) if grid else 1200))
        save(folder/"measurement.json",dict(panels=panels,work=work,density=sample,seconds=perf_counter()-begin,
                render_seconds=rendered-begin,guard_and_density_seconds=tested-rendered,
                peak_KiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss))
    finally:
        d.gallery({name:group},folder,intro)


if __name__=="__main__":
    check(__debug__ and len(sys.argv)==2,"audit mode")
    measure(Path(sys.argv[1]))
