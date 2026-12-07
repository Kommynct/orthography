"""Nonqualifying joint signed-field proposal and continuous-region transaction.
Dimensionless engineering margins; not human probabilities.
"""
import json, itertools, argparse, time
from pathlib import Path
import numpy as np
import torch
from torch.nn import functional as F
from scipy.ndimage import gaussian_filter
from scipy.special import logsumexp
from skimage.measure import find_contours
import shapely as S
from shapely.geometry import Polygon

A='abcdefghijklmnopqrstuvwxyz0123456789 '
LETTER=[('the',14250033),('ing',6646167),('and',5129810),('you',4980005),('hat',4418558),('tha',3573531),('her',3360876),('thi',3238341),('ere',2876983),('all',2379831)]
NUMBER=[('000',80933),('198',70882),('199',45336),('197',31874),('100',19378),('500',17629),('196',16293),('990',14230),('200',14099),('989',12724),('991',12186),('195',10748),('194',10417),('992',9897),('988',9822)]
H=24; T=6.; TOTAL=16

def blur(x,sigma):
    r=max(1,int(np.ceil(3*sigma)));z=torch.arange(-r,r+1,dtype=x.dtype);k=torch.exp(-.5*(z/sigma)**2);k=k/k.sum()
    return F.conv2d(F.conv2d(x,k.view(1,1,1,-1),padding=(0,r)),k.view(1,1,-1,1),padding=(r,0))

def unit(x):
    x=x.flatten(1);return x/(x.square().sum(1,keepdim=True)+1e-6).sqrt()

def margin(q,t):
    v=2*q@t.T-t.square().sum(1)[None];return v.diag()[:,None]-v

