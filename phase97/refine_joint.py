"""Joint continuous similarity-transform refinement of all 36 native programs.
The differentiable raster is a relaxation only. Actual geometry, structural
risk, exhaustive optics and blank margin must pass one atomic transaction.
"""
import argparse,copy,json,time
from pathlib import Path
import numpy as np
import torch as T
import torch.nn.functional as F
import strict_generate as S
G=S.G;Q=S.Q;C=S.C;N=36;I,J=np.triu_indices(N,1);T.set_num_threads(2)

def transform(a,v):
    # Forward geometry: scale*rotation about cell center + translation.
    c=T.cos(v[:,3]);s=T.sin(v[:,3]);k=T.exp(-v[:,2]);w=Q.A/2;h=Q.P/2
    m=T.stack([c*k,s*k*h/w,-s*k*w/h,c*k],1).reshape(N,2,2)
    b=-(m@T.stack([v[:,0]/w,v[:,1]/h],1)[:,:,None]);theta=T.cat([m,b],2)
    z=F.grid_sample(a[:,None],F.affine_grid(theta,a[:,None].shape,align_corners=False),align_corners=False,mode='bilinear',padding_mode='zeros')
    return F.avg_pool2d(z,2,2)[:,0]

def blur(a,s):
    r=int(4*s+.5);x=T.arange(-r,r+1,dtype=a.dtype);k=T.exp(-.5*(x/s)**2);k=k/k.sum();z=F.pad(a[:,None],(r,r,r,r));z=F.conv2d(z,k[None,None,None,:],padding=(0,r));z=F.conv2d(z,k[None,None,:,None],padding=(r,0));return z[:,0]

def margins(a,s,flank):
    b=blur(T.cat([a,T.zeros_like(a[:1])]),s);n=N+1;w=15;f=b.reshape(n,-1);g0=f@f.T;g1=b[:,:,w:].reshape(n,-1)@b[:,:,:-w].reshape(n,-1).T
    g2=b[:,:,2*w:].reshape(n,-1)@b[:,:,:-2*w].reshape(n,-1).T if b.shape[-1]>2*w else T.zeros_like(g0);diag=T.diag(g0);l,r=T.meshgrid(flank,flank,indexing='ij');l=l.flatten();r=r.flatten();c=diag[l]+diag[r]+2*g2[l,r];v=g1[l,:n]+g1[:n,r].T;e=c[:,None]+diag[None]+2*v
    d=2-2*(c[:,None,None]+g0[None]+v[:,:,None]+v[:,None,:])/T.sqrt((e[:,:,None]*e[:,None,:]).clamp_min(1e-12));d=d.amin(0);return d[I,J],d[:N,N]

def loss(a,v,flank,lex):
    z=transform(a,v);obj=T.zeros((),dtype=z.dtype);parts=[]
    for s,t,w in [(2.5,.004,1.),(1.2,.008,.5)]:
        m,b=margins(z,s,flank);obj+=w*(t*T.logsumexp(-m/t,0)+.2*t*T.logsumexp(-b/t,0)+.015*(lex*T.exp(-m/.045)).sum());parts.append(float(m.detach().min()))
    obj+=.002*(v[:,:2].square().mean()+16*v[:,2:].square().mean());return obj,parts

def apply(g,v):
    out=[];center=np.array([Q.A/2,Q.P/2]);
    for old,x in zip(g,v):
        q=copy.deepcopy(old);c=np.cos(x[3]);s=np.sin(x[3]);k=np.exp(x[2]);M=np.array([[c,-s],[s,c]])*k;q['p']=((np.array(q['p'])-center)@M.T+center+x[:2]).tolist();q['w']=(np.array(q['w'])*k).tolist();q['round']*=k
        for f in q['faces']:f['wall']*=k;f['round']*=k
        # Relations in this run are intrinsic graph/coordinate relationships,
        # not inherited axis-specific ties. Do not silently transform ties.
        if q.get('ties') or q.get('mirror'):raise ValueError('explicit axis relations require separate transform parameterization')
        out.append(q)
    return out

