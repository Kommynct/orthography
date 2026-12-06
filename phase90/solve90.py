import sys,math,json,argparse
from pathlib import Path
import numpy as np
import torch as T
import torch.nn.functional as F
from scipy.ndimage import gaussian_filter, distance_transform_edt, label
from skimage.morphology import skeletonize
R=Path(__file__).resolve().parent; ROOT=R.parent
sys.path.insert(0,str(ROOT/'phase89'))
import solve as old
from solve import CH,C,P,L,gram,blur,active,context,CT,I,J,wordloss,corpus
H,W=36,22

def kernel(s,dtype):
    r=math.ceil(s*3);x=T.arange(-r,r+1,dtype=dtype);k=T.exp(-.5*(x/s)**2);return k/k.sum()
def smooth(x,sx,sy):
    k=kernel(sx,x.dtype);j=kernel(sy,x.dtype)
    return F.conv2d(F.conv2d(x[:,None],k[None,None,None,:],padding=(0,len(k)//2)),j[None,None,:,None],padding=(len(j)//2,0))[:,0]
def coords(a):
    h,w=a.shape[-2:];return T.meshgrid((T.arange(h,dtype=a.dtype)+.5)/h-.5,(T.arange(w,dtype=a.dtype)+.5)/w-.5,indexing='ij')
def field(q,A,p):
    f=smooth(q,.60,.60);y,x=coords(f);d=T.minimum((.5-x.abs())*A,(.5-y.abs())*p);return f-2.2*T.exp(-d.square()/1.6)

def repair_ownership(b,sampling,ratio=.78,radius=1.0):
    # Minimum-change restoration. Detached material is legal if the main ink
    # component remains sufficiently informative. Only violating glyphs repair.
    h,w=b.shape
    for _ in range(12):
        labels,n=label(b);counts=np.bincount(labels.ravel());counts[0]=0
        if n<=1 or counts.max()/max(1,counts.sum())>=ratio:break
        main=labels==counts.argmax();dist,nearest=distance_transform_edt(~main,sampling=sampling,return_indices=True);choices=[]
        for k in range(1,n+1):
            if k==counts.argmax():continue
            other=labels==k;v=np.where(other,dist,np.inf);y,x=np.unravel_index(v.argmin(),v.shape);gap=v[y,x];iy,ix=nearest[:,y,x]
            # Straight shortest material path between nearest surfaces, evaluated
            # at high resolution. Compare actual added material per gained mass.
            path=np.zeros_like(b);steps=max(abs(int(y-iy)),abs(int(x-ix)))+1;yy=np.round(np.linspace(iy,y,steps)).astype(int);xx=np.round(np.linspace(ix,x,steps)).astype(int);path[yy,xx]=True;bridge=distance_transform_edt(~path,sampling=sampling)<=radius;add=np.count_nonzero(bridge&~b)
            choices.append((add/max(1,counts[k]),add,k,bridge))
        if not choices:break
        _,add,k,bridge=min(choices,key=lambda q:(q[0],q[1],q[2]))
        # If removal is materially cheaper and still preserves the main mass,
        # remove a tiny fragment instead of appending a gratuitous connector.
        if counts[k]<.045*counts.sum() and counts[k]<add:b[labels==k]=False
        else:b|=bridge
    return b

def project(q,A,p,lo=.83,hi=1.25):
    with T.no_grad():
        f=field(q,A,p);z=F.interpolate(f[:,None],scale_factor=4,mode='bicubic',align_corners=False)[:,0].numpy();h,w=z.shape[-2:];sampling=(float(p)/h,float(A)/w);out=[]
        for v in z:
            b=v>0;sk=skeletonize(b)
            if not sk.any():out.append(v);continue
            dist=distance_transform_edt(b,sampling=sampling);r=np.clip(dist,lo,hi);rec=np.zeros_like(b)
            for radius in np.linspace(lo,hi,5):
                at=sk&(abs(r-radius)<=(hi-lo)/8+1e-8)
                if at.any():rec|=distance_transform_edt(~at,sampling=sampling)<=radius
            rec=repair_ownership(rec,sampling,ratio=.78,radius=(lo+hi)/2)
            sd=distance_transform_edt(rec,sampling=sampling)-distance_transform_edt(~rec,sampling=sampling);out.append(np.clip(sd*.48,-2,2))
        u=T.tensor(np.stack(out),dtype=q.dtype);u=F.interpolate(u[:,None],size=q.shape[-2:],mode='bilinear',align_corners=False)[:,0];q.copy_(u)

def ring_grid(f,A,p):
    # Discrete skeleton working set comes from the crisp interpolated field,
    # no manually chosen strokes. Recompute frequently, optimize true ring samples.
    with T.no_grad():
        x=F.interpolate(f[:,None],scale_factor=3,mode='bicubic',align_corners=False)[:,0].numpy();h,w=x.shape[-2:];centers=[]
        for v in x:
            y,u=np.where(skeletonize(v>0));n=len(y)
            if n==0:y=np.array([h//2]);u=np.array([w//2]);n=1
            ix=np.round(np.linspace(0,n-1,80)).astype(int);centers.append(np.stack([(u[ix]+.5)/w*2-1,(y[ix]+.5)/h*2-1],1))
        base=T.tensor(np.stack(centers),dtype=f.dtype);angle=T.arange(16,dtype=f.dtype)*2*math.pi/16;rad=T.arange(1,10,dtype=f.dtype)*.25;delta=T.stack([T.cos(angle)[None,:]*rad[:,None]*2/A,T.sin(angle)[None,:]*rad[:,None]*2/p],-1);return base[:,:,None,:]+delta.reshape(1,1,-1,2)
def stroke_width(f,grid):
    v=F.grid_sample(f[:,None],grid,mode='bicubic',align_corners=False,padding_mode='border')[:,0].reshape(36,80,9,16);level=v.min(-1).values;v=T.sigmoid(level/.10).cummin(-1).values;w=2*.25*(.5+v.sum(-1));qlo=T.quantile(w,.1,dim=1);qhi=T.quantile(w,.9,dim=1);cv=w.std(1)/w.mean(1).clamp_min(.1);return w,qlo,qhi,cv,level

def stroke_reference():
    a=P.control('DejaVu Sans Mono',145);v=[];allw=[]
    for z in a:
        w=2*distance_transform_edt(z>.5)[skeletonize(z>.5)]/5;allw.extend(w);v.append([np.quantile(w,.1),np.quantile(w,.9),np.std(w)/np.mean(w)])
    v=np.array(v);return float(v[:,0].min()),float(v[:,1].max()),float(v[:,2].max()),float(np.quantile(allw,.1)),float(np.quantile(allw,.9))

def normshape(a,A,p):
    y,x=coords(a);x=x*A;y=y*p;m=a.sum((1,2)).clamp_min(.001);cx=(a*x).sum((1,2))/m;cy=(a*y).sum((1,2))/m
    r=((a*((x-cx[:,None,None])**2+(y-cy[:,None,None])**2)).sum((1,2))/m+1).sqrt();u=T.linspace(-2.6,2.6,24,dtype=a.dtype);yy,xx=T.meshgrid(u,u,indexing='ij');grid=T.stack([(xx*r[:,None,None]+cx[:,None,None])*2/A,(yy*r[:,None,None]+cy[:,None,None])*2/p],-1);return F.grid_sample(a[:,None],grid,align_corners=False)[:,0]
def features(z):
    a=F.avg_pool2d(z[:,None],3,1,1)[:,0];b=F.avg_pool2d(a[:,None],5,2,2)[:,0];dx=a[:,:,2:]-a[:,:,:-2];dy=a[:,2:]-a[:,:-2];return F.normalize(T.cat([a.flatten(1),2*dx.flatten(1),2*dy.flatten(1),2*b.flatten(1)],1),dim=1)
def morphology(a,k=3):
    def dil(x):return F.max_pool2d(x[:,None],k,1,k//2)[:,0]
    def ero(x):return -dil(-x)
    return dil(ero(a)),ero(dil(a)),ero(a),dil(a)
def measures(a,A,p):
    y,x=coords(a);m=a.sum((1,2)).clamp_min(.001);ar=m*A*p/(a.shape[-2]*a.shape[-1]);dx=(a[:,1:,1:]-a[:,1:,:-1])*a.shape[-1]/A;dy=(a[:,1:,1:]-a[:,:-1,1:])*a.shape[-2]/p;per=(dx.square()+dy.square()+1e-8).sqrt().sum((1,2))*A*p/(a.shape[-2]*a.shape[-1]);op,cl,_,_=morphology(a);tiny=((a-op).clamp_min(0).sum((1,2))+(cl-a).clamp_min(0).sum((1,2)))/m;vis=old.visibility(a,A,p);edge=(a*T.exp(-T.minimum((.5-x.abs())*A,(.5-y.abs())*p).square()/3)).sum((1,2))/m;return ar,per/ar.sqrt(),tiny,vis,edge

def owned(a):
    # Geodesic grayscale reconstruction from one local ink maximum. Only anchor
    # selection is discrete; bottlenecks, reachability and ink ownership are differentiable.
    b=smooth(a,2.,2.);anchors=[]
    for v,z in zip(a.detach().numpy(),b.detach().numpy()):
        labs,n=label(v>.5);counts=np.bincount(labs.ravel());counts[0]=0;mask=labs==counts.argmax() if n else np.ones_like(v,dtype=bool);anchors.append(int(np.where(mask,z,-np.inf).argmax()))
    ix=T.tensor(anchors);seed=T.zeros_like(a).flatten(1);seed.scatter_(1,ix[:,None],1.);reach=a*seed.reshape_as(a)
    for _ in range(max(a.shape[-2:])+4):
        reach=T.minimum(a,F.max_pool2d(reach[:,None],3,1,1)[:,0])
    core=a*T.sigmoid((reach-.40)/.065)
    return core,core.sum((1,2))/a.sum((1,2)).clamp_min(.001)
def ownership_margins(a,A,p):
    core,ratio=owned(a);base=features(normshape(a,A,p));f=features(normshape(core,A,p));selfsim=f@base.T;mutual=1-f@f.T
    return ratio,mutual,selfsim.diag()[:,None]-selfsim

def disk_morph(a):
    # Isotropic cross at the current near-square physical grid. Outside is blank.
    def dil(x):
        return T.maximum(F.max_pool2d(x[:,None],(3,1),1,(1,0))[:,0], F.max_pool2d(x[:,None],(1,3),1,(0,1))[:,0])
    def ero(x):return -dil(-x)
    return dil,ero

def skeleton(a):
    dil,ero=disk_morph(a);x=a;parts=[]
    for _ in range(6):
        e=ero(x);parts.append((x-dil(e)).clamp_min(0));x=e
    parts=T.stack(parts);sk=parts.max(0).values;weights=parts.sum((2,3));depth=T.arange(1,len(parts)+1,dtype=a.dtype)[:,None];m=weights.sum(0).clamp_min(.0001);mean=(weights*depth).sum(0)/m;sd=((weights*(depth-mean[None])**2).sum(0)/m+.0001).sqrt()/mean.clamp_min(.1)
    return sk,sd

def skeleton_margins(a,A,p):
    sk,sd=skeleton(a);z=normshape(smooth(sk,.75,.75),A,p);f=features(z);d=1-f@f.T
    v=features(T.cat([z.flip(-1),z.flip(-2),z.flip((-1,-2))])).reshape(3,len(z),-1);m=1-v@f.T
    return d,m,sd

def vertical(a,A,p):
    y,x=coords(a);y=y*p;m=a.sum((1,2)).clamp_min(.001);center=(a*y).sum((1,2))/m;extent=((a*y.square()).sum((1,2))/m).sqrt();return center.abs(),extent

def thick(a):
    m=a.sum((1,2)).clamp_min(.001);_,_,e3,_=morphology(a,3);_,_,e5,_=morphology(a,5)
    return e3.sum((1,2))/m,e5.sum((1,2))/m

def deformation(a,A,p):
    z=normshape(a,A,p);f=features(z);n=len(z);theta=[]
    for angle in (-18,18):
        t=math.radians(angle);theta.append([[math.cos(t),-math.sin(t),0],[math.sin(t),math.cos(t),0]])
    theta += [[[1.2,0,0],[0,.83,0]],[[.83,0,0],[0,1.2,0]],[[1,.2,0],[0,1,0]],[[1,-.2,0],[0,1,0]],[[1,0,.13],[0,1,-.13]],[[1,0,-.13],[0,1,.13]]]
    tr=T.tensor(theta,dtype=a.dtype).repeat_interleave(n,0);src=z.repeat(len(theta),1,1)[:,None];g=F.affine_grid(tr,src.shape,align_corners=False);v=F.grid_sample(src,g,align_corners=False)[:,0];u=features(v).reshape(len(theta),n,-1);sim=u@f.T;aug=sim.diagonal(dim1=-2,dim2=-1)[...,None]-sim
    v=features(T.cat([z.flip(-1),z.flip(-2),z.flip((-1,-2))])).reshape(3,n,-1);equiv=1-v@f.T
    return aug,equiv

def margins(a,A,p):
    z=normshape(a,A,p);f=features(z);direct=1-f@f.T;op,cl,er,di=morphology(a);views=[normshape(v,A,p) for v in (op,cl,.7*a+.3*er,.7*a+.3*di,smooth(a,.9,.9))];y,x=coords(z)
    for yy in (-.23,0,.23):
        for xx in (-.23,.23):views.append(z*(1-.65*T.exp(-((x-xx)**2+(y-yy)**2)/.024)))
    v=features(T.cat(views)).reshape(len(views),36,-1);sim=v@f.T;return direct,sim.diagonal(dim1=-2,dim2=-1)[...,None]-sim
MASK=~T.eye(36,dtype=T.bool)
def off(x):return x[...,MASK]
def lower(x,tau=.025):
    v=x.flatten();k=max(1,int(v.numel()*.04));return -tau*T.logsumexp(-v.topk(k,largest=False).values/tau,dim=0)+tau*math.log(k)
def init(seed):
    rng=np.random.default_rng(seed);arr=[]
    for _ in CH:
        v=sum(gaussian_filter(rng.normal(size=(H,W)),s)*s for s in (2.,4.,7.));v/=v.std();v-=v.mean();arr.append(v*.65+rng.uniform(-.12,.20))
    return T.tensor(np.array(arr),dtype=T.float32)
def metrics(a,A,p):
    s,m=margins(a,A,p);ar,per,tiny,vis,edge=measures(a,A,p);return [float(off(s).min()),float(off(m).min()),float(off(s).quantile(.1)),float(off(m).quantile(.1)),float(ar.min()),float(ar.max()),float(per.max()),float(tiny.max()),float(vis.min()),float(edge.max())]
def run(args):
    out=R/str(args.seed);out.mkdir(exist_ok=True);q=T.nn.Parameter(init(args.seed) if not args.resume else T.load(args.resume,weights_only=True)["q"].clone());A=T.nn.Parameter(T.tensor(float(args.width)));p=T.nn.Parameter(T.tensor(29.));opt=T.optim.Adam([{'params':[q],'lr':.055},{'params':[A,p],'lr':.018}]);sets=corpus(90)
    ra=T.tensor(P.control('DejaVu Sans Mono',116));ra=F.interpolate(ra[:,None],size=(H,W),mode='bilinear',align_corners=False,antialias=True)[:,0];rA=T.tensor(15.);rp=T.tensor(29.);ar,per,tiny,vis,edge=measures(ra,rA,rp);rs,rm=margins(ra,rA,rp);refvec=metrics(ra,rA,rp);rr,rc,rx=ownership_margins(ra,rA,rp);ratio_goal=max(.73,float(rr.min())*.98);core_goal=float(off(rc).quantile(.03));cross_goal=max(0.,float(off(rx).quantile(.02)));rt3,rt5=thick(ra);rdef,req=deformation(ra,rA,rp);defgoal=max(0.,float(off(rdef).quantile(.02)));eqgoal=float(off(req).quantile(.015));th3=float(rt3.max())*1.14;th5=float(rt5.max())*1.4;sk,skmirror,skcv=skeleton_margins(ra,rA,rp);sc_goal=float(off(sk).quantile(.03));sm_goal=float(off(skmirror).quantile(.015));cv_goal=float(skcv.max())*1.05;vc,ve=vertical(ra,rA,rp);vert_goal=float(ve.max())*1.03;center_goal=float(vc.max())*1.05;thlo=float(rt3.min())*.90;print('skeleton targets',sc_goal,sm_goal,cv_goal,vert_goal,center_goal,thlo,flush=True);print('deformation thickness targets',defgoal,eqgoal,th3,th5,flush=True);print('ownership targets',ratio_goal,core_goal,cross_goal,flush=True);print('reference',refvec,flush=True)
    area_lo=float(ar.min())*.9;area_hi=float(ar.max())*1.30;permax=float(per.max())*1.10;tinymax=float(tiny.max())*1.05;vismin=float(vis.min())*.95;edgemax=max(.02,float(edge.max()));direct_goal=float(off(rs).quantile(.03));stress_goal=max(0.,float(off(rm).quantile(.015)))
    refgs=gram(blur(T.cat([ra,T.zeros_like(ra[:1])]),rA,rp,2.5),W);_,refctx=active(refgs);ctxgoal=float(refctx.quantile(.03));print('targets',area_lo,area_hi,permax,tinymax,vismin,edgemax,direct_goal,stress_goal,ctxgoal,flush=True)
    hist=[];lam=None;idx=None;rho=2.;grid=None;sr=stroke_reference();print('stroke reference',sr,flush=True);wlo=sr[0]*.95;whi=sr[1]*1.12;wc=sr[2]*1.12;
    if not args.resume:project(q,A,p,lo=sr[3]*.50,hi=sr[4]*.53)
    if args.resume:opt.param_groups[0]["lr"]=.014
    for i in range(args.steps):
        eps=.065*(.035/.065)**min(1,i/(args.steps*.75));f=field(q,A,p);a=T.sigmoid(f/eps);
        if i%4==0 or grid is None:grid=ring_grid(f,A,p)
        sw,wqlo,wqhi,wcv,level=stroke_width(f,grid);s,m=margins(a,A,p);ratio,core,cross=ownership_margins(a,A,p);t3,t5=thick(a);aug,equiv=deformation(a,A,p);sk,skmirror,skcv=skeleton_margins(a,A,p);vc,ve=vertical(a,A,p);ar,per,tiny,vis,edge=measures(a,A,p);b=T.cat([a,T.zeros_like(a[:1])]);g=gram(blur(b,A,p,2.5),W)
        if i%30==0 or idx is None:idx,_=active(g)
        cm=context(g,CT[idx,0],CT[idx,1],I,J);g1=gram(blur(b,A,p,1.2),W);wl=T.stack([wordloss(g1,v[0]) for v in sets.values()]);cons=[(area_lo-ar)/area_lo,(ar-area_hi)/area_hi,(per-permax)/permax,(tiny-tinymax)/max(tinymax,.1),(vismin-vis)/vismin,(edge-edgemax)/edgemax,(direct_goal-off(s))/.2,(stress_goal-off(m))/.2,(ctxgoal-cm)/.05,(ratio_goal-ratio)/.15,(core_goal-off(core))/.2,(cross_goal-off(cross))/.2,(t3-th3)/.15,(t5-th5)/.10,(defgoal-off(aug))/.2,(eqgoal-off(equiv))/.2,(sc_goal-off(sk))/.2,(sm_goal-off(skmirror))/.2,(skcv-cv_goal)/.2,(ve-vert_goal)/vert_goal,(vc-center_goal)/center_goal,(thlo-t3)/.12,(wlo-wqlo)/.4,T.quantile(level[:,:,5],.9,dim=1)/.20,-T.quantile(level[:,:,1],.1,dim=1)/.20,(wcv-wc)/.12]
        if lam is None:lam=[T.zeros_like(v) for v in cons]
        penalty=0.
        for c,l in zip(cons,lam):
            z=(T.relu(l+rho*c).square()-l.square())/(2*rho);k=max(1,int(z.numel()*.04));penalty+=.75*z.flatten().topk(k).values.mean()+.25*z.max()
        primary=-.45*lower(off(s))-.75*lower(off(m))-1.3*lower(cm,.012)-.7*lower(off(core))-.7*lower(off(cross))-2.6*lower(off(aug))-.7*lower(off(equiv))-2.1*lower(off(sk))-.8*lower(off(skmirror))-.45*ratio.mean()+.12*wl[0]+.025*wl[1:].sum()+.10*skcv.mean()+.6*wcv.mean()+.4*(T.relu(sr[3]*.85-sw).square()+T.relu(sw-sr[4]*1.12).square()).mean();f=field(q,A,p);fx=f[:,:,1:]-f[:,:,:-1];fy=f[:,1:]-f[:,:-1];curv=(fx[:,:,1:]-fx[:,:,:-1]).square().mean()+(fy[:,1:]-fy[:,:-1]).square().mean();loss=primary+penalty+.035*curv;
        if args.resume:loss=loss+4*T.relu(-off(aug).min())+2*T.relu(-off(cross).min())+2*T.relu(-off(m).min())
        opt.zero_grad();loss.backward();q.grad.copy_(smooth(q.grad,.70,.70));opt.step()
        with T.no_grad():
            q.clamp_(-3,3);A.clamp_(args.width-args.flex,args.width);p.clamp_(29,29)
            if i%12==11:lam=[T.relu(l+rho*c.detach()).clamp_max(18) for l,c in zip(lam,cons)]
            if not args.resume and i%20==19 and i<int(args.steps*.75):
                project(q,A,p,lo=sr[3]*.50,hi=sr[4]*.53);grid=None
                opt.state[q]['exp_avg'].mul_(.2);opt.state[q]['exp_avg_sq'].mul_(.6)
            if i%100==99:rho=min(7,rho*1.2)
            if i==int(args.steps*.72):opt.param_groups[0]['lr']*=.45
            if i==int(args.steps*.88):opt.param_groups[0]['lr']*=.45
        if i%30==0 or i==args.steps-1:
            with T.no_grad():
                row={'step':i,'width':float(A),'pitch':float(p),'metrics':metrics(a,A,p),'ownership':[float(ratio.min()),float(ratio.mean()),float(off(core).min()),float(off(cross).min())],'deformation':[float(off(aug).min()),float(off(equiv).min()),float(t3.max()),float(t5.max())],'skeleton':[float(off(sk).min()),float(off(skmirror).min()),float(skcv.max()),float(ve.max()),float(vc.max()),float(t3.min())],'stroke':[float(wqlo.min()),float(wqhi.max()),float(wcv.max()),float(wcv.median())],'ctx_min':float(cm.min()),'word_losses':wl.tolist(),'violation':[float(c.max()) for c in cons]};hist.append(row);print(row,flush=True);T.save({'q':q.detach(),'field':field(q,A,p).detach(),'A':A.detach(),'P':p.detach(),'eps':eps},out/'state.pt');(out/'trace.json').write_text(json.dumps({'reference':refvec,'targets':[area_lo,area_hi,permax,tinymax,vismin,edgemax,direct_goal,stress_goal,ctxgoal],'trace':hist},indent=2))
if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--seed',type=int,default=90001);ap.add_argument('--steps',type=int,default=360);ap.add_argument('--width',type=float,default=15);ap.add_argument('--flex',type=float,default=0);ap.add_argument('--resume',default=None);run(ap.parse_args())
