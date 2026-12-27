"""Read-only downstream checks for a new junction on a simple open path.

Record primitive masks during the existing independent restart. Never fit,
render, extract or score another view. Compare the full returned masks to
the uninstrumented calculation in verify_joint_feasibility.rebuild.
"""
from contextlib import contextmanager
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys
from unittest.mock import patch

import numpy as np
from PIL import Image,ImageDraw

import description_models as dm
import skeleton_geometry as sk


def inspect(mask):
    """Count graph events with an independent edge construction."""
    p = set(map(tuple,np.argwhere(mask).tolist()))
    adjacent = {v:set() for v in p}
    squares = []
    for y,x in sorted(p):
        if {(y+1,x),(y,x+1),(y+1,x+1)}<=p:
            squares.append([y,x])
        for dy,dx in ((0,1),(1,0),(1,-1),(1,1)):
            other = y+dy,x+dx
            if other in p and not (dx and dy and ((y,x+dx) in p or (y+dy,x) in p)):
                adjacent[y,x].add(other)
                adjacent[other].add((y,x))
    degree = {v:len(q) for v,q in adjacent.items()}
    tips = sorted(v for v,d in degree.items() if d==1)
    junctions = sorted(v for v,d in degree.items() if d>=3)
    spurs = [v for v in tips if adjacent[v].intersection(junctions)]
    return dict(tips=tips,junctions=junctions,spurs=spurs,squares=squares,
                isolated=sum(d==0 for d in degree.values()))


def summarize(raw,mini,row):
    result = [inspect(m) for m in (raw,mini)]
    for z,e in zip(result,row["extraction"],strict=True):
        assert len(z["tips"])==e["terminal_pixels"] and z["isolated"]==e["isolated"]
        assert len(z["junctions"])==len(e["junction_pixels"])
    first,last = result
    simple = len(first["tips"])==2 and not first["junctions"] and not first["isolated"]
    return dict(raw=first,mini=last,new=bool(simple and last["junctions"]),
                first=row["first_loss"],retained=[e["loss"] is None for e in row["extraction"]])


class Observations(dict):
    def __init__(self):
        super().__init__()
        self.pruning = {}


@contextmanager
def capture():
    """Observe existing calls in the uncached verifier, preserving the return."""
    seen = Observations()
    emitted = []
    pruned = []
    original = sk._prune_subvisual_terminal_branches
    def prune(mask,limit):
        out = original(mask,limit)
        pruned.append((limit,mask,out))
        return out
    draw,observe = dm.rasterize,sk.equivariant_thinning
    def raster(chain,chosen,shape,**kw):
        mask = draw(chain,chosen,shape,**kw)
        step, = chosen
        emitted.append((step,mask))
        return mask
    def trace(*args,**kwargs):
        assert not emitted and kwargs.get("model_trace") is None
        kwargs["model_trace"] = info = {}
        pair = observe(*args,**kwargs)
        assert len(pruned)==1
        seen.pruning[id(pair[0])] = pruned.pop()
        steps = [s for c in info["chains"] for s in c["steps"]]
        assert len(steps)==len(emitted) and id(pair[0]) not in seen
        entries = []
        for meta,(step,mask) in zip(steps,emitted,strict=True):
            assert (meta["start"],meta["end"],meta["kind"])==(step.start,step.end,step.kind)
            entries.append((meta,step.coordinates,mask))
        seen[id(pair[0])] = (pair,info["fallback"],entries)
        emitted.clear()
        return pair
    with (patch.object(dm,"rasterize",raster),patch.object(sk,"equivariant_thinning",trace),
          patch.object(sk,"_prune_subvisual_terminal_branches",prune)):
        yield seen
    assert not emitted


def congruent(mask,other):
    return any(np.array_equal(other,np.rot90(view,k))
               for view in (mask,mask[:,::-1]) for k in range(4))


