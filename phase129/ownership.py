"""Phase129 corrective full-set development. No human probability estimates."""
import argparse, itertools, json, time, sys
from pathlib import Path
import numpy as np
import torch
from torch.nn import functional as F
from scipy.ndimage import gaussian_filter, label, binary_dilation
from PIL import Image, ImageDraw, ImageFont
import shapely as S
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'phase128'))
import diagnostic as D

H=D.H; N=37; TOTAL=16

def canon(im):
    ny,nx=im.shape[-2:];y,x=torch.meshgrid(torch.arange(ny,dtype=im.dtype)+.5,torch.arange(nx,dtype=im.dtype)+.5,indexing='ij');a=im[:,0];m=a.sum((1,2)).clamp_min(1e-5)
    cx=(a*x).sum((1,2))/m;cy=(a*y).sum((1,2))/m;cx=torch.where(m>1e-4,cx,nx/2);cy=torch.where(m>1e-4,cy,ny/2)
    rms=((a*((x-cx[:,None,None])**2+(y-cy[:,None,None])**2)).sum((1,2))/m+1e-3).sqrt().clamp(2.,40.)
    z=(torch.arange(36,dtype=im.dtype)+.5-18)/8.;zy,zx=torch.meshgrid(z,z,indexing='ij')
    return F.grid_sample(im,torch.stack((2*(cx[:,None,None]+rms[:,None,None]*zx)/nx-1,2*(cy[:,None,None]+rms[:,None,None]*zy)/ny-1),-1),align_corners=False)

def descriptor(a):
    # Multiple local orientation/junction and relational features on registered shape.
    b=D.blur(a,.85);dx=F.pad(b[:,:,:,2:]-b[:,:,:,:-2],(1,1,0,0));dy=F.pad(b[:,:,2:,:]-b[:,:,:-2,:],(0,0,1,1));xx=D.blur(dx.square(),1.8);yy=D.blur(dy.square(),1.8);xy=D.blur(dx*dy,1.8);junction=(xx*yy-xy.square()).clamp_min(0)/(xx+yy+1e-5)
    lap=F.pad(b[:,:,:,2:]+b[:,:,:,:-2]-2*b[:,:,:,1:-1],(1,1,0,0))+F.pad(b[:,:,2:,:]+b[:,:,:-2,:]-2*b[:,:,1:-1,:],(0,0,1,1))
    # Autocorrelation of the outline's occupancy gives global relative-displacement evidence.
    ff=torch.fft.rfft2(b,s=(72,72));corr=torch.fft.fftshift(torch.fft.irfft2(ff.abs().square(),s=(72,72)),dim=(-2,-1))[:,:,12:60,12:60]
    groups=[b,torch.cat((dx,dy),1),junction,torch.cat((lap.clamp_min(0),(-lap).clamp_min(0)),1),corr]
    return torch.cat([D.unit(F.adaptive_avg_pool2d(g,(12,12))) for g in groups],1)/len(groups)**.5

def matrices(x,main,width,labels):
    old,natural=D.families(x,width,labels);im=F.interpolate(torch.cat((x,x[:1]*0)),size=(2*H,2*width),mode='bilinear',align_corners=False);part=F.interpolate(torch.cat((main,main[:1]*0)),size=im.shape[-2:],mode='bilinear',align_corners=False)
    ca=canon(im);q=descriptor(ca);p=descriptor(canon(part));own=torch.minimum(D.margin(p,q),D.margin(p,p));struct=D.margin(q,q)
    transform=[]
    for flip in (False,True):
        a=ca.flip(-1) if flip else ca
        for k in range(4):
            z=descriptor(torch.rot90(a,k,(-2,-1)));transform.append(q.square().sum(1)[:,None]-(2*q@z.T-z.square().sum(1)[None]))
    trans=torch.stack(transform).amin(0);rob=[]
    for a in [-F.max_pool2d(-im,3,1,1),F.max_pool2d(im,3,1,1),D.blur(im,1.25)]:rob.append(D.margin(descriptor(canon(a)),q))
    old.update(structure=struct,transform=trans,ownership=own,structure_survival=torch.stack(rob).amin(0))
    return old,natural

def losses(m,labels):
    r={};allidx=torch.arange(N);digits=torch.tensor(labels[26:36]);
    for k,v in m.items():
        for prefix,idx in [('all_',allidx),('digit_',digits)]:
            if (prefix=='all_' and k=='numeric_context') or (prefix=='digit_' and k=='context'):continue
            x=v[idx][:,idx].masked_fill(torch.eye(len(idx),dtype=torch.bool),torch.inf)
            r[prefix+k+'_pair']=-x.min();r[prefix+k+'_row']=D.rows(v,idx).max()
    return r

