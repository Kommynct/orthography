"""Separate placement and alignment effects after the decision is sealed."""
from itertools import combinations

import numpy as np


def separate(primary,restart,archive):
    pairs = list(combinations(range(4),2))
    kept = np.asarray(archive["kept"],bool).reshape(4,33,6)
    frozen = restart["at_nominal_transforms"]
    selected = restart["selected"]
    peak = restart["maxima"]
    assert frozen.shape==selected.shape==peak.shape==(6,6535,2)
    assert np.isfinite(frozen).all() and np.all(frozen<=peak)
    assert np.array_equal(frozen[:,0],selected[:,0])
    def visible(x):
        return x[:,1:].reshape(6,6,33,33,*x.shape[2:])
    stay = visible(frozen)
    chosen = visible(selected)
    indices = visible(primary["choices"])
    same = indices==indices[:,:,:1,:1]
    assert np.array_equal(stay[same],chosen[same])
    scores = visible(primary["values"])
    held = stay.max(-1)
    assert np.array_equal(scores>.74,visible(peak).max(-1)>.74)
    bad = scores>.74
    ok = np.stack([kept[i].T[:,:,None]&kept[j].T[:,None,:] for i,j in pairs])
    assert ok.shape==bad.shape
    changed = (held<=.74)&bad
    # At the same placements compare the sibling extraction from the same size.
    sibling = bad[:,[1,0,3,2,5,4]]
    exposed = bad & ~bad[:,:,:1,:1]
    def count(mask):
        return mask.sum(axis=(2,3))
    witness = []
    for k,(i,j) in enumerate(pairs):
        c,u,v = np.unravel_index(scores[k].argmax(),scores[k].shape)
        z = scores[k,c]
        witness.append(dict(pair=[i,j],channel=int(c),offsets=[u,v],
             corners=[z[0,0],z[u,0],z[0,v],z[u,v]],fixed=held[k,c,u,v],
             nominal_transforms=indices[k,c,0,0],actual_transforms=indices[k,c,u,v],
             sibling=scores[k,c^1,u,v],supported=ok[k,c,u,v]))
    return dict(failures=count(bad),intact=count(bad&ok),requires_change=count(changed),
                displaced_from_pass=count(exposed),sibling_clear=count(bad&~sibling),
                neither_alone=count(exposed&~bad[:,:,:,:1]&~bad[:,:,:1,:]),witnesses=witness)


def first_losses(group,guards,folder):
    """Show enlarged exact pixels for the earliest failed view per slot."""
    from PIL import Image,ImageDraw
    first = {}
    for i,h,j,c in guards["misses"]:
        first.setdefault(int(i),(int(h),int(j)))
    if not first:
        return ["No failed support views.",""]
    page = Image.new("RGB",(740,238*len(first)),"white")
    draw = ImageDraw.Draw(page)
    for band,(i,(h,j)) in enumerate(first.items()):
        y = 238*band
        trace = guards["traces"][i][h*3+j]
        raw,mini = group[i]["phases"][h]["stages"][j]
        draw.text((8,y+4),f'Slot {i}    placement {h}    {trace["size"]} px    first loss {trace["first_loss"]}',fill="black")
        for n,(mask,label) in enumerate(((raw,"raw"),(mini,"minimized"),(raw|mini,"union"))):
            tile = np.full((64,64,3),255,np.uint8)
            tile[mask] = (8,22,38)
            if n==2:
                tile[raw&~mini] = (9,106,188)
                tile[mini&~raw] = (205,72,13)
                label = "Raw only in blue, minimized only in orange"
            else:
                e = trace["extraction"][n]
                label += f'    tips {e["terminal_pixels"]}    junction pixels {len(e["junction_pixels"])}'
            pos = (8+236*n,y+23)
            page.paste(Image.fromarray(tile).resize((192,192),Image.Resampling.NEAREST),pos)
            draw.text((pos[0],y+217),label,fill="black")
    page.save(folder/"first-loss.png")
    return ["First failed view per affected slot, enlarged from the exact masks. "
            "Earlier failures in the optical pipeline are listed in the guard record.","",
            "![Raw and minimized pixel differences](first-loss.png)",""]
