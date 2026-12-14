"""Phase205 development-only continuous medial/boundary construction probes."""
from dataclasses import dataclass
import hashlib
import json
import math
import os
from pathlib import Path
import sys

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi
from scipy.optimize import minimize
from scipy.spatial import cKDTree
import engine
import native_diagnostic as native
import visible_skeleton as old_visible
import skeleton_first as old_skeleton

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
CFG = json.loads((HERE / "config.json").read_text())
SEED = 2026121406
LIMIT = .74
EM = 24.
N = 48

@dataclass(frozen=True)
class Shape:
    # Cubic centerline and independent cubic radius; signed continuous field edits.
    sweeps: tuple = ()
    edits: tuple = ()

    def sweep(self, points, radii):
        p, r = np.asarray(points, float), np.asarray(radii, float)
        if p.shape != (4, 2) or r.shape != (4,) or not np.isfinite(p).all() or not np.isfinite(r).all() or min(r) <= 0:
            raise ValueError("invalid cubic sweep")
        return Shape(self.sweeps + ((p.tolist(), r.tolist()),), self.edits)

    def edit(self, center, sigma, amplitude):
        x, y = map(float, center)
        if not np.isfinite([x, y, sigma, amplitude]).all() or sigma <= 0:
            raise ValueError("invalid signed field edit")
        return Shape(self.sweeps, self.edits + ((x, y, float(sigma), float(amplitude)),))

def bezier(samples):
    t = np.linspace(0, 1, samples)
    return np.stack(((1-t)**3, 3*t*(1-t)**2, 3*t*t*(1-t), t**3), axis=1)

def grid(n):
    axis = (np.arange(n) + .5) * EM/n - EM/2
    return np.meshgrid(axis, axis)

def field(shape, n=N, samples=49):
    x, y = grid(n)
    f = np.full((n, n), -EM)
    b = bezier(samples)
    for p, r in shape.sweeps:
        for (cx, cy), radius in zip(b@np.asarray(p), b@np.asarray(r)):
            f = np.maximum(f, radius-np.hypot(x-cx, y-cy))
    for cx, cy, sigma, amplitude in shape.edits:
        f += amplitude*np.exp(-((x-cx)**2+(y-cy)**2)/(2*sigma*sigma))
    return f

def mask(shape, n=N, samples=49):
    # Continuous field, finite pixel sampling; verify against finer quadrature.
    return np.clip(.5+field(shape,n,samples)*n/EM,0,1)

def line(a, b):
    a,b=np.asarray(a,float),np.asarray(b,float)
    return [a, (2*a+b)/3, (a+2*b)/3, b]

def topology(a):
    z = a >= .5
    return int(ndi.label(z, np.ones((3,3)))[1]), int(ndi.label(ndi.binary_fill_holes(z)&~z)[1])

def quality(a):
    x,y=grid(len(a))
    mass=float(a.sum())
    if not mass:
        return {"components":0,"holes":0,"area":0.,"center":None,"span":0.}
    yy,xx=np.where(a>=.5)
    c,h=topology(a)
    return {"components":c,"holes":h,"area":mass*(EM/len(a))**2,
            "center":float(np.hypot((a*x).sum()/mass,(a*y).sum()/mass)),
            "span":float(max(np.ptp(xx),np.ptp(yy))*EM/len(a)) if len(xx) else 0.}

def feasible(a, advance, control=False):
    x,y=grid(len(a)); q=quality(a)
    if q["components"] == 0 or q["area"] < 9 or q["span"] < 6:
        return False
    if np.any(a[(np.abs(x)>advance/2-.65)|(np.abs(y)>10.5)]>.35):
        return False
    # For matched intervention probes only: do not solve a connected-control
    # conflict by breaking the body, deleting it, or displacing the entire form.
    return not control or (q["components"] == 1 and q["center"] < 2.4 and q["area"] < 75)