def largest(x):
    # Local derivative mask from current hard components. Actual vector component
    # and coverage re-evaluated on every transaction; no hard component quota.
    y=x.detach().numpy()[:,0]>.5;out=[]
    for a in y:
        lab,n=label(a);sizes=np.bincount(lab.ravel());sizes[0]=0
        b=lab==np.argmax(sizes) if n else np.ones_like(a);out.append(binary_dilation(b,iterations=2).astype(np.float32))
    return x*torch.tensor(np.array(out)[:,None])

def exact(gs,w,rh,rw):
    x=D.raster(gs,w,rh,rw);main=D.raster([max(S.get_parts(g),key=lambda p:p.area) for g in gs],w,rh,rw);return x,main

def control(path,w,rh,rw):
    s=4;f=ImageFont.truetype(path,round(s*w/.6));actual=f.getlength('M');f=ImageFont.truetype(path,round(f.size*(s*w)/actual));out=[]
    for c in D.A[:36]:
        im=Image.new('L',(s*w,s*H));ImageDraw.Draw(im).text((0,round(.79*s*H)),c,font=f,anchor='ls',fill=255)
        a=np.array(im,dtype=np.float32)/255;out.append(a)
    x=F.interpolate(torch.tensor(np.array(out)[:,None]),size=(rh,rw),mode='area');return x,largest(x)

FONTS=['/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf','/usr/share/fonts/truetype/liberation2/LiberationMono-Regular.ttf']

def values(r):return {k:float(v.detach()) for k,v in r.items()}

def ref_controls(w,rh,rw):
    a=[];labels=list(range(N))
    with torch.no_grad():
        for p in FONTS:
            x,z=control(p,w,rh,rw);a.append(values(losses(matrices(x,z,w,labels)[0],labels)))
    ref={k:min(v[k] for v in a) for k in a[0]};return ref,a

def objective(r,ref,smooth):
    v=torch.stack([(r[k]-ref[k])/max(.2,abs(ref[k])) for k in ref]);return torch.logsumexp(9*v,0)/9 if smooth else v.max()

def evalgs(gs,w,labels,ref,rh,rw):
    with torch.no_grad():
        x,p=exact(gs,w,rh,rw);m,n=matrices(x,p,w,labels);r=losses(m,labels);val=float(objective(r,ref,False));return val,values(r),m,n

def signed(raw):
    h,w=raw.shape[-2:];y,x=np.meshgrid((np.arange(h)+.5)*2/h-1,(np.arange(w)+.5)*2/w-1,indexing='ij');bar=5*(x**8+y**8)
    if isinstance(raw,torch.Tensor):return raw-torch.tensor(bar,dtype=raw.dtype)
    return raw-bar.astype(np.float32)

def save(out,raw,labels,w,trace,gs):
    np.savez_compressed(out/'field.npz',field=raw,labels=labels,width=w);(out/'trace.json').write_text(json.dumps(trace,indent=2)+'\n');(out/'regions.json').write_text(json.dumps([S.to_geojson(g) for g in gs])+'\n')

