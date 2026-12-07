"""Bounded Phase133 coupled finite-region diagnostic, never production synthesis."""
import argparse, itertools, json, sys, time
from pathlib import Path
import numpy as np
import shapely as S
from shapely.geometry import Polygon
from shapely.affinity import affine_transform, rotate, scale
from scipy.linalg import helmert
from scipy.ndimage import gaussian_filter, distance_transform_edt
from events import EventObserver,moments,whiten
from observer import Canvas,SetObserver,parts,summarize,sequence


def encode(gs):return [S.to_geojson(g) for g in gs]
def decode(s):return [S.from_geojson(g) for g in s]

def spectral(c,n,mode,phase):
    # Coupled simplex contrasts in a progressively expanded continuous cosine basis.
    # All identities share coefficients; no independent random fields.
    y=(np.arange(c.shape[0])+.5)/c.shape[0];x=(np.arange(c.shape[1])+.5)/c.shape[1]
    freq=[(i,j) for i in range(mode+1) for j in range(mode+1) if i+j and (i/c.h)**2+(j/c.w)**2<=(mode/c.h)**2+(mode/c.w)**2]
    B=np.stack([np.cos(np.pi*i*y[:,None])*np.cos(np.pi*j*x[None]) for i,j in freq]);B/=np.linalg.norm(B.reshape(len(B),-1),axis=1)[:,None,None]
    rng=np.random.default_rng(133001+100*mode+phase);Q=np.linalg.qr(rng.standard_normal((len(B),n-1)))[0].T
    # Smaller modes explore coarse shape; larger modes expand admissible relations.
    f=np.einsum('ij,jk,klm->ilm',helmert(n,full=False).T,Q,B)
    f/=np.sqrt(np.mean(f*f,axis=(1,2))).mean();assert abs(f.sum(0)).max()<1e-10
    return f

class Design:
    def __init__(self,n,w):
        self.n=n;self.c=Canvas(w);self.ev=EventObserver();self.fine_ev=EventObserver(48,96)
        self.phys=SetObserver(self.c,24,transforms=False);self.fine_phys=SetObserver(Canvas(w,scale=4),64,transforms=False)
        self.blank=Polygon()
    def valid(self,gs):
        return len(gs)==self.n and all(g.is_valid and not g.is_empty and self.c.domain.covers(g) and g.geom_type in ('Polygon','MultiPolygon') for g in gs)
    def event(self,gs,fine=False):
        e=self.fine_ev if fine else self.ev
        m=e.matrix(gs)[1];return tuple(np.sort(m.min(1))),m
    def assess(self,gs):
        ev,mat=self.event(gs);fine,fmat=self.event(gs,True)
        merit=tuple(np.sort(np.minimum(mat.min(1),fmat.min(1))))
        if min(merit)<=0:return None
        # Geometric exact invariance check is separate from event decision.
        a=self.ev.affine_overlap(gs);aff=float(a.min())
        m=self.phys.evaluate([*gs,self.blank]);f=self.fine_phys.evaluate([*gs,self.blank]);n=self.n
        guard=[aff,*[float(q[k,:n].min()) for q in (m,f) for k in (1,2,3)]]
        return {'merit':list(merit),'guards':guard,'event_coarse':list(ev),'event_fine':list(fine),'affine_pair':list(map(int,np.unravel_index(a.argmin(),a.shape))),'coarse':summarize(m,n),'fine':summarize(f,n),'topology':[[len(parts(g)),sum(len(p.interiors) for p in parts(g))] for g in gs]}
    def birth(self):
        empty=[self.blank]*self.n;assert all(g.is_empty for g in empty)
        # No shapes are accepted until a complete coupled nonempty state is tested.
        y,x=np.meshgrid((np.arange(self.c.shape[0])+.5)/self.c.shape[0]*2-1,(np.arange(self.c.shape[1])+.5)/self.c.shape[1]*2-1,indexing='ij');bar=2.2*(x**8+y**8)
        trials=[];short=[]
        for mode in (2,3,4,5):
            for phase in range(3):
                f=spectral(self.c,self.n,mode,phase)
                for threshold in (.12,.40):
                    try:gs=[self.c.region(z-bar-threshold) for z in f]
                    except ValueError:continue
                    if not self.valid(gs):continue
                    p,_=self.event(gs);r={'mode':mode,'phase':phase,'threshold':threshold,'event':list(p)};trials.append(r)
                    if min(p)>0:short.append((p,gs,r))
        short.sort(key=lambda v:v[0],reverse=True);best=None
        for p,gs,r in short[:12]:
            try:a=self.assess(gs)
            except ValueError as e:r['failure']=str(e);continue
            r['verified']=a
            if a is None or min(a['guards'])<=0:continue
            if best is None or tuple(a['merit'])>tuple(best[0]['merit']):best=(a,gs,r)
        return best, trials
    def aligned(self,g,h):
        if h.is_empty:return h
        # Fit rival to target via affine-canonical alignment, used only as direction.
        a=whiten(g);b=whiten(h);best=None
        for f in (False,True):
            z=scale(b,-1,1,origin=(0,0)) if f else b
            for angle in range(0,360,15):
                q=rotate(z,angle,origin=(0,0));v=a.intersection(q).area/a.union(q).area
                if best is None or v>best[0]:best=(v,q)
        _,mu,cov=moments(g);v,U=np.linalg.eigh(cov);M=(U*np.sqrt(v))@U.T
        return affine_transform(best[1],[*M.ravel(),*mu])
    def options(self,gs,i,m,step):
        g=gs[i];a=self.c.raster(g);js=np.argsort(m[i])[:2];riv=np.mean([self.c.raster(self.aligned(g,gs[j])) for j in js],axis=0)
        diff=a-riv;seen=set()
        def emit(q,name):
            if q.is_empty or not q.is_valid or q.equals(g) or q.geom_type not in ('Polygon','MultiPolygon') or not self.c.domain.covers(q):return None
            k=S.to_wkb(q)
            if k in seen:return None
            seen.add(k);return q,name
        probes=spectral(self.c,self.n,3+step%3,step+5)[i]
        y,x=np.meshgrid((np.arange(self.c.shape[0])+.5)/self.c.shape[0]*2-1,(np.arange(self.c.shape[1])+.5)/self.c.shape[1]*2-1,indexing='ij');bar=1.5*(x**8+y**8)
        for z in (diff,diff+.5*probes,probes):
            for sig in (.55,1.1):
                f=gaussian_filter(z,sig*self.c.scale);peak=abs(f).max()
                if peak<=0:continue
                for sign in (-1,1):
                    for frac in (.45,.70):
                        try:p=self.c.region(sign*f-frac*peak-bar)
                        except ValueError:continue
                        for patch in parts(p):
                            q=g.union(patch) if sign>0 else g.difference(patch)
                            candidate=emit(q,'add' if sign>0 else 'cut')
                            if candidate is not None:yield candidate
        # Interior cuts explore a previously zero first-order response in shared ink.
        inside=distance_transform_edt(a>.5)/self.c.scale
        f=gaussian_filter(inside*(.25+.75*riv),.55*self.c.scale)
        for frac in (.35,.55,.72,.85):
            try:p=self.c.region(f-frac*f.max())
            except ValueError:continue
            for patch in parts(p):
                z=emit(g.difference(patch),'interior_cut')
                if z is not None:yield z
        for r in (.4,.8,1.3):
            for q,name in [(g.buffer(r).intersection(self.c.domain),'grow'),(g.buffer(-r),'shrink'),(g.buffer(r).buffer(-r).intersection(self.c.domain),'close'),(g.buffer(-r).buffer(r).intersection(self.c.domain),'open')]:
                z=emit(q,name)
                if z is not None:yield z
        for p in parts(g):
            z=emit(g.difference(p),'cut_component')
            if z is not None:yield z
    def edit(self,gs,base,guard,step):
        merit,m=self.event(gs);_,mf=self.event(gs,True);rank=np.minimum(m.min(1),mf.min(1));active=np.argsort(rank)[:2];short=[];trials=[]
        for i in active:
            for q,name in self.options(gs,int(i),m,step):
                z=list(gs);z[i]=q
                if not self.valid(z):continue
                try:p,_=self.event(z)
                except ValueError:continue
                r={'identity':int(i),'kind':name,'coarse':list(p)};trials.append(r)
                # Coarse ranking is only a pre-screen. Fine and all physical rows
                # are exact-tested before acceptance, not estimated from the coarse score.
                if p[0]>=base['merit'][0]-1e-10:short.append((p,z,r))
        short.sort(key=lambda v:v[0],reverse=True);best=None
        for _,z,r in short[:14]:
            try:a=self.assess(z)
            except ValueError as e:r['failure']=str(e);continue
            r['verified']=a
            if a is None:continue
            if tuple(a['merit'])<=tuple(base['merit']) or np.any(np.array(a['guards'])<guard-1e-10):continue
            if best is None or tuple(a['merit'])>tuple(best[0]['merit']):best=(a,z,r)
        return best,trials


