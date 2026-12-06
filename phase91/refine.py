import sys,json,math
from pathlib import Path
import numpy as np
import torch as T
import torch.nn.functional as F
from synth import *
sys.path.insert(0,str(ROOT/'phase89'))
import solve as S
T.set_num_threads(3)

def arrays(g):
    n=max(len(x['edges']) for x in g);m=max(len(x['points']) for x in g);p=np.zeros((36,m,2));i=np.zeros((36,n),int);j=i.copy();k=np.zeros((36,n));mask=np.zeros((36,n),bool)
    for x,q in enumerate(g):
        p[x,:len(q['points'])]=q['points']
        for y,(a,b,c) in enumerate(q['edges']):i[x,y]=a;j[x,y]=b;k[x,y]=c;mask[x,y]=True
    return [T.tensor(v) for v in (p,i,j,k,mask)]

def bank(p,i,j,k,mask,A,width,ss=2):
    # Coverage of a union of swept circular strokes. Straight segments remain straight;
    # curved segments are sampled in parametric space, not optimized as pixels.
    t=T.linspace(0,1,17,dtype=p.dtype);u=1-t;idx=T.arange(36)[:,None];a=p[idx,i];b=p[idx,j];d=b-a;normal=T.stack([-d[...,1],d[...,0]],-1);v=a[:,:,None,:]+d[:,:,None,:]*t[None,None,:,None]+(3*t*u)[None,None,:,None]*k[:,:,None,None]*normal[:,:,None,:]
    starts=v[:,:,:-1,:];ends=v[:,:,1:,:];d=ends-starts
    y,x=T.meshgrid((T.arange(round(P*ss),dtype=p.dtype)+.5)/ss,(T.arange(round(A*ss),dtype=p.dtype)+.5)/ss,indexing='ij');xy=T.stack([x,y],-1).reshape(-1,2);chunks=[]
    for z in xy.split(320):
        v=z[None,None,None,:,:]-starts[:,:,:,None,:];h=((v*d[:,:,:,None,:]).sum(-1)/d.square().sum(-1).clamp_min(1e-8)[:,:,:,None]).clamp(0,1);dis=(v-h[...,None]*d[:,:,:,None,:]).square().sum(-1).masked_fill(~mask[:,:,None,None],1e4);dist=dis.amin((1,2)).clamp_min(1e-9).sqrt();chunks.append(T.sigmoid((width[:,None]/2-dist)/.18))
    a=T.cat(chunks,1).reshape(36,round(P*ss),round(A*ss));return F.avg_pool2d(a[:,None],ss,ss)[:,0]

def objective(a,A,sets,active):
    z=T.cat([a,T.zeros_like(a[:1])]);G=[S.gram(S.blur(z,T.tensor(A),T.tensor(P),s),a.shape[-1]) for s in (1.2,2.5)];m=[]
    for k,g in enumerate(G):
        ix=active[k];m.append(S.context(g,S.CT[ix,0],S.CT[ix,1],S.I,S.J))
    sm=S.structmargin(a,T.tensor(A),T.tensor(P));vis=S.visibility(a,T.tensor(A),T.tensor(P));loss=S.wordloss(G[0],sets['word'][0]);num=S.wordloss(G[0],sets['number_strict'][0]);mix=S.wordloss(G[0],sets['mixed'][0]);soft=lambda x,t:t*T.logsumexp(-x/t,0)
    val=soft(m[0],.012)+2*soft(m[1],.007)+.08*soft(sm,.045)+.015*loss+.002*(num+mix)+.002*F.relu(46-a.sum((1,2))).square().mean();return val,[float(x.detach().min()) for x in m],float(sm.detach().min()),[float(x.detach()) for x in (loss,num,mix)]
def eval_crisp(g,A):
    a=T.tensor(np.stack([raster(q,A,4).reshape(29,4,round(A),4).mean((1,3)) for q in g]),dtype=T.float32);z=T.cat([a,T.zeros_like(a[:1])]);m=[];act=[]
    for s in (1.2,2.5):
        gg=S.gram(S.blur(z,T.tensor(A),T.tensor(P),s),a.shape[-1]);ix,v=S.active(gg);act.append(ix);m.append(float(v.min()))
    f=feat(np.stack([normalized(raster(q,A,2)) for q in g]));dd=1-f@f.T;dd+=np.eye(36)*100;return m+[float(dd.min())],act

def main(src,dst):
    j=json.loads((src/'programs.json').read_text());A=float(j['layout'][0]);g=list(j['mapping'].values());p,i,kj,bend,mask=arrays(g);p=p.float();bend=bend.float();initial=p.clone();w=T.full((36,),WIDTH);delta=T.zeros_like(p,requires_grad=True);bs=T.zeros_like(bend,requires_grad=True);opt=T.optim.Adam([delta,bs],lr=.025);sets=S.corpus(91);before,act=eval_crisp(g,A);print('crisp initial',before,flush=True)
    # Directional finite-difference test on actual differentiable renderer and fixed active set.
    x=(initial+.013).double().requires_grad_();q=bend.double();ww=w.double();direction=T.randn_like(x);direction/=direction.norm();f=lambda v:bank(v,i,kj,q,mask,A,ww,ss=1).square().mean();grad=T.autograd.grad(f(x),x)[0];eps=1e-4;fd=float((f(x+eps*direction)-f(x-eps*direction))/(2*eps));ad=float((grad*direction).sum());print('gradient',ad,fd,abs(ad-fd),flush=True)
    best=g;bestv=before;trace=[]
    # Coordinate updates are bounded; originally straight segments stay straight.
    for step in range(24):
        pos=initial+delta;cur=bend+bs*(bend!=0);a=bank(pos,i,kj,cur,mask,A,w,ss=1);v,m,sm,loss=objective(a,A,sets,act);reg=.02*delta.square().mean()+.08*bs.square().mean();opt.zero_grad();(v+reg).backward();opt.step()
        with T.no_grad():delta.clamp_(-.55,.55);bs.clamp_(-.07,.07)
        if step%4==3 or step==23:
            pp=(initial+delta).detach().numpy();bb=(bend+bs*(bend!=0)).detach().numpy();cand=[];bad=0
            for n,old in enumerate(g):
                q={'points':pp[n,:len(old['points'])].tolist(),'edges':[(a,b,float(bb[n,k])) for k,(a,b,c) in enumerate(old['edges'])]}
                # No approximate geometry accepted when analytic checks fail.
                if not valid(q,A):q=old;bad+=1
                cand.append(q)
            actual,_=eval_crisp(cand,A);rec={'step':step,'relaxed':m,'crisp':actual,'invalid_programs_reverted':bad,'word_losses':loss};trace.append(rec);print(rec,flush=True)
            if min(actual[k]/before[k] for k in range(3))>=.995 and actual[0]+actual[1]>bestv[0]+bestv[1]:best,bestv=cand,actual
    dst.mkdir(exist_ok=True);export(best,A,dst,{'refined_from':src.name,'crisp_before':before,'crisp_after':bestv,'accepted':best is not g,'gradient_AD':ad,'gradient_FD':fd,'gradient_abs_error':abs(ad-fd)});(dst/'refine_trace.json').write_text(json.dumps(trace,indent=2))
if __name__=='__main__':main(Path(sys.argv[1]),Path(sys.argv[2]))