def canonical(a):
    # Remove translation and isotropic size as useful search cues, not aspect.
    z = np.argwhere(a>.35)
    if len(z)<2:
        raise ValueError("degenerate mask")
    center=np.average(np.argwhere(a>0),axis=0,weights=a[a>0])
    span=max(np.ptp(z,axis=0))+1
    scale=span/(.70*len(a))
    return ndi.affine_transform(a,np.eye(2)*scale,offset=center-scale*(len(a)-1)/2,order=1)

def channels(a):
    a=canonical(a)
    return [ndi.gaussian_filter(a,s) for s in (1.2,2.4,4.0)]

def contrasts(a,b):
    # Separate full-field contrast and worst local attenuation; no human scale.
    full=[]; retained=[]
    x,y=grid(len(a))
    windows=[np.exp(-((x-cx)**2+(y-cy)**2)/32) for cx,cy in
             ((-5,0),(5,0),(0,-5),(0,5),(-3,-3),(3,3))]
    for p,q in zip(channels(a),channels(b)):
        diff=(p-q)**2; denom=max(float((p*p+q*q).sum()),1e-9)
        full.append(float(diff.sum()/denom))
        retained.append(min(float((diff*(1-w)**2).sum()/denom) for w in windows))
    return full, retained

def pair_rows(masks):
    rows=[]
    for i in range(len(masks)):
        for j in range(i+1,len(masks)):
            clean, retained=contrasts(masks[i],masks[j])
            rows.append({"pair":[i,j],"coarse":clean,"attenuated":retained})
    return rows

def rank(rows):
    # Development trust-region priority: weakest surviving coarse contrast;
    # full rows kept, never an admission score.
    return tuple(sorted(min(r["attenuated"]) for r in rows))

def control_set():
    # Diagnostic controls, not identities, seeds or an admissible topology catalog.
    p=Shape().sweep([[-4,-6],[-7,0],[5,1],[4,6]],[1.,1.6,.85,1.25])
    q=Shape().sweep(line([-5,-5],[5,5]),[1.,1.,1.,1.])
    r=Shape().sweep(line([-5,5],[0,-5]),[1.2]*4).sweep(line([0,-5],[5,5]),[1.2]*4)
    # Intentional duplicate conflict in each three-control trial.
    return (p,p,q),(r,r,p)

def reachability():
    # Explicit controls only; same general operators for all cases.
    s=Shape()
    ring=s
    k=.5522847498*5
    for p in [[[5,0],[5,k],[k,5],[0,5]],[[0,5],[-k,5],[-5,k],[-5,0]],
              [[-5,0],[-5,-k],[-k,-5],[0,-5]],[[0,-5],[k,-5],[5,-k],[5,0]]]:
        ring=ring.sweep(p,[1.1]*4)
    line_shape=s.sweep(line([-5,-5],[5,5]),[.8,1.3,2.,.7])
    branch=line_shape.sweep(line([0,0],[-5,5]),[1.2]*4)
    split=line_shape.sweep(line([5,-6],[5,-5]),[.8]*4)
    filled=ring.edit([0,0],3.6,5.)
    cut=filled.edit([0,0],1.6,-7.)
    return {"empty":s,"variable_radius":line_shape,"junction":branch,"closed":ring,
            "disconnected":split,"filled":filled,"signed_cut":cut}

def boundary_centers(a, b, rng, directed):
    # Use exact current contour samples, then continuous subpixel offsets.
    # Conflict residual identifies common, poorly distinguished structural regions.
    z=(a>=.5)
    boundary=z & ~ndi.binary_erosion(z)
    yx=np.argwhere(boundary)
    if not len(yx):
        raise ValueError("missing boundary")
    if directed:
        difference=ndi.gaussian_filter((a-b)**2,3)
        weights=(1+12*difference[yx[:,0],yx[:,1]])**-1
        # Distinct spatial regions; candidate sites are not a fixed glyph lattice.
        chosen=[]
        for _ in range(4):
            idx=int(np.argmax(weights))
            site=yx[idx].astype(float)
            chosen.append(site)
            weights*=1-np.exp(-np.sum((yx-site)**2,axis=1)/36)
    else:
        chosen=yx[rng.choice(len(yx),4,replace=len(yx)<4)].astype(float)
    return [(np.asarray(v)[::-1]+.5)*EM/len(a)-EM/2+rng.uniform(-.18,.18,2) for v in chosen]

