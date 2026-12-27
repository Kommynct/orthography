"""One frozen crossing of hidden components. No access to a solver response."""
from hashlib import sha256
import os
from pathlib import Path
import resource
import subprocess
import sys
from time import perf_counter

import numpy as np

import block_recovery as block
from feasibility_observations import d, j, q, t
import opportunity_observations as obs
import opportunity_program as program
from placements import Placements
from recovery_task import ROOT, hidden_batch, read_block
from response_audit import PAIRS, check, read, save


def eligible_sites(g):
    """Local and support checks only. Whole-batch copies can be nuisance comparisons."""
    result = []
    for i,(ax,v,e) in enumerate(zip(g["axes"],g["nine"]["local"],g["export"],strict=True)):
        holes = int(ax["incidence"]["cycles"])
        result.append(bool(v["passed"] and not ax["uncertified"] and
                           tuple(e["topology"])==tuple(e["fine_topology"])==(1,holes) and
                           not g["topology"][i]["mismatches"] and np.all(g["kept"][i])))
    return result


def choose(table,available=None):
    check(table.dtype==np.float64 and table.shape==(6,6535) and np.isfinite(table).all(),"pair grid")
    pairs = [p for p in PAIRS if p[0]<2<=p[1]]
    scores = table[[PAIRS.index(p) for p in pairs]]
    if available is None:
        available = [True]*4
    check(len(available)==4 and all(type(z)==bool for z in available),"support coverage")
    use = [available[i] and available[j] for i,j in pairs]
    idx = min(range(4),key=lambda h:(not use[h],scores[h].max()))
    return dict(eligible_sites=available,selected=[pairs[idx][0],pairs[idx][1]-2],options=[
        dict(pair=list(pair),peak=float(x.max()),flags=int((x>.74).sum()),worst=int(x.argmax()),
             nine=float(x[t.CUTS["nine"][:6535]].max()),
             seventeen=float(x[t.CUTS["seventeen"][:6535]].max()))
        for x,pair in zip(scores,pairs,strict=True)])


def screen(out,cache):
    begin = perf_counter()
    spec = read_block(out)
    root = out/"batch"
    root.mkdir()
    entropy = os.urandom(136)
    save(root/"entropy.json",dict(bytes=entropy.hex()))
    print("Batch commitment",sha256((root/"entropy.json").read_bytes()).hexdigest(),flush=True)
    plans = hidden_batch(spec,entropy)
    slots = (0,0,1,1)
    assignments = ((0,0),(1,0),(0,0),(0,1))
    programs,switches = [],[]
    for blank,site,choice in zip(q.joint_empty(),slots,assignments,strict=True):
        plan = plans[choice]
        programs.append(program.draw(blank,plan["slots"][site]["after"]))
        switches.append(program.switches(plan,"11")[site])
    group,hits = cache.export(programs,"batch",root,slots)
    save(root/"index.json",dict(rows=t.IDS,phases=t.PHASES,transforms=d.GRID,layer=t.LAYER,
         members=["A0","A1","B0","B1"]))
    np.savez_compressed(root/"batch-audit-pixels.npz",**j.raster_arrays(group))
    j.r.phase_charts(group,root,"batch-audit",range(33))
    intro = ["# Withheld component crossing","",
        "Columns 0 and 1 vary the first edit. Columns 2 and 3 vary the second. "
        "These are four probes on a single source. Within-site pairs are nuisance comparisons. "
        "No repair claim. Placements 0–32. In each triplet sizes are 14, 18 and 24 px. "
        "Blue maps to orange. [Index](index.json) · [Selection](measurement.json) · "
        "[Replay](verification.json) · [Guards](batch-guards.json)",""]
    try:
        guards = obs.guards(group,switches)
        save(root/"batch-guards.json",guards)
        j.measure([group],t.PHASES,root/"full.npz",within=True,directions=True,separate_start=True)
        with np.load(root/"full.npz",allow_pickle=False) as f:
            decision = choose(f["values"],eligible_sites(guards))
        panels = {}
        for i,k in PAIRS:
            name = f"pair-{i}-{k}"
            panels[name] = d.witness_chart([group],root,["batch"],phase_count=33,
                              pair=(i,k),filename="full.npz",chart=name+".png")[0]
            intro.extend([f"![{name}]({name}.png)",""])
        d.witness_chart([group],root,["batch"],phase_count=33,filename="full.npz")
        save(root/"measurement.json",dict(**decision,panels=panels,work=d.work([group]),
             reused_placements=hits,peak_KiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
             seconds=perf_counter()-begin))
    finally:
        d.gallery({"batch":group},root,intro)
    save(out/"draw.json",plans[tuple(decision["selected"])])


def run(out):
    def process(module,*modes):
        subprocess.run([sys.executable,str(ROOT/(module+".py")),str(out),*modes],check=True)
    # Only the primary renderer survives across the two factorials. Every
    # verifier and the construction interface start from a fresh interpreter.
    cache = Placements()
    screen(out,cache)
    block.reference(out,cache)
    cache.retain([t.f.restore(z["state"]) for z in read(out/"reference/00.json")])
    process("verify_block","restart_reference")
    process("block_recovery","decide_reference")
    process("verify_block","verify_reference")
    process("block_recovery","isolate")
    block.measure(out,cache)


if __name__=="__main__":
    check(__debug__ and len(sys.argv)==2,"batch mode")
    run(Path(sys.argv[1]))
