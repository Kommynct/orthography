import sys,json,hashlib,time
from pathlib import Path
import numpy as np
import torch
from scipy.ndimage import gaussian_filter,label
from scipy.special import logsumexp,ndtri
from scipy.stats import qmc
from scipy.spatial.distance import cdist
ROOT=Path(__file__).resolve().parent
sys.path[:0]=[str(ROOT.parent/'phase181'),str(ROOT.parent/'phase178'),str(ROOT.parent/'phase183')]
from experiment181 import load_counts,metrics,nll,normalise,FAMILIES,N,LGRID,sha
from experiment182 import conditional_orientation
from inference import Dino,MEAN,STD,vectors
import generate as gen
SIGMAS=(.0625,.125,.25,.5,1.,2.)
ABC='abcdefghijklmnopqrstuvwxyz0123456789'

@torch.inference_mode()
def extract(out,weights,family):
    a=np.load(out/'geometry181.npz');assert sha(out/'geometry181.npz')=='2565b15508410f047f9a080b81b8925e0b7e6d6f911c369315cd882428dfb3cc'
    i=FAMILIES.index(family);clean=a['clean'][i];blur=a['blur'][i];peak=a['blur'].max();pitch=1.72905;sigma=pitch/(2*np.sqrt(2*np.log(2)));psf=5.8/(2*np.sqrt(2*np.log(2)));px=224/20
    xy=(np.arange(224)-111.5)/px;Y,X=np.meshgrid(xy,xy,indexing='ij');frames=[blur]
    for y in (-pitch,0,pitch):
        for x in (-pitch,0,pitch):
            atten=1-np.exp(-((X-x)**2+(Y-y)**2)/(2*sigma*sigma));frames.append(gaussian_filter(clean*atten,(0,psf*px,psf*px),mode='constant',cval=0,truncate=4))
    frames=np.stack(frames,1);assert frames.shape==(26,10,224,224);assert (frames>=0).all() and (frames[:,1:]<=frames[:,:1]+1e-12).all()
    x=torch.from_numpy((frames.reshape(-1,224,224)/peak).astype(np.float32))[:,None].expand(-1,3,-1,-1);x=(x-MEAN)/STD
    model=Dino(weights);y=model(x[:2]);ref=model(x[:2],explicit=True);par=float((y-ref).abs().max());feature_parity=float((vectors(y)['spatial']-vectors(ref)['spatial']).norm(dim=1).max());dup=model(x[:1].expand(2,-1,-1,-1),explicit=True);assert (dup[0]-dup[1]).abs().max()==0;assert feature_parity<1e-5
    feats=[]
    for j in range(0,len(x),13):
        v=vectors(model(x[j:j+13],explicit=True))['spatial'];assert float((v.double().norm(dim=1)-1).abs().max())<1e-6;feats.append(v.numpy())
        if j%65==0: print(family,j,len(x),flush=True)
    f=np.concatenate(feats).reshape(260,-1).astype(np.float64);g=f@f.T;d=np.maximum(0,np.diag(g)[::10,None]+np.diag(g)[None,::10]-2*g[::10,::10]);scale=np.median(d[~np.eye(26,dtype=bool)]);g=g/scale
    # Centering all means does not change likelihood decisions.
    g=g-g.mean(0)[None,:]-g.mean(1)[:,None]+g.mean();ev,u=np.linalg.eigh(g);assert ev.min()>-1e-9*ev.max();root=(u*np.sqrt(np.maximum(ev,0)))@u.T;assert abs(root@root.T-g).max()<1e-9
    np.savez(ROOT/f'{family}_gram.npz',g=g,root=root,scale=scale,parity=par,feature_parity=feature_parity);print(family,'scale',scale,'parity',par,'hash',sha(ROOT/f'{family}_gram.npz'),flush=True)

def meanmap(ll):
    a=np.isclose(ll,ll.max(axis=1,keepdims=True),rtol=0,atol=1e-12);return a/a.sum(1,keepdims=True)

def predict(family):
    z=np.load(ROOT/f'{family}_gram.npz');g=z['g'];root=z['root'];diag=g.diagonal();v=qmc.Sobol(261,scramble=True,seed=184).random_base2(11);noise=ndtri(v[:,:260])@root;assert np.isfinite(noise).all();weights=np.array([.5]+[.5/9]*9);cond=np.minimum(np.searchsorted(np.cumsum(weights),v[:,260]),9);assert abs(np.bincount(cond,minlength=10)/2048-weights).max()<.002
    # All classes see identical random visibility state and Gaussian observation. Candidate likelihoods marginalize the state's unknown location.
    out={k:{} for k in ('intact','mismatch','marginal','known')};inds=np.arange(0,260,10);row=np.arange(len(cond))
    for sigma in SIGMAS:
        ret={k:[] for k in out}
        for i in range(26):
            base=(g[i*10,inds][None,:]+sigma*noise[:,inds]-.5*diag[inds][None,:])/sigma**2
            ll=(g[i*10+cond]+sigma*noise-.5*diag[None,:])/sigma**2;ll=ll.reshape(2048,26,10)
            vals={'intact':base,'mismatch':ll[:,:,0],'marginal':logsumexp(ll+np.log(weights)[None,None,:],axis=2),'known':ll[row,:,cond]}
            for k,h in vals.items():
                p=meanmap(h);ret[k].append((p.mean(0),p[:1024].mean(0)))
        for k,rs in ret.items():out[k][str(sigma)]=np.stack(rs,axis=1)
        print(family,'sigma',sigma,flush=True)
    np.savez(ROOT/f'{family}_pred.npz',**{k+'_'+s:p for k,vs in out.items() for s,p in vs.items()});return out

