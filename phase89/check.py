import json,math,sys
import numpy as np
import torch as T
from scipy.ndimage import label
from solve import *
import outline58 as O
import edits85 as E

def tests():
    T.manual_seed(89); phi=init(911,18,14).double().requires_grad_();A=T.tensor(15.,dtype=T.double,requires_grad=True);p=T.tensor(29.,dtype=T.double,requires_grad=True);i=T.tensor([1,2,3]);j=T.tensor([2,3,4]);l=T.tensor([0,36,5]);r=T.tensor([7,2,36]);x=T.tensor([[1,2,3,36],[5,6,7,8]])
    def f(z,A,p):
        a=bank(z,.24);g=gram(blur(T.cat([a,T.zeros_like(a[:1])]),A,p,1.2),a.shape[-1]);return context(g,l,r,i,j).sum()+wordloss(g,x)+structmargin(a,A,p)[:20].mean()+visibility(a,A,p).mean()*.01
    v=f(phi,A,p);grad=T.autograd.grad(v,(phi,A,p));checks=[]
    for index,(q,g) in enumerate(zip((phi,A,p),grad)):
        d=T.randn_like(q);d=d/d.norm();eps=1e-5;args=[phi,A,p];plus=args.copy();minus=args.copy();plus[index]=q+eps*d;minus[index]=q-eps*d;fd=float((f(*plus)-f(*minus))/(2*eps));ad=float((g*d).sum());checks.append({'variable':['phi','advance','pitch'][index],'AD':ad,'FD':fd,'error':abs(ad-fd)})
    # Same physical raster and Gaussian grid, direct convolution/whole-field parity.
    rng=np.random.default_rng(89);raw=rng.random((36,29,15));a=T.tensor(np.concatenate([raw,np.zeros_like(raw[:1])]));gg=gram(blur(a,T.tensor(15.),T.tensor(29.),1.2),15);op=C.Optics(raw,1.2);zs=rng.integers(0,37,(128,3));rivals=rng.integers(0,37,128);v=context(gg,T.tensor(zs[:,0]),T.tensor(zs[:,2]),T.tensor(zs[:,1]),T.tensor(rivals)).numpy();direct=op.substitutions(zs)[np.arange(128),1,rivals];parity=float(np.max(abs(v-direct)))
    # Analytic target with two components and one hole, initialized with one component.
    yy,xx=T.meshgrid(T.linspace(-1,1,45),T.linspace(-1,1,45),indexing='ij');initial=.22-(xx+.35)**2-yy**2;ann=((xx+.35)**2+yy**2);target=((ann<.22)&(ann>.06))|((xx-.55)**2+yy**2<.09);z=initial.clone().requires_grad_();optim=T.optim.Adam([z],lr=.13);top0=top(z.detach()[None].numpy())[0]
    for _ in range(100):
        loss=F.binary_cross_entropy_with_logits(z/.2,target.float());optim.zero_grad();loss.backward();optim.step()
    top1=top(z.detach()[None].numpy())[0]
    # Scalar inequality AL toy: unconstrained x=2, constrained x<=.4; verify multiplier sign and residual.
    q=T.tensor(0.,requires_grad=True);lam=T.tensor(0.);rho=8.;opt=T.optim.SGD([q],lr=.04)
    for k in range(160):
        loss=(q-2).square()+al(q-.4,lam,rho);opt.zero_grad();loss.backward();opt.step()
        if k%8==7:lam=T.relu(lam+rho*(q.detach()-.4))
    return {'gradients':checks,'optical_parity_error':parity,'topology_toy':{'before':top0,'after':top1,'target':top(target[None].numpy())[0]},'inequality_toy':{'x':float(q.detach()),'lambda':float(lam),'violation':float(q.detach()-.4),'stationarity':float(2*(q.detach()-2)+lam)}}

def gate(raw):
    rejected=0;blank=0
    for i in range(36):
        for j in range(i+1,36):
            a=raw.copy();a[j]=a[i]
            try:C.exact_gate(a)
            except C.Collision:rejected+=1
        a=raw.copy();a[i]=0
        try:C.exact_gate(a)
        except C.Collision:blank+=1
    return {'copy_rejected':rejected,'blank_rejected':blank}

