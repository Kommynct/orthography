import sys,json,math,argparse,time
from pathlib import Path
import numpy as np
from scipy.ndimage import gaussian_filter,label,distance_transform_edt
import torch as T
import torch.nn.functional as F
R=Path(__file__).resolve().parent; ROOT=R.parent
for d in ('orthography_phase85','orthography_phase69','orthography_phase59','orthography_phase58'):sys.path.insert(0,str(ROOT/d))
import context85 as C, physical85 as P, lexicon69 as L
CH=C.CH; T.set_num_threads(3); T.set_num_interop_threads(1)
N=37; I,J=T.where(~T.eye(N,dtype=T.bool)); NI,NJ=T.where(~T.eye(36,dtype=T.bool)); CT=T.cartesian_prod(T.arange(N),T.arange(N))
def field(phi):
    h,w=phi.shape[-2:]; y=T.arange(h,dtype=phi.dtype);x=T.arange(w,dtype=phi.dtype);d=T.minimum(T.minimum(y,h-1-y)[:,None],T.minimum(x,w-1-x)[None,:]); edge=(1-d/3.5).clamp_min(0).square();return F.pad((phi-4*edge)[:,None],(1,1,1,1),value=-4)
def bank(phi,eps):
    high=F.interpolate(field(phi),scale_factor=3,mode='bicubic',align_corners=False);return F.avg_pool2d(T.sigmoid(high/eps),3,3)[:,0]
def blur(a,A,P,s):
    h,w=a.shape[-2:]; r=math.ceil(4*s*max(h/24,w/9)); x=T.arange(-r,r+1,dtype=a.dtype); kx=T.exp(-.5*(x*A/w/s)**2); ky=T.exp(-.5*(x*P/h/s)**2); kx=kx/kx.sum();ky=ky/ky.sum(); b=F.conv2d(a[:,None],kx[None,None,None,:],padding=(0,2*r));return F.conv2d(b,ky[None,None,:,None],padding=(2*r,0))[:,0]
