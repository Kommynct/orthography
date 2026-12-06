"""Experimental joint synthesis from empty graphs; no historical seeds or banks.
Relaxed objectives are proposal models, not native acceptance certificates.
"""
import argparse,itertools,json,time,sys
from pathlib import Path
import numpy as np
import torch as T
from torch import nn
from torch.nn import functional as F
import shapely as S
from shapely.ops import unary_union
ROOT=Path(__file__).resolve().parents[1]
CH='abcdefghijklmnopqrstuvwxyz0123456789'; W,H=15,29
class Program(nn.Module):
    def __init__(self,seed,k=5):
        super().__init__();r=np.random.default_rng(seed);self.k=k;n=36
        self.register_buffer('edges',T.tensor(list(itertools.combinations(range(k),2))))
        self.register_buffer('faces',T.tensor(list(itertools.combinations(range(k),3))))
        e=len(self.edges);f=len(self.faces)
        def p(x):return nn.Parameter(T.tensor(x,dtype=T.float32))
        self.xy=p(r.uniform(-1.6,1.6,(n,k,2)));self.rad=p(r.normal(-.4,.9,(n,k)))
        self.bend=p(r.normal(0,.5,(n,e)));self.cap=p(r.normal(0,.9,(n,e,2)))
        self.stroke=p(r.uniform(-1.8,-.6,(n,e)));self.face=p(r.uniform(-2.1,-.8,(n,f)));self.dot=p(r.uniform(-2.3,-1,(n,k)))
        y,x=T.meshgrid(T.arange(H)+.5,T.arange(W)+.5,indexing='ij');self.register_buffer('grid',T.stack((x,y),-1).reshape(-1,2))
    def geometry(self):
        p=1.8+self.xy.sigmoid()*self.xy.new_tensor([W-3.6,H-3.6]);r=.7+2.55*self.rad.sigmoid()
        i,j=self.edges.T;a,b=p[:,i],p[:,j];d=b-a;n=T.stack((-d[...,1],d[...,0]),-1);c=(a+b)/2+.65*self.bend.tanh()[...,None]*n
        return p,r,a,c,b,self.cap.sigmoid()
    def raster(self,hard,tau,temperature=.22):
        p,r,a,c,b,cap=self.geometry();gates=T.cat([self.stroke,self.face,self.dot],1);soft=(gates/tau).sigmoid();binary=(gates>=0).float();g=soft+(binary-soft).detach() if hard else soft
        t=T.linspace(0,1,7);path=(1-t[None,None,:,None])**2*a[:,:,None]+2*t[None,None,:,None]*(1-t[None,None,:,None])*c[:,:,None]+t[None,None,:,None]**2*b[:,:,None]
        i,j=self.edges.T;rr=r[:,i,None]*(1-t)+r[:,j,None]*t;z=path[:,:,:-1];d=path[:,:,1:]-z;delta=self.grid-z[:,:,:,None];u=(delta*d[:,:,:,None]).sum(-1)/d.square().sum(-1)[...,None].clamp_min(1e-6);u=u.clamp(0,1)
        dist=(delta-u[...,None]*d[:,:,:,None]).square().sum(-1).clamp_min(1e-8).sqrt()-rr[:,:,:-1,None]-(rr[:,:,1:]-rr[:,:,:-1])[...,None]*u;sd=dist.amin(2)
        v0=F.normalize(c-a,dim=-1);v1=F.normalize(b-c,dim=-1);end0=-((self.grid-a[:,:,None])*v0[:,:,None]).sum(-1)-r[:,i,None]*cap[:,:,0,None];end1=((self.grid-b[:,:,None])*v1[:,:,None]).sum(-1)-r[:,j,None]*cap[:,:,1,None];sd=T.maximum(T.maximum(sd,end0),end1);stroke=T.sigmoid(-sd/temperature)
        tri=p[:,self.faces];q=tri.roll(-1,2);v=q-tri;rel=self.grid-tri[:,:,:,None];cross=v[...,0,None]*rel[...,1]-v[...,1,None]*rel[...,0];orient=T.sign((v[:,:,0,0]*v[:,:,1,1]-v[:,:,0,1]*v[:,:,1,0]).detach());face=T.sigmoid((cross*orient[:,:,None,None]/v.norm(dim=-1).clamp_min(.001)[...,None]).amin(2)/temperature)
        dots=T.sigmoid((r[:,:,None]-(self.grid-p[:,:,None]).norm(dim=-1))/temperature);parts=T.cat([stroke,face,dots],1)*g[...,None];parts=parts.clamp(0,.999999);image=1-(1-parts).prod(1)
        return image.reshape(36,H,W),parts,g,soft
    def native(self,steps=65):
        p,r,a,c,b,cap=[x.detach().numpy() for x in self.geometry()];i,j=self.edges.numpy().T;es=self.stroke.detach().numpy()>=0;fs=self.face.detach().numpy()>=0;ds=self.dot.detach().numpy()>=0;shapes=[];programs=[];t=np.linspace(0,1,steps)[:,None];cell=S.box(0,0,W,H)
        for n in range(36):
            parts=[];pr={'points':p[n].tolist(),'radii':r[n].tolist(),'strokes':[],'faces':[],'dots':[]}
            for k in np.flatnonzero(es[n]):
                z=(1-t)**2*a[n,k]+2*t*(1-t)*c[n,k]+t**2*b[n,k];rad=((1-t)*r[n,i[k]]+t*r[n,j[k]])[:,0];d=np.diff(z,axis=0);norm=np.stack((-d[:,1],d[:,0]),1)/np.maximum(np.linalg.norm(d,axis=1)[:,None],1e-8)
                u=unary_union([S.Polygon([z[l]+norm[l]*rad[l],z[l+1]+norm[l]*rad[l+1],z[l+1]-norm[l]*rad[l+1],z[l]-norm[l]*rad[l]]) for l in range(steps-1)]+[S.Point(x).buffer(y,quad_segs=12) for x,y in zip(z,rad)])
                for endpoint,v,ext in [(a[n,k],c[n,k]-a[n,k],r[n,i[k]]*cap[n,k,0]),(b[n,k],c[n,k]-b[n,k],r[n,j[k]]*cap[n,k,1])]:
                    v=v/max(np.linalg.norm(v),1e-8);normal=np.array([-v[1],v[0]]);o=endpoint-ext*v;u=u.intersection(S.Polygon([o+normal*100,o-normal*100,o-normal*100+100*v,o+normal*100+100*v]))
                parts.append(u);pr['strokes'].append({'nodes':[int(i[k]),int(j[k])],'quadratic':[a[n,k].tolist(),c[n,k].tolist(),b[n,k].tolist()],'radii':[float(r[n,i[k]]),float(r[n,j[k]])],'cap_fraction':cap[n,k].tolist()})
            for k in np.flatnonzero(fs[n]):
                f=self.faces[k].tolist();parts.append(S.Polygon(p[n,f]));pr['faces'].append(f)
            for k in np.flatnonzero(ds[n]):parts.append(S.Point(p[n,k]).buffer(r[n,k],quad_segs=24));pr['dots'].append(int(k))
            geom=unary_union(parts).intersection(cell).simplify(.015,preserve_topology=True)
            if not geom.is_valid or geom.geom_type not in ('Polygon','MultiPolygon') or geom.is_empty or geom.area<1:raise ValueError(f'invalid/empty {CH[n]}')
            shapes.append(geom);programs.append(pr)
        return shapes,programs

