"""Phase109b: simultaneous hard graph proposal with component-aware and contextual stress.
All gates begin closed, no historical geometry, no discrete proposal bank.
"""
import argparse,json,time,sys
from pathlib import Path
import numpy as np
import torch as T
from torch.nn import functional as F
from scipy.ndimage import label,distance_transform_edt
from preview import Program,ROOT,W,H,CH,blur,save,I,J,ROT

# Shift the integration lattice each step. Average four subpixel offsets at each
# nominal cell. The hard native export remains an independent polygon union.
class Robust(Program):
    def raster(self,hard,tau,temperature=.18):
        old=self.grid
        # Integrate four subpixel phases in a single forward call. The base
        # implementation reshapes its output, so accumulate phase images.
        phase=int(getattr(self,'phase',0));shifts=((-.25,-.25),(.25,.25)) if phase%2==0 else ((-.25,.25),(.25,-.25))
        arr=[];parts=[]
        for dx,dy in shifts:
            self.grid=old+old.new_tensor([dx,dy]);a,p,g,s=super().raster(hard,tau,temperature);arr.append(a);parts.append(p)
        self.grid=old
        return T.stack(arr).mean(0),T.stack(parts).mean(0),g,s

N=20
Y,X=T.meshgrid(T.linspace(-2.55,2.55,N),T.linspace(-2.55,2.55,N),indexing='ij');GRID=T.stack((X,Y),-1)
Y0,X0=T.meshgrid(T.arange(H)+.5,T.arange(W)+.5,indexing='ij')
# Common translation, uniform scale, orientation and reflection hypotheses.
# These are geometric alignment probes, not candidate shapes.
TRANS=[]
for r in ROT:
    for s in (.82,1.,1.22):
        for x,y in ((0.,0.),(.32,0.),(-.32,0.),(0.,.32),(0.,-.32)):
            TRANS.append(GRID@r.T*s+T.tensor([x,y]))
TRANS=T.stack(TRANS);BASIC=T.einsum('hwi,vji->vhwj',GRID,ROT)

def moments(a):
    m=a.sum((1,2)).clamp_min(.01);x=(a*X0).sum((1,2))/m;y=(a*Y0).sum((1,2))/m
    r=((a*((X0-x[:,None,None])**2+(Y0-y[:,None,None])**2)).sum((1,2))/m).clamp_min(.25).sqrt()
    return T.stack((x,y),-1),r

def transform(a,cen,r,coords):
    n,v=len(a),len(coords);q=coords[None]*r[:,None,None,None,None]+cen[:,None,None,None,:];q=q/T.tensor([W/2,H/2])-1
    return F.grid_sample(a[:,None].expand(-1,v,-1,-1).reshape(-1,1,H,W),q.reshape(-1,N,N,2),align_corners=False).reshape(n,v,N*N)

def selected_alignment(a,cache=None,refresh=True):
    cen,r=moments(a);base=transform(a,cen,r,BASIC[:1])[:,0]
    if refresh or cache is None:
        with T.no_grad():
            best=T.full((36,36),-1.);ids=T.zeros((36,36),dtype=T.long)
            for start in range(0,len(TRANS),32):
                z=transform(a,cen,r,TRANS[start:start+32]);d=2*(base@z.reshape(-1,N*N).T).reshape(36,36,-1)/(base.square().sum(1)[:,None,None]+z.square().sum(2)[None]).clamp_min(1e-6);v,k=d.max(-1);ids=T.where(v>best,k+start,ids);best=T.maximum(best,v)
            cache=ids
    # Re-evaluate the strongest witness in both directions, gradients through
    # all 630 pairings. No frozen identity, no compensation for omitted pairs.
    aa=T.cat([I,J]);bb=T.cat([J,I]);idx=cache[aa,bb];q=TRANS[idx]*r[bb,None,None,None]+cen[bb,None,None,:];q=q/T.tensor([W/2,H/2])-1
    z=F.grid_sample(a[bb,None],q,align_corners=False).flatten(1);x=base[aa];v=2*(x*z).sum(1)/(x.square().sum(1)+z.square().sum(1)).clamp_min(1e-6);return T.maximum(v[:len(I)],v[len(I):]),cache

