"""Differentiable evaluation of the exact finite-grid contextual witness.
A witness is a constraint-generation direction, not a substitute for rescanning
all contexts on native geometry after a joint step."""
import sys
from pathlib import Path
import torch as T
import torch.nn.functional as F
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'phase100'))
import context as C

def basis(a,sigma,offsets=C.OFFSETS):
    n,h,w=a.shape;pad=int(np.ceil(4*sigma+max(abs(x) for p in offsets for x in p)*2+3));a=T.cat((a,T.zeros_like(a[:1])))
    slots=T.stack([F.pad(a,(pad+k*w,pad+(2-k)*w,pad,pad)) for k in range(3)]);H,W=slots.shape[-2:]
    r=int(4*sigma+.5);x=T.arange(-r,r+1,dtype=a.dtype,device=a.device);k=T.exp(-.5*(x/sigma)**2);k=k/k.sum();z=slots.reshape(-1,1,H,W);z=F.conv2d(z,k[None,None,None,:],padding=(0,r));z=F.conv2d(z,k[None,None,:,None],padding=(r,0));z=z.reshape(3,n+1,H,W)
    yy,xx=T.meshgrid(T.arange(H,dtype=a.dtype,device=a.device),T.arange(W,dtype=a.dtype,device=a.device),indexing='ij');out=[]
    for dy,dx in offsets:
        if dx==dy==0:out.append(z);continue
        grid=T.stack((2*(xx-dx)/(W-1)-1,2*(yy-dy)/(H-1)-1),-1);v=F.grid_sample(z.reshape(1,-1,H,W),grid[None],align_corners=True,padding_mode='zeros').reshape_as(z);out.append(v)
    return out

def margin(b,mode,i,j,w):
    l,r,u,v=map(int,w)
    def scene(t,k):
        if mode=='global':return b[k][0,l]+b[k][1,t]+b[k][2,r]
        if mode=='center':return b[0][0,l]+b[k][1,t]+b[0][2,r]
        raise ValueError('mode')
    a,c=scene(i,u),scene(j,v);a=a/a.norm().clamp_min(1e-15);c=c/c.norm().clamp_min(1e-15);return (a-c).square().sum()

def residuals(a,policy,witnesses,keys):
    bases={s:basis(a,s) for s in (1.2,2.5)};out=[]
    for key in keys:
        parts=key.split('/');kind,s,m=parts[:3];s=float(s);i=int(parts[3]);j=int(parts[4]) if kind=='optical' else len(a);floor=policy.optical_floors[s,m][0 if kind=='optical' else 1];out.append(1-margin(bases[s],m,i,j,witnesses[key])/floor)
    return T.stack(out)

def parity():
    rng=np.random.default_rng(101);a=rng.random((4,7,5));at=T.tensor(a,dtype=T.float64,requires_grad=True);out=[];maxerr=0.
    for s in (1.2,2.5):
        b=basis(at,s);exact=C.audit(a,s)
        for m,(d,w) in exact.items():
            for i in range(len(a)):
                for j in range(i+1,len(a)+1):
                    val=margin(b,m,i,j,w[i,j]);maxerr=max(maxerr,abs(float(val.detach())-d[i,j]));out.append(val)
    loss=T.stack(out).mean();g=T.autograd.grad(loss,at)[0];assert maxerr<1e-10 and T.isfinite(g).all() and g.norm()>0
    return {'witness_margin_error':maxerr,'gradient_norm':float(g.norm()),'witnesses':len(out)}
if __name__=='__main__':print(parity())