def blur(a,s):
    rad=int(np.ceil(3*s));x=T.arange(-rad,rad+1,dtype=a.dtype);k=T.exp(-.5*(x/s)**2);k=k/k.sum();return F.conv2d(F.conv2d(a[:,None],k.reshape(1,1,1,-1),padding=(0,rad)),k.reshape(1,1,-1,1),padding=(rad,0))[:,0]
N=24;Y,X=T.meshgrid(T.linspace(-2.75,2.75,N),T.linspace(-2.75,2.75,N),indexing='ij');GRID=T.stack((X,Y),-1);Y0,X0=T.meshgrid(T.arange(H)+.5,T.arange(W)+.5,indexing='ij');I,J=T.triu_indices(36,36,1);ANG=T.arange(8)*np.pi/4
ROT=T.stack([T.stack([ANG.cos(),-ANG.sin()],-1),T.stack([ANG.sin(),ANG.cos()],-1)],-2);ROT=T.cat([ROT,ROT*T.tensor([-1.,1.])[None,None]],0);COORD=T.einsum('hwi,vji->vhwj',GRID,ROT)
def canonical(a):
    m=a.sum((1,2)).clamp_min(.01);x=(a*X0).sum((1,2))/m;y=(a*Y0).sum((1,2))/m;r=((a*((X0-x[:,None,None])**2+(Y0-y[:,None,None])**2)).sum((1,2))/m).clamp_min(.25).sqrt();cen=T.stack((x,y),-1);coords=COORD[None]*r[:,None,None,None,None]+cen[:,None,None,None,:];coords=coords/T.tensor([W/2,H/2])-1
    return F.grid_sample(a[:,None].expand(-1,len(ROT),-1,-1).reshape(-1,1,H,W),coords.reshape(-1,N,N,2),align_corners=False).reshape(36,len(ROT),N,N)
def structural(a):
    z=canonical(a).flatten(2);ref=z[:,0];dot=(ref@z.reshape(-1,N*N).T).reshape(36,36,len(ROT));den=ref.square().sum(1)[:,None,None]+z.square().sum(2)[None];s=2*dot/den.clamp_min(1e-6);s=T.maximum(s.amax(-1),s.amax(-1).T);return s[I,J],s

def physical(a):
    vals=[];n=36
    for sig in (1.1,2.3):
        z=blur(F.pad(a,(3,3,3,3)),sig);base=F.normalize(z.flatten(1),dim=1);offsets=[(y,x) for y in (-1,0,1) for x in (-1,0,1)];v=T.stack([T.roll(z,(y,x),dims=(1,2)) for y,x in offsets],1);v=F.normalize(v.flatten(2),dim=-1);s=(base@v.reshape(n*len(offsets),-1).T).reshape(n,n,-1).amax(-1);s=T.maximum(s,s.T);vals.append(s[I,J])
    return T.stack(vals)
