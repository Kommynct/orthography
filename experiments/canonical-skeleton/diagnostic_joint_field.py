"""One-off user-authorized nonqualifying joint field diagnostic. No historical glyph seeds."""
import hashlib
import json
import math
import sys
import tempfile
from pathlib import Path

import numpy as np
import torch
from torch.nn import functional as F
from scipy import ndimage
from PIL import Image, ImageDraw, ImageFont

from aligned_prescore import sources, load_model, require

CHARS = "abcdefghijklmnopqrstuvwxyz0123456789"
LINES = ("quick nymph bugs vex fjord waltz", "QUICK NYMPH BUGS VEX FJORD WALTZ", "0123456789")
N,H,W = 36,84,52
SEED = 20261212
TRI = torch.triu(torch.ones(N,N,dtype=torch.bool),1)
OFF = ~torch.eye(N,dtype=torch.bool)
Y,X = torch.meshgrid(torch.linspace(-1,1,H),torch.linspace(-1,1,W),indexing="ij")
X,Y = X[None,None],Y[None,None]
EDGE = torch.maximum((X.abs()-.86)/.14,(Y.abs()-.87)/.13).clamp(0,1)
EDGE = EDGE.square()*(3-2*EDGE)
MEAN = torch.tensor([.485,.456,.406]).view(1,3,1,1)
STD = torch.tensor([.229,.224,.225]).view(1,3,1,1)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def blur(m,s):
    radius=math.ceil(3*s)
    k=torch.arange(-radius,radius+1,dtype=m.dtype,device=m.device)
    k=torch.exp(-.5*(k/s)**2);k=k/k.sum()
    return F.conv2d(F.conv2d(m,k.view(1,1,1,-1),padding=(0,radius)),k.view(1,1,-1,1),padding=(radius,0))


def field(a,b,progress):
    coarse=F.interpolate(a,(H,W),mode="bicubic",align_corners=True)
    fine=F.interpolate(b,(H,W),mode="bicubic",align_corners=True)
    return (coarse+.35*progress*fine)*(1-EDGE)-2*EDGE


def initial():
    # All 36 blank fields receive the same joint zero-sum perturbation.
    a=torch.randn(N,1,5,4)
    a=(a-a.mean(0,keepdim=True))*.09-.45
    b=torch.randn(N,1,11,7)
    b=(b-b.mean(0,keepdim=True))*.025
    return torch.nn.Parameter(a),torch.nn.Parameter(b)


def mask(a,b,progress,hard):
    return torch.sigmoid(hard*field(a,b,progress))


