"""Direct constraint-directed signed-region transactions, provisional diagnostics.
No precomputed glyph bank. Every edit is proposed against the current joint state.
The failed medial likelihood proxy is not an acceptance objective.
"""
import argparse,itertools,json,time,sys
from pathlib import Path
import numpy as np
import shapely as S
from shapely.geometry import Polygon,Point,LineString
from scipy.ndimage import distance_transform_edt, gaussian_filter,map_coordinates
from scipy.stats import qmc
from medial import ROOT,Canvas,parts,SetObserver,summarize,sequence,moments,whiten,graph,support

class Equiv:
    def __init__(self):
        self.cache={};self.pairs={};self.size=72;self.na=72;self.extent=5
        xy=(np.arange(self.size)+.5)*2*self.extent/self.size-self.extent;self.X,self.Y=np.meshgrid(xy,xy)
        r=(np.arange(36)+.5)*self.extent/36;theta=np.arange(self.na)*2*np.pi/self.na
        self.coords=np.stack(((r[:,None]*np.sin(theta)+self.extent)*self.size/(2*self.extent)-.5,(r[:,None]*np.cos(theta)+self.extent)*self.size/(2*self.extent)-.5));self.weight=np.sqrt(r[:,None]*self.extent/36*2*np.pi/self.na)
    def desc(self,g):
        k=S.to_wkb(g)
        if k not in self.cache:
            if g.is_empty:p=np.zeros((36,self.na))
            else:
                z=whiten(g);a=S.contains_xy(z,self.X,self.Y).astype(float);a=gaussian_filter(a,.15*self.size/(2*self.extent));p=map_coordinates(a,self.coords,order=1,mode='constant')*self.weight
            self.cache[k]=(np.fft.rfft(p,axis=-1),float((p*p).sum()))
        return k,self.cache[k]
    def distance(self,g,h):
        k,(a,n)=self.desc(g);l,(b,m)=self.desc(h)
        if (k,l) not in self.pairs:
            if g.is_empty or h.is_empty:d=0. if g.is_empty and h.is_empty else 1.
            else:
                c=max(np.fft.irfft((a*b.conj()).sum(0),n=self.na).max(),np.fft.irfft((a*b).sum(0),n=self.na).max());d=max(0.,(n+m-2*c)/max(n+m,1e-12))
            self.pairs[k,l]=self.pairs[l,k]=d
        return self.pairs[k,l]

