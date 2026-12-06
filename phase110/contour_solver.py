"""Joint continuous contour proposal solver; native oracle owns feasibility.

Arbitrary ordered rings, even-odd native fill, latent closed gates at start.
Free vertices and corner rounding, no glyph seeds or finite shape bank.
This development implementation is not permission for alphabet synthesis.
"""
from dataclasses import dataclass,asdict,replace
from copy import deepcopy
from pathlib import Path
from itertools import combinations
import json,math,sys
import numpy as np
import shapely as S
import torch as T
from torch import nn
from torch.nn import functional as F
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'phase106'),str(ROOT/'phase107'),str(ROOT/'phase100')]
from polygon_coverage import area_coverage
from outline_controls import filled
from identity_margin import coefficients,curves
from structural_admission import states,compare as structural
import context as context_oracle
from native_conditions import condition_keys,feasible,optical_conditions
from interior_topology import topology
from optical_exchange import select_cuts as optical_select,loss as optical_loss
from thin_feature import stressed,opening


@dataclass(frozen=True)
class Config:
    identities:int=4
    width:int=15
    height:int=29
    rings:int=2
    vertices:int=9
    corner_samples:int=4
    direct:bool=False
    seed:int=110321
    lr:float=.055
    area_low:float=35.
    area_high:float=155.
    warmup:int=24
    check_every:int=12
    max_boxes:int=5000
    position_boxes:int=128


class Contours(nn.Module):
    def __init__(self,c):
        super().__init__();self.config=c;r=np.random.default_rng(c.seed);n,k,v=c.identities,c.rings,c.vertices
        # Latent coordinates may start organized enough for stable gradients;
        # no ring exists until its independent gate crosses zero.
        phi=np.linspace(0,2*np.pi,v,endpoint=False)[None,None,:]+r.uniform(-np.pi,np.pi,(n,k,1))+r.uniform(-.25,.25,(n,k,v));rad=r.uniform(.38,1.,(n,k,v));center=r.uniform(.38,.62,(n,k,1,2));sz=r.uniform(.23,.43,(n,k,1,2));xy=center+rad[...,None]*np.stack((np.cos(phi),np.sin(phi)),-1)*sz;xy=np.clip(xy,.05,.95)
        dtype=T.float64 if c.direct else T.float32;coords=.6+xy*np.array([c.width-1.2,c.height-1.2]) if c.direct else np.log(xy/(1-xy));self.xy=nn.Parameter(T.tensor(coords,dtype=dtype));self.rounding=nn.Parameter(T.tensor(r.uniform(-2,1,(n,k,v)),dtype=dtype));self.gate=nn.Parameter(T.tensor(r.uniform(-1.5,-.65,(n,k)),dtype=dtype));y,x=T.meshgrid(T.arange(c.height,dtype=dtype)+.5,T.arange(c.width,dtype=dtype)+.5,indexing='ij');self.register_buffer('grid',T.stack((x,y),-1).reshape(-1,2));assert (self.gate<0).all()

    def vertices(self):
        if self.config.direct:return T.minimum(self.xy.clamp_min(.6),self.xy.new_tensor([self.config.width-.6,self.config.height-.6]))
        return .6+self.xy.sigmoid()*self.xy.new_tensor([self.config.width-1.2,self.config.height-1.2])

    def paths(self):
        p=self.vertices()
        if self.config.direct:return p
        f=.48*self.rounding.sigmoid()[...,None];a=p+f*(p.roll(1,2)-p);b=p+f*(p.roll(-1,2)-p);t=T.linspace(0,1,self.config.corner_samples,device=p.device,dtype=p.dtype);q=(1-t[None,None,None,:,None])**2*a[...,None,:]+2*t[None,None,None,:,None]*(1-t[None,None,None,:,None])*p[...,None,:]+t[None,None,None,:,None]**2*b[...,None,:]
        return q.flatten(2,3)

    def native_paths(self):
        # A fixed ring-sized computation avoids capacity-dependent SIMD tails.
        # Native values, not the batched gradient proxy, define hard geometry.
        with T.no_grad():
            rows=[];c=self.config
            for i in range(c.identities):
                row=[]
                for k in range(c.rings):
                    p=self.xy[i,k].double()
                    if c.direct:p=T.minimum(p.clamp_min(.6),p.new_tensor([c.width-.6,c.height-.6]))
                    else:
                        p=.6+p.sigmoid()*p.new_tensor([c.width-1.2,c.height-1.2]);f=.48*self.rounding[i,k].double().sigmoid()[:,None];a=p+f*(p.roll(1,0)-p);b=p+f*(p.roll(-1,0)-p);t=T.linspace(0,1,c.corner_samples,dtype=p.dtype)[None,:,None];p=((1-t)**2*a[:,None]+2*t*(1-t)*p[:,None]+t*t*b[:,None]).flatten(0,1)
                    row.append(p)
                rows.append(T.stack(row))
            return T.stack(rows)

    def native(self):
        rings=self.native_paths().numpy();g=self.gate.detach().numpy()>=0;out=[]
        for p,m in zip(rings,g):
            if not m.any():out.append(S.Polygon());continue
            try:out.append(filled(list(p[m]),evenodd=True))
            except ValueError:out.append(S.Polygon())
        return out

    def soft(self,temperature=.35,gate_temperature=.75):
        p=self.paths();q=p.roll(-1,2);d=q-p;g=self.grid;v=g-p[...,None,:];t=(v*d[...,None,:]).sum(-1)/d.square().sum(-1)[...,None].clamp_min(1e-7);z=v-t.clamp(0,1)[...,None]*d[...,None,:];distance=z.square().sum(-1).clamp_min(1e-9).sqrt().amin(2)
        with T.no_grad():
            y=g[:,1];x=g[:,0];ay=p[...,1,None];by=q[...,1,None];ax=p[...,0,None];bx=q[...,0,None];den=by-ay;safe=T.where(den.abs()>1e-8,den,T.ones_like(den));cross=(ay>y)!=(by>y);inside=((cross&(x<(ax+(y-ay)*(bx-ax)/safe))).sum(2)%2).bool();sign=inside.to(p.dtype)*2-1
        ring=T.sigmoid(sign*distance/temperature)*(self.gate/gate_temperature).sigmoid()[...,None]
        return ((1-(1-2*ring).prod(1))/2).reshape(-1,self.config.height,self.config.width)

    def coverage(self,hard=False):
        a=self.soft(.27 if hard else .4)
        if not hard:return a
        p=self.native();v=exact_coverage(p,self.config);return a+(T.from_numpy(v).to(a)-a).detach()


