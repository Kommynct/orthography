"""Explain fixed score tables and inspect the five D5 support losses."""
from unittest.mock import patch

import numpy as np
from PIL import Image, ImageDraw

import description_models as dm
import structural_survival as sv
from response_audit import check, read, save
from subdivision_audit import GRID, IDENTITY, draw_witness, fields

CASES = (("00",0,11,14),("00",0,19,18),("00",0,31,18),("11",1,8,14),("11",1,21,14))


def monotone(pieces):
    # A strictly monotone projection of a continuous chain excludes self-intersections.
    if not pieces or any(not np.array_equal(x[-1],y[0]) for x,y in zip(pieces,pieces[1:])):
        return False
    return any(all(len(p) in (2,3) and p[0,k]!=p[-1,k] and
                   np.all(sign*np.diff(p[:,k])>=0) for p in pieces)
               for k in (0,1) for sign in (-1,1))


def trace(ink,size,raw,mini):
    cfg = dict(sv.CFG,skeleton_observer_sizes_px=[size],
               simplification_blurs=[sv.CFG["simplification_blurs"][sv.SIZES.index(size)]])
    replay = sv.d.v.engine.observer_skeleton_stages
    info = []
    with patch.object(dm,"rasterize",wraps=dm.rasterize) as calls:
        (r,m), = replay(ink,cfg,model_traces=info)
    (r0,m0), = replay(ink,dict(cfg,skeleton_spur_tolerance_native_px=0.))
    check(np.array_equal(raw,r) and np.array_equal(mini,m) and np.array_equal(raw,r0),
          "support replay")
    check(sv.incidence(raw)==(1,0,0,2,0) and np.array_equal(m0,mini),"unexpected pruning")
    meta, = info
    chain, = meta["chains"]
    check(meta["fallback"] is None and not np.array_equal(raw,mini),"no changed fit")
    pieces = []
    for step,call in zip(chain["steps"],calls.call_args_list,strict=True):
        source,(primitive,),shape = call.args
        check(shape==raw.shape and (step["start"],step["end"],step["kind"])==
              (primitive.start,primitive.end,primitive.kind),"trace order")
        if step["accepted"]:
            pieces.append(primitive.coordinates)
        else:
            xy = np.asarray(source[primitive.start:primitive.end+1],float)
            pieces.extend(xy[k:k+2] for k in range(len(xy)-1))
    return dict(model=meta,pieces=pieces,projection_proved=monotone(pieces),
                raw=sv.incidence(raw),minimized=sv.incidence(mini),pruning_changed=False)


def losses(out,prior):
    panel = Image.new("RGB",(820,48+144*len(CASES)),"white")
    draw = ImageDraw.Draw(panel)
    for x,label in zip((12,355,509,662),("D5 lost support","Raw","Minimized","Difference")):
        draw.text((x,12),label,font_size=17,fill="#183451")
    rows = []
    for h,(arm,i,p,size) in enumerate(CASES):
        with np.load(prior/f"{arm}-audit-pixels.npz",allow_pickle=False) as data:
            ink = data["ink"][i,p]
            raw,mini = data[f"masks_{size}"][i,p].astype(bool)
        row = trace(ink,size,raw,mini)
        loss = read(prior/f"{arm}-guards.json")["traces"][i][3*p+sv.SIZES.index(size)]["losses"]
        check(loss and all(z[0]=="minimized" for z in loss),"unexpected support cause")
        rows.append(dict(case=[arm,i,p,size],losses=loss,**row))
        top = 46+144*h
        draw.multiline_text((12,top+18),f"Group {arm}, slot {i}, offset {p}, {size} px\n"
            f"Lost {', '.join(z[1] for z in loss)}\n"
            f"Tips {row['raw'][3]} to {row['minimized'][3]}\n"
            f"Junction pixels {row['raw'][4]} to {row['minimized'][4]}",
            font_size=16,fill="#183451",spacing=6)
        diff = np.full((64,64,3),255,np.uint8)
        diff[raw&mini] = [25,32,43]
        diff[raw&~mini] = [0,91,184]
        diff[mini&~raw] = [221,85,0]
        for x,img in zip((355,509,662),(np.uint8(~raw)*255,np.uint8(~mini)*255,diff)):
            panel.paste(Image.fromarray(img).resize((128,128),Image.Resampling.NEAREST),(x,top))
    panel.save(out/"support.png")
    save(out/"support.json",rows)
    return dict(cases=len(rows),simple_fitted_chains=sum(r["projection_proved"] for r in rows))


def counts(base,left,right,end):
    code = 8*base.astype(int)+4*left+2*right+end
    return np.bincount(code.ravel(),minlength=16)