def proposal(shapes,masks,pair,rng,directed,step):
    i,j=pair
    out=[]
    for center in boundary_centers(masks[i],masks[j],rng,directed):
        sigma=3.1 if step<5 else 2.0
        # Both identities can change together. Opposing broad additions/removals
        # are evaluated exactly against every rival. Finite trust region.
        if directed:
            signs=(1,-1)
        else:
            signs=tuple(rng.choice([-1,1],2))
        for sign in signs:
            amp=(1.7 if step<5 else 1.0)*sign
            new=list(shapes)
            new[i]=shapes[i].edit(center,sigma,amp)
            new[j]=shapes[j].edit(center,sigma,-amp if directed else amp*rng.choice([-1,1]))
            out.append(tuple(new))
    return out

def intervention(initial,advance,directed,seed):
    rng=np.random.default_rng(seed)
    shapes=initial
    masks=[mask(s) for s in shapes]
    rows=pair_rows(masks)
    trace=[{"step":0,"rows":rows,"quality":[quality(a) for a in masks]}]
    evaluations=0
    for step in range(10):
        pair=min(rows,key=lambda r:min(r["attenuated"]))["pair"]
        best=(rank(rows),shapes,masks,rows)
        for candidate in proposal(shapes,masks,pair,rng,directed,step):
            a=[mask(s) for s in candidate]
            evaluations+=1
            if not all(feasible(x,advance,True) for x in a):
                continue
            rr=pair_rows(a)
            # Whole-set lexicographic comparison; weak pair improvement cannot
            # conceal a new even worse pair. No stochastic accept or retry.
            key=rank(rr)
            if key>best[0]:
                best=(key,candidate,a,rr)
        _,shapes,masks,rows=best
        trace.append({"step":step+1,"rows":rows,"quality":[quality(a) for a in masks]})
    return shapes,{"evaluations":evaluations,"trace":trace}

def normalize(points):
    p=np.asarray(points,float)
    p=p-p.mean(0)
    r=np.sqrt(np.mean(np.sum(p*p,axis=1)))
    if r<=1e-10:
        raise ValueError("degenerate points")
    return p/r

def apply_transform(p,angle,ratio,flip):
    c,s=math.cos(angle),math.sin(angle)
    mat=np.array([[c,-s],[s,c]])@np.diag([(-1 if flip else 1)*math.exp(ratio),1.])
    return normalize(p@mat.T)

def directed_registration(a,b):
    a,b=normalize(a),normalize(b)
    tree=cKDTree(a)
    def errors(par,flip,full=False):
        z=apply_transform(b,*par,flip)
        dist=np.r_[tree.query(z)[0],cKDTree(z).query(a)[0]]
        if full:
            return {"rms":float(np.sqrt(np.mean(dist**2))),"q95":float(np.quantile(dist,.95)),
                    "max":float(dist.max()),"angle_rad":float(par[0]),"axis_ratio":float(math.exp(par[1])),"reflection":bool(flip)}
        return float(np.mean(dist**2))
    # Same fine grid used by every control; continuous refinement, both directions.
    # This is a bounded witness search, not proof of exhaustive global equivalence.
    records=[]
    extent=math.log(1.5/.67)
    for flip in (False,True):
        seeds=[(errors((a,r),flip),(a,r)) for a in np.arange(24)*math.pi/12 for r in np.linspace(-extent,extent,9)]
        for _,p in sorted(seeds)[:3]:
            opt=minimize(lambda t:errors(t,flip),p,method="Powell",bounds=[(-2*math.pi,4*math.pi),(-extent,extent)],
                         options={"maxiter":25,"xtol":1e-6,"ftol":1e-9})
            records.extend((errors(p,flip,True),errors(opt.x,flip,True)))
    return min(records,key=lambda r:r["rms"])