def save(p,data):p.write_text(json.dumps(data,indent=2)+'\n')
def main():
    p=argparse.ArgumentParser();p.add_argument('out',type=Path);p.add_argument('stage',choices=['birth','edit','verify']);p.add_argument('--width',type=int,default=14);p.add_argument('--count',type=int,default=6);a=p.parse_args();a.out.mkdir(exist_ok=True,parents=True)
    if a.stage=='birth':
        d=Design(a.count,a.width);best,trace=d.birth();r={'width':a.width,'count':a.count,'trials':trace,'accepted':best is not None}
        if best:
            s,g,t=best;r.update(result=s,regions=encode(g),selected=t)
        save(a.out/f'birth_{a.width}.json',r);print(a.width,'birth',r.get('result',{}).get('merit'),r.get('result',{}).get('guards'),flush=True)
        return
    path=a.out/'design.json'
    if not path.exists():
        choices=[json.loads(q.read_text()) for q in a.out.glob('birth_*.json')];good=[q for q in choices if q['accepted']]
        if not good:raise RuntimeError('no verified joint birth')
        r=max(good,key=lambda q:(tuple(q['result']['merit']),-q['width']));v={'width':r['width'],'count':r['count'],'regions':r['regions'],'result':r['result'],'guard':r['result']['guards'],'trace':[]};save(path,v)
    else:v=json.loads(path.read_text())
    d=Design(v['count'],v['width']);g=decode(v['regions']);base=v['result'];guard=np.array(v['guard'])
    if a.stage=='edit':
        best,trials=d.edit(g,base,guard,len(v['trace']));r={'accepted':best is not None,'trials':trials}
        if best:
            s,g,t=best;v.update(result=s,regions=encode(g));r['selected']=t
        v['trace'].append(r);save(path,v);print('edit',len(v['trace']),r['accepted'],v['result']['merit'],v['result']['guards'],flush=True)
    else:
        # Independent finer sampling, not used in selection.
        e=EventObserver(72,144);m=e.matrix(g);o=SetObserver(Canvas(v['width'],scale=6),96,transforms=False);f=o.evaluate([*g,Polygon()]);save(a.out/'independent.json',{'event':m[1].min(1).tolist(),'fine':summarize(f,len(g)),'sequences':sequence([*g,Polygon()],Canvas(v['width'],scale=2))});print('verify done',flush=True)
if __name__=='__main__':main()
