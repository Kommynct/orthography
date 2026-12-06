"""Bound fixed-budget identity margins over a continuous translation box.

At each center, the optimal fractional deletion dual multiplier is a valid
multiplier everywhere in that box. Bound its weighted native pixel integral
by exactly partitioning source pixels into regions of reachable neighbors.
"""
import numpy as np
import shapely as S
from shapely import affinity as A
from test_native_attenuation import cover,CELL


def dual(q,c,budget):
    q=np.asarray(q,float).ravel();c=np.asarray(c,float).reshape(-1,len(q));B=float(budget)
    if B<0 or np.any(q<0) or not np.isfinite(c).all():raise ValueError('invalid dual data')
    order=np.argsort(-c,axis=1,kind='stable');v=np.take_along_axis(c,order,axis=1);m=q[order];running=np.cumsum(m,axis=1)
    k=np.sum(running<B,axis=1).clip(0,len(q)-1);lam=np.maximum(v[np.arange(len(c)),k],0.)
    # If all capacity is removed lambda=0 is optimal.
    if B>=q.sum():lam[:]=0.
    value=np.minimum(c,lam[:,None])@q-lam*B
    return value,lam


def partition(p,q,hx,hy,scale,offset):
    """Sparse exact area of the nine source subregions per occupied pixel."""
    h,w=q.shape;pitch=1/scale
    if min(hx,hy)<0 or max(hx,hy)>pitch/2:raise ValueError('unsupported box halfwidth')
    y,x=np.nonzero(q>0);px=x*pitch+offset[0];py=y*pitch+offset[1]
    xs=(0,hx,pitch-hx,pitch);ys=(0,hy,pitch-hy,pitch);mass=[];neigh=[]
    S.prepare(p)
    for iy in range(3):
        for ix in range(3):
            if xs[ix+1]<=xs[ix] or ys[iy+1]<=ys[iy]:continue
            box=S.box(px+xs[ix],py+ys[iy],px+xs[ix+1],py+ys[iy+1]);inside=S.covers(p,box);touch=S.intersects(p,box)&~inside;v=inside.astype(float)*(xs[ix+1]-xs[ix])*(ys[iy+1]-ys[iy]);v[touch]=S.area(S.intersection(p,box[touch]));v*=scale**2
            ids=np.flatnonzero(v>0)
            if not len(ids):continue
            dx=(0,-1) if ix==0 else (0,1) if ix==2 else (0,);dy=(0,-1) if iy==0 else (0,1) if iy==2 else (0,)
            idx=[]
            for a in dy:
                for b in dx:
                    yy=y[ids]+a;xx=x[ids]+b
                    if np.any((yy<0)|(yy>=h)|(xx<0)|(xx>=w)):raise ValueError('transport beyond padded canvas')
                    idx.append(yy*w+xx)
            mass.append(v[ids]);neigh.append(np.array(idx))
    if abs(sum(float(v.sum()) for v in mass)-float(q.sum()))>1e-8*max(1.,float(q.sum())):raise ValueError('transport mass mismatch')
    return mass,neigh


def enclosure(p,c,budget,half,scale,offset=(0.,0.)):
    q=cover([p],scale,offset)[0];c=np.asarray(c,float).reshape(-1,q.size);value,lam=dual(q,c,budget);m,idx=partition(p,q,*half,scale,offset);lower=-lam*budget
    for v,j in zip(m,idx):
        weights=c[:,j].min(axis=1);lower+=np.minimum(weights,lam[:,None])@v
    if np.any(lower>value+1e-8):raise ValueError('lower above center')
    return np.minimum(lower,value),value


def adaptive(p,c,budget,scale,offset=(0.,0.),limit=256):
    """Only unresolved constraints trigger children. Every leaf covers its box."""
    c=np.asarray(c,float);n=len(c);upper=np.full(n,np.inf);best_lower=np.full(n,np.inf);sample_at=np.zeros((n,2));count=0;unresolved=0;stack=[(0.,0.,.25,.25,np.arange(n))]
    while stack:
        x,y,hx,hy,ids=stack.pop();shifted=A.translate(p,x,y);lo,hi=enclosure(shifted,c[ids],budget,(hx,hy),scale,offset);count+=1
        better=hi<upper[ids];upper[ids[better]]=hi[better];sample_at[ids[better]]=[x,y]
        # A negative center is a constructive failure; retain its lower bound.
        done=(lo>0)|(upper[ids]<=0)|(count+len(stack)+2>limit)
        best_lower[ids[done]]=np.minimum(best_lower[ids[done]],lo[done]);remaining=ids[~done]
        if len(remaining):
            if hx>=hy:
                hx/=2;stack.extend(((x-hx,y,hx,hy,remaining),(x+hx,y,hx,hy,remaining)))
            else:
                hy/=2;stack.extend(((x,y-hy,hx,hy,remaining),(x,y+hy,hx,hy,remaining)))
    return {'lower':best_lower.tolist(),'upper':upper.tolist(),'sample_at':sample_at.tolist(),'cells':count,'unresolved':int(np.sum((best_lower<=0)&(upper>0)))}
