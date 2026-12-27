"""Independent angular and stretch transfer on the same verified exports and all rows."""
import os
from pathlib import Path
import resource
import sys
from time import perf_counter

import numpy as np

from feasibility_observations import a, d, j, q, t
from response_audit import PAIRS, VIEWS, check, read, save


def grid(entropy):
    """Two extreme aspects, unit scale, and a held intermediate in each sector."""
    check(len(entropy)==96,"transfer entropy")
    values = np.frombuffer(entropy,dtype=">u2").reshape(24,2)
    result = []
    for k,(angle,scale) in enumerate(values):
        theta = k*15.+3.75+7.5*(float(angle)+.5)/65536.
        short = .67+.83*(float(scale)+.5)/65536.
        for x,y in ((.67,1.5),(1.,1.),(1.5,.67),(short,1.5) if k%2 else (1.5,short)):
            for flip in (False,True):
                result.append((x,y,flip,theta))
    return result


def public_images(folder,names):
    """Recover all clouds from the saved public programs and audited pixels."""
    groups = []
    for name in names:
        records = read(folder/(name+".json"))
        group = []
        with np.load(folder/(name+"-audit-pixels.npz"),allow_pickle=False) as saved:
            masks = [saved["masks_"+str(k)] for k in (14,18,24)]
        for i,item in enumerate(records):
            state = t.f.restore(item["state"])
            check(item["identity"]==i and item["path"]==q.v.path(state.region(q.v.FINE_TOL)),"path")
            phases = []
            for p in range(33):
                views = [z[i,p] for z in masks]
                pts = {key:np.argwhere(views[k//2][k%2])[:,::-1].astype(float)
                       for k,key in enumerate(VIEWS[1:])}
                if not p:
                    pts["axis"] = a.axis_points(state.graph)
                phases.append(dict(points=pts,stages=views))
            group.append(dict(s=state,phases=phases))
        groups.append(group)
    return groups


def measure(out):
    first = read(out/"verification.json")
    check(first["verified"],"missing initial audit")
    labels = ("reference","trials") if first["decision"]["submitted"] else ("reference",)
    entropy = os.urandom(96)
    maps = grid(entropy)
    save(out/"transfer.json",dict(entropy=entropy.hex(),matrices=maps))
    for label in labels:
        source = out/label
        names = read(source/"index.json")["arms"]
        folder = source/"transfer"
        folder.mkdir()
        begin = perf_counter()
        groups = public_images(source,names)
        j.measure(groups,t.PHASES,folder/"supplement.npz",within=True,directions=True,
                  separate_start=True,extra_grid=maps)
        work = d.work(groups)
        work["directed_transform_scores"] = work["directed_transform_scores"]//1200*len(maps)
        def overlay(chart,**kw):
            return d.witness_chart(groups,folder,names,filename="supplement.npz",phase_count=33,
                                   chart=chart+".png",extra_grid=maps,**kw)
        images = dict(witnesses=overlay("witnesses"))
        for i,k in PAIRS:
            title = "pair-"+str(i)+"-"+str(k)
            images[title] = overlay(title,pair=(i,k))
        save(folder/"measurement.json",dict(work=work,panels=images,seconds=perf_counter()-begin,
             peak_KiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss))
        (folder/"GALLERY.md").write_text("# Held transforms\n\n"
            "Rows 00, 10, 01, 11. Blue maps to orange. Indices use the [held grid](../../transfer.json). "
            "[Same exported groups](../GALLERY.md) · [Decisions](verification.json)\n\n"+
            "\n\n".join(f"![{key}]({key}.png)" for key in images)+"\n")
        with (source/"GALLERY.md").open("a") as log:
            log.write("\n[Held-transform sensitivity](transfer/GALLERY.md)\n")


def combined(source):
    """Reapply the original rule, protecting all six panel by family combinations."""
    folder = source/"transfer"
    names = read(source/"index.json")["arms"]
    check(names==["00","10","01","11"],"factorial order")
    def read_panel(root,file):
        with np.load(root/file,allow_pickle=False) as data:
            return data["values"].reshape(6,4,6535).transpose(1,0,2).reshape(4,-1)
    x = np.hstack((read_panel(source,"full.npz"),read_panel(folder,"supplement.npz")))
    check(x.shape==(4,78420),"combined rows")
    masks = {"axis":t.LAYER==0,"original":(t.LAYER>0)&(t.LAYER<3),"additional":t.LAYER>2}
    parts = {label+"_"+name:np.hstack([bits if h==k else np.zeros_like(bits) for h in range(2)])
             for k,label in enumerate(("frozen","held")) for name,bits in masks.items()}
    return x,parts


def transact(source):
    folder = source/"transfer"
    control = read(source/"control.json")
    names = read(source/"index.json")["arms"]
    x,parts = combined(source)
    def verified(root):
        with np.load(root/"verified.npz",allow_pickle=False) as f:
            return f["dense"].reshape(6,4,6535).transpose(1,0,2).reshape(4,-1)
    y = np.hstack([verified(source),verified(folder)])
    check(j.jr.parity(x.ravel(),y.ravel())<=1e-12,"both grids")
    payload = {k:t.wire(read(source/(k+".json"))) for k in names}
    moves = {}
    for key,old in control["moves"].items():
        u,v = key.split("-")
        left,right = [control["arms"][k] for k in (u,v)]
        i,h = names.index(u),names.index(v)
        changed = {i0 for i0 in range(2) if u[i0]!=v[i0]}
        fixed = np.tile(np.array([not changed.intersection((l,r)) for l,r,*_ in t.IDS]),2)
        active = x[i,~fixed]>.74
        error = max(j.jr.parity(z[i,fixed],z[h,fixed]) for z in (x,y))
        row = j.jr.restoration(x[i],x[h],y[i],y[h],parts,
               base_ok=left["valid"] and left["retained"] and old["edits_verified"] and
                       bool(active.any() and not active.all()),
               trial_ok=right["valid"],retained=right["retained"])
        # Both decisions are required. A stronger combined reduction cannot
        # promote a rejected ordinary transaction.
        row["progress"] = row["progress"] and old["progress"]
        row["replace"] = row["replace"] and old["replace"]
        row.update(fixed_error=error,at_risk=int((~active).sum()),incident_failures=int(active.sum()))
        row["checkpoint"] = t.transaction(folder/(key+"-state.json"),payload[u],payload[v],row["replace"])
        moves[key] = row
    save(folder/"moves.json",moves)


if __name__=="__main__":
    check(__debug__ and len(sys.argv)==2,"transfer mode")
    measure(Path(sys.argv[1]))
