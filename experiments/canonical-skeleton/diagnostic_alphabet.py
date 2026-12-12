"""One-off nonqualifying joint optical-field diagnostic. No human data or prior glyph seeds."""
import json,hashlib,os,sys
from pathlib import Path
import numpy as np
from scipy.ndimage import gaussian_filter,zoom
from scipy.special import expit,logsumexp
from skimage.measure import find_contours,approximate_polygon
from geometry_observer import optical_distances,FROZEN_BLURS_PX
from PIL import Image
import cairosvg

LABELS="abcdefghijklmnopqrstuvwxyz0123456789"
N,H,W=36,24,16
SEED=18625120
STEPS=320
SIGMAS=FROZEN_BLURS_PX
TEMP=.035
MARGIN=np.ones((H,W));MARGIN[[0,-1],:]=0;MARGIN[:,[0,-1]]=0
YY,XX=np.mgrid[-1:1:complex(H),-1:1:complex(W)]
TRANSFORMS=((False,False),(False,True),(True,False),(True,True))
OFF=~np.eye(N,dtype=bool)

def transform(a,fy,fx):
    # self-inverse isometries on last two axes
    if fy:a=a[...,::-1,:]
    if fx:a=a[...,:,::-1]
    return a

def field(p):
    return gaussian_filter(p,(0,1.05,1.05),mode="reflect")

def objective(p,sharp):
    # All identities jointly evaluated. One optical representation, no fitted
    # human decision parameters. Reflect/rotate controls use the same metric.
    f=field(p);a=expit(f*sharp)*MARGIN
    blurred=np.stack([gaussian_filter(a,(0,s,s)) for s in SIGMAS],axis=1)
    norm=np.maximum(np.sqrt((blurred*blurred).sum(axis=(2,3),keepdims=True)),1e-9)
    v=blurred/norm/np.sqrt(len(SIGMAS));b=v.reshape(N,-1)
    sims=np.stack([b@transform(v,*t).reshape(N,-1).T for t in TRANSFORMS])
    w=np.zeros_like(sims)
    z=sims[:,OFF]/TEMP
    loss=TEMP*(logsumexp(z)-np.log(z.size))
    w[:,OFF]=np.exp(z-logsumexp(z))
    grad=np.zeros_like(v)
    for t,weights in zip(TRANSFORMS,w):
        other=transform(v,*t).reshape(N,-1)
        grad+=(weights@other).reshape(v.shape)
        grad+=transform((weights.T@b).reshape(v.shape),*t)
    # Backpropagate per-blur unit normalization.
    unit=v*np.sqrt(len(SIGMAS))
    gb=(grad-unit*(grad*unit).sum(axis=(2,3),keepdims=True))/(norm*np.sqrt(len(SIGMAS)))
    ga=sum(gaussian_filter(gb[:,i],(0,s,s)) for i,s in enumerate(SIGMAS))
    # Diagnostic geometric feasibility regularizers, not human likelihood.
    # Same constraints for every identity: ink amount, center, spread, and
    # small boundary cost. No fixed features, motifs or identity-specific edits.
    area=a.mean(axis=(1,2));err=area-.22
    loss+=12*np.mean(err**2)
    ga+=24*err[:,None,None]/(N*H*W)
    for coord in (XX,YY):
        mass=np.maximum(a.sum(axis=(1,2)),1e-9)
        c=(a*coord).sum(axis=(1,2))/mass
        loss+=.35*np.mean(c*c)
        ga+=.7*c[:,None,None]*(coord-c[:,None,None])/(N*mass[:,None,None])
        q=(a*coord**2).sum(axis=(1,2))/mass
        under=np.minimum(q-.16,0)
        loss+=1.4*np.mean(under**2)
        ga+=2.8*under[:,None,None]*(coord**2-q[:,None,None])/(N*mass[:,None,None])
    # Reduce tiny texture/fragmentation: differentiable spatial boundary cost.
    for axis in (1,2):
        delta=np.diff(a,axis=axis)
        loss+=.08*np.mean(delta*delta)
        g=.16*delta/delta.size
        lo=[slice(None)]*3;hi=lo.copy();lo[axis]=slice(0,-1);hi[axis]=slice(1,None)
        ga[tuple(lo)]-=g;ga[tuple(hi)]+=g
    gp=ga*sharp*expit(f*sharp)*(1-expit(f*sharp))*MARGIN
    gp=gaussian_filter(gp,(0,1.05,1.05),mode="reflect")
    return float(loss),gp