def main(src,dst,steps,project=False):
    j=json.loads((src/'programs.json').read_text());g=[j['mapping'][x] for x in Q.CH];aa=[Q.raster(Q.shape(q)) for q in g];a=T.tensor(np.stack(aa),dtype=T.float64);flank=T.tensor(np.r_[np.argsort(-np.sum(aa,axis=(1,2)))[:6],N]);stats=Q.assign.stats('word',30000);lex=T.tensor((stats[0]+stats[0].T)[I,J],dtype=T.float64);v=T.zeros((N,4),dtype=T.float64,requires_grad=True);optimizer=T.optim.Adam([v],lr=.018);bounds=T.tensor([.58,.80,.07,.12],dtype=T.float64)
    # Directional derivative at a non-grid-aligned transform to avoid
    # choosing a bilinear interpolation kink as the test point.
    rng=np.random.default_rng(9703);x=T.tensor(rng.uniform(-.007,.007,(N,4)),dtype=T.float64,requires_grad=True);direction=T.tensor(rng.normal(size=(N,4)),dtype=T.float64);direction/=direction.norm();f=lambda u:loss(a,u,flank,lex)[0];grad=T.autograd.grad(f(x),x)[0];eps=1e-5;fd=float((f(x+eps*direction)-f(x-eps*direction)).detach()/(2*eps));ad=float((grad*direction).sum());check={'AD':ad,'FD':fd,'absolute_error':abs(ad-fd)};trace=[]
    for step in range(steps):
        val,parts=loss(a,v,flank,lex);optimizer.zero_grad();val.backward();optimizer.step()
        with T.no_grad():v.copy_(T.maximum(-bounds,T.minimum(bounds,v)))
        if step%10==0 or step==steps-1:trace.append({'step':step,'relaxation':float(val.detach()),'sampled_margin':parts})
    oldexact=S.exact(aa);oldf=[C.describe(x) for x in aa];d,risk,_=G.matrices(aa,oldf,np.arange(N),None,2)
    def structural(r):return np.array([r.max(),r.sum(1).max(),r[I,J].mean()])
    oldrisk=structural(risk);trials=[];chosen=None
    for scale in (1.,.5,.25,.125):
        delta=v.detach().numpy()*scale
        if project:
            # Projection only enforces each program's local geometry validity;
            # no individual recognition/structural improvement is accepted.
            factors=np.ones(N);cand=apply(g,delta);record=[G.record(q) for q in cand]
            for _ in range(8):
                bad=np.array([x is None for x in record]);
                if not bad.any():break
                factors[bad]*=.5;cand=apply(g,delta*factors[:,None]);record=[G.record(q) if b else x for q,b,x in zip(cand,bad,record)]
            bad=np.array([x is None for x in record]);factors[bad]=0.;cand=apply(g,delta*factors[:,None]);record=[G.record(q) if b else x for q,b,x in zip(cand,bad,record)]
            row={'scale':scale,'invalid_programs':sum(x is None for x in record),'projection_factors':factors.tolist()}
        else:
            cand=apply(g,delta);record=[G.record(q) for q in cand];row={'scale':scale,'invalid_programs':sum(x is None for x in record)}
        if any(x is None for x in record):trials.append(row);continue
        a2,f2=map(list,zip(*record));ex=S.exact(a2);d2,r2,_=G.matrices(a2,f2,np.arange(N),None,2);rr=structural(r2);row.update(exact=ex.tolist(),risk=rr.tolist());ok=np.all(ex>=oldexact-1e-7) and np.all(rr<=oldrisk+1e-8) and ex[:,0].sum()>oldexact[:,0].sum()+1e-7;row['accepted']=bool(ok);trials.append(row)
        if ok:chosen=cand;break
    dst.mkdir(exist_ok=True);report={'source':src.name,'gradient':check,'relaxed_trace':trace,'exact_before':oldexact.tolist(),'structural_before':oldrisk.tolist(),'trials':trials,'accepted':chosen is not None,'geometric_projection':project,'scope':'144 coupled continuous variables: x/y translation, isotropic scale, rotation. Native point and stroke graph topology fixed. Not full node-wise continuous optimization.'};(dst/'refinement.json').write_text(json.dumps(report,indent=2));print(json.dumps(report),flush=True)
    if chosen is not None:
        j['mapping']=dict(zip(Q.CH,chosen));j['meta']['joint_continuous_refinement']=report;(dst/'programs.json').write_text(json.dumps(j,indent=2));Q.export(dst)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('src',type=Path);p.add_argument('dst',type=Path);p.add_argument('--steps',type=int,default=60);p.add_argument('--project',action='store_true');v=p.parse_args();main(v.src,v.dst,v.steps,v.project)
