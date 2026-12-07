import sys,json
from pathlib import Path
import numpy as np
import torch
from scipy.stats import qmc
from scipy.special import ndtri,ndtr,softmax
from scipy.spatial.distance import cdist
from experiment181 import FAMILIES,N,OFF,TGRID,LGRID,load_counts,sha,write,nll,metrics,normalise,choices
from inference import Dino,MEAN,STD,vectors

NOISE=(.0625,.125,.25,.5,1.,2.)
GAINS=(.25,.5)

def gram(x,center):
    x=x.astype(np.float64)
    if center:x=x-x.mean(0)
    g=x@x.T
    d=np.maximum(0,g.diagonal()[:,None]+g.diagonal()[None,:]-2*g)
    scale=np.median(d[OFF]);assert scale>0
    g/=scale
    e,v=np.linalg.eigh(g);assert e.min()>-1e-9*max(e.max(),1)
    root=(v*np.sqrt(np.maximum(e,0)))@v.T
    assert np.max(abs(root@root.T-g))<1e-8
    return g,root,scale

@torch.inference_mode()
def extract(b,weights):
    torch.set_num_threads(4);torch.set_num_interop_threads(1);model=Dino(weights)
    x=torch.from_numpy((b/b.max()).reshape(52,224,224).astype(np.float32))[:,None].expand(-1,3,-1,-1);x=(x-MEAN)/STD
    y=model(x[:2]);par=float((y-model(x[:2],explicit=True)).abs().max());assert par<2e-4
    parts=[]
    for i in range(0,52,13):parts.append(vectors(model(x[i:i+13]))['spatial'].numpy())
    return np.concatenate(parts).reshape(2,N,-1),par

def conditional_orientation(c,p,valid):
    ok=np.triu(valid[:,None]&valid[None,:],1);a,b=np.where(ok);ab=c[a,b];ba=c[b,a];den=p[a,b]+p[b,a];q=np.divide(p[a,b],den,out=np.full(len(a),.5),where=den>0);q=np.clip(q,1e-15,1-1e-15)
    return float(-(ab*np.log(q)+ba*np.log1p(-q)).sum()/(ab+ba).sum()),int((ab+ba).sum())

def integrate(ll):
    r={}
    for mode in ('map','probability'):
        x=choices(ll,mode)
        r[mode]=(normalise(x.mean(1)),normalise(x[:,:4096].mean(1)))
    return r

def store(out,key,s,values):
    for mode,p in values.items():out.setdefault(key+'_'+mode,{})[s]=p

def obs(x,z,out,rep):
    g,root,scale=gram(x,True);eps=z[:,:N]@root;diag=g.diagonal();
    for s in NOISE:
        projection=g[:,None,:]+s*eps[None,:,:]
        ll=(projection-.5*diag)/(s*s)
        store(out,rep+'_shared',s,integrate(ll))
    if rep=='pixel':
        g,root,scale=gram(x,False);eps=z[:,:N]@root;diag=g.diagonal()
        for gain in GAINS:
            a=1+gain*z[:,N]
            for s in NOISE:
                projection=g[:,None,:]*a[None,:,None]+s*eps[None,:,:]
                ll=(projection-.5*diag)/(s*s);v=1+gain*gain*diag/(s*s)
                correct=ll-.5*np.log(v)+gain*gain*(projection-diag)**2/(2*s**4*v)
                store(out,f'pixel_gain{gain}_mismatch',s,integrate(ll));store(out,f'pixel_gain{gain}_marginal',s,integrate(correct))

def baseline(x,ret,key):
    d=cdist(x,x,'sqeuclidean');scale=np.median(d[OFF]);assert scale>0
    ret[key]={t:(p,p) for t in TGRID if (p:=normalise(softmax(-d/(scale*t),axis=1))) is not None}

def run(out,weights):
    assert sha(out/'geometry181.npz')=='2565b15508410f047f9a080b81b8925e0b7e6d6f911c369315cd882428dfb3cc'
    c,valid,audit=load_counts(out);b=np.load(out/'geometry181.npz')['blur'];dino,par=extract(b,weights);z=ndtri(qmc.Sobol(N+1,scramble=True,seed=182).random_base2(13));assert np.isfinite(z).all()
    preds={}
    for i,f in enumerate(FAMILIES):
        ret={};x=b[i].reshape(N,-1);y=dino[i];baseline(x,ret,'pixel_baseline');baseline(y,ret,'dino_baseline');baseline(x/np.linalg.norm(x,axis=1,keepdims=True),ret,'pixel_normalized');obs(x,z,ret,'pixel');obs(y,z,ret,'dino');preds[f]=ret
    prior=json.loads((out/'results181.json').read_text());results={}
    for f,h in [(FAMILIES[0],FAMILIES[1]),(FAMILIES[1],FAMILIES[0])]:
        results[f]={}
        for k,vs in preds[f].items():
            opts=[]
            for t,(p,_) in vs.items():
                for l in LGRID:opts.append((nll(c[f][valid[f]],((1-l)*p+l/N)[valid[f]]),t,l))
            loss,t,l=min(opts);a,b=preds[h][k][t];a=normalise((1-l)*a+l/N);b=normalise((1-l)*b+l/N);m=metrics(c[h],a,valid[h]);small=metrics(c[h],b,valid[h]);m['orientation_nll'],m['orientation_errors']=conditional_orientation(c[h],a,valid[h]);m.update({'fit_nll':loss,'fit_param':t,'fit_lapse':l,'qmc_max_abs':float(abs(a-b).max()),'qmc_wrong_nll_delta':small['wrong_nll']-m['wrong_nll']});results[f][k]=m
        for k,p in [('pixel_baseline','blur_pixel'),('dino_baseline','blur_spatial')]:
            assert max(abs(results[f][k][t]-prior['fit_family_to_other'][f][p][t]) for t in ('full_nll','wrong_nll','wrong_rank','absolute_l1'))<1e-5
        print(f+' -> '+h,flush=True)
        for k,m in results[f].items():print(k,*(round(m[t],5) for t in ('full_nll','wrong_nll','wrong_rank','absolute_l1','orientation_nll')),m['largest_underprediction'],m['fit_param'],m['fit_lapse'],flush=True)
    write(out/'results182.json',{'source_sha256':sha(Path(__file__)),'geometry_sha256':sha(out/'geometry181.npz'),'dino_parity':par,'negative_gain_probability':{str(g):float(ndtr(-1/g)) for g in GAINS},'results':results})

if __name__=='__main__':run(Path(sys.argv[1]),Path(sys.argv[2]))