K=4

def component_masks(a):
    # Components estimated from current detached, integrated hard raster;
    # use nearest labeled foreground for continuous mass attribution.
    out=np.zeros((36,K,H,W),np.float32);counts=[]
    for n,x in enumerate(a.detach().numpy()):
        lab,k=label(x>.36,structure=np.ones((3,3),int));counts.append(k)
        if not k:out[n,0]=1;continue
        areas=np.bincount(lab.ravel(),weights=x.ravel(),minlength=k+1);order=np.argsort(-areas[1:])+1
        near=distance_transform_edt(lab==0,return_distances=False,return_indices=True);owner=lab[tuple(near)]
        for j,num in enumerate(order[:K]):out[n,j]=(owner==num)
        if k>K:out[n,-1]+=~np.isin(owner,order[:K])
    return T.from_numpy(out),counts

def components(a,mask):
    c=(a[:,None]*mask).reshape(-1,H,W);mass=c.sum((1,2)).reshape(36,K);frac=mass/mass.sum(1,keepdim=True).clamp_min(1e-6);cen,r=moments(c);z=transform(c,cen,r,BASIC);x=z[:,0];d=2*(x@z.reshape(-1,N*N).T).reshape(len(c),len(c),len(BASIC))/(x.square().sum(1)[:,None,None]+z.square().sum(2)[None]).clamp_min(1e-6);sim=d.amax(-1).reshape(36,K,36,K).permute(0,2,1,3);sim=T.maximum(sim,sim.permute(1,0,3,2));alive=(mass>1.)
    sim=sim*alive[:,None,:,None]*alive[None,:,None,:];# directed coverage of reusable parts, not location
    x=(sim.amax(-1)*frac[:,None,:]).sum(-1);bag=T.minimum(x,x.T)
    # Match a major portion in both glyphs; adding faint marks cannot cancel it.
    witness=(sim*T.minimum(frac[:,None,:,None],frac[None,:,None,:]).clamp_min(1e-9).sqrt()).amax((-1,-2))
    return bag[I,J],witness[I,J],c.reshape(36,K,H,W),frac

