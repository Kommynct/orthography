"""Crisp subpixel forward pass, relaxed derivatives; all identities jointly optimized."""
import argparse,json,time,sys
from pathlib import Path
import numpy as np
import torch as T
from torch.nn import functional as F
from preview import Program,ROOT,W,H,CH,blur,save,I,J
from robust import selected_alignment,component_masks,components,contextual,risk,upper
class Crisp(Program):
    def geometry(self):
        r=.8+2.2*self.rad.sigmoid();margin=r+.55;p=margin[...,None]+self.xy.sigmoid()*(self.xy.new_tensor([W,H])-2*margin[...,None]);i,j=self.edges.T;a,b=p[:,i],p[:,j];d=b-a;n=T.stack((-d[...,1],d[...,0]),-1);middle=(a+b)/2
        # Bound the quadratic handle in the safe cell, without clipping the outline.
        move=.58*self.bend.tanh()[...,None]*n;rr=T.maximum(r[:,i],r[:,j])[...,None]+.3;lower=(middle-rr)/(-move).clamp_min(1e-6);upper=(self.xy.new_tensor([W,H])-rr-middle)/move.clamp_min(1e-6);lim=T.where(move<0,lower,upper).amin(-1).clamp(0,1);c=middle+lim[...,None]*move
        return p,r,a,c,b,self.cap.sigmoid()
    def raster(self,hard,tau,temperature=.20):
        p,r,a,c,b,cap=self.geometry();gates=T.cat([self.stroke,self.face,self.dot],1);soft=(gates/tau).sigmoid();binary=(gates>=0).float();g=soft+(binary-soft).detach() if hard else soft
        # Two phases per forward pass, all four over each consecutive pair of steps.
        shifts=((-0.25,-0.25),(.25,.25)) if self.phase%2==0 else ((-.25,.25),(.25,-.25));grid=(self.grid[None]+self.grid.new_tensor(shifts)[:,None]).reshape(-1,2)
        t=T.linspace(0,1,9);path=(1-t[None,None,:,None])**2*a[:,:,None]+2*t[None,None,:,None]*(1-t[None,None,:,None])*c[:,:,None]+t[None,None,:,None]**2*b[:,:,None]
        i,j=self.edges.T;rr=r[:,i,None]*(1-t)+r[:,j,None]*t;z=path[:,:,:-1];d=path[:,:,1:]-z;delta=grid-z[:,:,:,None];u=(delta*d[:,:,:,None]).sum(-1)/d.square().sum(-1)[...,None].clamp_min(1e-6);u=u.clamp(0,1);dist=(delta-u[...,None]*d[:,:,:,None]).square().sum(-1).clamp_min(1e-8).sqrt()-rr[:,:,:-1,None]-(rr[:,:,1:]-rr[:,:,:-1])[...,None]*u;sd=dist.amin(2)
        v0=F.normalize(c-a,dim=-1);v1=F.normalize(b-c,dim=-1);end0=-((grid-a[:,:,None])*v0[:,:,None]).sum(-1)-r[:,i,None]*cap[:,:,0,None];end1=((grid-b[:,:,None])*v1[:,:,None]).sum(-1)-r[:,j,None]*cap[:,:,1,None];sd=T.maximum(T.maximum(sd,end0),end1)
        tri=p[:,self.faces];q=tri.roll(-1,2);v=q-tri;rel=grid-tri[:,:,:,None];cross=v[...,0,None]*rel[...,1]-v[...,1,None]*rel[...,0];orient=T.sign((v[:,:,0,0]*v[:,:,1,1]-v[:,:,0,1]*v[:,:,1,0]).detach());face=-(cross*orient[:,:,None,None]/v.norm(dim=-1).clamp_min(.001)[...,None]).amin(2);dot=(grid-p[:,:,None]).norm(dim=-1)-r[:,:,None]
        fields=T.cat([sd,face,dot],1);prob=T.sigmoid(-fields/temperature);occ=prob+((fields<=0).float()-prob).detach() if hard else prob;parts=occ*g[...,None];image=1-(1-parts).prod(1);return image.reshape(36,2,H,W).mean(1),parts.reshape(36,-1,2,H*W).mean(2),g,soft