def contours(p):
    # Continuous interpolated free field; export vector contours, no hand edits.
    f=field(p)
    hi=zoom(f,(1,4,4),order=3,grid_mode=True,mode="grid-mirror")
    hi[:, :2]=-9;hi[:, -2:]=-9;hi[:,:, :2]=-9;hi[:,:,-2:]=-9
    paths=[]
    for a in hi:
        parts=[]
        for poly in find_contours(a,0.0):
            poly=approximate_polygon(poly,tolerance=.65)
            if len(poly)<4:continue
            xy=np.c_[(poly[:,1]+.5)/4,(poly[:,0]+.5)/4]
            parts.append("M"+" ".join(f"{x:.2f},{y:.2f}" for x,y in xy)+"Z")
        if not parts:raise ValueError("empty diagnostic identity")
        paths.append("".join(parts))
    return paths

def glyph_svg(path):
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}"><path d="{path}" fill="black" fill-rule="evenodd"/></svg>'

def rasters(paths,h):
    w=round(W*h/H)
    import io
    arr=[]
    for p in paths:
        png=cairosvg.svg2png(bytestring=glyph_svg(p).encode(),output_width=w,output_height=h)
        im=Image.open(io.BytesIO(png)).convert("RGBA")
        arr.append(np.asarray(im,dtype=np.float64)[:,:,3]/255)
    return np.stack(arr)

def optical_metrics(paths,h):
    a=rasters(paths,h)
    d=optical_distances(dict(zip(LABELS,a)),labels=LABELS)
    closest=sorted([(float(d[i,j]),LABELS[i]+LABELS[j]) for i,j in zip(*np.triu_indices(N,1))])[:10]
    v=np.stack([gaussian_filter(a,(0,s,s)) for s in SIGMAS],axis=1)
    v/=np.maximum(np.sqrt((v*v).sum(axis=(2,3),keepdims=True)),1e-12)
    b=v.reshape(N,-1)/np.sqrt(len(SIGMAS));raw=1-b@b.T
    robust=np.ones((N,N))
    for t in TRANSFORMS:
        b2=transform(v,*t).reshape(N,-1)/np.sqrt(len(SIGMAS))
        robust=np.minimum(robust,1-b@b2.T)
    r=sorted([(float(robust[i,j]),LABELS[i]+LABELS[j]) for i,j in zip(*np.triu_indices(N,1))])[:10]
    return {"height_px":h,"width_px":a.shape[2],"raw_min_distance":float(raw[OFF].min()),
      "raw_median_distance":float(np.median(raw[OFF])),"relative_min_distance":float(d[OFF].min()),
      "closest_pairs":[{"pair":k,"relative_distance":v} for v,k in closest],
      "reflection_rotation_min_distance":float(robust[OFF].min()),
      "transform_closest_pairs":[{"pair":k,"raw_distance":v} for v,k in r],
      "ink_fraction_range":[float(a.mean(axis=(1,2)).min()),float(a.mean(axis=(1,2)).max())]}