def contextual(a,step):
    # Sample deterministic flanker witnesses each iteration. Isolated and
    # context risks independent; all 630 identity pairs present in each scene.
    vals=[];basevals=[]
    for sig in (1.2,2.5):
        pad=8;z=blur(F.pad(a,(pad,pad,pad,pad)),sig);n=len(a);r=T.Generator().manual_seed(109100+step//4)
        # Center-translation uncertainty: every pair can select its own shift.
        b=F.normalize(z.flatten(1),dim=1);v=T.stack([T.roll(z,(y,x),dims=(1,2)) for y in (-2,0,2) for x in (-2,0,2)],1);f=F.normalize(v.flatten(2),dim=-1);s=(b@f.reshape(n*9,-1).T).reshape(n,n,-1).amax(-1);basevals.append(T.maximum(s,s.T)[I,J])
        # Padded triplet fields, no language guessing. 8 sampled flank pairs.
        left,right=T.randint(0,n+1,(2,8),generator=r);q=T.cat([z,T.zeros_like(z[:1])]);l=F.pad(q[left],(0,2*W));rr=F.pad(q[right],(2*W,0));center=F.pad(z,(W,W));scenes=center[None]+l[:,None]+rr[:,None];x=F.normalize(scenes.flatten(2),dim=-1);mat=x@x.transpose(1,2);vals.append(mat[:,I,J].amax(0))
    return T.stack(basevals),T.stack(vals)

def risk(s):
    # No empirical-rank clipping. Continuous steep inverse-margin pressure.
    return -T.log((1-s).clamp_min(1e-5))
def upper(s):return T.logsumexp(s.flatten()*7,0)/7

def run(seed,steps,out):
    T.set_num_threads(4);T.manual_seed(seed);m=Robust(seed);initial={k:v.detach().clone() for k,v in m.named_parameters()};assert all((getattr(m,k)<0).all() for k in ('stroke','face','dot'));opt=T.optim.Adam(m.parameters(),lr=.064);out.mkdir(parents=True,exist_ok=True);history=[];cache=None;start=time.monotonic()
    for step in range(steps):
        m.phase=step;hard=step>=int(.23*steps);tau=max(.40,1-.6*step/steps);a,p,g,soft=m.raster(hard,tau,.19 if hard else .26);st,cache=selected_alignment(a,cache,step%4==0);mask,count=component_masks(a);bag,shared,c,frac=components(a,mask);optical,context=contextual(a,step)
        area=a.sum((1,2));peak=blur(a,2.5).amax((1,2));visibility=((42-area).relu()/42).square().mean()+((area-150).relu()/70).square().mean()+((.32-peak).relu()/.32).square().mean()
        boundary=a[:,:1].mean()+a[:,-1:].mean()+a[:,:,:1].mean()+a[:,:,-1:].mean()
        points,r,aa,cc,bb,_=m.geometry();tri=points[:,m.faces];d=tri.roll(-1,2)-tri;inradius=(d[:,:,0,0]*d[:,:,1,1]-d[:,:,0,1]*d[:,:,1,0]).abs()/d.norm(dim=-1).sum(2).clamp_min(.01);validity=((1.15-inradius).relu().square()*g[:,len(m.edges):len(m.edges)+len(m.faces)]).mean()+((2.2-(bb-aa).norm(dim=-1)).relu().square()*g[:,:len(m.edges)]).mean()/4
        # Area and blur survival per component; no connectivity restriction.
        ca=c.sum((2,3));cp=blur(c.reshape(-1,H,W),1.2).amax((1,2)).reshape(36,K);frag=(frac*((.43-cp).relu()/.43).square()).sum(1).mean()
        remain=(1-p).clamp_min(1e-6);unique=(p*remain.prod(1,keepdim=True)/remain).sum(-1);mass=p.sum(-1);red=(.12*mass-unique).relu().sum()/mass.sum().clamp_min(1)
        # Penalize dominant recurring component motifs across the entire set.
        full=risk(st);part=risk(bag.clamp_max(.99999));sharedrisk=risk(shared);op=risk(optical);cx=risk(context)
        loss=.60*full.mean()+.33*upper(full)+.40*part.mean()+.18*upper(part)+.28*sharedrisk.mean()+.14*upper(sharedrisk)+.35*op.mean()+.25*upper(op)+.30*cx.mean()+.15*upper(cx)+4.0*visibility+.9*validity+.50*frag+.45*boundary+.65*red+.016*soft.mean()
        gates=T.cat([m.stroke,m.face,m.dot],1);loss=loss+.8*(.28-gates.max(1).values).relu().mean();opt.zero_grad();loss.backward();T.nn.utils.clip_grad_norm_(m.parameters(),4);opt.step()
        if step==int(.65*steps):
            for pg in opt.param_groups:pg['lr']=.03
        if step%15==0 or step==steps-1:
            row={'step':step,'hard':hard,'loss':float(loss.detach()),'structural_max':float(st.max().detach()),'component_bag_max':float(bag.max().detach()),'component_bag_mean':float(bag.mean().detach()),'context_max':float(context.max().detach()),'ink_min':float(area.min().detach()),'estimated_components':sum(count),'seconds':time.monotonic()-start};history.append(row);print(json.dumps(row),flush=True)
            if hard:
                try:sh,pr=m.native();save(out,m,sh,pr,history,seed,initial)
                except (ValueError,Exception) as e:print(type(e).__name__+': '+str(e),flush=True)
    return m
if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--seed',type=int,default=109002);ap.add_argument('--steps',type=int,default=180);ap.add_argument('--out',type=Path,default=ROOT/'phase109/109002');x=ap.parse_args();run(x.seed,x.steps,x.out)