def evaluate(out):
    c,valid,_=load_counts(out);ps={f:dict(np.load(ROOT/f'{f}_pred.npz')) for f in FAMILIES};res={}
    for f,h in zip(FAMILIES,FAMILIES[::-1]):
        res[f]={}
        for k in ('intact','mismatch','marginal','known'):
            opts=[]
            for s in SIGMAS:
                p=ps[f][k+'_'+str(s)][0];normalise(p)
                for l in LGRID:opts.append((nll(c[f][valid[f]],((1-l)*p+l/N)[valid[f]]),s,l))
            loss,s,l=min(opts);a,b=ps[h][k+'_'+str(s)];a=normalise((1-l)*a+l/N);b=normalise((1-l)*b+l/N);m=metrics(c[h],a,valid[h]);m['orientation_nll'],m['orientation_errors']=conditional_orientation(c[h],a,valid[h]);m.update({'fit_nll':loss,'fit_sigma':s,'fit_lapse':l,'qmc_wrong_nll_delta':metrics(c[h],b,valid[h])['wrong_nll']-m['wrong_nll'],'qmc_max_abs':float(abs(a-b).max())});res[f][k]=m;print(f,h,k,m,flush=True)
    (ROOT/'results184.json').write_text(json.dumps(res,indent=2)+'\n')

@torch.inference_mode()
def fixture():
    import gzip
    packed=gzip.decompress((ROOT/'fixture183.bits.gz').read_bytes());m=np.unpackbits(np.frombuffer(packed,dtype=np.uint8)).reshape(36,84,52).astype(bool)
    torch.set_num_threads(4)
    def f(a):
        a=torch.tensor(a[:,None],dtype=torch.float32);return gen.feats(gen.canonical(a)).numpy()
    z=f(m);d=cdist(z,z,'sqeuclidean');intact=d.copy();np.fill_diagonal(intact,np.inf)
    largest=[];minus=[];components=[];owners=[];counts=[];frac=[]
    for i,a in enumerate(m):
        l,n=label(a);counts.append(n);cs=[l==j for j in range(1,n+1)];big=max(cs,key=lambda c:c.sum());largest.append(big);minus.append(a&~big);frac.append(big.sum()/a.sum());components+=cs;owners.extend([i]*len(cs))
    # original canonical routine assumes N=36, pad final batch with valid duplicates.
    def rows(a):
        ret=[]
        for i in range(0,len(a),36):
            r=a[i:i+36];n=len(r);r=np.concatenate([r,np.repeat(r[:1],36-n,axis=0)]);ret.append(f(r)[:n])
        return np.concatenate(ret)
    result={'component_counts':counts,'dominant_fraction':list(map(float,frac)),'intact_min_distance':float(intact.min())}
    for k,a,idx in [('largest_only',np.array(largest),np.arange(36)),('largest_removed',np.array(minus),np.arange(36)),('single_component',np.array(components),np.array(owners))]:
        dist=cdist(rows(a),z,'sqeuclidean');true=dist[np.arange(len(idx)),idx];dist[np.arange(len(idx)),idx]=np.inf;near=dist.argmin(1);margin=dist[np.arange(len(idx)),near]-true;worst=np.argsort(margin)[:8];result[k]={'probes':len(idx),'wrong':int((margin<0).sum()),'ties':int((margin==0).sum()),'minimum_margin':float(margin.min()),'mean_margin':float(margin.mean()),'worst':[[ABC[idx[j]],ABC[near[j]],float(margin[j])] for j in worst]}
    (ROOT/'fixture_audit.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result),flush=True)

if __name__=='__main__':
    mode=sys.argv[1];out=ROOT.parent/'phase181';torch.set_num_threads(4);torch.set_num_interop_threads(1)
    if mode=='extract':extract(out,Path(sys.argv[3]),sys.argv[2])
    elif mode=='predict':predict(sys.argv[2])
    elif mode=='eval':evaluate(out)
    elif mode=='fixture':fixture()
    else:raise ValueError(mode)