def audit(d,full=False):
    s=T.load(d/'state.pt',weights_only=True);j=json.loads((d/'alphabet89.json').read_text());A,P0=j['layout'];g=[[np.array(c) for c in j['mapping'][k]] for k in CH];w,h=round(A),round(P0); raw=np.stack([O.raster(q,w,h,ss=6) for q in g]);C.exact_gate(raw);res={'layout':j['layout'],'raster_layout':[w,h],'collision_gate':gate(raw),'contexts':{},'export':{},'adversarial':{}}
    # Cubic, original field (crisp and relaxed) parity across numerical scale/phase.
    phi=field(s['phi']);sets=corpus(89);refs,ref_loss=reference(sets,*s['phi'].shape[-2:]);refscale=[max(float(v.min()),.001) for v in refs];
    for kind,a in [('relaxed',bank(s['phi'],s['eps'])),('crisp',T.sigmoid(phi[:,0]/.025)),('cubic',T.tensor(np.stack([O.raster(q,phi.shape[-1],phi.shape[-2],ss=8) for q in g])))]:
        m,l,_,_=evaluate(a,s['A'],s['P'],sets,0);_,dev,_,_=evaluate(a,s['A'],s['P'],sets,1);scales=[refscale[0],refscale[1],refscale[2],refscale[3],refscale[4]];res['export'][kind]={'min':[float(v.min()) for v in m],'q10':[float(T.quantile(v,.1)) for v in m],'word_losses':l.tolist(),'dev_losses':dev.tolist(),'reference_ratios':[float(m[k].min()/scales[k]) for k in (0,1,2,4)],'per_identity_visibility_min_ratio':float((m[3]/refs[3]).min())}
    for factor in (1,2):
        for phase in ((0,0),(.4,.4)) if factor==1 else ((0,0),):
            b=np.stack([O.raster(q,w*factor,h*factor,phase=phase,ss=4) for q in g]);C.exact_gate(b)
            for sigma in (1.2,2.5):
                op=C.Optics(b,sigma*factor);m=op.stress();tri=np.triu_indices(36,1);sym=np.minimum(m,m.T);order=np.argsort(sym[:36,:36][tri]);v=sym[:36,:36][tri];key=f'{factor}/{phase}/{sigma}';res['contexts'][key]={'parity':op.parity(),'min':float(v.min()),'q10':float(np.quantile(v,.1)),'median':float(np.median(v)),'worst_blank':float(sym[36,:36].min()),'closest_pairs':[(CH[tri[0][i]]+CH[tri[1][i]],float(v[i])) for i in order[:20]],'matrix':[[None if i==j else float(m[i,j]) for j in range(37)] for i in range(37)]}
    # Independent nuisance audit using actual curves, not optimization samples.
    b=np.stack([O.raster(q,w*3,h*3,ss=4) for q in g]); bt=T.tensor(b);base=structural(bt,T.tensor(A),T.tensor(P0));core=structural(bt*core_masks(bt),T.tensor(A),T.tensor(P0));
    for name,z in [('full',bt),('dominant',bt*core_masks(bt)),('mirror_x',bt.flip(-1)),('mirror_y',bt.flip(-2)),('scale',F.interpolate(F.interpolate(bt[:,None],scale_factor=.8,mode='bilinear',align_corners=False),size=bt.shape[-2:],mode='bilinear',align_corners=False)[:,0])]:
        f=structural(z,T.tensor(A),T.tensor(P0));sim=f@base.T; own=sim.diag();sim.fill_diagonal_(-float('inf'));rival,ix=sim.max(1);margin=own-rival;res['adversarial'][name]={'min_margin':float(margin.min()),'wrong_nearest':int((margin<0).sum()),'worst':[(CH[i],CH[int(ix[i])],float(margin[i])) for i in T.argsort(margin)[:10]]}
    if full:
        data={k:C.encode_corpus(k) for k in ('word','number_strict','mixed')};edges={k:E.edit_edges(k) for k in data};res['full_corpus']={}
        for sigma in (1.2,2.5):
            op=C.Optics(raw,sigma);res['full_corpus'][str(sigma)]={k:{'substitutions':C.corpus(op,v),'edits':E.eval_edges(op,edges[k])[0]} for k,v in data.items()}
    (d/'audit.json').write_text(json.dumps(res,indent=2));print(d,'gate',res['collision_gate'],'export',res['export'],'closest',res['contexts']['1/(0, 0)/2.5']['closest_pairs'][:8],flush=True)
if __name__=='__main__':
    if sys.argv[1]=='test':
        q=tests();(R/'tests.json').write_text(json.dumps(q,indent=2));print(json.dumps(q,indent=2))
    else:audit(Path(sys.argv[1]),'--full' in sys.argv)