def run(out,end):
    torch.set_num_threads(3);rh,rw=48,32
    if (out/'field.npz').exists():
        z=np.load(out/'field.npz');raw=z['field'];w=int(z['width']);labels=z['labels'].tolist();trace=json.loads((out/'trace.json').read_text());frozen=json.loads((out/'reference.json').read_text());ref=frozen['ref'];guard=frozen['guard'];radius=trace[-1]['radius'];gs=D.geometry(signed(raw),w);val,r,_,_=evalgs(gs,w,labels,ref,rh,rw);assert abs(val-trace[-1]['worst'])<1e-5
    else:
        rng=np.random.default_rng(129001);w=14;labels=list(range(N));radius=.12;empty=np.full((36,1,rh,rw),-1.,np.float32);noise=gaussian_filter(rng.normal(size=empty.shape),sigma=(0,0,4,3));noise/=noise.std(axis=(2,3),keepdims=True)
        for birth in (1.,1.4,1.8,2.2):
            raw=(empty+1.8*noise.astype(np.float32)+birth).clip(-3,3);gs=D.geometry(signed(raw),w)
            if gs is not None:break
        assert gs is not None;ref,controls=ref_controls(w,rh,rw);val,r,_,_=evalgs(gs,w,labels,ref,rh,rw);guard={k:max(r[k],ref[k])+.005 for k in r};frozen={'ref':ref,'controls':controls,'guard':guard,'initial_width':w};(out/'reference.json').write_text(json.dumps(frozen,indent=2)+'\n');trace=[dict(step=0,worst=val,metrics=r,width=w,radius=radius,reason='joint restoration from empty',birth=birth)];save(out,raw,labels,w,trace,gs);print('initial',val,'worst',sorted([(k,(r[k]-ref[k])/max(.2,abs(ref[k]))) for k in r],key=lambda x:-x[1])[:4],flush=True)
    for ep in range(len(trace)-1,end):
        t0=time.monotonic();v=torch.tensor(raw,requires_grad=True);opt=torch.optim.Adam([v],lr=radius);sigma=max(.6,1.8*(1-ep/TOTAL))
        for _ in range(8):
            opt.zero_grad();x=torch.sigmoid(signed(v)/.20);m,_=matrices(x,largest(x),w,labels);loss=objective(losses(m,labels),ref,True);loss.backward()
            with torch.no_grad():v.grad.copy_(torch.tensor(gaussian_filter(v.grad.numpy(),sigma=(0,0,sigma,sigma))))
            opt.step()
            with torch.no_grad():v.clamp_(-3,3)
        p=v.detach().numpy();trials=[];ok=False
        for f in (1.,.5,.25,.125,.0625):
            q=raw+f*(p-raw);g=D.geometry(signed(q),w)
            if g is None:trials.append({'scale':f,'reason':'geometry'});continue
            nv,nr,_,_=evalgs(g,w,labels,ref,rh,rw);viol=[k for k in nr if nr[k]>guard[k]];trials.append({'scale':f,'worst':nv,'violations':viol})
            if nv<val-1e-5 and not viol:raw=q;gs=g;val,r=nv,nr;ok=True;break
        radius=min(.20,radius*1.04) if ok else max(.02,radius*.7)
        # Exact whole-state width proposals, compare against frozen matched-width controls.
        if ep%4==0:
            for width in (w-1,w+1):
                if not 10<=width<=16:continue
                g=D.geometry(signed(raw),width);nv,nr,_,_=evalgs(g,width,labels,ref,rh,rw);viol=[k for k in nr if nr[k]>guard[k]];trials.append({'width':width,'worst':nv,'violations':viol})
                if nv<val-1e-5 and not viol:w=width;gs=g;val,r=nv,nr;break
            # Assignment exchange evaluates all groups, including letter/digit swaps.
            _,_,m,n=evalgs(gs,w,labels,ref,rh,rw);cost=D.context_cost(n);a=[(b.numpy(),l.numpy(),rr.numpy()) for b,l,rr in n]
            def newmetrics(perm):
                d=np.array(perm[26:36]);v=np.minimum.reduce([b[np.ix_(d,d)]+2*(l[np.ix_(d,d,d)].min(0)+rr[np.ix_(d,d,d)].min(0)) for b,l,rr in a]);m['numeric_context']=torch.zeros((N,N));m['numeric_context'][d[:,None],d[None,:]]=torch.tensor(v);rs=losses(m,perm);return float(objective(rs,ref,False)),values(rs)
            # Each cross-group exchange evaluated in the same frozen constraints.
            for i,j in itertools.combinations(range(36),2):
                perm=labels.copy();perm[i],perm[j]=perm[j],perm[i]
                if (i<26)!=(j<26):
                    nv,nr=newmetrics(perm)
                    if nv<val-1e-5 and all(nr[k]<=guard[k] for k in nr):labels=perm;val,r=nv,nr
                else:
                    grams=D.LETTER if i<26 else D.NUMBER
                    if D.natural_score(cost,perm,grams)<D.natural_score(cost,labels,grams)-1e-8:labels=perm
            val,r,_,_=evalgs(gs,w,labels,ref,rh,rw)
        trace.append(dict(step=ep+1,accepted=ok,worst=val,metrics=r,width=w,radius=radius,trials=trials));save(out,raw,labels,w,trace,gs);print(ep+1,ok,round(val,5),w,round(time.monotonic()-t0,2),flush=True)
    print('finished',val,'worst',sorted([(k,(r[k]-ref[k])/max(.2,abs(ref[k]))) for k in r],key=lambda x:-x[1])[:6],flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('out',type=Path);p.add_argument('--end',type=int,required=True);a=p.parse_args();a.out.mkdir(exist_ok=True,parents=True);run(a.out,a.end)
