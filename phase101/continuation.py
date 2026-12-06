"""Joint soft-topology continuation, small native fixture, no alphabet run.
All gates and coordinates remain jointly variable. Exact audits remain separate
from the differentiable proposal; infeasible checkpoints never become commits.
"""
import sys,json
from pathlib import Path
import numpy as np
import torch as T
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'phase100'))
from joint_graph import GraphBatch,residuals as optical_proxy
from stable_paths import residuals as path_proxy
from gate import assess_model,compare
from test_overhaul import policy
import context as C
import witness

class ContinuationGraph(GraphBatch):
    tau=1.
    hard_feedback=False
    def controls(self,hard=False):
        if not (hard or self.hard_feedback):
            c,r,_=super().controls(False);return c,r,(self.edge/self.tau).sigmoid()
        # Hard adjacency and smooth-node eligibility are identical in the
        # forward proposal and native renderer. Shared tangent axes must lie
        # between opposite outgoing rays, not merely be collinear.
        extent=self.xy.new_tensor(self.cell);p=2.9+(extent-5.8)*self.xy.sigmoid();r=.75+1.9*self.width.sigmoid()
        binary=(self.edge>=0).to(p.dtype);g=(self.edge/self.tau).sigmoid();g=binary if hard else (g+(binary-g).detach())*(1-2e-6)+1e-6
        i,j=self.ij.T;a,b=p[:,i],p[:,j];d=b-a;L=d.norm(dim=-1,keepdim=True).clamp_min(1e-6);u=d/L;v=T.stack((-u[...,1],u[...,0]),-1);bend=self.bend.tanh()*.42
        c=a+d/3+bend[...,0,None]*L*v;e=b-d/3+bend[...,1,None]*L*v
        axis=T.stack((self.angle.cos(),self.angle.sin()),-1);active=binary.detach().cpu().numpy();elig=T.zeros_like(self.smooth);projected=[]
        for n in range(self.n):
            row=[]
            for k in range(self.k):
                incident=[u[n,q] if k==aa else -u[n,q] for q,(aa,bb) in enumerate(self.ij.tolist()) if active[n,q] and k in (aa,bb)]
                x=axis[n,k]
                if len(incident)==2:
                    elig[n,k]=1;aa,bb=incident;dif=aa-bb;fallback=dif/dif.norm().clamp_min(1e-8);x=T.where(((x@aa)*(x@bb)<-1e-5),x,fallback)
                row.append(x)
            projected.append(T.stack(row))
        axis=T.stack(projected);sm=self.smooth.sigmoid();bs=(self.smooth>=0).to(p.dtype);sm=(bs if hard else sm+(bs-sm).detach())*elig
        ti,tj=axis[:,i],axis[:,j];ti=ti*T.where((ti*u).sum(-1,keepdim=True)>=0,1.,-1.);tj=tj*T.where((tj*u).sum(-1,keepdim=True)>=0,1.,-1.)
        c=T.lerp(c,a+ti*L/3,sm[:,i,None]);e=T.lerp(e,b-tj*L/3,sm[:,j,None])
        return T.stack((a,c,e,b),-2),T.stack((r[:,i],r[:,j]),-1),g

def active_witnesses(a,p,count=8):
    vals={};witnesses={};n=len(a)
    for s in (1.2,2.5):
        for mode,(d,w) in C.audit(a,s).items():
            pf,bf=p.optical_floors[s,mode]
            for i in range(n):
                for j in range(i+1,n+1):
                    key=f'optical/{s}/{mode}/{i}/{j}' if j<n else f'blank/{s}/{mode}/{i}'
                    vals[key]=float(1-d[i,j]/(pf if j<n else bf));witnesses[key]=w[i,j]
    # Include most threatened pair of each identity, rather than allowing
    # one worst pair to consume all contextual proposal effort.
    keys=set(sorted(vals,key=lambda k:-vals[k])[:count])
    for i in range(n):
        own=[k for k in vals if i in map(int,k.split('/')[3:])];keys.add(max(own,key=vals.get))
    return witnesses,sorted(keys),max(vals.values())