def registration(a,b):
    return {"a_to_b":directed_registration(b,a),"b_to_a":directed_registration(a,b)}

def old_similarity(a,b):
    # Retain Phase204 comparator and .74 flag, not a transferred threshold.
    identity=[(1.,1.,False,0)]
    av=old_visible.point_vectors(a,identity)[0]
    bv=old_visible.point_vectors(b,identity)[0]
    grid=old_visible.FINE
    return float(max((old_visible.point_vectors(a,grid)@bv).max(),(old_visible.point_vectors(b,grid)@av).max()))

def compare_masks(a,b):
    try:
        aa,bb=engine.observer_skeleton_stages(a,CFG),engine.observer_skeleton_stages(b,CFG)
    except (engine.InvalidGeometry, ValueError) as exc:
        return {"unavailable":str(exc)}
    rows={}
    for n,one,two in zip(CFG["skeleton_observer_sizes_px"],aa,bb):
        rows[str(n)]={}
        for mode,x,y in zip(("raw","minimized"),one,two):
            p,q=np.argwhere(x)[:,::-1],np.argwhere(y)[:,::-1]
            if min(len(p),len(q))<2:
                rows[str(n)][mode]={"unavailable":"degenerate extracted skeleton"}
                continue
            old=old_similarity(p,q)
            rows[str(n)][mode]={"legacy_fine_cosine":old,"legacy_flag":old>LIMIT,"registration":registration(p,q)}
    return rows

def chart(groups,out):
    # Actual exact sampled field geometry, not a new alphabet or generated illustration.
    img=Image.new("RGB",(760,120*len(groups)+40),"white")
    draw=ImageDraw.Draw(img)
    draw.text((12,10),"Phase205 constructive controls — not an alphabet",fill="black")
    for row,(name,shapes) in enumerate(groups):
        y=36+row*120
        draw.text((10,y),name,fill="black")
        for i,shape in enumerate(shapes):
            a=mask(shape,112,97)
            ink=Image.fromarray(np.uint8(np.rint((1-a)*255)))
            img.paste(ink,(220+i*125,y))
    img.save(out/"controls.png")