def exact_coverage(p,c,scale=1,offset=(0.,0.)):
    out=np.zeros((len(p),c.height*scale,c.width*scale));ids=[i for i,q in enumerate(p) if not q.is_empty and q.is_valid]
    if ids:out[ids]=area_coverage([p[i] for i in ids],(c.width,c.height),offset,scale)
    return out


def blur(a,s):
    x=T.arange(-math.ceil(3*s),math.ceil(3*s)+1,dtype=a.dtype);k=T.exp(-.5*(x/s)**2);k/=k.sum();r=len(k)//2;return F.conv2d(F.conv2d(a[:,None],k.reshape(1,1,1,-1),padding=(0,r)),k.reshape(1,1,-1,1),padding=(r,0))[:,0]


def canonical(a,n=24):
    h,w=a.shape[-2:];y,x=T.meshgrid(T.arange(h,dtype=a.dtype)+.5,T.arange(w,dtype=a.dtype)+.5,indexing='ij');m=a.sum((1,2)).clamp_min(.01);cx=(a*x).sum((1,2))/m;cy=(a*y).sum((1,2))/m;r=((a*((x-cx[:,None,None])**2+(y-cy[:,None,None])**2)).sum((1,2))/m).clamp_min(.25).sqrt();cen=T.stack((cx,cy),-1);u=T.linspace(-2.6,2.6,n);yy,xx=T.meshgrid(u,u,indexing='ij');grid=T.stack((xx,yy),-1)[None]*r[:,None,None,None]+cen[:,None,None,:];return F.grid_sample(a[:,None],grid/T.tensor([w/2,h/2])-1,align_corners=False)[:,0]