class Direct:
    def __init__(self,n,w,seed=135001):
        self.n=n;self.c=Canvas(w);self.empty=Polygon();self.eq=Equiv();self.obs=SetObserver(self.c,n=20,transforms=False);self.rng=qmc.Halton(d=18,scramble=True,seed=seed);self.cache={};self.domain=S.box(.65,1.,w-.65,23.)
    def state(self,gs):
        k=tuple(S.to_wkb(g) for g in gs)
        if k in self.cache:return self.cache[k]
        m=self.obs.evaluate([*gs,self.empty]);live=np.array([not g.is_empty for g in gs]);idx=np.flatnonzero(live)
        if len(idx):
            physical=np.minimum(m[1,idx],m[3,idx]);native=m[2,idx];p=float(physical.min());v=float(native.min())
            # All current live identities, every rival including unfilled slots
            # and blank. Empty slots are violations of visibility, not shapes.
            a=np.array([[np.inf if i==j else self.eq.distance(gs[i],gs[j]) for j in idx] for i in idx]);e=float(a.min()) if len(idx)>1 else 1.
            near=np.sort(a.min(1)) if len(idx)>1 else np.array([1.]);ph=np.sort(physical.min(1));nn=np.sort(native.min(1));guards=np.array([p,v])
        else:
            a=np.empty((0,0));e=0.;near=np.array([0.]);ph=nn=np.array([0.]);guards=np.zeros(2)
        z={'live':int(live.sum()),'guards':guards,'eq':e,'near':near,'ph':ph,'nn':nn,'pairs':a,'idx':idx,'m':m};self.cache[k]=z;return z
    def key(self,z,mode='structure'):
        # Provisional restoration requires physically nonnegative live rows.
        # Then optimize all pair nearest rows, not standalone shape properties.
        return (z['live'],*z['near'],*z['ph']) if mode=='structure' else (z['live'],*z['ph'],*z['near'])
    def support_points(self,g):
        if g.is_empty:return None
        x=self.c.raster(g);mask=x>.5;dt=distance_transform_edt(np.pad(mask,1))[1:-1,1:-1]/self.c.scale
        if not mask.any():return None
        # Support from medial clearance, not selected endpoint/branch types.
        from scipy.ndimage import maximum_filter
        ridges=mask&(dt>=maximum_filter(dt,size=3)-1e-9);a=np.argwhere(ridges)
        if not len(a):a=np.argwhere(mask)
        p=(a[:,::-1]+.5)/self.c.scale;weights=dt[tuple(a.T)]**2;weights/=weights.sum();return p,np.cumsum(weights)
    def sweep(self,a,b,d,r0,r1,bend):
        # An arbitrary quadratic curve with free controls and varying support.
        # Region approximation by local convex hulls, no final stroke grammar.
        ab=b-a;length=np.linalg.norm(ab);normal=np.array([-ab[1],ab[0]])/max(length,1e-9);mid=(a+b)*.5+normal*bend*length;u=np.linspace(0,1,max(3,int(length/1.4)+2));p=(1-u[:,None])**2*a+2*u[:,None]*(1-u[:,None])*mid+u[:,None]**2*b;rad=(1-u)*r0+u*r1
        # Independent radial interpolation enables both constant and tapered boundaries.
        discs=[Point(*x).buffer(float(r),quad_segs=10) for x,r in zip(p,rad)];return S.union_all([*discs,*(discs[i].union(discs[i+1]).convex_hull for i in range(len(discs)-1))])
    def clip(self,g):
        q=g.intersection(self.domain);return S.orient_polygons(S.union_all(parts(q)))
    def patches(self,g,count,active_rival=None):
        w=self.c.w;supportp=self.support_points(g);out=[];seen=set()
        # Samples are continuous numerical perturbations of the CURRENT joint
        # state; no complete shape collection or historical seed is retained.
        for u in self.rng.random(count):
            l,t,r,b=self.domain.bounds
            p=np.array([l+(r-l)*(.1+.8*u[0]),t+(b-t)*(.1+.8*u[1])]);q=np.array([l+(r-l)*(.1+.8*u[2]),t+(b-t)*(.1+.8*u[3])]);rr=.7+2.2*u[4];ss=.7+2.2*u[5]
            if supportp is not None and u[6]<.72:
                pts,cum=supportp;p=pts[min(len(pts)-1,np.searchsorted(cum,u[7]))].copy()
            if not g.is_empty and active_rival is not None and not active_rival.is_empty and u[8]<.4:
                # Explore current overlapping or exclusive support; no target glyph reconstruction.
                ov=g.intersection(active_rival);ex=active_rival.difference(g);z=ov if u[9]<.5 else ex
                if not z.is_empty and z.area>1e-8:
                    a=z.representative_point();p=np.array([a.x,a.y])
            patch=self.sweep(p,q,None,rr,ss,(u[10]-.5)*1.35)
            if g.is_empty:
                # A joint signed finite birth may already contain a cut, or
                # an attached region. The candidate is judged as one transaction.
                h=patch
                if u[11]<.65:
                    p2=(p+q)*.5;z=np.array([l+(r-l)*u[12],t+(b-t)*u[13]]);p3=p2+(z-p2)*(.35+.65*u[14]);k=self.sweep(p2,p3,None,.7+2.8*u[15],.7+2.4*u[16],(u[17]-.5)*1.2)
                    h=h.union(k) if u[11]<.43 else h.difference(k)
            else:
                # Add/cut + compensated edits selected by current support.
                if u[11]<.38:h=g.union(patch)
                elif u[11]<.76:h=g.difference(patch)
                else:
                    a=g.buffer(.25+.8*u[12],quad_segs=8);h=a.difference(patch) if u[13]<.5 else a.union(patch)
            h=self.clip(h)
            if h.is_empty or not h.is_valid or h.equals(g) or h.area<2:continue
            k=S.to_wkb(h)
            if k not in seen:out.append(h);seen.add(k)
        # Adaptive exact topology alternatives from current medial clearance.
        if not g.is_empty:
            a=self.c.raster(g);dt=distance_transform_edt(np.pad(a>.5,1))[1:-1,1:-1]/self.c.scale
            loc=np.unravel_index(dt.argmax(),dt.shape);p=np.array([(loc[1]+.5)/self.c.scale,(loc[0]+.5)/self.c.scale]);rad=dt[loc]
            if rad>1.3:
                for x in (.45,.65,.85):
                    q=self.clip(g.difference(Point(*p).buffer(rad*x,quad_segs=20)))
                    if not q.is_empty and q.is_valid and not q.equals(g):out.append(q)
            for x in (.5,1.):
                for q in [g.buffer(x),g.buffer(-x),g.buffer(x).buffer(-x)]:
                    q=self.clip(q)
                    if q.is_valid and not q.is_empty and not q.equals(g):out.append(q)
        return out
    def report(self,gs):
        z=self.state(gs);return {'live':z['live'],'width':self.c.w,'eq':z['eq'],'guards':z['guards'].tolist(),'physical':summarize(z['m'],len(gs)),'near':z['near'].tolist(),'topology':[[len(parts(g)),sum(len(p.interiors) for p in parts(g))] for g in gs]}
    def step(self,gs,step,mode='structure',count=12):
        base=self.state(gs);basekey=self.key(base,mode);best=(basekey,gs,base,None);trials=0;valid=0
        # Full-set active constraints: choose all empty slots (joint birth) or
        # both sides of weakest active structural/physical pair.
        missing=[i for i,g in enumerate(gs) if g.is_empty]
        if missing:active=missing
        elif mode=='structure':
            i,j=np.unravel_index(base['pairs'].argmin(),base['pairs'].shape);active=[int(base['idx'][i]),int(base['idx'][j])]
        else:
            m=np.minimum(base['m'][1,:self.n],base['m'][3,:self.n]);i,j=np.unravel_index(m.argmin(),m.shape);active=[int(i)]+([int(j)] if j<self.n else [])
        proposal=list(gs);chosen=[]
        # Coordinate alternatives are compared on the entire state, and a
        # coupled block of the best directions is also checked exactly.
        for i in active:
            # During birth consider all candidates against every already-live
            # identity; after restoration both directions of active pair.
            r=None
            if not missing:
                if mode=='structure':r=gs[active[1] if i==active[0] else active[0]]
                else:
                    v=np.minimum(base['m'][1,i],base['m'][3,i]);j=v.argmin();r=gs[j] if j<self.n else None
            local=None
            for h in self.patches(gs[i],count,r):
                q=list(gs);q[i]=h;z=self.state(q);trials+=1
                if np.any(z['guards'] < -1e-9):continue
                if not missing:
                    # Separate family guard floors, not weighted compensation.
                    # The physical improvement mode may improve either guard,
                    # but must not weaken the existing geometric minimum.
                    if mode=='structure' and np.any(z['guards']<np.minimum(base['guards'],[.015,.012])-1e-9):continue
                    if mode=='physical' and z['eq']<base['eq']-1e-9:continue
                valid+=1;k=self.key(z,mode)
                if local is None or k>local[0]:local=(k,h)
                if k>best[0]:best=(k,q,z,i)
            if local:proposal[i]=local[1];chosen.append(i)
        # Exact all-state coordinated changes; no independent local acceptance.
        if chosen:
            z=self.state(proposal);trials+=1;k=self.key(z,mode)
            if np.all(z['guards']>=-1e-9) and (missing or (mode=='structure' and np.all(z['guards']>=np.minimum(base['guards'],[.015,.012])-1e-9)) or (mode=='physical' and z['eq']>=base['eq']-1e-9)) and k>best[0]:best=(k,proposal,z,chosen)
        return best[1],{'step':step,'mode':mode,'active':active,'trials':trials,'feasible':valid,'changed':best[3],'after':self.report(best[1])}