def main(out):
    out=Path(out)
    out.mkdir(parents=True,exist_ok=True)
    groups=[]
    results={"status":"CONSTRUCTOR_CONTROLS_UNQUALIFIED","source_commit":os.environ.get("GITHUB_SHA"),
             "seed":SEED,"full_alphabet_generated":False,"formal_synthesis_authorized":False,
             "protected_outcomes_read":False,"historical_seed_used":False,"legacy_threshold":LIMIT}
    shapes=reachability()
    results["reachability"]={}
    for name,s in shapes.items():
        a,b=mask(s,112,49),mask(s,112,97)
        results["reachability"][name]={"geometry":quality(b),"quadrature_mean_abs_error":float(np.mean(abs(a-b))),
             "quadrature_topology_stable":topology(a)==topology(b)}
        if name!="empty":
            groups.append((name,[s]))
    results["interventions"]={}
    for k,initial in enumerate(control_set()):
        groups.append((f"control {k}: initial",initial))
        for advance in (18,22):
            for directed in (False,True):
                label=f"{k}/{advance}/{'directed' if directed else 'random'}"
                s,r=intervention(initial,advance,directed,SEED+k)
                r["final_shapes"]=[{"sweeps":g.sweeps,"edits":g.edits} for g in s]
                exact=[mask(g,112,97) for g in s]
                r["final_visible_comparison"]={f"{i}/{j}":compare_masks(exact[i],exact[j])
                    for i in range(len(s)) for j in range(i+1,len(s))}
                results["interventions"][label]=r
                groups.append((label,s))
                print("Completed matched intervention "+label,flush=True)
    chart(groups,out)
    # Actual extracted skeleton images; missing stages remain explicitly blank.
    tiles=Image.new("L",(220+3*3*70,34+len(groups)*78),255)
    draw=ImageDraw.Draw(tiles)
    draw.text((8,8),"Phase205 minimized skeletons: 14 / 18 / 24 px per shape",fill=0)
    for row,(name,ss) in enumerate(groups):
        y=34+row*78
        draw.text((8,y+3),name,fill=0)
        for i,shape in enumerate(ss):
            try:
                stages=engine.observer_skeleton_stages(mask(shape,112,97),CFG)
            except (engine.InvalidGeometry,ValueError):
                draw.text((220+i*210,y+8),"unavailable",fill=0)
                continue
            for j,(_,mini) in enumerate(stages):
                tile=Image.fromarray(np.uint8(255-255*mini)).resize((64,64),Image.Resampling.NEAREST)
                tiles.paste(tile,(220+i*210+j*70,y))
    tiles.save(out/"minimized-controls.png")
    # Exact transformed controls use same continuous sample correspondence only to
    # construct known labels. Registration itself receives unordered point sets.
    curve=np.asarray(shapes["variable_radius"].sweeps[0][0])
    base=bezier(81)@curve
    curved=bezier(81)@np.asarray(control_set()[0][0].sweeps[0][0])
    cases={"translation":base+[11,-3],"uniform_scale":base*1.4,
           "axis_scale":curved*np.array([1.35,.8]),"rotation":apply_transform(curved,.37,0,False),
           "reflection":curved*np.array([-1,1]),
           "combined":apply_transform(curved,.43,math.log(1.7),True)+[4,8],
           "distinct_curve":base,"controlled_bend":curved+np.column_stack((.65*np.sin(np.linspace(0,np.pi,len(curved))),np.zeros(len(curved))))}
    results["analytic_transform_controls"]={}
    for name,b in cases.items():
        a=base if name in ("translation","uniform_scale") else curved
        results["analytic_transform_controls"][name]=registration(a,b)
    # Conventional fonts and archived rejected Phase204, read-only controls.
    fonts=json.loads((ROOT/"environment.json").read_text())["fonts"]
    family="DejaVu Sans Mono"
    rasters,_=native.font_set(family,112,fonts[family])
    labels=native.LABELS
    results["font_controls"]={p:compare_masks(rasters[labels.index(p[0])],rasters[labels.index(p[1])]) for p in ("bd","cl","ox")}
    archive=HERE/"results/visible-skeleton/visible-skeleton-20261214-01/paths.json"
    paths=json.loads(archive.read_text())["paths"]
    # Match Phase204 exact cubic-stroke raster path, never construct from it.
    # Phase204 used skeleton_first.glyph, not robust_joint filled-path glyph.
    import cairosvg
    import io
    def historical(ch):
        path=paths[labels.index(ch)]
        svg='<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24"><g transform="translate(3 0)">'+old_skeleton.glyph(path)+'</g></svg>'
        png=cairosvg.svg2png(bytestring=svg.encode(),output_width=112,output_height=112)
        return np.asarray(Image.open(io.BytesIO(png)).convert("RGBA"),float)[:,:,3]/255
    results["rejected_controls"]={p:compare_masks(historical(p[0]),historical(p[1])) for p in ("tu","y5","q8")}
    results["files"]={p.name:hashlib.sha256(p.read_bytes()).hexdigest()
                      for p in sorted(out.glob("*.png"))}
    (out/"summary.json").write_text(json.dumps(results,indent=2,allow_nan=False)+"\n")

if __name__=="__main__":
    main(sys.argv[1])