def run(model,p,steps=260,refresh=10):
    opt=T.optim.Adam(model.parameters(),lr=.065);trace=[];native=[];dual=None;other_dual=None
    for it in range(steps):
        # Temperature is held high initially to let inactive adjacency
        # variables receive gradients; anneal only after ink grows.
        model.tau=float(max(.5,1.-.5*max(0,it-60)/(steps-60)))
        # Once every identity has activated ink, give the optimizer the
        # hard graph in the forward pass and soft gate derivatives backward.
        model.hard_feedback=bool(it>=60 and (model.edge.detach().amax(1)>=0).all())
        a=model.raster(temperature=max(.10,.32*model.tau))
        if it%refresh==0 or dual is None:
            w,keys,v=active_witnesses(a.detach().numpy(),p);dual=T.full((len(keys),),.2,dtype=a.dtype)
        r=witness.residuals(a,p,w,keys);s=path_proxy(model);o=optical_proxy(a,pair_floor=.10,visibility=.10);g=(model.edge/model.tau).sigmoid()
        rp=r.clamp_min(0);sp=s.clamp_min(0);op=o.clamp_min(0)
        # Independent positive residual penalties in the proposal only;
        # not a weighted acceptance score. A frozen witness is refreshed.
        # Absolute contrast, area and nonempty hardening are essential: normalized
        # optical margins alone can be excellent for nearly invisible ink.
        vis=[]
        for sig, floor in zip((0.,.6,1.2,2.5),p.peak_floors):
            z=a if sig==0 else witness.basis(a,sig,((0.,0.),))[0][1,:len(a)]
            vis.append(1-z.flatten(1).amax(1)/floor)
        vis.append(1-a.sum((1,2))/p.area_floor)
        logit=model.edge.amax(1)
        # Existence of one active primitive per identity, not a count quota.
        # Use logits to avoid vanishing gradient when all gates are closed.
        for i in range(model.n):
            fills=[v for (ident,_),v in zip(model.cycles,model.fill) if ident==i]
            if fills:logit=T.cat((logit[:i],T.maximum(logit[i],T.stack(fills).max())[None],logit[i+1:]))
        vis.append(1-logit)
        q=T.cat((s,o,*vis));qp=q.clamp_min(0)
        if other_dual is None:other_dual=T.full_like(q,.2)
        loss=(dual*rp+rp.square()).mean()+(other_dual*qp+2*qp.square()).mean()+.02*(g*(1-g)).mean()*it/steps
        opt.zero_grad();loss.backward();opt.step();dual=(dual+.12*r.detach()).clamp_min(.02);other_dual=(other_dual+.12*q.detach()).clamp_min(.02)
        if it%refresh==0 or it==steps-1:
            row={'step':it,'temperature':model.tau,'hard_feedback':model.hard_feedback,'last_rescan_soft_worst_context_residual':v,'active_edges':(model.edge.detach()>=0).sum(1).tolist(),'loss':float(loss.detach()),'active_witnesses':len(keys)}
            try:
                out=assess_model(model,p);z=np.array(list(out['residuals'].values()));row.update(native_max=float(z.max()),native_positive=int((z>1e-8).sum()),native_feasible=out['feasible']);native.append(out['residuals'])
            except ValueError as e:row['native_error']=str(e)
            trace.append(row);print(row,flush=True)
    return trace,native

def main():
    T.set_num_threads(1);m=ContinuationGraph(4,4,seed=101);initial=m.xy.detach().clone();assert all(x.is_empty for x in m.native()[0]);trace,native=run(m,policy(4));out={'trace':trace,'identities_moved':int(((m.xy.detach()-initial).abs().sum((1,2))>1e-8).sum()),'native_feasible_checkpoints':sum(q.get('native_feasible',False) for q in trace),'scope':'four arbitrary latent graphs; not generated alphabet or human-calibrated thresholds','release_qualified':False};(Path(__file__).parent/'continuation_validation.json').write_text(json.dumps(out,indent=2))
if __name__=='__main__':main()
