"""Active optical counterexamples for joint differentiable proposals.

Selection prioritizes a bounded working set, not acceptance. The independent
native oracle still evaluates every condition. Proposal interpolation and
frozen adversarial masks are not certificates.
"""
from collections import defaultdict
import math
import numpy as np
import torch as T
from torch.nn import functional as F
import context as contexts
from test_native_attenuation import OFFSETS


def select_cuts(res,evidence,limit=24):
    groups=defaultdict(list)
    for e in evidence:
        key=e['key'];v=res[key]
        if v is not None and v<=0:continue
        kind=key.split('/')[0];priority=float(e['distance']) if 'distance' in e else float(e['lower']);groups[kind].append((priority,key,e))
    return [e for kind in sorted(groups) for _,_,e in sorted(groups[kind],key=lambda x:(x[0],x[1]))[:limit]]


def shift(a,dx,dy):
    if not dx and not dy:return a
    h,w=a.shape[-2:];mat=a.new_tensor([[1.,0.,-2*dx/w],[0.,1.,-2*dy/h]])[None].expand(len(a),2,3)
    return F.grid_sample(a[:,None],F.affine_grid(mat,(len(a),1,h,w),align_corners=False),align_corners=False)[:,0]


def render(a,scale,k):
    x=F.interpolate(a[:,None],scale_factor=scale,mode='bilinear',align_corners=False)[:,0] if scale!=1 else a
    dx,dy=OFFSETS[k];return shift(x,-dx*scale,-dy*scale)


def gaussian(a,sigma):
    r=round(4*sigma);x=T.arange(-r,r+1,dtype=a.dtype,device=a.device);k=T.exp(-.5*(x/sigma)**2);k/=k.sum()
    return F.conv2d(F.conv2d(a[:,None],k.reshape(1,1,1,-1),padding=(0,r)),k.reshape(1,1,-1,1),padding=(r,0))[:,0]


def position_loss(a,i,j,sigma,position,scale):
    q=F.pad(a,(8*scale,8*scale,8*scale,8*scale));u=gaussian(q[[i,j]],sigma);t=F.normalize(u.flatten(1),dim=1).reshape_as(u);c=gaussian((t[0]-t[1])[None],sigma)[0];x,y=position;v=shift(q[i:i+1],x*scale,y*scale)[0]
    # Exact fractional deletion for the current surrogate raster; detach only
    # the selected adversary, not the template or retained-ink derivatives.
    with T.no_grad():
        c0=c.flatten();q0=v.flatten();order=T.argsort(c0,descending=True,stable=True);m=q0[order];b=.025*q0.sum();d=T.minimum((b-T.cumsum(m,0)+m).clamp_min(0),m)*(c0[order]>0);ratio=T.zeros_like(q0);ratio[order]=T.where(m>0,d/m.clamp_min(1e-12),T.zeros_like(m));ratio=ratio.reshape_as(v)
    margin=((v*(1-ratio))*c).sum()/u[0].norm().clamp_min(1e-6)
    return T.exp(-margin.clamp(-2,2)*6)


def triplet(a,labels,scale,sigma,mode='global',offset=0):
    q=T.cat((a,T.zeros_like(a[:1])));w=a.shape[-1];pad=math.ceil(4*sigma+4*scale);l,c,r=[q[x:x+1] for x in labels];l=F.pad(l,(pad,2*w+pad,pad,pad));c=F.pad(c,(w+pad,w+pad,pad,pad));r=F.pad(r,(2*w+pad,pad,pad,pad));dy,dx=contexts.OFFSETS[offset]
    z=shift(l+c+r,dx*scale,dy*scale) if mode=='global' else l+shift(c,dx*scale,dy*scale)+r
    return F.normalize(gaussian(z,sigma).flatten(),dim=0,eps=1e-12)


def loss(a,cuts):
    if not cuts:return a.new_zeros(())
    n=len(a);cache={};values=[]
    for e in cuts:
        fields=e['key'].split('/');kind=fields[0];scale,k=int(fields[1]),int(fields[2]);sig=float(fields[3])*scale
        if (scale,k) not in cache:cache[scale,k]=render(a,scale,k)
        b=cache[scale,k]
        if kind=='position':
            i,j=map(int,fields[4:]);values.append(position_loss(b,i,j,sig,e['position'],scale));continue
        if kind=='context':
            mode=fields[4];i,j=map(int,fields[5:]);l,r,x,y=e['witness'];u=triplet(b,[l,i,r],scale,sig,mode,x);v=triplet(b,[l,j,r],scale,sig,mode,y)
        elif kind in ('trigram','digits'):
            q=int(fields[4]);r=e['rival'];size=10 if kind=='digits' else n+1;start=26 if kind=='digits' else 0
            u=triplet(b,[int(x)+start for x in np.unravel_index(q,(size,)*3)],scale,sig);v=triplet(b,[int(x)+start for x in np.unravel_index(r,(size,)*3)],scale,sig)
        else:raise ValueError('unrecognized optical cut')
        values.append((u*v).sum().clamp(0,1).pow(4))
    z=T.stack(values);return z.mean()+z.max()