def square(m):
    return F.pad(m,((H-W)//2,(H-W)//2,0,0))


def center(m):
    s=m.sum((-1,-2),keepdim=True).clamp_min(1e-6)
    cx=(m*X).sum((-1,-2),keepdim=True)/s
    cy=(m*Y).sum((-1,-2),keepdim=True)/s
    theta=torch.zeros((len(m),2,3),dtype=m.dtype,device=m.device)
    theta[:,0,0]=theta[:,1,1]=1
    theta[:,0,2]=cx.flatten();theta[:,1,2]=cy.flatten()
    return F.grid_sample(m,F.affine_grid(theta,m.shape,align_corners=True),align_corners=True)


def unit(t):
    return F.normalize(t-t.mean(dim=-1,keepdim=True),dim=-1,eps=1e-8)


def optical(m):
    # All identities use the same raster and multiscale optical preprocessing.
    result=[]
    for h,w,s in ((24,15,.8),(16,10,1.8),(12,7,2.8)):
        p=F.adaptive_avg_pool2d(blur(m,s),(h,w)).flatten(1)
        result.append(unit(p))
    return torch.cat(result,dim=1)/math.sqrt(len(result))


def dist(a,b):
    return (1-a@b.T).clamp_min(0)


def worst(v,t=.035):
    return t*(torch.logsumexp(-v/t,dim=0)-math.log(v.numel()))


def geometry(m):
    z=optical(m)
    registered=dist(z,z)[TRI]
    s=square(center(m))
    canonical=optical(s)
    transformed=[s.flip(-1),s.flip(-2),s.flip((-1,-2)),
                 torch.rot90(s,1,(-2,-1)),torch.rot90(s,3,(-2,-1))]
    # Reject simple scaling variants as well as position/reflection shortcuts.
    for scale in (.8,1.2):
        affine=torch.zeros((N,2,3),dtype=m.dtype)
        affine[:,0,0]=affine[:,1,1]=scale
        transformed.append(F.grid_sample(s,F.affine_grid(affine,s.shape,align_corners=True),align_corners=True))
    cross=torch.cat([dist(canonical,optical(v))[OFF] for v in [s,*transformed]])
    frac=m.mean((1,2,3))
    mass=(F.relu(.18-frac).square()+F.relu(frac-.40).square()).mean()
    perimeter=(m[:,:,:,1:]-m[:,:,:,:-1]).abs().mean()+(m[:,:,1:]-m[:,:,:-1]).abs().mean()
    # Soft opening removes unsupported narrow marks, without fixing component counts.
    eroded=-F.max_pool2d(-m,5,stride=1,padding=2)
    opened=F.max_pool2d(eroded,5,stride=1,padding=2)
    fragile=F.relu(m-opened).square().mean()
    thick=F.relu(blur(m,3.4)-.92).square().mean()
    binary=(m*(1-m)).mean()
    loss=worst(registered)+.65*worst(cross)+180*mass+3.5*perimeter+4*fragile+3*thick+.10*binary
    return loss,{"registered_min":float(registered.min().detach()),
                 "transform_min":float(cross.min().detach()),
                 "ink_range":[float(frac.min().detach()),float(frac.max().detach())]}


def neural_features(model,m,sigma):
    rgb=1-F.interpolate(square(blur(m,sigma)),(224,224),mode="bilinear",align_corners=False)
    x=(rgb.expand(-1,3,-1,-1)-MEAN)/STD
    t=model.forward_features(x)["x_prenorm"]
    require(t.shape==(len(m),257,768),"DINO token layout")
    cls=unit(t[:,0])
    loc=t[:,1:].reshape(len(m),4,4,4,4,768).mean(dim=(2,4)).reshape(len(m),16,768)
    loc=unit(loc).flatten(1)/4
    return cls,loc


def neural_all(model,m,sigma):
    features=[neural_features(model,v,sigma) for v in m.split(4)]
    return tuple(torch.cat([x[i] for x in features]) for i in (0,1))


def dino_objective(g,l):
    return worst(dist(g,g)[TRI],.025)+worst(dist(l,l)[TRI],.025)


def native(m,h):
    w=round(W*h/H)
    result=[]
    for x in m:
        im=Image.fromarray(np.asarray(x*255+.5,dtype=np.uint8))
        result.append(np.asarray(im.resize((w,h),Image.Resampling.LANCZOS),dtype=np.float32)/255)
    return np.stack(result)


def pair_metrics(z):
    d=np.maximum(0,1-z@z.T)
    i,j=np.triu_indices(N,1)
    order=np.argsort(d[i,j])
    return {"min":float(d[i,j].min()),"median":float(np.median(d[i,j])),
            "closest":[{"pair":CHARS[i[k]]+CHARS[j[k]],"distance":float(d[i[k],j[k]])} for k in order[:12]]}


def normalize(z):
    z=z-z.mean(axis=1,keepdims=True)
    return z/np.maximum(np.linalg.norm(z,axis=1,keepdims=True),1e-8)


def audit(m):
    result={"native":{},"components":[]}
    for h in (12,16,24,84):
        a=native(m,h)
        z=normalize(a.reshape(N,-1))
        rec=pair_metrics(z)
        # Compare native query to the 84px identity templates resampled to same dimensions.
        rec["binary_duplicates"]=int(sum(np.array_equal(a[i]>.5,a[j]>.5)
            for i in range(N) for j in range(i)))
        result["native"][str(h)]=rec
    for k,x in enumerate(m):
        labels,n=ndimage.label(x>.5,structure=np.ones((3,3),int))
        counts=np.bincount(labels.ravel())[1:]
        frac=float(counts.max()/max(1,counts.sum())) if len(counts) else 0
        result["components"].append({"id":CHARS[k],"count":int(n),"largest_ink_fraction":frac,
                                     "ink":float((x>.5).mean())})
    return result


def chart(m,out):
    font=ImageFont.load_default(size=22)
    cw,ch=176,156
    im=Image.new("L",(6*cw,6*ch),255);d=ImageDraw.Draw(im)
    small=native(m,16)
    for i,c in enumerate(CHARS):
        x,y=i%6*cw,i//6*ch
        d.rectangle((x,y,x+cw-1,y+ch-1),outline=220)
        d.text((x+10,y+6),c,font=font,fill=0)
        g=Image.fromarray(np.uint8((1-m[i])*255))
        im.paste(g,(x+46,y+35))
        s=Image.fromarray(np.uint8((1-small[i])*255)).resize((40,64),Image.Resampling.NEAREST)
        im.paste(s,(x+120,y+49))
    im.save(out/"chart.png")
    # Exact 84x52 mask fixture; not a font or continuous vector export.
    for h in (16,24,48):
        a=native(m,h);w=a.shape[2];gap=max(1,h//10)
        line_h=h+max(5,h//4)
        pic=Image.new("L",(max(len(x) for x in LINES)*(w+gap)+24,3*line_h+24),255)
        d=ImageDraw.Draw(pic)
        for row,line in enumerate(LINES):
            for col,c in enumerate(line):
                if c==" ":continue
                x=12+col*(w+gap);y=12+row*line_h
                pic.paste(Image.fromarray(np.uint8((1-a[CHARS.index(c.lower())])*255)),(x,y+3))
                if c.isupper():d.line((x,y,x+w-1,y),fill=0,width=max(1,h//24))
        pic.save(out/f"specimen-{h}px.png")


def main(out):
    out=Path(out);out.mkdir(parents=True,exist_ok=True)
    torch.manual_seed(SEED);torch.set_num_threads(4);torch.set_num_interop_threads(1)
    require(torch.__version__=="2.8.0+cpu","pinned CPU torch")
    report={"status":"DIAGNOSTIC_INCOMPLETE","qualification":"none","seed":SEED,
            "human_outcome_values_read":False,"protected_outcomes_read":False,
            "reuse_as_seed":False,"shape":[N,H,W],"advance_px":W,"trace":[],"stages":{}}
    def save():
        report["files"]={p.name:sha(p) for p in sorted(out.iterdir()) if p.is_file() and p.name!="result.json"}
        (out/"result.json").write_text(json.dumps(report,indent=2,allow_nan=False)+"\n")
    def snapshot(name,m):
        a=(m[:,0].detach().numpy()>=.5).astype(np.float32)
        require(a.shape==(N,H,W) and np.all(a.sum((1,2))>0),"nonempty masks")
        np.savez_compressed(out/f"{name}.npz",masks=a.astype(np.uint8))
        report["stages"][name]=audit(a);save()
        return a
    try:
        a,b=initial()
        opt=torch.optim.Adam([a,b],lr=.045)
        for step in range(140):
            progress=min(1.,max(0.,(step-40)/70))
            opt.zero_grad()
            m=mask(a,b,progress,6+2*step/139)
            loss,met=geometry(m);loss.backward();opt.step()
            if step in (0,39,79,119,139):
                report["trace"].append({"geometry_step":step,**met})
        before=snapshot("geometry",mask(a,b,1,8))
        chart(before,out);save()
        with tempfile.TemporaryDirectory() as temp:
            src,_=sources();model,_=load_model(Path(temp),src)
            require(model.num_register_tokens==0 and model.embed_dim==768,"DINO model layout")
            def neural_audit(array):
                x=torch.from_numpy(array[:,None])
                result={}
                with torch.inference_mode():
                    for sigma in (.8,2.4):
                        g,l=neural_all(model,x,sigma)
                        result[str(sigma)]={"global":pair_metrics(g.numpy()),"local":pair_metrics(l.numpy())}
                return result
            report["stages"]["geometry"]["neural"]=neural_audit(before);save()
            opt=torch.optim.Adam([a,b],lr=.012)
            for step in range(3):
                sigma=(.8,2.4,.8)[step]
                m=mask(a,b,1,8)
                with torch.no_grad():g,l=neural_all(model,m,sigma)
                g.requires_grad_();l.requires_grad_()
                dl=dino_objective(g,l)
                dg,dd=torch.autograd.grad(dl,(g,l))
                opt.zero_grad()
                gl,met=geometry(m)
                gl.backward(retain_graph=True)
                gm=torch.zeros_like(m)
                for j in range(0,N,4):
                    v=m.detach()[j:j+4].requires_grad_()
                    gg,ll=neural_features(model,v,sigma)
                    gm[j:j+4]=torch.autograd.grad((gg,ll),v,(dg[j:j+4],dd[j:j+4]))[0]
                m.backward(.6*gm)
                torch.nn.utils.clip_grad_norm_([a,b],2.)
                opt.step()
                report["trace"].append({"neural_step":step,"sigma":sigma,"neural_loss":float(dl.detach()),**met})
            final=snapshot("diagnostic",mask(a,b,1,8))
            chart(final,out);save()
            report["stages"]["diagnostic"]["neural"]=neural_audit(final)
        report["status"]="DIAGNOSTIC_ONLY_NOT_QUALIFIED"
    except Exception as exc:
        report.update(exception=type(exc).__name__,error=str(exc)[:240])
    save()


if __name__=="__main__":
    main(sys.argv[1])
