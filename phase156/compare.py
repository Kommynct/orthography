"""Retrospective source-held comparison, exact Phase155 behavioral and geometry inputs."""
import argparse
import json
from pathlib import Path
import numpy as np
from scipy.ndimage import gaussian_filter
from scipy.optimize import linear_sum_assignment, minimize
from scipy.special import expit, logsumexp, softmax
from skimage.measure import find_contours
from phase155 import evaluate as old
from phase156.metrics import (score, full_score, uniform, conditional, wrong,
                              paired_bootstrap, reference_splits, require)

ROOT=Path(__file__).resolve().parents[1]
FROZEN_PRED='3af7d2f381dfa60f5289473f13cf0d860d75c3b3ad86b4143bede2226ab87f16'
FROZEN_RESULT='da0b5fb2190b7d996fdaf662b8af5f1507c3a0a456632d63949f88fd4bf71176'


def write(path,value):
    path.write_text(json.dumps(value,indent=2,allow_nan=False)+'\n')


def squared(x):
    x=x.reshape(len(x),-1);d=x[:,None]-x[None,:];return np.einsum('ijk,ijk->ij',d,d)


def context_hist(im):
    # Same 64-point shape-context component as Phase127, fixed orientation.
    cs=find_contours(np.pad(im,1),.5)
    seg=np.concatenate([np.stack((c[:-1],c[1:]),1) for c in cs]);length=np.linalg.norm(seg[:,1]-seg[:,0],axis=1)
    seg=seg[length>0];length=length[length>0];require(len(seg)>0,'no visible contour')
    cum=np.r_[0,np.cumsum(length)];u=(np.arange(64)+.5)*cum[-1]/64;j=np.searchsorted(cum,u,side='right')-1
    p=seg[j,0]+((u-cum[j])/length[j])[:,None]*(seg[j,1]-seg[j,0]);d=p[None]-p[:,None];r=np.linalg.norm(d,axis=2);off=~np.eye(64,dtype=bool)
    rb=np.searchsorted([.25,.5,1,2],r/r[off].mean(),side='right');ab=np.floor((np.arctan2(d[:,:,0],d[:,:,1])+np.pi)*12/(2*np.pi)).astype(int)%12
    return np.stack([np.bincount((rb*12+ab)[i,off[i]],minlength=60) for i in range(64)])/63


def shape_context(ims):
    h=[context_hist(a) for a in ims];n=len(h);out=np.zeros((n,n))
    for i in range(n):
        for j in range(i+1,n):
            a,b=h[i][:,None],h[j][None];cost=.5*((a-b)**2/(a+b+1e-15)).sum(2);u,v=linear_sum_assignment(cost);out[i,j]=out[j,i]=cost[u,v].mean()
    return out


def csf(ims,angle=.5):
    # Previously used Phase127 Watson-Ahumada approximation, nominal cell only.
    n=ims.shape[-1];fy,fx=np.meshgrid(np.fft.fftfreq(n,d=angle/n),np.fft.fftfreq(n,d=angle/n),indexing='ij');f=np.hypot(fx,fy)
    radial=373.08*(1/np.cosh(np.minimum((f/4.1726)**.7786,700))-.8493/np.cosh(np.minimum(f/1.3625,700)))
    ob=1-(1-np.exp(-np.maximum(0,f-3.48)/13.57))*np.sin(2*np.arctan2(fy,fx))**2
    return squared(np.fft.ifft2(np.fft.fft2(ims)*(radial*ob/217.3)).real)


def moments(ims):
    # Low-order moments comparator inspired by geometric-moment work, not its exact fitted model.
    n=ims.shape[-1];Y,X=np.indices((n,n),dtype=float);X=(X+.5)/n;Y=(Y+.5)/n;out=[]
    for a in ims:
        mass=a.sum();require(mass>0,'blank target');p=a/mass;x=X-(p*X).sum();y=Y-(p*Y).sum();v=[a.mean()]
        for k in (2,3,4):
            for i in range(k+1):
                t=(p*x**i*y**(k-i)).sum();v.append(np.sign(t)*abs(t)**(1/k))
        out.append(v)
    return squared(np.array(out))


def geometry(paths,pred):
    out={}
    for source,(labels,raw) in old.stimuli(paths).items():
        z=pred[source]['actual'];require(labels==z['labels'],'geometry label mapping');ims=np.stack([old.render(a,False) for a in raw]);n=len(ims)
        check=squared(gaussian_filter(ims,(0,.55*old.S,.55*old.S),mode='constant'))/old.N**2
        require(np.max(np.abs(check-np.asarray(z['optical'])))<1e-12,'optical rendering parity')
        matrices={k:np.asarray(z[k]) for k in ('learned','optical','learned_stress','optical_stress')}
        matrices.update(raw=squared(ims),csf=csf(ims),shape_context=shape_context(ims),moments=moments(ims))
        for m in matrices.values():require(m.shape==(n,n) and np.isfinite(m).all(),'geometry coverage')
        out[source]={'labels':labels,**{k:v.tolist() for k,v in matrices.items()}}
    return out


def scale_matrix(a):
    n=len(a);mask=~np.eye(n,dtype=bool);x=a[mask].reshape(n,n-1)
    # Off-diagonal minimum centering by row does not change choice odds.
    b=a.copy()-x.min(1)[:,None];s=np.median(b[mask]);require(np.isfinite(s) and s>1e-15,'degenerate distance scale')
    np.fill_diagonal(b,0);return b/s


def choice(X,b):
    a=-(X@b);np.fill_diagonal(a,-np.inf);return np.exp(a-logsumexp(a,axis=1,keepdims=True))


