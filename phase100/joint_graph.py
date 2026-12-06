"""Direct, coupled continuous graph construction prototype.
All potential adjacency variables, coordinates, widths and curve controls are
free from initialization. No glyph alternatives, seeds, shape bank or
population. Relaxation is NOT the final perceptual observer or native raster.
"""
import itertools
import numpy as np
import torch as T
from torch import nn
from shapely.geometry import Polygon,Point
from shapely.ops import unary_union

class GraphBatch(nn.Module):
    def __init__(self,n=36,k=4,cell=(15.,29.),seed=100,dtype=T.float64):
        super().__init__();self.n=n;self.k=k;self.cell=cell
        rng=np.random.default_rng(seed);self.register_buffer('ij',T.tensor(list(itertools.combinations(range(k),2)),dtype=T.long))
        # No activated geometry at hard threshold. Latent coordinates are
        # merely a starting point in continuous parameter space.
        def param(a):return nn.Parameter(T.tensor(a,dtype=dtype))
        self.xy=param(rng.normal(0,.75,(n,k,2)));self.width=param(rng.normal(0,.2,(n,k)))
        self.edge=param(np.full((n,len(self.ij)),-3.)+rng.normal(0,.1,(n,len(self.ij))))
        self.bend=param(rng.normal(0,.12,(n,len(self.ij),2)));self.angle=param(rng.uniform(-np.pi,np.pi,(n,k)))
        self.smooth=param(np.full((n,k),-1.));self.cycles=[];self.fill=nn.ParameterList()
    def add_cycle(self,identity,ids,logit=-3.):
        ids=tuple(map(int,ids));identity=int(identity)
        if len(ids)<3 or len(set(ids))!=len(ids) or not 0<=identity<self.n or min(ids)<0 or max(ids)>=self.k:raise ValueError('invalid cycle')
        canon=min(q[i:]+q[:i] for q in (ids,ids[::-1]) for i in range(len(ids)))
        if (identity,canon) in self.cycles:return False
        self.cycles.append((identity,canon));self.fill.append(nn.Parameter(self.xy.new_tensor(logit)));return True
    def discover_cycles(self,threshold=.5):
        """Any bounded cycle of current graph can become a filled face.
        Fundamental cycle basis (not exhaustive all simple cycles).
        Existing inactive fill variables are retained; no inset-ring operator.
        """
        active=(self.edge.sigmoid().detach().cpu().numpy()>=threshold);pairs=self.ij.tolist();added=0
        for i,row in enumerate(active):
            adj=[[] for _ in range(self.k)]
            for v,(a,b) in zip(row,pairs):
                if v:adj[a].append(b);adj[b].append(a)
            parent={};depth={};seen=set()
            def dfs(a,p):
                nonlocal added
                parent[a]=p;depth[a]=0 if p is None else depth[p]+1;seen.add(a)
                for b in adj[a]:
                    if b==p:continue
                    if b not in seen:dfs(b,a)
                    elif depth[b]<depth[a]:
                        chain=[a]
                        while chain[-1]!=b and parent[chain[-1]] is not None:chain.append(parent[chain[-1]])
                        if chain[-1]==b and len(chain)>=3:added+=int(self.add_cycle(i,chain))
            for a in range(self.k):
                if a not in seen:dfs(a,None)
        return added
    def grow(self,seed):
        """Increase free graph capacity, preserving old continuous state.
        New adjacency is inactive initially; no final vertex-count quota.
        Return a new module, rebuild optimizer because parameter shapes change.
        """
        new=GraphBatch(self.n,self.k+1,self.cell,seed,self.xy.dtype);lookup={tuple(p):j for j,p in enumerate(new.ij.tolist())};ids=[lookup[tuple(p)] for p in self.ij.tolist()]
        with T.no_grad():
            for name in ('xy','width','angle','smooth'):getattr(new,name)[:,:self.k].copy_(getattr(self,name))
            for name in ('edge','bend'):getattr(new,name)[:,ids]=getattr(self,name)
            for (i,ids),f in zip(self.cycles,self.fill):new.add_cycle(i,ids,float(f))
        return new
    def controls(self,hard=False):
        # Coordinates bounded by common cell, radii independently adjustable.
        extent=self.xy.new_tensor(self.cell);p=2.9+(extent-5.8)*self.xy.sigmoid();r=.75+1.9*self.width.sigmoid();gate=self.edge.sigmoid()
        sm=self.smooth.sigmoid()
        if hard:
            gate=(gate>=.5).to(gate.dtype);deg=T.zeros_like(sm)
            deg.scatter_add_(1,self.ij[:,0].expand(self.n,-1),gate);deg.scatter_add_(1,self.ij[:,1].expand(self.n,-1),gate)
            sm=((sm>=.5)&(deg==2)).to(sm.dtype)
        i,j=self.ij.T;a,b=p[:,i],p[:,j];d=b-a;L=d.norm(dim=-1,keepdim=True).clamp_min(1e-6);u=d/L;v=T.stack((-u[...,1],u[...,0]),-1);bend=self.bend.tanh()*.42
        c=a+d/3+bend[...,0,None]*L*v;e=b-d/3+bend[...,1,None]*L*v
        axis=T.stack((self.angle.cos(),self.angle.sin()),-1);ti=axis[:,i];tj=axis[:,j]
        ti=ti*T.where((ti*u).sum(-1,keepdim=True)>=0,1.,-1.);tj=tj*T.where((tj*u).sum(-1,keepdim=True)>=0,1.,-1.)
        c=T.lerp(c,a+ti*L/3,sm[:,i,None]);e=T.lerp(e,b-tj*L/3,sm[:,j,None]);return T.stack((a,c,e,b),-2),T.stack((r[:,i],r[:,j]),-1),gate
    @staticmethod
    def curve(ctrl,steps):
        t=T.linspace(0,1,steps,dtype=ctrl.dtype,device=ctrl.device);b=T.stack(((1-t)**3,3*(1-t)**2*t,3*(1-t)*t*t,t**3),-1);return T.einsum('sc,...cd->...sd',b,ctrl),t
    def raster(self,scale=1,temperature=.25,steps=13,hard=False):
        ctrl,r,g=self.controls(hard);z,t=self.curve(ctrl,steps);radius=r[...,0,None]+(r[...,1]-r[...,0])[...,None]*(3*t*t-2*t*t*t)
        w,h=map(lambda x:round(x*scale),self.cell);yy,xx=T.meshgrid((T.arange(h,dtype=z.dtype)+.5)/scale,(T.arange(w,dtype=z.dtype)+.5)/scale,indexing='ij');grid=T.stack((xx,yy),-1).reshape(-1,2)
        def segment_dist(path,rad=None):
            a,b=path[...,:-1,:],path[...,1:,:];d=b-a;rel=grid-a[...,None,:];q=(rel*d[...,None,:]).sum(-1)/d.square().sum(-1)[...,None].clamp_min(1e-10);q=q.clamp(0,1);dist=(rel-q[...,None]*d[...,None,:]).square().sum(-1).clamp_min(1e-10).sqrt()
            if rad is not None:dist=dist-rad[...,:-1,None]-(rad[...,1:]-rad[...,:-1])[...,None]*q
            return dist.amin(-2)
        # Chunk identities to bound memory. Union is probabilistic only in
        # relaxation; native verification uses actual geometric union.
        parts=[];lookup={tuple(p):j for j,p in enumerate(self.ij.tolist())}
        for i in range(self.n):
            occ=T.sigmoid(-segment_dist(z[i],radius[i])/temperature)*g[i,:,None];primitives=[occ]
            for (ident,ids),fill in zip(self.cycles,self.fill):
                if ident!=i:continue
                paths=[];eg=[]
                for a,b in zip(ids,ids[1:]+ids[:1]):
                    j=lookup[tuple(sorted((a,b)))];paths.append((z[i,j] if a<b else z[i,j].flip(0))[:-1]);eg.append(g[i,j])
                poly=T.cat(paths);poly=T.cat((poly,poly[:1]));q=poly[:,None]-grid[None];a,b=q[:-1],q[1:];cross=a[...,0]*b[...,1]-a[...,1]*b[...,0];dot=(a*b).sum(-1)
                # Discrete inside/outside sign is not differentiated. Distance
                # to moving boundary is. Native topology checked separately.
                inside=T.atan2(cross,dot).sum(0).abs()>np.pi;sd=segment_dist(poly);sd=T.where(inside,-sd,sd);fg=fill.sigmoid();fg=(fg>=.5).to(fg.dtype) if hard else fg;
                primitives.append((T.sigmoid(-sd/temperature)*fg)[None])
            parts.append(1-T.prod(1-T.cat(primitives).clamp(0,1),0))
        return T.stack(parts).reshape(self.n,h,w)
    def native(self,steps=65):
        """Harden adjacency and tangent relations together; exact GEOS union
        of sampled stroke strips/disks and optional filled cycle polygons.
        Curves remain authoritative cubic controls; polygonization is not a
        certified cubic outline export. Invalid face geometry is rejected.
        """
        with T.no_grad():
            c,r,g=self.controls(True);z,t=self.curve(c,steps);z=z.numpy();r=r.numpy();g=g.numpy();t=t.numpy();c=c.numpy()
        lookup={tuple(p):j for j,p in enumerate(self.ij.tolist())};out=[];programs=[]
        for i in range(self.n):
            parts=[];edges=[];faces=[]
            for node in range(self.k):
                incident=[(j,a,b) for j,(a,b) in enumerate(self.ij.tolist()) if g[i,j] and node in (a,b)]
                if len(incident)!=2 or float(self.smooth[i,node].detach())<0:continue
                tangents=[c[i,j,1]-c[i,j,0] if node==a else c[i,j,2]-c[i,j,3] for j,a,b in incident]
                if np.dot(*tangents)>=0:raise ValueError('cusp at smooth node')
            for j in np.flatnonzero(g[i]):
                path=z[i,j];rad=r[i,j,0]+(r[i,j,1]-r[i,j,0])*(3*t*t-2*t*t*t);d=np.diff(path,axis=0);L=np.linalg.norm(d,axis=1)
                if np.any(L<1e-8):raise ValueError('degenerate active edge')
                normal=np.stack((-d[:,1],d[:,0]),1)/L[:,None]
                for k,norm in enumerate(normal):parts.append(Polygon([path[k]+norm*rad[k],path[k+1]+norm*rad[k+1],path[k+1]-norm*rad[k+1],path[k]-norm*rad[k]]))
                parts.extend(Point(x).buffer(rr,quad_segs=12) for x,rr in zip(path,rad));edges.append({'nodes':self.ij[j].tolist(),'cubic':c[i,j].tolist(),'radii':r[i,j].tolist()})
            for (ident,ids),fill in zip(self.cycles,self.fill):
                if ident!=i or float(fill.detach().sigmoid())<.5:continue
                paths=[]
                for a,b in zip(ids,ids[1:]+ids[:1]):
                    j=lookup[tuple(sorted((a,b)))];
                    paths.append((z[i,j] if a<b else z[i,j][::-1])[:-1])
                poly=Polygon(np.concatenate(paths));
                if not poly.is_valid or poly.area<=0:raise ValueError('invalid filled face')
                parts.append(poly);faces.append({'nodes':list(ids),'boundary_cubics':[(c[i,lookup[tuple(sorted((a,b)))]] if a<b else c[i,lookup[tuple(sorted((a,b))) ]][::-1]).tolist() for a,b in zip(ids,ids[1:]+ids[:1])]})
            geom=unary_union(parts)
            if not geom.is_valid:raise ValueError('invalid native union')
            out.append(geom);programs.append({'edges':edges,'faces':faces})
        return out,programs