def loss_terms(a,parts,g,soft,hard):
    st,mat=structural(a);opt=physical(a);area=a.sum((1,2));peak=blur(a,2.3).amax((1,2));risk=mat.masked_fill(T.eye(36,dtype=T.bool),0).pow(8).sum(1)
    vis=((30-area).relu()/30).square().mean()+((area-130).relu()/60).square().mean()+((.27-peak).relu()/.27).square().mean();boundary=(a[:,:1].mean()+a[:,-1:].mean()+a[:,:,:1].mean()+a[:,:,-1:].mean());remain=(1-parts).clamp_min(1e-6);union=remain.prod(1,keepdim=True);unique=(parts*union/remain).sum(-1);mass=parts.sum(-1);redundant=(.13*mass-unique).relu().sum()/mass.sum().clamp_min(1)
    existence=(.28-g.max(1).values).relu().mean() if not hard else (1-g.max(1).values).relu().mean();stloss=st.pow(6).mean()+.40*T.logsumexp(st*18,0)/18+.09*risk.mean()+.04*risk.max();oloss=opt.pow(9).mean()+.6*T.logsumexp(opt.flatten()*24,0)/24;total=stloss+1.15*oloss+2.5*vis+.22*boundary+.9*redundant+.9*existence+.012*soft.mean()
    return total,{'structural_max':float(st.max().detach()),'structural_mean':float(st.mean().detach()),'physical_max':float(opt.max().detach()),'ink_min':float(area.min().detach()),'ink_max':float(area.max().detach()),'active':(g.detach()>=.5).sum(1).tolist()}
def save(out,m,sh,pr,history,seed,initial):
    mapping={};geo=[]
    for ch,s in zip(CH,sh):
        contours=[];parts=list(s.geoms) if s.geom_type=='MultiPolygon' else [s]
        for p in parts:
            for ring in [p.exterior,*p.interiors]:
                a=np.asarray(ring.coords)[:-1]/[W,H];d=np.roll(a,-1,axis=0)-a;contours.append(np.stack([a,a+d/3,a-np.roll(d,1,axis=0)/3],1).tolist())
        mapping[ch]=contours;geo.append({'id':ch,'ink_area':s.area,'components':len(parts),'holes':sum(len(p.interiors) for p in parts),'segments':sum(map(len,contours))})
    (out/'alphabet109.json').write_text(json.dumps({'layout':[W,H],'mapping':mapping},separators=(',',':')));(out/'programs.json').write_text(json.dumps({'seed':seed,'layout':[W,H],'mapping':dict(zip(CH,pr))},indent=2));(out/'geometry.json').write_text(json.dumps(geo,indent=2));(out/'trace.json').write_text(json.dumps(history,indent=2));np.savez_compressed(out/'parameters.npz',**{k:v.detach().numpy() for k,v in m.named_parameters()});(out/'initialization.json').write_text(json.dumps({'seed':seed,'empty_graphs':36,'all_36_coordinate_blocks_changed':bool(((m.xy.detach()-initial['xy']).abs().sum((1,2))>0).all()),'release_qualified':False}));sys.path.insert(0,str(ROOT/'orthography_phase69'));from render69 import render;render(out/'alphabet109.json',show_case=True)
def run(seed,steps,out):
    T.set_num_threads(4);T.manual_seed(seed);m=Program(seed);initial={k:v.detach().clone() for k,v in m.named_parameters()};assert all((getattr(m,k)<0).all() for k in ('stroke','face','dot'));opt=T.optim.Adam(m.parameters(),lr=.075);out.mkdir(parents=True,exist_ok=True);history=[];start=time.monotonic()
    for step in range(steps):
        hard=step>=int(steps*.38);tau=max(.40,1-.6*step/steps);a,p,g,s=m.raster(hard,tau,temperature=.28 if not hard else .19);loss,stats=loss_terms(a,p,g,s,hard);gates=T.cat([m.stroke,m.face,m.dot],1);loss=loss+.45*(.18-gates.max(1).values).relu().mean();opt.zero_grad();loss.backward();T.nn.utils.clip_grad_norm_(m.parameters(),3);opt.step()
        if step==int(steps*.66):
            for pg in opt.param_groups:pg['lr']=.035
        if step%10==0 or step==steps-1:
            stats.update(step=step,hard=hard,loss=float(loss.detach()),seconds=time.monotonic()-start);history.append(stats);print(json.dumps(stats),flush=True)
            if hard:
                try:sh,pr=m.native();save(out,m,sh,pr,history,seed,initial)
                except (ValueError,S.errors.GEOSException) as e:print(str(e),flush=True)
    return m
if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--seed',type=int,default=109001);ap.add_argument('--steps',type=int,default=180);ap.add_argument('--out',type=Path,default=ROOT/'phase109/109001');args=ap.parse_args();run(args.seed,args.steps,args.out)
