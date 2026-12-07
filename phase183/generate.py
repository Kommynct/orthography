import sys,time,math
from pathlib import Path
import torch
import torch.nn.functional as F
sys.path.insert(0,str(Path(__file__).parent.parent/'phase178'))
from inference import Dino, MEAN, STD, vectors
N,H,W=36,84,52
ROOT=Path(__file__).parent
Y,X=torch.meshgrid(torch.linspace(-1,1,H),torch.linspace(-1,1,W),indexing='ij');X=X[None,None];Y=Y[None,None]
EDGE=torch.maximum((X.abs()-.78)/.22,(Y.abs()-.86)/.14).clamp(0,1);EDGE=EDGE.square()*(3-2*EDGE)
OFF=~torch.eye(N,dtype=torch.bool);TRI=torch.triu(torch.ones(N,N,dtype=torch.bool),1)
def smooth(x,s):
    r=math.ceil(3*s);k=torch.arange(-r,r+1,dtype=x.dtype);k=torch.exp(-.5*(k/s)**2);k=k/k.sum()
    return F.conv2d(F.conv2d(x,k.view(1,1,1,-1),padding=(0,r)),k.view(1,1,-1,1),padding=(r,0))
def field(a,b):return (F.interpolate(a,(H,W),mode='bicubic',align_corners=True)+.45*F.interpolate(b,(H,W),mode='bicubic',align_corners=True))*(1-EDGE)-2*EDGE
def mask(a,b,hard=7):return torch.sigmoid(hard*field(a,b))
def canonical(m):
    v=m.sum((-1,-2),keepdim=True).clamp_min(1);cx=(m*X).sum((-1,-2),keepdim=True)/v;cy=(m*Y).sum((-1,-2),keepdim=True)/v
    theta=torch.zeros((N,2,3),dtype=m.dtype);theta[:,0,0]=theta[:,1,1]=1;theta[:,0,2]=cx.flatten();theta[:,1,2]=cy.flatten()
    return F.grid_sample(m,F.affine_grid(theta,m.shape,align_corners=True),align_corners=True)
def feats(m):
    arr=[F.normalize(F.adaptive_avg_pool2d(smooth(m,s),(24,16)).flatten(1),dim=1) for s in (.8,2.3,5.)]
    return torch.cat(arr,dim=1)/math.sqrt(len(arr))
def worst(d,temp):return temp*(torch.logsumexp(-d/temp,dim=0)-math.log(d.numel()))
def geom_loss(m):
    a=canonical(m);z=feats(a);d=2-2*z@z.T;core=worst(d[TRI],.035)
    sq=F.pad(a,(16,16,0,0));base=feats(sq);vs=[sq.flip(-1),sq.flip(-2),sq.flip((-1,-2)),torch.rot90(sq,1,(-2,-1)),torch.rot90(sq,-1,(-2,-1))];cross=torch.cat([(2-2*base@feats(v).T)[OFF] for v in vs]);sym=worst(cross,.035)
    frac=m.mean((-1,-2,-3));mass=(F.relu(.18-frac).square()+F.relu(frac-.38).square()).mean()
    tv=(m[:,:,:,1:]-m[:,:,:,:-1]).abs().mean()+(m[:,:,1:]-m[:,:,:-1]).abs().mean();thick=F.relu(smooth(m,3.1)-.90).square().mean();bin=(m*(1-m)).mean();edge=(m*EDGE).mean()
    loss=core+.42*sym+150*mass+.75*tv+4*thick+.15*bin+2*edge
    return loss,{'geo_min':float(d[TRI].min().detach()),'transform_min':float(cross.min().detach()),'ink_range':[float(frac.min().detach()),float(frac.max().detach())]}
def dino_input(m,s):
    a=F.interpolate(F.pad(smooth(m,s),(16,16,0,0)),(224,224),mode='bilinear',align_corners=False)
    return (a.expand(-1,3,-1,-1)-MEAN)/STD
def fwd(model,m,s):return torch.cat([vectors(model(a))['spatial'] for a in dino_input(m,s).split(4)])
def train():
    torch.manual_seed(183);torch.set_num_threads(4);torch.set_num_interop_threads(1)
    a=torch.nn.Parameter(torch.full((N,1,11,7),-.30)+.11*torch.randn(N,1,11,7));b=torch.nn.Parameter(.045*torch.randn(N,1,21,13))
    opt=torch.optim.Adam([a,b],lr=.036);log=[];start=time.monotonic()
    for step in range(60):
        opt.zero_grad();m=mask(a,b,6+step/55);loss,met=geom_loss(m);loss.backward();opt.step()
        if step%20==0 or step==59:
            print('geometry',step,round(float(loss.detach()),5),met,round(time.monotonic()-start,1),flush=True);log.append({'step':step,**met})
    torch.save({'a':a.detach(),'b':b.detach(),'log':log},ROOT/'geometry.pt')
    model=Dino(Path(sys.argv[1]));opt=torch.optim.Adam([a,b],lr=.012)
    for step in range(5):
        s=1.7 if step%2==0 else .55;m=mask(a,b,8);loss,met=geom_loss(m)
        with torch.no_grad():z=fwd(model,m,s)
        z.requires_grad_();d=2-2*z@z.T;dl=worst(d[TRI],.025);dz=torch.autograd.grad(dl,z)[0]
        opt.zero_grad();loss.backward(retain_graph=True);gradmask=torch.zeros_like(m)
        for j in range(0,N,4):
            v=m.detach()[j:j+4].requires_grad_();zz=vectors(model(dino_input(v,s)))['spatial'];gradmask[j:j+4]=torch.autograd.grad(zz,v,dz[j:j+4])[0]
        m.backward(.85*gradmask);torch.nn.utils.clip_grad_norm_([a,b],2.);opt.step()
        dm=float(d[TRI].min().detach());print('dino',step,'blur',s,'min',dm,'loss',round(float(dl.detach()),5),met,'elapsed',round(time.monotonic()-start,1),flush=True);log.append({'dino_step':step,'blur':s,'dino_min':dm,**met});torch.save({'a':a.detach(),'b':b.detach(),'log':log},ROOT/'candidate.pt')
    print('done',flush=True)
if __name__=='__main__':train()