def describe(pair,summary,entries,fallback):
    primitives = []
    for meta,c,mask in entries:
        step = np.diff(c,axis=0)
        turning = np.flatnonzero(step.min(0)*step.max(0)<0)
        z = inspect(mask)
        primitives.append(dict(kind=meta["kind"],accepted=meta["accepted"],
            range=[meta["start"],meta["end"]],turns=turning.tolist(),
            monotone=bool(np.min(step@(c[-1]-c[0]))>0.),
            junctions=len(z["junctions"]),squares=len(z["squares"]),spurs=len(z["spurs"]),
            entire=congruent(mask,pair[1])))
    detail = dict(primitives=primitives,fallback=fallback)
    if summary["new"]:
        detail["controls"] = [p.tolist() for _,p,_ in entries]
        origin = "unresolved"
        if fallback is None and primitives and all(v["accepted"] for v in primitives):
            if len(primitives)==1 and primitives[0]["entire"]:
                origin = "single primitive"
            elif (len(primitives)>1 and not any(v["junctions"] for v in primitives)
                  and congruent(np.logical_or.reduce([m for _,_,m in entries]),pair[1])):
                origin = "assembly"
            elif any(v["junctions"] for v in primitives):
                origin = "includes branched piece"
        detail["origin"] = origin
    return detail


def record(group,archive,seen,folder):
    from verify_terminal_reserve import walk
    rows = []
    pruning = []
    used = set()
    for i,item in enumerate(group):
        axis = archive["axes"][i]["incidence"]
        simple = (axis["terminals"],axis["junctions"],axis["cycles"])==(2,0,0)
        for h,d in enumerate(item["phases"]):
            for j,pair in enumerate(d["stages"]):
                key = id(pair[0])
                exact,fallback,entries = seen[key]
                assert key not in used and exact[0] is pair[0] and exact[1] is pair[1]
                used.add(key)
                row = archive["traces"][i][h*3+j]
                z = summarize(*pair,row)
                limit,before,after = seen.pruning[key]
                assert congruent(before,pair[0]) and np.all(~after | before)
                if axis["junctions"] and axis["terminals"]:
                    lengths = walk(before)
                    slack = (min(lengths)/limit-1.)*36./row["size"] if lengths else None
                    pruning.append(dict(slot=i,phase=h,size=row["size"],limit=limit,lengths=lengths,
                        room=slack,removed=int((before & ~after).sum()),expected=axis["terminals"],
                        tips=[len(z["raw"]["tips"]),len(inspect(after)["tips"]),len(z["mini"]["tips"])],
                        fallback=fallback,first=row["first_loss"],retained=z["retained"]))
                if simple:
                    fit = describe(pair,z,entries,fallback)
                    rows.append(dict(slot=i,phase=h,size=row["size"],**z,**fit))
    assert len(used)==396 and used==set(seen)
    assert used==set(seen.pruning)
    payload = dict(checked=len(used),rows=rows,pruning=pruning)
    (folder/"turns.json").write_text(json.dumps(payload,allow_nan=False,default=lambda z:z.tolist(),separators=(",",":"))+"\n")


def overlay(raw,mini):
    rgb = np.full((*raw.shape,3),255,np.uint8)
    rgb[raw & mini] = (23,32,43)
    rgb[raw & ~mini] = (18,110,167)
    rgb[mini & ~raw] = (238,124,19)
    for p in inspect(mini)["junctions"]:
        rgb[p] = (202,0,81)
    return Image.fromarray(rgb).resize((256,256),Image.Resampling.NEAREST)