def run(seed,steps,out):
    T.set_num_threads(4);T.manual_seed(seed);m=Crisp(seed,k=6);initial={k:v.detach().clone() for k,v in m.named_parameters()};assert all((getattr(m,k)<0).all() for k in ('stroke','face','dot'));opt=T.optim.Adam(m.parameters(),lr=.055);out.mkdir(parents=True,exist_ok=True);history=[];cache=None;start=time.monotonic();duals=None
    for step in range(steps):
        m.phase=step;hard=step>=int(.22*steps);tau=max(.45,1-.55*step/steps);a,p,g,soft=m.raster(hard,tau,.23);st,cache=selected_alignment(a,cache,step%4==0);mask,count=component_masks(a);bag,shared,c,frac=components(a,mask);optical,context=contextual(a,step)
        area=a.sum((1,2));peak=blur(a,2.5).amax((1,2));vis=T.cat([(45-area)/45,(area-155)/80,(.34-peak)/.34]);points,r,aa,cc,bb,_=m.geometry();tri=points[:,m.faces];d=tri.roll(-1,2)-tri;inradius=(d[:,:,0,0]*d[:,:,1,1]-d[:,:,0,1]*d[:,:,1,0]).abs()/d.norm(dim=-1).sum(2).clamp_min(.01);validity=T.cat([((1.25-inradius)*g[:,len(m.edges):len(m.edges)+len(m.faces)]).flatten(),((2.5-(bb-aa).norm(dim=-1))*g[:,:len(m.edges)]).flatten()/2]);ca=c.sum((2,3));cp=blur(c.reshape(-1,H,W),1.2).amax((1,2)).reshape(36,4);frag=(frac*((.46-cp).relu()/.46).square()).sum(1).mean()
        remain=(1-p).clamp_min(1e-6);unique=(p*remain.prod(1,keepdim=True)/remain).sum(-1);mass=p.sum(-1);red=(.15*mass-unique).relu().sum()/mass.sum().clamp_min(1)
        # Independent augmented residuals; thresholds are proposal targets only.
        # No pair or visibility residual can be compensated by a lower one in its dual update.
        rr=T.cat([(st-.75)/.25,(bag-.82)/.18,(shared-.78)/.22,(optical.flatten()-.90)/.10,(context.flatten()-.962)/.038,vis,validity]);pos=rr.relu()
        if duals is None or step==int(.22*steps):duals=T.full_like(rr,.1)
        aug=(duals*pos+1.5*pos.square()).mean()+.06*pos.max().square();full=risk(st);part=risk(bag.clamp_max(.99999));sr=risk(shared);op=risk(optical);cx=risk(context)
        loss=aug+.32*full.mean()+.2*upper(full)+.32*part.mean()+.24*upper(part)+.15*sr.mean()+.12*upper(sr)+.30*op.mean()+.13*upper(op)+.26*cx.mean()+.18*upper(cx)+9*vis.relu().square().mean()+3*vis.relu().max().square()+1.5*validity.relu().square().mean()+.8*validity.relu().max().square()+.8*frag+.6*red+.01*soft.mean()
        gates=T.cat([m.stroke,m.face,m.dot],1);loss=loss+1.2*(.28-gates.max(1).values).relu().mean();opt.zero_grad();loss.backward();T.nn.utils.clip_grad_norm_(m.parameters(),5);opt.step();duals=(duals+.08*rr.detach()).clamp_min(.05)
        if step==int(.7*steps):
            for pg in opt.param_groups:pg['lr']=.025
        if step%20==0 or step==steps-1:
            row={'step':step,'hard':hard,'loss':float(loss.detach()),'structural_max':float(st.max().detach()),'component_bag_max':float(bag.max().detach()),'component_bag_mean':float(bag.mean().detach()),'context_max':float(context.max().detach()),'ink_min':float(area.min().detach()),'estimated_components':sum(count),'max_proposal_residual':float(pos.max().detach()),'seconds':time.monotonic()-start};history.append(row);print(json.dumps(row),flush=True)
            if hard:
                try:sh,pr=m.native();save(out,m,sh,pr,history,seed,initial)
                except (ValueError,Exception) as e:print(type(e).__name__+': '+str(e),flush=True)
    return m
if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--seed',type=int,default=109003);ap.add_argument('--steps',type=int,default=240);ap.add_argument('--out',type=Path,default=ROOT/'phase109/109003');x=ap.parse_args();run(x.seed,x.steps,x.out)
