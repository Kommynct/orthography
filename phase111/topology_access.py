"""Analytic reachability controls, never alphabet seeds or synthesis."""
import argparse,json,sys,time
from pathlib import Path
import numpy as np
import shapely as S
from shapely import affinity as A
import torch as T
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'phase110'))
from contour_solver import Config,Contours,exact_coverage,crossing_penalty,filled


class Composed(Contours):
    def __init__(self,c):
        super().__init__(c)
        self.polarity=T.nn.Parameter(T.zeros_like(self.gate))

    def soft(self,temperature=.35,gate_temperature=.75):
        p=self.paths();q=p.roll(-1,2);d=q-p;g=self.grid
        v=g-p[...,None,:];t=(v*d[...,None,:]).sum(-1)/d.square().sum(-1)[...,None].clamp_min(1e-7)
        distance=(v-t.clamp(0,1)[...,None]*d[...,None,:]).square().sum(-1).clamp_min(1e-9).sqrt().amin(2)
        with T.no_grad():
            y=g[:,1];x=g[:,0];ay=p[...,1,None];by=q[...,1,None];ax=p[...,0,None];bx=q[...,0,None];den=by-ay
            safe=T.where(den.abs()>1e-8,den,T.ones_like(den));inside=(((ay>y)!=(by>y))&(x<(ax+(y-ay)*(bx-ax)/safe))).sum(2)%2
        mask=T.sigmoid((inside.to(p.dtype)*2-1)*distance/temperature)*(self.gate/gate_temperature).sigmoid()[...,None]
        z=T.zeros_like(mask[:,0]);ink=self.polarity.sigmoid()
        for i in range(mask.shape[1]):z=z*(1-mask[:,i])+ink[:,i,None]*mask[:,i]
        return z.reshape(-1,self.config.height,self.config.width)

    def native(self):
        rings=self.native_paths().numpy();g=self.gate.detach().numpy()>=0;pol=self.polarity.detach().numpy()>=0
        out=[]
        for p,m,b in zip(rings,g,pol):
            z=S.Polygon()
            for r,active,add in zip(p,m,b):
                if active:
                    q=filled([r],evenodd=True)
                    z=z.union(q) if add else z.difference(q)
            out.append(z)
        return out


def targets(seed):
    rng=np.random.default_rng(seed);w=float(rng.uniform(2.6,3.3));l=float(rng.uniform(10.5,12.0));v=float(rng.uniform(12,16));cross=S.box(-l/2,-w/2,l/2,w/2).union(S.box(-w/2,-v/2,w/2,v/2));tee=S.box(-l/2,3,l/2,3+w).union(S.box(-w/2,-v/2,w/2,3+w));loop=S.box(-4.5,-6,4.5,6).difference(S.box(-4.5+w,-6+w,4.5-w,6-w));poly=S.Polygon([(-3,-6),(3,-5),(4,1),(1,6),(-4,3),(-4,-2)])
    return [A.translate(A.rotate(p,float(rng.uniform(-12,12)),origin=(0,0)),7.5,14.5) for p in (cross,tee,loop,poly)]


def topology(q):
    parts=list(q.geoms) if q.geom_type=='MultiPolygon' else ([] if q.is_empty else [q])
    return [len(parts),sum(len(p.interiors) for p in parts)]


def composition_oracle():
    a=S.box(1,4,12,7);b=S.box(5,0,8,13);r=S.box(2,2,12,12);h=S.box(4,4,8,8);cut=S.box(6,0,8,14)
    z=a.union(b);x=a.symmetric_difference(b);assert z.area==a.area+b.area-9 and x.area==z.area-9 and topology(z)==[1,0] and topology(x)==[4,0]
    assert r.difference(h).area==84 and topology(r.difference(h))==[1,1]
    assert topology(r.difference(cut))==[2,0]
    return {'union_area':z.area,'xor_area':x.area,'union_topology':topology(z),'xor_topology':topology(x),'hole_and_cut_pass':True}


def run(seed,mode,steps=96):
    c=Config(identities=4,rings=3,vertices=9,seed=seed,lr=.055,warmup=24)
    model=Composed(c) if mode=='boolean' else Contours(c);assert all(q.is_empty for q in model.native())
    opt=T.optim.Adam(model.parameters(),lr=c.lr);target=targets(seed);a=T.tensor(exact_coverage(target,c),dtype=T.float32);mass=a.sum((1,2));trace=[]
    for k in range(steps):
        hard=k>=c.warmup
        if hard:
            with T.no_grad():
                j=model.gate.max(1).indices;model.gate[T.arange(4),j]=model.gate[T.arange(4),j].clamp(min=.25)
        b=model.coverage(hard);loss=((a-b).square().sum((1,2))/mass).mean()
        if mode=='xor-penalty':loss=loss+8*crossing_penalty(model)
        opt.zero_grad();loss.backward();T.nn.utils.clip_grad_norm_(model.parameters(),5);opt.step()
        if k in (23,47,95):trace.append([k+1,float(loss.detach())])
    out=[]
    for name,p,q in zip(('cross','tee','loop','compact'),target,model.native()):
        intersection=p.intersection(q).area;union=p.union(q).area
        out.append({'target':name,'iou':intersection/union,'missed_ink':p.difference(q).area,'extra_ink':q.difference(p).area,'topology':topology(q),'target_topology':topology(p),'valid':q.is_valid and not q.is_empty,'target_wkt':p.wkt,'output_wkt':q.wkt})
    return {'seed':seed,'mode':mode,'steps':steps,'rows':out,'loss_trace':trace}

if __name__=='__main__':
    T.set_num_threads(1);p=argparse.ArgumentParser();p.add_argument('seed',type=int);p.add_argument('mode',choices=('xor-penalty','xor','boolean'));args=p.parse_args();t=time.monotonic();z=run(args.seed,args.mode);z['oracle']=composition_oracle();z['seconds']=time.monotonic()-t;print(json.dumps(z,allow_nan=False))
