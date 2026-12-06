"""Batched version of the same continuous support certificate.

All pruning uses the previous interval inequalities. A sparse source sample
may give a weaker lower bound, never a stronger one. Full samples certify
constructive witnesses. No comparison is accepted on search exhaustion.
"""
from heapq import heappush,heappop
from itertools import count
import numpy as np
from support_certificate import domain,linear,interval,compare as scalar,DIRECTIONS,SLACK


def representatives(x,n=24):
    if len(x)<=n:return x
    idx=[int(np.argmax(np.linalg.norm(x-x.mean(0),axis=1)))];d=np.sum((x-x[idx[0]])**2,axis=1)
    for _ in range(n-1):
        i=int(np.argmax(d));idx.append(i);d=np.minimum(d,np.sum((x-x[i])**2,axis=1))
    return x[idx]


def batch_enclosure(a,b,boxes,reflect,delta,ra,rb):
    q=np.asarray(boxes,float).copy();f=np.asarray(reflect,float);v=q.mean(2);h=(q[:,:,1]-q[:,:,0])*.5;s=v[:,1];c=np.cos(v[:,0])*s;d=np.sin(v[:,0])*s;m=np.stack((c,-f*d,d,f*c),axis=1).reshape(-1,2,2);motion=b.radius*(h[:,1]+q[:,1,1]*2*np.sin(h[:,0]/2));tol=delta*np.minimum(1.,q[:,1,1]);u=(b.hull[None]@m.transpose(0,2,1))@DIRECTIONS.T;mn,mx=u.min(1),u.max(1);r=tol+motion+SLACK;lo=np.maximum(a.minimum-mn,a.maximum-mx)-r[:,None];hi=np.minimum(a.minimum-mn,a.maximum-mx)+r[:,None];keep=np.all(lo<=hi,axis=1);q[:,2:,0]=np.maximum(q[:,2:,0],lo[:,[0,4]]-SLACK);q[:,2:,1]=np.minimum(q[:,2:,1],hi[:,[0,4]]+SLACK);keep&=np.all(q[:,:,0]<=q[:,:,1],axis=1);t=q[:,2:].mean(2);th=(q[:,2:,1]-q[:,2:,0])/2;mid=t@DIRECTIONS.T;span=th@abs(DIRECTIONS.T);keep&=np.all(mid-span<=hi+SLACK,axis=1)&np.all(mid+span>=lo-SLACK,axis=1)
    ids=np.flatnonzero(keep)
    if not len(ids):return []
    q,m,t,s,f,motion,tol,th=[x[ids] for x in (q,m,t,s,f,motion,tol,th)];rad=motion+np.linalg.norm(th,axis=1)
    x=(ra[None]-t[:,None])@m/(s[:,None,None]**2);y=rb[None]@m.transpose(0,2,1)+t[:,None];d1=b.tree.query(x)[0].max(1)*s-s*b.cover;d2=a.tree.query(y)[0].max(1)-a.cover;lower=np.maximum(0.,np.maximum(d1,d2)-rad-2*SLACK)
    # Sparse on-support points are enough for a rigorous lower bound. Only
    # investigate a constructive midpoint if every sparse point can be near.
    ids=np.flatnonzero(lower<=tol+SLACK)
    if not len(ids):return []
    q,m,t,s,f,rad,tol,lower,d1,d2=[x[ids] for x in (q,m,t,s,f,rad,tol,lower,d1,d2)];upper=np.full(len(q),np.inf)
    possible=np.flatnonzero(np.maximum(d1,d2)<=delta*np.minimum(1.,s)+SLACK)
    if len(possible):
        z=possible;x=(a.samples[None]-t[z,None])@m[z]/(s[z,None,None]**2);y=b.samples[None]@m[z].transpose(0,2,1)+t[z,None];v1=b.tree.query(x)[0].max(1)*s[z];v2=a.tree.query(y)[0].max(1);lower[z]=np.maximum(lower[z],np.maximum(0.,np.maximum(v1-s[z]*b.cover,v2-a.cover)-rad[z]-2*SLACK));upper[z]=np.maximum(v1+a.cover,v2+s[z]*b.cover)+SLACK
    return [(q[i],int(f[i]),float(lower[i]),float(upper[i]),m[i],t[i],float(tol[i])) for i in range(len(q)) if lower[i]<=tol[i]+SLACK]


def compare(a,b,delta,proposals=(),max_boxes=12000,batch=64):
    if delta<=0 or max_boxes<1 or batch<1:raise ValueError('bad request')
    d=domain(a,b,delta)
    if d is None or not len(d):return scalar(a,b,delta,proposals,max_boxes)
    best=float('inf');best_m=None;heap=[];serial=count();work=0;ra=representatives(a.samples);rb=representatives(b.samples)
    def update(m,t,hi):
        nonlocal best,best_m
        s=float(np.hypot(m[0,0],m[1,0]));u=hi/min(1.,s)
        if u<best:best=u;best_m=[*m.ravel(),*(t+a.center-m@b.center)]
    def result(status):return {'status':status,'upper':best if np.isfinite(best) else None,'matrix':None if best_m is None else list(map(float,best_m)),'boxes':work,'remaining':len(heap),'scope':'batched continuous similarity-domain support certificate'}
    for z in proposals:
        m=np.asarray(z[:4]).reshape(2,2);s=np.linalg.norm(m[:,0]);t=m@b.center+z[4:]-a.center
        if s>SLACK and np.max(abs(m.T@m-s*s*np.eye(2)))<=SLACK*max(1.,s*s):update(m,t,interval(a,b,m,t)[1])
    if best<=delta-SLACK:return result('witness')
    def add(q,f):
        nonlocal work
        work+=len(q)
        for x,g,lo,hi,m,t,tol in batch_enclosure(a,b,q,f,delta,ra,rb):
            update(m,t,hi);heappush(heap,(lo/max(min(1.,x[1,1]),SLACK),next(serial),x,g))
    q=[];f=[]
    for g in (1,-1):
        for l,r in zip(np.linspace(-np.pi,np.pi,17)[:-1],np.linspace(-np.pi,np.pi,17)[1:]):
            x=d.copy();x[0]=l,r;q.append(x);f.append(g)
    add(q,f)
    while heap and best>delta-SLACK and work+2<=max_boxes:
        q=[];f=[]
        for _ in range(min(len(heap),batch//2 or 1,(max_boxes-work)//2)):
            lo,_,x,g=heappop(heap);h=(x[:,1]-x[:,0])/2;k=int(np.argmax(h*np.array([b.radius*x[1,1],b.radius,1.,1.])));m=x[k].mean()
            if m==x[k,0] or m==x[k,1]:heappush(heap,(lo,next(serial),x,g));break
            u=x.copy();v=x.copy();u[k,1]=m;v[k,0]=m;q.extend((u,v));f.extend((g,g))
        if not q:break
        add(q,f)
    return result('witness' if best<=delta-SLACK else 'unknown' if heap else 'absent')