def gram(b,w):
    k=len(b); z=b.flatten(1); G=[z@z.T]
    for d in range(1,(b.shape[-1]-1)//w+1):
        shift=d*w;G.append(b[:,:,shift:].reshape(k,-1)@b[:,:,:-shift].reshape(k,-1).T)
    return G
def distance(E,s,D):
    V=(E+2*s+D).clamp_min(0); den=(E*V).clamp_min(1e-12).sqrt();q=2-2*(E+s)/den
    return T.where((E<1e-8)|(V<1e-8),T.where((E<1e-8)&(V<1e-8),0.,1.),q.clamp_min(0))
def context(G,left,right,i,j):
    g=G[0];d=g.diag();g1=G[1]; E=d[left]+d[i]+d[right]+2*(g1[left,i]+g1[i,right]);
    if len(G)>2:E=E+2*G[2][left,right]
    s=g[i,j]-d[i]+g1[left,j]-g1[left,i]+g1[j,right]-g1[i,right];D=d[i]+d[j]-2*g[i,j];return distance(E,s,D)
def active(G):
    with T.no_grad():
        v=[];m=[]
        for start in range(0,len(I),128):
            i=I[start:start+128,None];j=J[start:start+128,None]; d=context(G,CT[:,0],CT[:,1],i,j); mn,ix=d.min(1);v.append(mn);m.append(ix)
        return T.cat(m),T.cat(v)
def structural(a,A,P):
    h,w=a.shape[-2:]; yy,xx=T.meshgrid(T.linspace(-1,1,h,dtype=a.dtype),T.linspace(-1,1,w,dtype=a.dtype),indexing='ij'); m=a.sum((1,2)).clamp_min(1e-6);cx=(a*xx).sum((1,2))/m;cy=(a*yy).sum((1,2))/m
    sx=((a*(xx-cx[:,None,None])**2).sum((1,2))/m+.02).sqrt();sy=((a*(yy-cy[:,None,None])**2).sum((1,2))/m+.02).sqrt()
    scale=((sx*A)**2+(sy*P)**2).sqrt()/2; x=xx[None]*scale[:,None,None]*2.2/A+cx[:,None,None];y=yy[None]*scale[:,None,None]*2.2/P+cy[:,None,None]; z=F.grid_sample(a[:,None],T.stack([x,y],-1),align_corners=True)[:,0];z=F.avg_pool2d(z[:,None],3,1,1)[:,0]
    dx=z[:,:,2:]-z[:,:,:-2];dy=z[:,2:,:]-z[:,:-2,:]; return F.normalize(T.cat([z.flatten(1),dx.flatten(1)*2,dy.flatten(1)*2],1),dim=1)
def structmargin(a,A,P):
    f=structural(a,A,P); b=F.avg_pool2d(a[:,None],3,1,1)[:,0];q=structural(b,A,P); sim=q@f.T; return 2*(sim.diag()[NI]-sim[NI,NJ])
def core_masks(a):
    masks=[]
    for v in a.detach().numpy():
        labs,n=label(v>.5); counts=np.bincount(labs.ravel(),weights=v.ravel());counts[0]=0
        if n<=1:masks.append(np.ones_like(v));continue
        # Assign every pixel to the nearest existing component, allowing boundary motion.
        nearest=distance_transform_edt(labs==0,return_distances=False,return_indices=True);region=labs[tuple(nearest)];masks.append((region==counts.argmax()).astype(v.dtype))
    return T.tensor(np.stack(masks),dtype=a.dtype)
def coremargin(a,A,P):
    core=a*core_masks(a);base=structural(a,A,P);f=structural(core,A,P);sim=f@base.T; margin=2*(sim.diag()[NI]-sim[NI,NJ]);return T.minimum(structmargin(core,A,P),margin)
def visibility(a,A,P):
    b=blur(a,A,P,2.5);return b.square().sum((1,2))*A*P/(a.shape[-1]*a.shape[-2])
def wordloss(G,x):
    g=G[0];d=g.diag(); n,l=x.shape;dot=g[x].clone()
    for k in range(1,min(l,len(G))):
        dot[:,:-k]+=G[k].T[x[:,k:]];dot[:,k:]+=G[k][x[:,:-k]]
    own=dot.gather(2,x[...,None])[...,0];E=own.sum(1);s=dot-own[...,None];D=d[x][...,None]+d[None,None,:]-2*g[x]; dist=distance(E[:,None,None],s,D);valid=(x[...,None]!=T.arange(N))&(x[...,None]!=36); logits=(-dist/.035).masked_fill(~valid,-1e6); loss=T.logsumexp(T.cat([T.zeros((n,1),dtype=g.dtype),logits.flatten(1)],1),1)
    if l>1:
        i,j=x[:,:-1],x[:,1:]; s1=s[:,:-1].gather(2,j[...,None])[...,0];s2=s[:,1:].gather(2,i[...,None])[...,0];delta=D[:,:-1].gather(2,j[...,None])[...,0]+D[:,1:].gather(2,i[...,None])[...,0]+2*(G[1][j,i]-G[1][j,j]-G[1][i,i]+G[1][i,j]);v=distance(E[:,None],s1+s2,delta); swap=(i!=j)&(i!=36)&(j!=36);loss=loss+T.log1p((T.exp(-v/.035)*swap).sum(1))
    return loss.mean()
def corpus(seed):
    rng=np.random.default_rng(seed);out={}
    for kind in ('word','number_strict','mixed'):
        parts=L.split(L.read(kind)); blocks=[]
        for part in parts[:2]:
            keys=list(part);freq=np.array(list(part.values()),float); ix=rng.choice(len(keys),size=256,p=freq/freq.sum(),replace=True); words=[keys[i] for i in ix]; length=max(map(len,words));x=T.full((len(words),length),36,dtype=T.long)
            for i,w in enumerate(words):x[i,:len(w)]=T.tensor([CH.index(c) for c in w])
            blocks.append(x)
        out[kind]=blocks
    return out
def evaluate(a,A,P,sets,idx,refresh=None):
    z=T.cat([a,T.zeros_like(a[:1])]); gs=[gram(blur(z,A,P,s),a.shape[-1]) for s in (1.2,2.5)]; act=[]; full=[]; margins=[]
    for k,g in enumerate(gs):
        ix,m=active(g) if refresh is None else (refresh[k],None);act.append(ix);full.append(m);margins.append(context(g,CT[ix,0],CT[ix,1],I,J))
    sm=structmargin(a,A,P);vis=visibility(a,A,P); losses=T.stack([wordloss(gs[0],v[idx]) for v in sets.values()]);return margins+[sm,vis,coremargin(a,A,P)],losses,act,full
def top(a):return [[int(label(z>0)[1]),int(label(~np.pad(z>0,1))[1]-1)] for z in a]
def init(seed,h,w):
    rng=np.random.default_rng(seed); out=[]
    for _ in range(36):
        f=sum(gaussian_filter(rng.normal(size=(h,w)),s)*s for s in (1.4,2.8,5.0));f-=f.mean();f/=f.std();out.append(f*.6-.04)
    return T.tensor(np.array(out),dtype=T.float32)
def al(g,lam,rho):return ((T.relu(lam+rho*g).square()-lam.square())/(2*rho)).sum()/max(1,math.sqrt(g.numel()))
def run(seed,h,w,steps,start,out,sets,refs,ref_loss,cap=23,resume=None):
    phi=T.nn.Parameter(init(seed,h,w) if resume is None else resume['phi'].clone()); A=T.nn.Parameter(T.tensor(float(start)));p=T.nn.Parameter(T.tensor(29.) if resume is None else resume['P'].clone());t=T.nn.Parameter(T.tensor(.05));opt=T.optim.Adam([{'params':[phi],'lr':.04},{'params':[A,p],'lr':.055},{'params':[t],'lr':.012}]);rho=8.;lam=None;act=None;logs=[];initial=top(field(phi.detach())[:,0].numpy());scale=[max(float(r.min()),.001) for r in refs];scale[4]=max(float(T.quantile(refs[4],.10)),.10)
    out.mkdir(exist_ok=True,parents=True)
    for step in range(steps):
        eps=.26*(.055/.26)**(step/max(steps-1,1)); a=bank(phi,eps); refresh=step%12==0 or act is None; m,loss,act,full=evaluate(a,A,p,sets,0,None if refresh else act)
        g=[t-m[k]/scale[k] for k in range(3)]+[1.-m[3]/refs[3].clamp_min(1.),t-m[4]/scale[4]];g.append((loss[1:]-ref_loss[1:])/.25);g.append((loss[:1]-ref_loss[:1])/.25)
        if lam is None:lam=[T.zeros_like(v) for v in g]
        # Active worst-identity structural repair avoids waiting for the scalar
        # epigraph to catch up after the discrete component working set switches.
        core=m[4].reshape(36,35)/scale[4]; worst=-.10*T.logsumexp(-core/.10,dim=1); repair=-.10*T.logsumexp(-worst/.10,dim=0)
        objective=-t-.75*repair+loss[0]*.08+sum(al(v,l,rho) for v,l in zip(g,lam));opt.zero_grad();objective.backward();grad=float(phi.grad.norm());opt.step()
        with T.no_grad():
            A.clamp_(9,cap);p.clamp_(25,33);t.clamp_(-2,5);phi.clamp_(-3,3);phi.copy_(phi+.006*(F.avg_pool2d(phi[:,None],3,1,1)[:,0]-phi));
            if step%4==3:lam=[T.relu(l+rho*v.detach()) for l,v in zip(lam,g)]
        if refresh or step==steps-1:
            row={'step':step,'A':float(A.detach()),'P':float(p.detach()),'t':float(t.detach()),'min':[float(v.detach().min()) for v in m],'loss':loss.detach().tolist(),'max_violation':[float(v.detach().max()) for v in g],'grad':grad};logs.append(row);print(seed,row,flush=True)
            T.save({'phi':phi.detach(),'A':A.detach(),'P':p.detach(),'eps':eps,'t':t.detach(),'lam':lam},out/'state.pt');(out/'trace.json').write_text(json.dumps({'seed':seed,'initial_topology':initial,'final_topology':top(field(phi.detach())[:,0].numpy()),'trace':logs},indent=2))
    out.mkdir(exist_ok=True,parents=True);T.save({'phi':phi.detach(),'A':A.detach(),'P':p.detach(),'eps':eps,'t':t.detach(),'lam':lam},out/'state.pt');(out/'trace.json').write_text(json.dumps({'seed':seed,'initial_topology':initial,'final_topology':top(field(phi.detach())[:,0].numpy()),'trace':logs},indent=2));return out
def reference(sets,h,w):
    a=T.tensor(P.control('DejaVu Sans Mono',29)); A=T.tensor(float(a.shape[-1]));p=T.tensor(29.);a=F.interpolate(a[:,None],size=(h+2,w+2),mode='bilinear',align_corners=False)[:,0];m,l,_,_=evaluate(a,A,p,sets,0);return [v.detach() for v in m],l.detach()
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--steps',type=int,default=72);p.add_argument('--seed',type=int,default=89001);p.add_argument('--width',type=float,default=15);p.add_argument('--h',type=int,default=24);p.add_argument('--w',type=int,default=16);p.add_argument('--cap',type=float,default=23);args=p.parse_args();sets=corpus(89);refs,ref_loss=reference(sets,args.h,args.w);print('reference', [float(r.min()) for r in refs],ref_loss.tolist(),flush=True);(R/'reference.json').write_text(json.dumps({'min':[float(r.min()) for r in refs],'core_q10':float(T.quantile(refs[4],.10)),'loss':ref_loss.tolist()}));run(args.seed,args.h,args.w,args.steps,args.width,R/str(args.seed),sets,refs,ref_loss,args.cap)