def sheet(paths):
    width,height=700,570
    out=[f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" height="{height}">',
         '<rect width="100%" height="100%" fill="white"/>',
         '<g fill="#171717" font-family="sans-serif"><text x="20" y="25" font-size="15" font-weight="bold">Diagnostic alphabet — not qualified</text>']
    for i,(label,p) in enumerate(zip(LABELS,paths)):
        x=20+(i%9)*74;y=44+(i//9)*91
        out.append(f'<g transform="translate({x+13},{y}) scale(2.5)"><path d="{p}" fill-rule="evenodd"/></g>')
        out.append(f'<text x="{x+33}" y="{y+74}" font-size="13" text-anchor="middle">{label}</text>')
    out.append('<text x="20" y="421" font-size="12">Specimen • same advance, uppercase overline</text>')
    by=dict(zip(LABELS,paths))
    for k,s in enumerate(("quick nymph bugs vex fjord waltz","QUICK NYMPH BUGS VEX FJORD WALTZ","0123456789")):
        for j,l in enumerate(s):
            if l==" ":continue
            x=20+j*21;y=435+k*42
            out.append(f'<g transform="translate({x},{y+4}) scale(1.2)"><path d="{by[l.lower()]}" fill-rule="evenodd"/>')
            if l.isupper():out.append('<path d="M1,-1H15" stroke="#171717" stroke-width="1.2" fill="none"/>')
            out.append('</g>')
    return "\n".join(out)+"</g></svg>\n"

def main(output):
    out=Path(output);out.mkdir(parents=True,exist_ok=True)
    rng=np.random.default_rng(SEED)
    p=np.full((N,H,W),-3.,dtype=float)
    assert not (field(p)>0).any()
    # First simultaneous continuous perturbation from empty; not a glyph bank,
    # no prior glyph data, no selected identities. All 36 continue jointly.
    p+=rng.normal(0,1,(N,H,W))*2.1
    m=np.zeros_like(p);v=np.zeros_like(p);trace=[];before=None
    for step in range(1,STEPS+1):
        sharp=1.1+2.2*step/STEPS
        loss,g=objective(p,sharp)
        if not np.isfinite(g).all():raise ValueError("nonfinite gradient")
        m=.9*m+.1*g;v=.999*v+.001*g*g
        p-=.10*(m/(1-.9**step))/(np.sqrt(v/(1-.999**step))+1e-8)
        p=np.clip(p,-12,12)
        if step in (40,80,160,240,320):
            trace.append({"step":step,"objective":loss})
            if step==40:
                try:before=optical_metrics(contours(p),24)
                except ValueError:before=None
    paths=contours(p)
    metrics=[optical_metrics(paths,h) for h in (14,18,24)]
    (out/"chart.svg").write_text(sheet(paths))
    cairosvg.svg2png(url=str(out/"chart.svg"),write_to=str(out/"chart.png"),output_width=1400,output_height=1140)
    np.savez_compressed(out/"field.npz",parameters=p)
    result={"status":"NONQUALIFYING_ONE_OFF_DIAGNOSTIC","source_commit":os.environ.get("GITHUB_SHA"),
            "seed":SEED,"steps":STEPS,"labels":LABELS,"body_width":W,"body_height":H,
            "paths":paths,"metrics":metrics,"step40_metrics":before,"trace":trace,
            "empty_start":True,"prior_glyph_seeds_used":False,"human_outcomes_read":False,
            "observer_qualified":False,"solver_qualified":False,"accepted_inventory_changed":False,
            "synthesis_remains_paused":True,"mapping":"arbitrary index-to-identity, not optimized",
            "limitations":["Optical v1 distance only; no calibrated wrong-identity probabilities.",
                           "Fixed 16x24 body geometry and provisional spacing; no reading/width optimization.",
                           "Finite numerical field discretization, continuous interpolation; not certified Phase119 solver.",
                           "Only exact post-export optical tests; no learned/contextual or full geometry feasibility audit."]}
    (out/"summary.json").write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")
    files={n:hashlib.sha256((out/n).read_bytes()).hexdigest() for n in ("chart.svg","chart.png","field.npz","summary.json")}
    (out/"manifest.json").write_text(json.dumps(files,indent=2)+"\n")
if __name__=="__main__":main(sys.argv[1])
