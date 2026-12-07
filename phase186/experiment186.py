import sys,json
from pathlib import Path
import numpy as np
import torch
from scipy.ndimage import shift
from scipy.special import logsumexp,ndtri
from scipy.stats import qmc
ROOT=Path(__file__).resolve().parent
sys.path[:0]=[str(ROOT.parent/p) for p in ('phase181','phase178','phase184')]
from experiment181 import load_counts,metrics,nll,normalise,FAMILIES,N,LGRID,sha
from experiment182 import conditional_orientation
from inference import Dino,MEAN,STD,vectors
SIGMAS=(.0625,.125,.25,.5,1.,2.)
PRIOR=np.array([.5,.125,.125,.125,.125]);K=len(PRIOR)
DRAWS=4096

def make_gram(f):
    g=f@f.T;diag=g.diagonal()[::K];d=diag[:,None]+diag[None,:]-2*g[::K,::K];s=np.median(d[~np.eye(N,dtype=bool)]);assert s>0
    g=g/s;g=g-g.mean(0)[None,:]-g.mean(1)[:,None]+g.mean();ev,u=np.linalg.eigh(g);assert ev.min()>-1e-9*ev.max();root=(u*np.sqrt(np.maximum(ev,0)))@u.T;assert abs(root@root.T-g).max()<1e-9
    return dict(g=g,root=root,scale=s)

def frames_for(family):
    p=ROOT.parent/'phase181/geometry181.npz';assert sha(p)=='2565b15508410f047f9a080b81b8925e0b7e6d6f911c369315cd882428dfb3cc'
    b=np.load(p)['blur'];a=b[FAMILIES.index(family)];pmax=b.max();delta=.864525*224/20
    frames=np.stack([a]+[shift(a,(0,y,x),order=1,mode='constant',cval=0,prefilter=False) for y,x in ((delta,0),(-delta,0),(0,delta),(0,-delta))],axis=1)
    mass=frames.sum((2,3));err=float(np.max(abs(mass/mass[:,:1]-1)));assert err<.005 and frames.min()>=0 and frames.max()<=pmax
    return frames.reshape(N*K,-1)/pmax,err

@torch.inference_mode()
def extract(family,weights,start,stop):
    f,err=frames_for(family)
    if start==0:np.savez(ROOT/f'{family}_pixel_gram.npz',**make_gram(f),mass_error=err)
    m=Dino(weights);x=torch.from_numpy(f.reshape(-1,224,224).astype(np.float32))[:,None].expand(-1,3,-1,-1);x=(x-MEAN)/STD
    ref=m(x[:2],explicit=True);fast=m(x[:2]);par=float((vectors(ref)['spatial']-vectors(fast)['spatial']).norm(dim=1).max());assert par<1e-5
    dup=m(x[:1].expand(2,-1,-1,-1),explicit=True);assert (dup[0]-dup[1]).abs().max()==0
    features=[]
    for j in range(start,stop,13):
        v=vectors(m(x[j:min(j+13,stop)],explicit=True))['spatial'];assert float((v.double().norm(dim=1)-1).abs().max())<1e-6;features.append(v.numpy())
    np.savez(ROOT/f'{family}_{start}_{stop}.npz',features=np.concatenate(features),mass_error=err,feature_parity=par)
    print(family,start,stop,'mass_error',err,'parity',par,flush=True)

def join(family):
    fs=[np.load(ROOT/f'{family}_{i}_{min(i+26,N*K)}.npz') for i in range(0,N*K,26)];f=np.concatenate([v['features'] for v in fs]).astype(np.float64);assert len(f)==N*K
    np.savez(ROOT/f'{family}_dino_gram.npz',**make_gram(f),mass_error=max(float(v['mass_error']) for v in fs),feature_parity=max(float(v['feature_parity']) for v in fs))

def map_choice(a):
    best=np.isclose(a,a.max(1,keepdims=True),rtol=0,atol=1e-12);return best/best.sum(1,keepdims=True)

def predict(family,rep):
    z=np.load(ROOT/f'{family}_{rep}_gram.npz');g=z['g'];root=z['root'];diag=g.diagonal();v=qmc.Sobol(N*K+1,scramble=True,seed=186).random_base2(12);noise=ndtri(v[:,:N*K])@root;assert np.isfinite(noise).all();cond=np.minimum(np.searchsorted(np.cumsum(PRIOR),v[:,-1]),K-1);assert abs(np.bincount(cond,minlength=K)/DRAWS-PRIOR).max()<.002
    names=('intact','mismatch','marginal','known');out={};inds=np.arange(0,N*K,K);rows=np.arange(DRAWS)
    for s in SIGMAS:
        ret={k:[] for k in names}
        for i in range(N):
            base=(g[i*K,inds][None,:]+s*noise[:,inds]-.5*diag[inds][None,:])/s**2
            ll=((g[i*K+cond]+s*noise-.5*diag[None,:])/s**2).reshape(DRAWS,N,K)
            vals={'intact':base,'mismatch':ll[:,:,0],'marginal':logsumexp(ll+np.log(PRIOR)[None,None,:],axis=2),'known':ll[rows,:,cond]}
            for k,h in vals.items():
                p=map_choice(h);ret[k].append((p.mean(0),p[:DRAWS//2].mean(0)))
        for k,rs in ret.items():
            a=np.stack(rs,axis=1);normalise(a[0]);normalise(a[1]);out[k+'_'+str(s)]=a
        print(family,rep,s,flush=True)
    np.savez(ROOT/f'{family}_{rep}_pred.npz',**out)

def evaluate():
    c,valid,_=load_counts(ROOT.parent/'phase181');result={}
    for f,h in zip(FAMILIES,FAMILIES[::-1]):
        result[f]={}
        for rep in ('pixel','dino'):
            a=np.load(ROOT/f'{f}_{rep}_pred.npz');b=np.load(ROOT/f'{h}_{rep}_pred.npz')
            for k in ('intact','mismatch','marginal','known'):
                loss,s,l=min((nll(c[f][valid[f]],((1-l)*a[k+'_'+str(s)][0]+l/N)[valid[f]]),s,l) for s in SIGMAS for l in LGRID)
                p,q=b[k+'_'+str(s)];p=normalise((1-l)*p+l/N);q=normalise((1-l)*q+l/N);m=metrics(c[h],p,valid[h]);m['orientation_nll'],m['orientation_errors']=conditional_orientation(c[h],p,valid[h]);m.update(fit_nll=loss,fit_sigma=s,fit_lapse=l,qmc_max_abs=float(abs(p-q).max()),qmc_wrong_nll_delta=metrics(c[h],q,valid[h])['wrong_nll']-m['wrong_nll']);result[f][rep+'_'+k]=m
                print(f,h,rep,k,*(round(m[t],6) for t in ('full_nll','wrong_nll','wrong_rank','absolute_l1','orientation_nll')),m['largest_underprediction'],m['worst_observed'],flush=True)
    (ROOT/'results186.json').write_text(json.dumps(result,indent=2)+'\n')

if __name__=='__main__':
    torch.set_num_threads(4);torch.set_num_interop_threads(1)
    mode=sys.argv[1]
    if mode=='extract':extract(sys.argv[2],Path(sys.argv[3]),int(sys.argv[4]),int(sys.argv[5]))
    elif mode=='join':join(sys.argv[2])
    elif mode=='predict':predict(sys.argv[2],sys.argv[3])
    elif mode=='eval':evaluate()
    else:raise ValueError(mode)