def skeleton(a):
    # Differentiable morphological proposal proxy, not native graph evidence.
    x=a[:,None];out=T.zeros_like(x)
    for _ in range(6):
        er=-F.max_pool2d(-x,3,1,1);op=F.max_pool2d(er,3,1,1);z=(x-op).relu();out=out+(1-out)*z;x=er
    return out[:,0]


def alignment(a,angles=16):
    n,h,w=a.shape;theta=T.arange(angles,dtype=a.dtype)*2*np.pi/angles;c,s=theta.cos(),theta.sin();mat=T.stack((c,-s,s,c),-1).reshape(-1,2,2);mat=T.cat((mat,mat*T.tensor([-1.,1.])[None,None]),0);base=F.normalize(a.flatten(1),dim=1,eps=1e-6);m=len(mat);aff=T.cat((mat,T.zeros(m,2,1)),2);grid=F.affine_grid(aff,(m,1,h,w),align_corners=False);z=F.grid_sample(a[:,None].expand(n,m,h,w).reshape(n*m,1,h,w),grid[None].expand(n,-1,-1,-1,-1).reshape(n*m,h,w,2),align_corners=False).reshape(n,m,-1);z=F.normalize(z,dim=-1,eps=1e-6);s=(base@z.reshape(n*m,-1).T).reshape(n,n,m).amax(2);return T.maximum(s,s.T)


def pairrisk(s):
    i,j=T.triu_indices(len(s),len(s),1);v=s[i,j];return v.clamp(0,1).pow(4)


def aggregate(x):return x.mean()+.55*T.logsumexp(8*x,0)/8


def crossing_penalty(model):
    """Segment penetration, not a topology quota or an acceptance criterion."""
    p=model.vertices();n,k,v,_=p.shape;a=p.reshape(n,k*v,2);b=p.roll(-1,2).reshape(n,k*v,2);i,j=T.triu_indices(k*v,k*v,1);ri,rj=i//v,j//v;u,w=i%v,j%v;keep=(ri!=rj)|((u-w).abs()!=1)&((u-w).abs()!=v-1);i,j,ri,rj=i[keep],j[keep],ri[keep],rj[keep]
    x,y,z,t=a[:,i],b[:,i],a[:,j],b[:,j];d=y-x;e=t-z
    def cross(u,v):return u[...,0]*v[...,1]-u[...,1]*v[...,0]
    s1=cross(d,z-x)/d.norm(dim=-1).clamp_min(1e-6);s2=cross(d,t-x)/d.norm(dim=-1).clamp_min(1e-6);t1=cross(e,x-z)/e.norm(dim=-1).clamp_min(1e-6);t2=cross(e,y-z)/e.norm(dim=-1).clamp_min(1e-6)
    depth=T.stack((s1.abs(),s2.abs(),t1.abs(),t2.abs()),-1).amin(-1);hit=((s1*s2<0)&(t1*t2<0)).to(p.dtype)
    weight=model.gate.sigmoid();w=weight[:,ri]*weight[:,rj];z=hit*w*(.2+depth)
    return z.sum()/n


def core_views(a,model,hard):
    """Detached native/soft region attribution, differentiable retained ink."""
    from scipy.ndimage import label,distance_transform_edt
    n,h,w=a.shape;mask=np.ones((n,h,w),np.float32);active=[]
    native=model.native() if hard else None
    for i,q in enumerate(a.detach().numpy()):
        if hard and not native[i].is_empty and native[i].geom_type=='MultiPolygon':
            parts=sorted(native[i].geoms,key=lambda p:-p.area)
            if parts[0].area<=native[i].area/2:continue
            c=exact_coverage([parts[0]],model.config)[0];fg=exact_coverage([native[i]],model.config)[0];nz=fg>1e-12
            nearest=distance_transform_edt(~nz,return_distances=False,return_indices=True);v=np.divide(c,fg,out=np.zeros_like(c),where=nz);mask[i]=v[tuple(nearest)];active.append(i)
        elif not hard:
            lab,k=label(q>q.max()*.45,structure=np.ones((3,3)))
            if k<2:continue
            nearest=distance_transform_edt(lab==0,return_distances=False,return_indices=True);owner=lab[tuple(nearest)];m=np.bincount(owner.ravel(),weights=q.ravel(),minlength=k+1);j=int(np.argmax(m[1:])+1)
            if m[j]>m.sum()/2:mask[i]=(owner==j);active.append(i)
    return a*T.from_numpy(mask).to(a),active


