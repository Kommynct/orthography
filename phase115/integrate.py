"""Nonqualifying all-36 physical-observer/free-curve integration diagnostic."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import sys
import time
import numpy as np
from scipy.ndimage import map_coordinates
from scipy.special import ndtr
import shapely as S
from shapely import affinity as A
from shapely.geometry import Polygon
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'phase112'),str(ROOT/'phase114')]
from signed_region import Native, polygonal
from joint_exchange import finite_trial
import curve_regions as C

N=36
CH='abcdefghijklmnopqrstuvwxyz0123456789'
PITCH=29
SIGMA=1.
CONDITIONS=(.20,.40,.80)
FLAT=.005
SEED=115001


def radial(f):
    return 373.08*(1/np.cosh((f/4.1726)**.7786)-.8493/np.cosh(f/1.3625))


def transfer(h,w,angular):
    # Pad sufficiently to avoid adjacent copies influencing the small cell.
    dy=np.fft.fftfreq(h,d=angular/PITCH)[:,None]
    dx=np.fft.fftfreq(w,d=angular/PITCH)[None,:]
    f=np.hypot(dx,dy)
    oblique=1-(1-np.exp(-np.maximum(0,f-3.48)/13.57))*np.sin(2*np.arctan2(dy,dx))**2
    return radial(f)*oblique/217.3*(60*angular/PITCH)


def distance2(x):
    g=x@x.T
    return np.maximum(0,g.diagonal()[:,None]+g.diagonal()[None,:]-2*g)


class Physical:
    def __init__(self,w,conditions=CONDITIONS):
        self.w=w
        self.pad=16
        self.filters=[transfer(PITCH+2*self.pad,w+2*self.pad,a) for a in conditions]

    def responses(self,x,h):
        x=np.pad(x,((0,0),(self.pad,self.pad),(self.pad,self.pad)))
        return np.fft.ifft2(np.fft.fft2(x,axes=(-2,-1))*h,axes=(-2,-1)).real.reshape(len(x),-1)

    def adjoint(self,x,h):
        q=np.fft.ifft2(np.fft.fft2(x.reshape(-1,*h.shape),axes=(-2,-1))*h,axes=(-2,-1)).real
        return q[:,self.pad:-self.pad,self.pad:-self.pad]

    def rows(self,x):
        x=np.concatenate((x,np.zeros_like(x[:1])))
        rows=[]
        for h in self.filters:
            v=self.responses(x,h)
            d=distance2(v)
            p=.5*np.exp(-d/(8*SIGMA**2));np.fill_diagonal(p,0.)
            rows.append((v,d,p,p.sum(1),p[26:36,26:36].sum(1)))
        return rows

    def merit(self,x):
        rows=self.rows(x)
        return (max(float(r[3].max()) for r in rows),max(float(r[4].max()) for r in rows),float(np.mean([r[3].mean() for r in rows])))

    def value_gradient(self,x):
        rows=self.rows(x)
        worst=max(float(r[3].max()) for r in rows)
        grad=np.zeros_like(x);active=0
        for h,(v,d,p,risks,num) in zip(self.filters,rows):
            ids=np.flatnonzero(np.abs(risks-worst)<1e-12)
            if not len(ids):continue
            # d(sum_j .5 exp(-Dij² / 8σ²))/d template vector.
            m=np.zeros_like(p);m[ids]=p[ids]
            m=(m+m.T)/(4*SIGMA**2)
            g=m@v-m.sum(1)[:,None]*v
            grad+=self.adjoint(g[:-1],h);active+=len(ids)
        return worst,grad/active


def encode(curves):
    return [[[[[bool(c),v.tolist()] for c,v in r] for r in part] for part in g] for g in curves]


def decode(raw):
    return [[[[ (bool(c),np.asarray(v,dtype=float)) for c,v in r] for r in part] for part in g] for g in raw]


def curves_of(g,tol=.05):
    q,_=C.safe_fit(g,tol,FLAT)
    # A straight segment is a special cubic, not a permanently locked shape family.
    return [[[(True,c) for _,c in r] for r in p] for p in q]


def regions(curves,tol=FLAT):
    return tuple(C.region(q,tol) for q in curves)


def valid(gs,w):
    dom=S.box(0,0,w,PITCH)
    return all(g.is_valid and (g.is_empty or g.difference(dom).area<=1e-9) for g in gs)


def raster(native,gs):
    return np.stack([native.render(g) for g in gs])


def score(native,gs):
    return (*Physical(native.w).merit(raster(native,gs)),native.w)


def transaction(state,iteration):
    w,curves=state;native=Native(w,PITCH);op=Physical(w)
    gs=regions(curves);base=raster(native,gs)
    current=(*op.merit(base),w);best=current;out=curves
    records=[]
    delta=finite_trial(base,op.value_gradient,SEED+iteration,steps=6)
    peak=float(np.abs(delta).max())
    if peak>0:
        for points,triangles in native.meshes[:2]:
            fields=[map_coordinates(d,[points[:,1]-.5,points[:,0]-.5],order=1,mode='nearest',prefilter=False) for d in delta]
            for frac in (.5,.25,.1):
                row={'kind':'surgery','mesh':len(points),'fraction':frac};records.append(row)
                q=tuple(polygonal(g.union(native.region(points,triangles,v,peak*frac)).difference(native.region(points,triangles,-v,peak*frac))) for g,v in zip(gs,fields))
                if not valid(q,w):row['reject']='invalid polygon';continue
                # Preserve unchanged curves, including their handles, rather than refitting them.
                cv=[]
                try:
                    for old,oldg,newg in zip(curves,gs,q):
                        cv.append(old if oldg.equals(newg) else curves_of(newg))
                    fresh=regions(cv);fine=regions(cv,FLAT/4)
                except (ValueError,S.errors.GEOSException) as e:row['reject']=str(e);continue
                if not valid(fresh,w) or not valid(fine,w) or any(C.topology(a)!=C.topology(b) for a,b in zip(q,fine)):
                    row['reject']='invalid curve topology or extent';continue
                # Refit may have tiny excursions at the cell boundary; no silent clipping.
                v=(*op.merit(raster(native,fresh)),w);row['merit']=v
                if v<best:out,best=cv,v;row['accepted_best']=True
    # All identities' actual shared knots and free handles update simultaneously.
    ts=[C.tessellate(q,FLAT) for q in out];gs=regions(out);x=raster(native,gs)
    _,weight=op.value_gradient(x)
    grad=[C.gradient(native,q,t,v) for q,t,v in zip(out,ts,weight)]
    scale=max((float(np.linalg.norm(v,axis=1).max()) for g in grad for p in g for r in p for v in r),default=0.)
    if scale>0:
        for j in range(8):
            cv=[C.displaced(q,d,-.5/(scale*2**j)) for q,d in zip(out,grad)]
            row={'kind':'curve','halvings':j};records.append(row)
            q=regions(cv);fine=regions(cv,FLAT/4)
            if not valid(q,w) or not valid(fine,w) or any(C.topology(a)!=C.topology(b) for a,b in zip(gs,fine)):
                row['reject']='invalid curve topology or extent';continue
            v=(*op.merit(raster(native,q)),w);row['merit']=v
            if v<best:out,best=cv,v;row['accepted_best']=True;break
    # Free subdivision changes no ideal continuous curve; offers new handles.
    if iteration%2==1:
        cv=[]
        for g in out:
            cv.append([[[piece for _,c in r for piece in [(True,v) for v in C.split(c)]] for r in p] for p in g])
        q=regions(cv);fine=regions(cv,FLAT/4)
        row={'kind':'subdivision'};records.append(row)
        if valid(q,w) and valid(fine,w) and all(C.topology(a)==C.topology(b) for a,b in zip(regions(out),fine)):
            v=(*op.merit(raster(native,q)),w);row['merit']=v
            if v<=best:out,best=cv,v;row['accepted_best']=True
    # Width changes scale the entire set. Compare at the same angular pitch.
    ow=w;old=out
    for width in (14,16):
        if width==ow:continue
        cv=[[[[(c,v*np.array([width/ow,1.])) for c,v in r] for r in p] for p in g] for g in old]
        q=regions(cv);fine=regions(cv,FLAT/4);row={'kind':'advance','width':width};records.append(row)
        if not valid(q,width) or not valid(fine,width):row['reject']='invalid width transform';continue
        v=score(Native(width,PITCH),q);row['merit']=v
        if v<best:w,out,best=width,cv,v;row['accepted_best']=True
    # Assignments only affect the separate digit-only condition, not all-rival geometry.
    native=Native(w,PITCH);op=Physical(w);x=raster(native,regions(out))
    rr=op.rows(x);risk=np.max([r[4] for r in rr],axis=0);i=26+int(np.argmax(risk))
    for j in range(26):
        y=x.copy();y[[i,j]]=y[[j,i]]
        v=(*op.merit(y),w)
        if v<best:
            cv=list(out);cv[i],cv[j]=cv[j],cv[i];out,x,best=cv,y,v
            records.append({'kind':'mapping','swap':[i,j],'merit':v,'accepted_best':True})
    assert best<=current and valid(regions(out),w)
    return (w,out),{'iteration':iteration,'before':current,'after':best,'records':records,'nonempty':sum(not g.is_empty for g in regions(out)),'segments':sum(len(r) for g in out for p in g for r in p)}


def checkpoint(path,w,curves,trace):
    data={'protocol':'phase115-v1','seed':SEED,'width':w,'pitch':PITCH,'iteration':len(trace),'curves':encode(curves),'trace':trace}
    tmp=path.with_suffix('.tmp');tmp.write_text(json.dumps(data,separators=(',',':'),allow_nan=False)+'\n');os.replace(tmp,path)


def oracles():
    from scipy.optimize import minimize_scalar
    p=minimize_scalar(lambda f:-radial(f),bounds=(0,30),method='bounded');peak=float(p.x);gain=float(radial(peak))
    assert abs(peak-3.45)<.01 and abs(gain-217.3)<.1,(peak,gain)
    rng=np.random.default_rng(SEED);x=rng.uniform(.1,.9,(N,PITCH,15));d=rng.normal(size=x.shape);d/=np.linalg.norm(d)
    op=Physical(15);v,g=op.value_gradient(x);eps=1e-5
    num=(op.value_gradient(x+eps*d)[0]-op.value_gradient(x-eps*d)[0])/(2*eps);ana=float(np.sum(g*d))
    assert abs(ana-num)<1e-7,(ana,num)
    # For two equal-prior templates the analytic and shared Gaussian-score decision agree.
    a=rng.normal(size=(2,12));D=float(np.linalg.norm(a[0]-a[1]));z=a[0]+rng.normal(size=(200000,12));obs=float(np.mean(np.sum((z-a[1])**2,1)<np.sum((z-a[0])**2,1)));expect=float(ndtr(-D/2))
    return {'peak_cpd':peak,'peak_gain':gain,'risk_gradient_analytic':ana,'risk_gradient_finite':num,'risk_gradient_error':abs(ana-num),'two_template_error_mc':obs,'two_template_error_exact':expect}


def main():
    p=argparse.ArgumentParser();p.add_argument('checkpoint',type=Path);p.add_argument('--steps',type=int,default=1);p.add_argument('--oracle',action='store_true');a=p.parse_args()
    if a.oracle:print(json.dumps(oracles(),indent=2));return
    if a.checkpoint.exists():
        d=json.loads(a.checkpoint.read_text());assert d['protocol']=='phase115-v1' and d['seed']==SEED
        w,curves,trace=d['width'],decode(d['curves']),d['trace']
    else:w,curves,trace=15,[[] for _ in range(N)],[];checkpoint(a.checkpoint,w,curves,trace)
    for _ in range(a.steps):
        t=time.monotonic();(w,curves),row=transaction((w,curves),len(trace));trace.append(row);checkpoint(a.checkpoint,w,curves,trace)
        print(json.dumps({k:v for k,v in row.items() if k!='records'}),round(time.monotonic()-t,3),flush=True)

if __name__=='__main__':main()
