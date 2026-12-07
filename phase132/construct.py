"""Joint exact finite topology transactions on a bounded unlabeled diagnostic set."""
import argparse,itertools,json,time,sys
from pathlib import Path
import numpy as np
import shapely as S
from shapely.geometry import Polygon
from shapely.affinity import scale as scale_geometry
from scipy.linalg import helmert
from scipy.ndimage import gaussian_filter, affine_transform, distance_transform_edt
from observer import *
from invariant import Equivalent

class Design:
    def __init__(self,n,w,samples=20):
        self.n=n;self.c=Canvas(w);self.o=SetObserver(self.c,samples);self.empty=Polygon();self.equiv=Equivalent()
    def measure(self,gs):
        m=self.o.evaluate([*gs,self.empty]);r=np.minimum(m[1,:self.n],m[3,:self.n]).min(1)
        # Robust structural/ownership margins share correspondence units. Native
        # and transform checks remain separate guard families, not weighted sums.
        merit=tuple(np.sort(self.equiv.matrix([*gs,self.empty])[:self.n].min(1)));guards=np.array([r.min(),m[2,:self.n].min()]);return merit,guards,m
    def valid(self,gs):return len(gs)==self.n and all(g.is_valid and self.c.domain.covers(g) for g in gs)
    def record(self,gs):
        merit,guard,m=self.measure(gs);return {'width':self.c.w,'merit':list(merit),'guards':guard.tolist(),'families':summarize(m,self.n),'normalized_geometry_worst':float(merit[0]),'topology':[[len(parts(g)),sum(len(p.interiors) for p in parts(g))] for g in gs]}
    def directions(self,phase):
        # Regular simplex in a shared low-frequency numerical basis; all rows
        # are coupled (zero-sum, equal-norm contrasts). No individual RNG fields.
        # Expand/refine frequency support across finite probes, not glyph families.
        n=self.n;h,w=self.c.shape;y=(np.arange(h)+.5)/h;x=(np.arange(w)+.5)/w
        modes=sorted(((i,j) for i in range(5) for j in range(5) if i+j),key=lambda z:((z[0]/self.c.h)**2+(z[1]/self.c.w)**2,z))
        inds=[modes[(k+phase//4)%len(modes)] for k in range(n-1)];B=np.array([np.cos(np.pi*i*y[:,None])*np.cos(np.pi*j*x[None]) for i,j in inds]);B/=np.linalg.norm(B.reshape(n-1,-1),axis=1)[:,None,None]
        Q=helmert(n,full=False).T.copy();ang=(phase+1)*np.pi*(np.sqrt(5)-1)/2
        for k in range(n-2):
            c,s=np.cos(ang*(k+1)),np.sin(ang*(k+1));a,b=Q[:,k].copy(),Q[:,k+1].copy();Q[:,k]=c*a-s*b;Q[:,k+1]=s*a+c*b
        f=np.einsum('ij,jkl->ikl',Q,B);assert np.max(abs(f.sum(0)))<1e-12
        f/=np.sqrt(np.mean(f*f,axis=(1,2)))[:,None,None];return f
    def patch_options(self,g,field,threshold=.5):
        p=self.c.region(field-threshold);return [p,*parts(p)] if len(parts(p))>1 else [p]
    def birth(self):
        empty=[self.empty]*self.n;assert all(g.is_empty for g in empty);base=self.measure(empty);best=None;trials=[]
        y,x=np.meshgrid((np.arange(self.c.shape[0])+.5)/self.c.shape[0]*2-1,(np.arange(self.c.shape[1])+.5)/self.c.shape[1]*2-1,indexing='ij');bar=.85*(x**8+y**8)
        for phase in range(4):
            f=self.directions(phase)
            for threshold in (.22,.48):
                options=[self.patch_options(g,z-bar,threshold) for g,z in zip(empty,f)]
                if any(all(p.is_empty for p in v) for v in options):continue
                # Each candidate birth is a complete all-identity transaction.
                # Retain distinct coherent alternatives; choose with the global objective.
                proposals=[[v[0] for v in options],[max(v[1:] or v,key=lambda p:p.area) for v in options]]
                for q in proposals:
                    if not self.valid(q) or any(g.is_empty for g in q):continue
                    v,guard,_=self.measure(q);trials.append({'phase':phase,'threshold':threshold,'worst':float(v[0]),'guards':guard.tolist()})
                    if min(guard)<=0 or v<=base[0]:continue
                    if best is None or v>best[0]:best=(v,q,guard,phase,threshold)
        if best is None:return empty,{'accepted':False,'trials':trials,'reason':'no joint birth improved empty state'}
        v,q,guard,p,t=best
        return q,{'accepted':True,'phase':p,'threshold':t,'trials':trials,'before':self.record(empty),'after':self.record(q)}
    def aligned(self,a,b):
        # Moment alignment only for proposal direction; not applied to observations.
        if not a.any() or not b.any():return b
        y,x=np.indices(a.shape);P=np.stack((y,x),-1)
        def moment(v):
            cen=(P*v[:,:,None]).sum((0,1))/v.sum();r=np.sqrt((((P-cen)**2).sum(2)*v).sum()/v.sum());return cen,r
        ca,ra=moment(a);cb,rb=moment(b);ratio=rb/max(ra,1e-9);return affine_transform(b,np.eye(2)*ratio,cb-ratio*ca,order=1,mode='constant')
    def edit(self,gs,guard,step):
        base,_,m=self.measure(gs);a=[self.c.raster(g) for g in gs]+[np.zeros(self.c.shape)];best=None;trials=[];directions=self.directions(step+8)
        active=np.argsort(self.equiv.matrix(gs).min(1))[:2];best_each=[None]*self.n
        for i in active:
            i=int(i);g=gs[i]
            # Complete-set active rival constraints, not reconstruction targets.
            rr=np.minimum(m[1,i],m[3,i]);rivals=np.argsort(rr)[:2];rival=np.mean([self.aligned(a[i],a[j]) for j in rivals],axis=0);diff=a[i]-rival
            # Coherent finite alternatives: signed rival mismatch and a coupled
            # numerical probe in the null space of the local active direction.
            options=[]
            for z in (diff,.65*diff+.35*directions[i]):
                for sigma in (1.2,.55):
                    f=gaussian_filter(z,sigma*self.c.scale);peak=abs(f).max()
                    if peak<1e-9:continue
                    for sign in (-1,1):
                        for p in parts(self.c.region(sign*f-.55*peak)):
                            q=g.union(p) if sign>0 else g.difference(p)
                            if not q.is_empty and q.is_valid and not q.equals(g):options.append((q,'add' if sign>0 else 'cut'))
            # Interior overlap has zero ordinary contrast gradient; finite cut
            # alternatives use the actual signed distance field there. No holes
            # or component counts are required or rewarded independently.
            inside=distance_transform_edt(a[i]>.5)/self.c.scale
            f=gaussian_filter(inside*(.35+.65*rival),.55*self.c.scale)
            for frac in (.36,.58,.78):
                for p in parts(self.c.region(f-frac*f.max())):
                    q=g.difference(p)
                    if not q.is_empty:options.append((q,'interior_cut'))
            # Finite boundary movement, gap closure, and restoration alternatives.
            for rad in (.55,1.15):
                for q,kind in ((g.buffer(rad).intersection(self.c.domain),'grow'),(g.buffer(-rad),'shrink'),(g.buffer(rad).buffer(-rad).intersection(self.c.domain),'bridge')):
                    if not q.is_empty and not q.equals(g):options.append((q,kind))
            # Explicit complete-component cut; retained separately from the best field patch.
            options.extend((g.difference(p),'cut_component') for p in parts(g) if len(parts(g))>1)
            seen=set();local=None
            for q,kind in options:
                key=S.to_wkb(q)
                if key in seen:continue
                seen.add(key);trial=list(gs);trial[i]=q
                if not self.valid(trial):continue
                v,b,_=self.measure(trial);ok=v>base and np.all(b>=guard-1e-10);trials.append({'identity':i,'kind':kind,'worst':float(v[0]),'guards':b.tolist(),'accepted_candidate':bool(ok)})
                if local is None or v>local[0]:local=(v,q,kind)
                if ok and (best is None or v>best[0]):best=(v,trial,i,kind)
            best_each[i]=local
        # The best locally proposed alternatives can also be a coupled move.
        q=[v[1] if v else g for v,g in zip(best_each,gs)]
        if self.valid(q):
            v,b,_=self.measure(q);ok=v>base and np.all(b>=guard-1e-10);trials.append({'identity':'all','kind':'coupled','worst':float(v[0]),'guards':b.tolist(),'accepted_candidate':bool(ok)})
            if ok and (best is None or v>best[0]):best=(v,q,'all','coupled')
        if best is None:return gs,{'accepted':False,'trials':trials}
        _,q,i,kind=best;return q,{'accepted':True,'identity':i,'operation':kind,'before':self.record(gs),'after':self.record(q),'trials':trials}

def save(out,gs,w,trace):
    (out/'design.json').write_text(json.dumps({'width':w,'regions':[S.to_geojson(g) for g in gs],'trace':trace},indent=2)+'\n')

def run(out,n,steps,design_cls=Design):
    if (out/'design.json').exists():
        j=json.loads((out/'design.json').read_text());d=design_cls(n,j['width']);gs=[S.from_geojson(g) for g in j['regions']];trace=j['trace'];guard=np.array(trace[0]['after']['guards']);assert len(gs)==n
    else:
        # Actual width candidates from the start, not a density claim.
        births=[]
        for w in (13,14,15):
            d=design_cls(n,w);p=out/f'birth_{w}.json'
            if p.exists():
                v=json.loads(p.read_text());gs=[S.from_geojson(g) for g in v['regions']];r=v['birth']
            else:
                gs,r=d.birth();p.write_text(json.dumps({'regions':[S.to_geojson(g) for g in gs],'birth':r},indent=2)+'\n')
            print('birth',w,r['accepted'],r.get('after',{}).get('merit'),flush=True);births.append((d,gs,r))
        feasible=[(d,gs,r) for d,gs,r in births if r['accepted']]
        if not feasible:
            (out/'birth_failure.json').write_text(json.dumps([r for _,_,r in births],indent=2)+'\n');return
        d,gs,r=max(feasible,key=lambda t:(t[2]['after']['merit'],-t[0].c.w));r['width_alternatives']=[{'width':a.c.w,'birth':dict(b)} for a,_,b in births];trace=[r];guard=np.array(r['after']['guards']);save(out,gs,d.c.w,trace)
    for k in range(len(trace)-1,steps):
        g,r=d.edit(gs,guard,k);trace.append(r);gs=g;save(out,gs,d.c.w,trace);print('edit',k,r['accepted'],d.record(gs)['merit'],flush=True)
        if not r['accepted']:break
    (out/'summary.json').write_text(json.dumps(d.record(gs),indent=2)+'\n')

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('out',type=Path);p.add_argument('--count',type=int,default=6);p.add_argument('--steps',type=int,default=4);p.add_argument('--coarse-replay',action='store_true');a=p.parse_args();a.out.mkdir(exist_ok=True,parents=True)
    if a.coarse_replay:run(a.out,a.count,a.steps)
    else:
        from multires import VerifiedDesign
        run(a.out,a.count,a.steps,VerifiedDesign)