def state_pair_risk(a,b,active):
    """All full/majority cross-identity proposals, not local motif quotas."""
    if not active:return a.new_zeros(())
    n=len(a);z=T.cat((a,b[active]));s=alignment(canonical(z));q=alignment(skeleton(canonical(z)));i,j=T.triu_indices(len(z),len(z),1);ids=T.tensor([*range(n),*active]);keep=(ids[i]!=ids[j])&(j>=n);return aggregate(s[i[keep],j[keep]].clamp(0,1).pow(4))+aggregate(q[i[keep],j[keep]].clamp(0,1).pow(4))


def native_transform(a,b,z):
    ca,cb=a.description['canonical'],b.description['canonical'];m=np.asarray(z[:4]).reshape(2,2)*ca.diameter/cb.diameter;t=np.array([a.shape.centroid.x,a.shape.centroid.y])+ca.diameter*np.asarray(z[4:])-m@np.array([b.shape.centroid.x,b.shape.centroid.y]);return [*m.ravel(),*t]


def witness_loss(a,core,cuts,model=None):
    # Coherent native witness is frozen for this local proposal. Move both
    # participating geometries; never use an unconstrained learned classifier.
    if not cuts:return a.new_zeros(())
    n,h,w=a.shape;gr=[];i=[];j=[];y,x=T.meshgrid(T.arange(h,dtype=a.dtype)+.5,T.arange(w,dtype=a.dtype)+.5,indexing='ij');p=T.stack((x,y),-1);cache={};native=None
    def image(idx,label):
        nonlocal native
        base=core[idx] if label.endswith('majority') else a[idx]
        if not label.startswith('opened-') or model is None:return base
        key=(idx,label)
        if key in cache:return cache[key]
        if native is None:native=model.native()
        q=native[idx]
        if label.endswith('majority') and q.geom_type=='MultiPolygon':
            part=max(q.geoms,key=lambda z:z.area)
            if part.area>q.area/2:q=part
        if q.is_empty:cache[key]=base;return base
        z,_=opening(q)
        if z is None:cache[key]=base;return base
        u=exact_coverage([z[0]],model.config)[0];v=exact_coverage([native[idx]],model.config)[0];mask=np.divide(u,v,out=np.zeros_like(u),where=v>1e-12);cache[key]=a[idx]*T.from_numpy(mask).to(a);return cache[key]
    for v in cuts:
        m=T.tensor(v['matrix'][:4],dtype=a.dtype).reshape(2,2);t=T.tensor(v['matrix'][4:],dtype=a.dtype);g=(p-t)@T.linalg.inv(m).T;gr.append(g/T.tensor([w/2,h/2])-1);i.append(image(v['i'],v['states'][0]));j.append(image(v['j'],v['states'][1]))
    b=F.grid_sample(T.stack(j)[:,None],T.stack(gr),align_corners=False)[:,0];x=skeleton(T.stack(i));y=skeleton(b);v=(F.normalize(x.flatten(1),dim=1)*F.normalize(y.flatten(1),dim=1)).sum(1);return aggregate(v.clamp(0,1).pow(4))