def families(x,width,labels):
    x=torch.cat((x,x[:1]*0),0);im=F.interpolate(x,size=(2*H,2*width),mode='bilinear',align_corners=False)
    ny,nx=im.shape[-2:];y,xg=torch.meshgrid(torch.arange(ny,dtype=im.dtype)+.5,torch.arange(nx,dtype=im.dtype)+.5,indexing='ij');ink=im[:,0];mass=ink.sum((1,2)).clamp_min(1e-5)
    cy=(ink*y).sum((1,2))/mass;cx=(ink*xg).sum((1,2))/mass
    cy=torch.where(mass>1e-4,cy,torch.full_like(cy,ny/2));cx=torch.where(mass>1e-4,cx,torch.full_like(cx,nx/2))
    rms=((ink*((y-cy[:,None,None])**2+(xg-cx[:,None,None])**2)).sum((1,2))/mass+1e-3).sqrt().clamp(2.,40.)
    z=(torch.arange(32,dtype=im.dtype)+.5-16)/7.;zy,zx=torch.meshgrid(z,z,indexing='ij');gx=2*(cx[:,None,None]+rms[:,None,None]*zx)/nx-1;gy=2*(cy[:,None,None]+rms[:,None,None]*zy)/ny-1
    canon=F.grid_sample(im,torch.stack((gx,gy),-1),align_corners=False)
    def structure(v):
        b=blur(v,.85);dx=b[:,:,:,2:]-b[:,:,:,:-2];dy=b[:,:,2:,:]-b[:,:,:-2,:];edges=torch.cat((F.pad(dx,(1,1,0,0)),F.pad(dy,(0,0,1,1))),1)
        return torch.cat((unit(F.adaptive_avg_pool2d(b,(12,12))),unit(F.adaptive_avg_pool2d(edges,(12,12)))),1)/2**.5
    a=structure(canon);structural=margin(a,a)
    transforms=[]
    for flip in (False,True):
        c=canon.flip(-1) if flip else canon
        for k in range(4):
            b=structure(torch.rot90(c,k,(-2,-1)));v=2*a@b.T-b.square().sum(1)[None];transforms.append(a.square().sum(1)[:,None]-v)
    transform=torch.stack(transforms).amin(0)
    nat=F.avg_pool2d(im,2);native=blur(nat,.65).flatten(1)/(H*width*.14)**.5
    coarse=F.interpolate(blur(nat,1.05),size=(H//2,max(2,width//2)),mode='area');cv=coarse.flatten(1)/(coarse.shape[-1]*coarse.shape[-2]*.14)**.5
    visibility=torch.minimum(margin(native,native),margin(cv,cv))
    eroded=-F.max_pool2d(-im,3,1,1);dilated=F.max_pool2d(im,3,1,1);pert=[]
    for v in [eroded,dilated,F.pad(im[:,:,:,:-1],(1,0,0,0)),F.pad(im[:,:,:,1:],(0,1,0,0))]:
        u=blur(F.avg_pool2d(v,2),.65).flatten(1)/(H*width*.14)**.5;pert.append(margin(u,native))
    survival=torch.stack(pert).amin(0)
    nv=nat/(nat.square().sum((1,2,3),keepdim=True)+1e-6).sqrt();temp=unit(blur(nv,1.2));sq=temp.square().sum(1);zero=nv*0
    context=[];numcontext=[];natural=[];digitidx=torch.tensor(labels[26:36])
    for offset in (-max(1,width//5),0,max(1,width//5)):
        def crop(v):return blur(v,1.6)[:,:,:,width+offset:2*width+offset].flatten(1)@temp.T
        l=crop(torch.cat((nv,zero,zero),-1));c=crop(torch.cat((zero,nv,zero),-1));r=crop(torch.cat((zero,zero,nv),-1))
        left=l[:,:,None]-l[:,None,:];right=r[:,:,None]-r[:,None,:];base=2*(c.diag()[:,None]-c)-sq[:,None]+sq[None]
        context.append(base+2*(left.amin(0)+right.amin(0)));numcontext.append(base+2*(left[digitidx].amin(0)+right[digitidx].amin(0)));natural.append((base,left,right))
    return dict(structure=structural,transform=transform,visibility=visibility,survival=survival,context=torch.stack(context).amin(0),numeric_context=torch.stack(numcontext).amin(0)),natural

def rows(m,idx):
    v=m[idx][:,idx].masked_fill(torch.eye(len(idx),dtype=torch.bool),torch.inf);return torch.logsumexp(-T*v,1)/T-np.log(len(idx)-1)/T

def merit(x,width,labels,soft=True):
    mats,natural=families(x,width,labels);allidx=torch.arange(37);dig=torch.tensor(labels[26:36]);out={}
    for name,v in mats.items():
        if name!='numeric_context':out[name]=rows(v,allidx)
        if name in ('structure','transform','visibility','survival','numeric_context'):out['digit_'+name]=rows(v,dig)
    worst=torch.stack([v.max() for v in out.values()]);loss=torch.logsumexp(12*worst,0)/12 if soft else worst.max()
    return loss,out,mats,natural

def context_cost(natural):
    v=np.minimum.reduce([b.numpy()[None,:,None,:]+2*(l.numpy()[:,:,None,:]+r.numpy().transpose(1,0,2)[None]) for b,l,r in natural]);v=np.where(np.eye(37,dtype=bool)[None,:,None,:],np.inf,v)
    return logsumexp(-T*v,axis=3)/T-np.log(36)/T

def natural_score(cost,labels,grams):
    q=np.array([[labels[A.index(c)] for c in s] for s,_ in grams]);w=np.array([n for _,n in grams]);return float(np.average(cost[q[:,0],q[:,1],q[:,2]],weights=w))

def stats(out):return {k:float(v.max().detach()) for k,v in out.items()}

def geometry(field,width):
    result=[];rh,rw=field.shape[-2:]
    for z in field[:,0]:
        pad=np.pad(z,1,constant_values=-10);rings=[]
        for q in find_contours(pad,0):
            q=(q[:,::-1]-.5)*np.array([width/rw,H/rh]);p=Polygon(q)
            if not p.is_valid:return None
            if p.area>1e-10:rings.append(p)
        g=Polygon()
        for p in sorted(rings,key=lambda p:-p.area):g=g.symmetric_difference(p)
        g=g.intersection(S.box(0,0,width,H))
        if g.geom_type not in ('Polygon','MultiPolygon') or not g.is_valid or g.is_empty:return None
        result.append(S.orient_polygons(g))
    return result

def raster(gs,width,rh,rw):
    y,x=np.indices((rh,rw));sx=width/rw;sy=H/rh;cells=S.box(x.ravel()*sx,y.ravel()*sy,(x.ravel()+1)*sx,(y.ravel()+1)*sy)
    a=np.stack([S.area(S.intersection(cells,g)).reshape(rh,rw)/(sx*sy) for g in gs]);return torch.tensor(a[:,None],dtype=torch.float32).clamp(0,1)

def score(gs,width,labels,rh,rw):
    with torch.no_grad():
        v,out,_,n=merit(raster(gs,width,rh,rw),width,labels,False);c=context_cost(n);return float(v),stats(out),[natural_score(c,labels,g) for g in (LETTER,NUMBER)]

def fixture():
    rng=np.random.default_rng(128);n=5;L=rng.normal(size=(n,n));R=rng.normal(size=(n,n));C=rng.normal(size=(n,n));fact=C+2*((L[:,:,None]-L[:,None,:]).min(0)+(R[:,:,None]-R[:,None,:]).min(0));explicit=np.empty((n,n))
    for t,k in itertools.product(range(n),repeat=2):explicit[t,k]=min(C[t,k]+2*(L[l,t]-L[l,k]+R[r,t]-R[r,k]) for l,r in itertools.product(range(n),repeat=2))
    assert np.allclose(fact,explicit,atol=1e-12);return float(np.max(np.abs(fact-explicit)))

def save(out,f,labels,width,trace,gs):
    np.savez_compressed(out/'field.npz',field=f,labels=labels,width=width);(out/'trace.json').write_text(json.dumps(trace,indent=2)+'\n');(out/'regions.json').write_text(json.dumps([S.to_geojson(g) for g in gs])+'\n')

def run(out,end):
    torch.set_num_threads(3);rh,rw=48,32
    if (out/'field.npz').exists():
        a=np.load(out/'field.npz');current=a['field'];width=int(a['width']);labels=a['labels'].tolist();trace=json.loads((out/'trace.json').read_text());radius=trace[-1]['radius'];gs=geometry(current,width);val,metrics,natural=score(gs,width,labels,rh,rw);assert abs(val-trace[-1]['worst'])<1e-6
    else:
        rng=np.random.default_rng(128001);width=14;labels=list(range(37));radius=.17;empty=np.full((36,1,rh,rw),-1.,dtype=np.float32)
        noise=gaussian_filter(rng.normal(size=empty.shape),sigma=(0,0,4.,3.));noise/=noise.std(axis=(2,3),keepdims=True);current=empty+1.7*noise.astype(np.float32)+1.
        current[:,:,[0,-1],:]=-3;current[:,:,:,[0,-1]]=-3;gs=geometry(current,width);assert gs is not None
        val,metrics,natural=score(gs,width,labels,rh,rw);trace=[dict(step=0,reason='restore nonempty feasibility from jointly empty',worst=val,metrics=metrics,natural=natural,width=width,radius=radius)];print('initial',val,metrics,flush=True);save(out,current,labels,width,trace,gs)
    for epoch in range(len(trace)-1,end):
        t0=time.monotonic();v=torch.tensor(current,requires_grad=True);sigma=max(.65,2.2*(1-epoch/TOTAL));opt=torch.optim.Adam([v],lr=radius)
        for inner in range(8):
            opt.zero_grad();loss,*_=merit(torch.sigmoid(v/.22),width,labels);loss.backward()
            with torch.no_grad():v.grad.copy_(torch.tensor(gaussian_filter(v.grad.numpy(),sigma=(0,0,sigma,sigma))))
            opt.step()
            with torch.no_grad():v.clamp_(-3,3);v[:,:,[0,-1],:]=-3;v[:,:,:,[0,-1]]=-3
        p=v.detach().numpy();accepted=False;trials=[]
        for scale in [1.,.5,.25,.125]:
            q=current+(p-current)*scale;g=geometry(q,width)
            if g is None:trials.append({'scale':scale,'reason':'geometry'});continue
            nv,nm,nn=score(g,width,labels,rh,rw);trials.append({'scale':scale,'worst':nv,'metrics':nm})
            if nv<val-1e-5 and all(nm[k]<=max(metrics[k]+.035,nv) for k in nm):
                current=q;gs=g;val,metrics,natural=nv,nm,nn;accepted=True;break
        radius=min(.26,radius*1.07) if accepted else max(.035,radius*.65)
        if epoch%3==0:
            for w in [width-1,width+1]:
                if w<10 or w>16:continue
                g=geometry(current,w);nv,nm,nn=score(g,w,labels,rh,rw);trials.append({'width':w,'worst':nv,'metrics':nm})
                if nv<val-1e-5 and all(nm[k]<=max(metrics[k]+.025,nv) for k in nm):width=w;gs=g;val,metrics,natural=nv,nm,nn;break
            with torch.no_grad():
                _,n=families(raster(gs,width,rh,rw),width,labels);cost=context_cost(n)
                for inds,grams in [(range(26),LETTER),(range(26,36),NUMBER)]:
                    base=natural_score(cost,labels,grams)
                    for i,j in itertools.combinations(inds,2):
                        perm=labels.copy();perm[i],perm[j]=perm[j],perm[i];z=natural_score(cost,perm,grams)
                        if z<base-1e-8:labels=perm;base=z
                natural=[natural_score(cost,labels,g) for g in (LETTER,NUMBER)]
        trace.append(dict(step=epoch+1,accepted=accepted,width=width,worst=val,metrics=metrics,natural=natural,radius=radius,trials=trials));save(out,current,labels,width,trace,gs);print(epoch+1,accepted,round(val,5),width,round(time.monotonic()-t0,2),flush=True)
    (out/'fixture.json').write_text(json.dumps({'factorization_error':fixture(),'seed':128001,'planned_steps':TOTAL})+'\n');print('finished',val,metrics,natural,flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('out',type=Path);p.add_argument('--end',type=int,required=True);a=p.parse_args();a.out.mkdir(exist_ok=True,parents=True);run(a.out,a.end)