def save(path,gs,trace,w):
    p=path.with_suffix('.tmp');p.write_text(json.dumps({'width':w,'regions':[S.to_geojson(g) for g in gs],'trace':trace},indent=2)+'\n');p.replace(path)
def main():
    p=argparse.ArgumentParser();p.add_argument('out',type=Path);p.add_argument('--n',type=int,default=6);p.add_argument('--width',type=int,default=14);p.add_argument('--end',type=int,default=12);p.add_argument('--count',type=int,default=12);a=p.parse_args();a.out.mkdir(exist_ok=True,parents=True);f=a.out/'design.json';d=Direct(a.n,a.width)
    if f.exists():
        j=json.loads(f.read_text());gs=[S.from_geojson(g) for g in j['regions']];trace=j['trace'];assert len(gs)==a.n and j['width']==a.width
        d.rng.fast_forward(sum(r.get('qmc',0) for r in trace))
    else:gs=[d.empty]*a.n;trace=[]
    for i in range(len(trace),a.end):
        before=d.rng.num_generated;mode='structure' if i%3!=2 or any(g.is_empty for g in gs) else 'physical';gs,r=d.step(gs,i,mode,a.count);r['qmc']=d.rng.num_generated-before;trace.append(r);save(f,gs,trace,a.width);print(i,r['changed'],r['trials'],r['feasible'],r['after']['live'],round(r['after']['eq'],5),r['after']['guards'],flush=True)
if __name__=='__main__':main()