class NativeOracle:
    """Complete independent residual set; missing or unresolved fails closed."""
    def __init__(self,c):self.c=c;self.calls=0
    def evaluate(self,p):
        self.calls+=1;c=self.c;res=dict.fromkeys(condition_keys(c));cuts=[];struct=[];n=len(p)
        if n!=c.identities:raise ValueError('wrong identity count')
        cell=S.box(0,0,c.width,c.height)
        for i,q in enumerate(p):
            valid=q.is_valid and not q.is_empty and q.area>0 and q.geom_type in ('Polygon','MultiPolygon')
            res[f'valid/{i}']=0. if valid else 1.;res[f'area-low/{i}']=c.area_low-q.area;res[f'area-high/{i}']=q.area-c.area_high
            res[f'cell/{i}']=q.difference(cell).area if valid else None
            res[f'contact/{i}']=float(bool(topology(q)['contacts'])) if valid else None
        ok=all(res[f'valid/{i}']==0 and res[f'cell/{i}']==0 for i in range(n));descriptions=[stressed(q) if res[f'valid/{i}']==0 else (None,None) for i,q in enumerate(p)];d=[x[0] for x in descriptions]
        for i,j in combinations(range(n),2):
            if d[i] is None or d[j] is None:continue
            z=structural(d[i],d[j],max_boxes=c.max_boxes);struct.append({'i':i,'j':j,'result':z});res[f'structure/{i}/{j}']=0. if z['status']=='separated' else 1. if z['status']=='near' else None
            for t in z['comparisons']:
                q=t['certificate'];m=q.get('matrix')
                if q['status']!='absent' and m is not None:
                    a=next(x for x in d[i] if x.label==t['states'][0]);b=next(x for x in d[j] if x.label==t['states'][1]);cuts.append({'i':i,'j':j,'matrix':native_transform(a,b,m),'states':t['states'],'status':q['status']})
        ev=optical_conditions(p,c,res) if ok else []
        return {'residuals':res,'cuts':cuts,'structural':struct,'visible_states':[x[1] for x in descriptions],'optical':ev,'optical_cuts':optical_select(res,ev),'feasible':feasible(res,c),'scope':'development finite native oracle; production uncertainty/style/lexical checks additional'}


def export(p,c):
    rings=[]
    for q in p:
        x=[]
        if not q.is_empty:
            for r in (list(q.geoms) if q.geom_type=='MultiPolygon' else [q]):
                for z in (r.exterior,*r.interiors):x.append(np.asarray(z.coords)[:-1].tolist())
        rings.append(x)
    data=json.dumps({'layout':[c.width,c.height],'rings':rings},separators=(',',':'),allow_nan=False);decoded=json.loads(data);q=[filled([np.asarray(z) for z in x],evenodd=True) if x else S.Polygon() for x in decoded['rings']]
    if any(a.symmetric_difference(b).area>1e-9 or not b.is_valid for a,b in zip(p,q)):raise ValueError('native export mismatch')
    return data