def witness(out,pair,anchor,lookup,values,winners,points):
    i,j,s,k,_,p,q = anchor
    tests = [("Both axes",(i,j,0,0,0,0,0),2),
             ("Left observation only",(i,j,s,k,0,p,0),2),
             ("Right observation only",(i,j,s,0,k,0,q),2),
             ("Right projected onto line",(i,j,s,k,k+2,p,q),2),
             ("Uniform scales",anchor,0),("Without extreme ratios",anchor,1),
             ("All transforms",anchor,2)]
    canvas = Image.new("RGB",(820,68+110*len(tests)),"white")
    draw = ImageDraw.Draw(canvas)
    title = f"Slots {i} and {j}, {s} px {('raw','minimized')[k-1]}, offsets {p} and {q}"
    draw.text((12,7),title,font_size=18,fill="#183451")
    draw.text((359,32),"Source         Target        Overlap",font_size=19,fill="#183451")
    selected = []
    for h,(label,key,level) in enumerate(tests):
        r = lookup[key]
        rev = int(values[r,1,level]>values[r,0,level])
        tr = int(winners[r,rev,level])
        score = float(values[r,rev,level])
        _,_,_,u,v,l,m = key
        ids = [(i,s if u else 0,u,l),(j,s if v else 0,v,m)]
        src,tgt = ids[1-rev],ids[rev]
        source = fields(points[src],GRID[[tr]])[0]
        target = fields(points[tgt],IDENTITY)[0]
        check(abs(source@target-score)<=1e-12,"overlay value")
        top = 60+110*h
        draw.multiline_text((12,top+13),f"{label}\n{src[0]} to {tgt[0]}, transform {tr}\n{score:.8f}",
                            font_size=16,spacing=6,fill="#183451")
        draw_witness(canvas,top,source,target)
        selected.append(dict(row=r,level=level,direction=rev,transform=tr,score=score))
    canvas.save(out/f"pair-{pair}.png")
    return selected


def explain(keys,values,winners,points,out,prior):
    lookup = {key:r for r,key in enumerate(keys)}
    peaks = values.max(1)
    kept = np.asarray(read(prior/"11-guards.json")["kept"])
    groups,overlays = {},{}
    for i,j in ((0,1),(0,2),(1,2)):
        pair = f"{i}-{j}"
        axis = peaks[lookup[i,j,0,0,0,0,0]]
        stats = dict(axis=axis,views=[])
        candidates = []
        for h,size in enumerate(sv.SIZES):
            def rows(u,v):
                return np.array([[lookup[i,j,size,u,v,p if u else 0,q if v else 0]
                                  for q in range(33)] for p in range(33)])
            for k in (1,2):
                ix = rows(k,k)
                candidates.extend(ix.ravel())
                z = peaks[ix]
                failed = z>.74
                full = failed[:,:,2]
                good = kept[i,:,h,k-1,None] & kept[j,None,:,h,k-1]
                levels = np.stack((failed[:,:,0],failed[:,:,1]&~failed[:,:,0],
                                   full&~failed[:,:,1]),axis=2)
                item = dict(size=size,role=k,failed=failed.sum((0,1)),peak=z.max((0,1)),
                            necessity=levels.sum((0,1)),both_supported=(levels&good[:,:,None]).sum((0,1)),
                            direction_flags=(values[ix,:,-1]>.74).sum((0,1)),
                            left_offsets=full.sum(1),right_offsets=full.sum(0))
                if j==2:
                    def flags(u,v):
                        return peaks[rows(u,v),2]>.74
                    item["operand_patterns"] = counts(np.full_like(full,axis[2]>.74),
                                                      flags(k,0),flags(0,k),full)
                    projected = flags(k,k+2)
                    item["line_projection"] = dict(failed=int(projected.sum()),
                        cleared=int((full&~projected).sum()),introduced=int((~full&projected).sum()))
                    if k==2:
                        item["minimization_patterns"] = counts(flags(1,1),flags(2,1),flags(1,2),full)
                stats["views"].append(item)
        groups[pair] = stats
        if j==2:
            r = max(candidates,key=lambda r:peaks[r,2])
            overlays[pair] = witness(out,pair,keys[r],lookup,values,winners,points)
    save(out/"matches.json",overlays)
    gallery(out,prior.name)
    return groups


def gallery(out,name):
    root = f"../{name}"
    md = ["# D6. Why do these comparisons fail?","",
          "[Protocol](../../../COLLISION_ATTRIBUTION.md) · [Row definitions](index.json) · "
          "[Overlay witnesses](matches.json) · [Support traces](support.json)","",
          "These panels use the archived D5 exports. Rows 00, 10, 01 and 11 show the start, "
          "added branch, deeper arc and both edits. All four groups were rejected. "
          "Slots 0–3 show the corner or junction, arc, straight segment and oval. "
          "Raw and minimized triplets are 14, 18 and 24 px.",""]
    for text,stem in (("Filled regions","controls"),("Generating axes","generated-axes"),
                      ("Raw masks","raw-controls"),("Minimized masks","minimized-controls")):
        md.extend([f"![{text}]({root}/{stem}.png)",""])
    md.extend([f"[All 33 offsets and six pair panels for every group]({root}/GALLERY.md)","",
        "## Same placements, different inputs","",
        "Each panel holds the highest visible match in D5 group 11 at the same two offsets. "
        "Left and right refer to slot order in the heading. A missing observation is replaced by "
        "its generating axis. Projection retains every horizontal coordinate and sample multiplicity "
        "of the straight slot and removes its vertical variation. Blue source is transformed onto "
        "orange target. Each row searches both directions. The last row uses the binding observer.","",
        "![Deep arc and segment](pair-1-2.png)","","![Junction and segment](pair-0-2.png)","",
        "## Every distinct support loss","",
        "Black pixels are shared. Blue pixels disappear and orange pixels appear during minimization. "
        "These are the actual 64 px observation masks enlarged with nearest-neighbor sampling.","",
        "![All five support losses](support.png)",""])
    (out/"GALLERY.md").write_text("\n".join(md))