def panel(root,history):
    examples = []
    for base,name,arm,rows in history:
        with np.load(BytesIO(base),allow_pickle=False) as f:
            masks = {s:f[f"masks_{s}"].astype(bool) for s in (14,18,24)}
        # Up to three branch events, one other loss and a pass per slot.
        for k in sorted(set(r["slot"] for r in rows)):
            cases = [r for r in rows if r["slot"]==k]
            bad = [r for r in cases if r["new"]]
            good = [r for r in cases if all(r["retained"])]
            other = [r for r in cases if not r["new"] and not all(r["retained"])]
            for z in (*bad[:3],*other[:1],*good[:1]):
                h,s = z["phase"],z["size"]
                pair = masks[s][k,h]
                for m,key in zip(pair,("raw","mini"),strict=True):
                    assert json.loads(json.dumps(inspect(m)))==z[key]
                examples.append((f"{name} {arm}{k}  placement {h}  {s}px",overlay(*pair),z))
    if not examples:
        return
    page = Image.new("RGB",(4*267,48+307*((len(examples)+3)//4)),"white")
    draw = ImageDraw.Draw(page)
    draw.text((8,8),"Actual masks. Common pixels in black, raw only in blue, minimized only in orange. "
              "Junctions after fitting in red. Passing views are controls.",fill="black")
    for n,(label,image,z) in enumerate(examples):
        x,y = (n%4)*267+5,(n//4)*307+41
        draw.text((x,y),label,fill="black")
        page.paste(image,(x,y+16))
        t = z["mini"]
        draw.text((x,y+276),f'{len(t["tips"])} tips   {len(t["junctions"])} junction pixels   '
                  f'{len(t["squares"])} squares',fill="black")
    page.save(root/"turns.png")


DIGESTS = {
    "A/A-audit-pixels.npz": "add0c5bc640e3b8e62f571c73aae071fd9704e6ac192a2c666e74ab89502afbe",
    "A/A-guards.json": "77c9d2f331f3c69914044496ed1a6aae918fc78a62b7b23ead4da7a07fa1766b",
    "B/B-audit-pixels.npz": "45a9221c25aba008208b32f1b0db3e1754871f84416512af7cb5d6bf61d585f7",
    "B/B-guards.json": "b30d5e54e768aceeda46496391a645072545756e0364078958bed0b7f4be32fd",
    "index.json": "4b01c7e5e82c1ad0c5676075b5b07328c87a1f562db192b0fff1b908d0b292ae",
    "verification.json": "eeb8a3f20eccdd9950179bb2477efb44557953746fcedb6cf26b22a3e7e8e9b8"
}


def prior(root):
    old = root.parent/"response-audit-20261227-33"
    def verified(path):
        b = (old/path).read_bytes()
        assert sha256(b).hexdigest()==DIGESTS[path]
        return b
    idx = json.loads(verified("index.json"))
    assert idx["source"]=="0a7b81dacff308c64f113548e3726b9eca730cad" and idx["request"]=="581ba2c9567a3e35cdc69e9ce7442d456c25a1e9"
    assert str(idx["run"])=="52088481391" and json.loads(verified("verification.json"))["verified"]
    out = {}
    examples = []
    for arm in "AB":
        log = json.loads(verified(f"{arm}/{arm}-guards.json"))
        pixels = verified(f"{arm}/{arm}-audit-pixels.npz")
        slots = sorted({i for i,*_ in log["misses"]})
        assert len(slots)==1
        i, = slots
        rows = []
        with np.load(BytesIO(pixels),allow_pickle=False) as f:
            for j,size in enumerate((14,18,24)):
                masks = f[f"masks_{size}"][i].astype(bool)
                for h,pair in enumerate(masks):
                    row = log["traces"][i][h*3+j]
                    assert row["size"]==size
                    rows.append(dict(slot=i,phase=h,size=size,**summarize(*pair,row)))
        assert len(rows)==99 and sum(v["new"] for v in rows)==len(log["misses"])
        out[arm] = rows
        examples.append((pixels,"E8a",arm,json.loads(json.dumps(rows))))
    payload = dict(archive="0bf9069c95c47496cb44da54ee2047ebb0e74b0f",digests=DIGESTS,rows=out)
    (root/"prior-turns.json").write_text(json.dumps(payload,allow_nan=False,separators=(",",":"))+"\n")
    return examples


if __name__=="__main__":
    assert __debug__ and len(sys.argv)==2
    root = Path(sys.argv[1])
    assert json.loads((root/"verification.json").read_bytes())["verified"]
    examples = []
    for arm in "ABC":
        v = json.loads((root/arm/"turns.json").read_bytes())
        examples.append(((root/arm/(arm+"-audit-pixels.npz")).read_bytes(),"Current",arm,v["rows"]))
    panel(root,examples)