class Solver:
    def __init__(self,c=Config()):
        self.c=c;self.model=Contours(c);self.opt=T.optim.Adam(self.model.parameters(),lr=c.lr);self.oracle=NativeOracle(c);self.step_id=0;self.cuts=[];self.optical_cuts=[];self.checked_at=None;self.growth=[];self.trace=[];self.initial=[p.detach().clone() for p in self.model.parameters()];self.current=None;assert all(q.is_empty for q in self.model.native())
    def step(self,check=True):
        c=self.c;m=self.model;hard=self.step_id+1>=c.warmup
        if hard:
            # Project each gate block onto the nonempty-program constraint.
            # This creates no fixed ring quota: all other gates remain free.
            with T.no_grad():
                g=m.gate.max(1).indices;m.gate[T.arange(c.identities),g]=m.gate[T.arange(c.identities),g].clamp(min=.25)
        a=m.coverage(hard);core,active=core_views(a,m,hard);z=canonical(a);st=pairrisk(alignment(z));med=pairrisk(alignment(skeleton(z)));physical=[]
        for s in (1.2,2.5):
            b=F.normalize(blur(a,s).flatten(1),dim=1,eps=1e-6);physical.append(pairrisk(b@b.T))
        area=a.sum((1,2));visibility=((c.area_low-area).relu()/c.area_low).square()+((area-c.area_high).relu()/c.area_high).square();p=m.vertices();edges=(p-p.roll(-1,2)).norm(dim=-1);validity=((.8-edges).relu().square()*(m.gate.sigmoid()[...,None])).mean();exist=(.2-m.gate.max(1).values).relu().square();loss=aggregate(st)+1.3*aggregate(med)+1.5*aggregate(T.cat(physical))+55*visibility.mean()+55*visibility.max()+4*exist.mean()+.2*validity+1.5*witness_loss(a,core,self.cuts,m)+1.1*state_pair_risk(a,core,active)+8*crossing_penalty(m)+2*optical_loss(a,self.optical_cuts)
        self.opt.zero_grad();loss.backward();T.nn.utils.clip_grad_norm_(m.parameters(),5);self.opt.step();self.step_id+=1
        if check and (self.step_id==c.warmup or self.step_id>c.warmup and self.step_id%c.check_every==0):
            self.current=self.oracle.evaluate(m.native());self.cuts=self.current['cuts'];self.optical_cuts=self.current['optical_cuts'];self.checked_at=self.step_id;row={'step':self.step_id,'loss':float(loss.detach()),'violations':sum(v is None or v>0 for v in self.current['residuals'].values()),'structural':[(x['i'],x['j'],x['result']['status']) for x in self.current['structural']],'feasible':self.current['feasible'],'oracle_calls':self.oracle.calls,'optical_cuts':[x['key'] for x in self.optical_cuts]};self.trace.append(row);return row
        return None
    def eligible(self):
        return self.checked_at==self.step_id and self.current is not None and feasible(self.current['residuals'],self.c)
    def expand(self,extra_rings=0,refine=False):
        """Geometry-preserving growth; reset moments only for reparameterized coordinates."""
        if extra_rings<0 or not (extra_rings or refine):raise ValueError('invalid capacity growth')
        old=self.model;before=old.native();c=self.c;vertices=old.native_paths().shape[2]*2 if refine else c.vertices;nc=replace(c,rings=c.rings+extra_rings,vertices=vertices,direct=c.direct or refine,corner_samples=0 if refine else c.corner_samples)
        model=Contours(replace(nc,seed=c.seed+1000003*(len(self.growth)+1)+self.step_id));model.config=nc
        with T.no_grad():
            model.gate[:,:c.rings].copy_(old.gate)
            if refine:
                p=old.native_paths();model.xy[:,:c.rings].copy_(p.repeat_interleave(2,dim=2));model.rounding[:,:c.rings].zero_()
            else:
                model.xy[:,:c.rings].copy_(old.xy);model.rounding[:,:c.rings].copy_(old.rounding)
        after=model.native()
        if not all(a.equals(b) for a,b in zip(before,after)):raise ValueError('capacity growth changed native geometry')
        opt=T.optim.Adam(model.parameters(),**self.opt.defaults)
        for name,src in old.named_parameters():
            dst=dict(model.named_parameters())[name]
            if refine and name!='gate':continue
            for key,val in self.opt.state.get(src,{}).items():
                if isinstance(val,T.Tensor) and val.shape==src.shape:
                    z=T.zeros_like(dst);z[:,:c.rings].copy_(val);opt.state[dst][key]=z
                else:opt.state[dst][key]=deepcopy(val)
        for a,b in zip(opt.param_groups,self.opt.param_groups):
            for k,v in b.items():
                if k!='params':a[k]=deepcopy(v)
        self.model=model;self.opt=opt;self.c=nc;self.oracle.c=nc;self.growth.append({'step':self.step_id,'old_rings':c.rings,'new_rings':nc.rings,'old_vertices':c.vertices,'new_vertices':nc.vertices,'direct':nc.direct,'geometry_preserved':True,'reset_moments':['xy','rounding'] if refine else [],'insertion':'duplicate endpoint, independent parameters' if refine else None})
    def checkpoint(self):
        return deepcopy({'config':asdict(self.c),'model':self.model.state_dict(),'optimizer':self.opt.state_dict(),'step':self.step_id,'cuts':self.cuts,'optical_cuts':self.optical_cuts,'checked_at':self.checked_at,'growth':self.growth,'trace':self.trace,'current':self.current,'oracle_calls':self.oracle.calls,'initial':self.initial,'torch_rng':T.random.get_rng_state(),'numpy_rng':np.random.get_state()})
    @classmethod
    def restore(cls,x):
        s=cls(Config(**x['config']));s.model.load_state_dict(x['model']);s.opt.load_state_dict(x['optimizer']);s.step_id=x['step'];s.cuts=x['cuts'];s.optical_cuts=x['optical_cuts'];s.checked_at=x['checked_at'];s.growth=x['growth'];s.trace=x['trace'];s.current=x['current'];s.oracle.calls=x['oracle_calls'];s.initial=x['initial'];T.random.set_rng_state(x['torch_rng']);np.random.set_state(x['numpy_rng']);return s