def fit(training,features,ridge=1.):
    rows=[]
    for name,s in training.items():
        w=wrong(s['counts']).sum(0);X=np.stack([scale_matrix(s['matrix'][k]) for k in features],axis=-1)
        rows.append((w,X))
    def fun(b):
        loss=.5*ridge*(b@b);grad=ridge*b
        for w,X in rows:
            p=choice(X,b);off=~np.eye(len(w),dtype=bool);n=w.sum()*len(rows)
            if np.any(p[off]==0):raise RuntimeError('underflow in readout fit')
            loss-=np.sum(w[off]*np.log(p[off]))/n;grad+=np.einsum('ij,ijk->k',w-w.sum(1)[:,None]*p,X)/n
        return loss,grad
    d=len(features);v=np.random.default_rng(15603).normal(size=d);v/=np.linalg.norm(v);b=np.ones(d)*.1;h=1e-5;fd=(fun(b+h*v)[0]-fun(b-h*v)[0])/(2*h);require(abs(fd-fun(b)[1]@v)<1e-7,'gradient check')
    r=minimize(fun,np.zeros(d),jac=True,method='L-BFGS-B',bounds=[(0,None)]*d,options={'ftol':1e-13,'gtol':1e-8,'maxiter':300});require(r.success,'readout fit did not converge')
    return r.x,dict(coefficients=r.x.tolist(),ridge=ridge,features=features,training_conditions=sorted(training),objective=float(r.fun),gradient_error=float(abs(fd-fun(b)[1]@v)),iterations=r.nit)


def main(paths,out):
    old.check(paths);prior=ROOT/'phase155/out';require(old.digest(prior/'predictions.json')==FROZEN_PRED and old.digest(prior/'results.json')==FROZEN_RESULT,'prior evidence hash')
    pred=json.loads((prior/'predictions.json').read_text());previous=json.loads((prior/'results.json').read_text());geo=geometry(paths,pred);write(out/'geometry.json',geo)
    h1,a1=old.human_sloan(paths);h2,a2=old.human_words(paths);sets={}
    for (source,cond),(labels,c) in sorted({**h1,**h2}.items()):
        name=source+'/'+cond;z=geo[source];ix=[z['labels'].index(k) for k in labels];mat={k:np.array(v)[np.ix_(ix,ix)] for k,v in z.items() if k!='labels'}
        require(labels==previous['sets'][name]['labels'] and np.array_equal(c.sum(0),previous['sets'][name]['counts']),'human response parity')
        sets[name]=dict(source='Sloan' if source=='Sloan' else 'Rastle',labels=labels,counts=c,matrix=mat)
    feature_sets={k:[k] for k in ('raw','optical','csf','shape_context','moments','learned')}
    feature_sets['combined']=['raw','optical','csf','shape_context','moments','learned']
    frozen=json.loads(old.FROZEN.read_text());l=float(expit(frozen['best']['elastic_only']['beta'][-1]));fits={};results={}
    for held in ('Sloan','Rastle'):
        training={k:v for k,v in sets.items() if v['source']!=held};test={k:v for k,v in sets.items() if v['source']==held};require(set(training).isdisjoint(test),'source fold overlap');fits[held]={}
        for method,features in feature_sets.items():
            b,info=fit(training,features);fits[held][method]=info
        write(out/'readout_fits.json',fits)
        for name,s in test.items():
            c=s['counts'];mat=s['matrix'];labels=s['labels'];n=len(labels);u=uniform(n);pfull=(1-l)*softmax(-mat['learned'],axis=1)+l/n;fr=conditional(pfull)
            models={'uniform':(-u,u),'frozen_elastic':(-fr,fr),'elastic_stress':(mat['learned_stress'],None),'optical_stress':(mat['optical_stress'],None)}
            for k in feature_sets:
                f=fits[held][k];b=np.array(f['coefficients']);X=np.stack([scale_matrix(mat[j]) for j in f['features']],axis=-1);p=choice(X,b);models['source_fit_'+k]=(-p,p)
                if k!='combined':models['rank_'+k]=(mat[k],None)
            v={}
            for k,(cost,p) in models.items():
                row=score(c,cost,p,labels);row['vs_uniform']=paired_bootstrap(c,cost,-u,p,u) if p is not None else paired_bootstrap(c,cost,-u)
                ref=models['source_fit_optical'];row['vs_optical']=paired_bootstrap(c,cost,ref[0],p,ref[1]) if p is not None else paired_bootstrap(c,cost,mat['optical']);v[k]=row
            base=previous['sets'][name]['views']['actual']['learned'];require(abs(v['frozen_elastic']['micro'][0]-base['error_rank_percentile'])<1e-10 and abs(v['frozen_elastic']['wrong_nll']-base['wrong_nll'])<1e-10,'frozen observer score parity')
            refs=reference_splits(c,models,splits=100)
            results[name]={'source_group':held,'reader_count':len(c),'labels':labels,'counts':c.sum(0).tolist(),'frozen_full_conditional_on_valid_response':full_score(c,pfull),'models':v,'reader_split_references':refs}
            write(out/'results.json',dict(sources=old.SOURCES,previous_predictions=FROZEN_PRED,previous_results=FROZEN_RESULT,sloan_exclusions=a1,word_exclusions=a2,sets=results))
            print(name,[(k,round(z['micro'][0],4),round(z.get('wrong_nll',0),4),round(z['worst_target_rank'],4)) for k,z in v.items() if k=='frozen_elastic' or k.startswith('source_fit_')],flush=True)

if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('paths',type=Path);ap.add_argument('out',type=Path);a=ap.parse_args();a.out.mkdir(parents=True,exist_ok=True);main(a.paths,a.out)