def residuals(a,pair_floor=.08,visibility=.1):
    """Differentiable proposal direction ONLY. All pairs jointly active;
    exact observer/context gate must accept hardened program before use.
    No claim this surrogate measures unfamiliar-script recognition.
    """
    n=a.shape[0];parts=[]
    for k in (1,3,5):
        z=a if k==1 else T.nn.functional.avg_pool2d(a[:,None],k,1,k//2)[:,0];z=z.flatten(1);z=T.nn.functional.normalize(z,dim=1);d=(z[:,None]-z[None,:]).square().sum(-1);ix=T.triu_indices(n,n,1);parts.append(pair_floor-d[ix[0],ix[1]])
    parts.append(visibility-a.mean((1,2)));return T.cat(parts)

def propose(model,steps=20,lr=.035,pair_floor=.08,visibility=.1):
    """One simultaneous continuous transaction. No per-glyph selection.
    Primal-dual proposal penalty on separate optical, visibility and direct
    graph-path residuals; not a feasibility certificate.
    """
    opt=T.optim.Adam(model.parameters(),lr=lr);dual=None;trace=[]
    for i in range(steps):
        a=model.raster();from relaxed_structure import residuals as structural_residuals
        r=T.cat((residuals(a,pair_floor,visibility),structural_residuals(model)))
        if dual is None:dual=T.ones_like(r)*.2
        pos=r.clamp_min(0);loss=(dual*pos+2*pos.square()).sum();opt.zero_grad();loss.backward();opt.step();dual=(dual+.1*r.detach()).clamp_min(.02);trace.append(float(pos.max().detach()))
    return trace
