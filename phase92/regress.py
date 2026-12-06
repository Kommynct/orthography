"""Independent exported-raster diagnostics. No fixtures enter synthesis."""
import sys,json,subprocess,hashlib
from pathlib import Path
import numpy as np
from scipy.ndimage import shift,gaussian_filter,label
from search import ROOT,CH,S,features,distances
sys.path.insert(0,str(ROOT/'orthography_phase85'))
import physical85 as P

def load(path):
    j=json.loads(path.read_text());w,h=map(round,j['layout']);return np.stack([S.O.raster([np.array(q) for q in j['mapping'][c]],w*2,h*2,ss=4) for c in CH])

def pair_summary(a):
    f=[features(x) for x in a];d=np.stack([distances(v,f) for v in f]);tri=np.triu_indices(36,1);v=np.minimum(d,d.T)[tri];order=np.argsort(v);return {'min':float(v.min()),'q10':float(np.quantile(v,.1)),'closest':[(CH[tri[0][i]]+CH[tri[1][i]],float(v[i])) for i in order[:15]],'matrix':d.tolist()}

def nuisance(a):
    base=S.feat(np.stack([S.normalized(x) for x in a]));out={}
    for mode in ('near_copy','scale','rotate','position','dominant','partial_top','partial_bottom'):
        views=[]
        for x in a:
            n=S.normalized(x)
            if mode=='near_copy':n=shift(n,(.15,-.13),order=1)
            if mode=='scale':n=S.transform(n,0,.83,1.12)
            if mode=='rotate':n=S.transform(n,15)
            if mode=='position':n=shift(n,(2,-2),order=1)
            if mode=='dominant':
                l,k=label(x>.4);m=np.bincount(l.ravel());m[0]=0;n=S.normalized(x*(l==m.argmax()))
            if mode=='partial_top':n[:10]=0
            if mode=='partial_bottom':n[-10:]=0
            views.append(n)
        f=S.feat(np.stack(views));sim=f@base.T;own=sim.diagonal().copy();np.fill_diagonal(sim,-np.inf);r=sim.argmax(1);m=own-sim.max(1);out[mode]={'wrong':int((m<=0).sum()),'min':float(m.min()),'q10':float(np.quantile(m,.1)),'worst':[(CH[i],CH[r[i]],float(m[i])) for i in np.argsort(m)[:8]],'self_similarity_min':float(own.min())}
    return out

def conditioned(a,seed=92):
    # Fixed random 3x3 visual fields, conditional on surrounding identities.
    # Central substitution, deletion and horizontal/vertical transpositions.
    # Position offset applied to observed whole field, not labels.
    raw=a.reshape(36,a.shape[1]//2,2,a.shape[2]//2,2).mean((2,4));h,w=raw.shape[1:];raw=np.concatenate([raw,np.zeros_like(raw[:1])]);rng=np.random.default_rng(seed);fields=rng.integers(0,37,(108,9));fields[:,4]=np.tile(np.arange(36),3);out={}
    for sigma in (1.2,2.5):
        basis=np.zeros((9,37,3*h,3*w),np.float32)
        for k in range(9):
            y,x=divmod(k,3);basis[k,:,y*h:(y+1)*h,x*w:(x+1)*w]=raw
        basis=gaussian_filter(basis,(0,0,sigma,sigma));# Retain surrounding bands of ink, not only center cell.
        crop=(slice(h//2,5*h//2),slice(w//2,5*w//2));records=[]
        for ids in fields:
            t=ids[4];scene=basis[np.arange(9),ids].sum(0);templates=scene[None]-basis[4,t]+basis[4];labels=list(range(37));extra=[]
            for k in (1,3,5,7):
                j=ids[k]
                if j==t:continue
                extra.append(scene-basis[4,t]-basis[k,j]+basis[4,j]+basis[k,t]);labels.append(int(j))
            if extra:templates=np.concatenate([templates,np.stack(extra)])
            T=templates[:,crop[0],crop[1]].reshape(len(templates),-1);T/=np.linalg.norm(T,axis=1,keepdims=True).clip(1e-9)
            for mode,off in [('aligned',(0,0)),('offset',(1.5,-1.5)),('offset_opposite',(-1.5,1.5))]:
                obs=shift(scene,off,order=1)[crop].ravel();obs/=np.linalg.norm(obs).clip(1e-9);sim=T@obs;true=sim[np.asarray(labels)==t].max();wrong=sim[np.asarray(labels)!=t].max();rival=labels[int(np.argmax(np.where(np.asarray(labels)!=t,sim,-np.inf)))];records.append((mode,float(true-wrong),CH[t],(CH+' ')[rival]))
        out[str(sigma)]={mode:{'wrong':sum(z[1]<=0 for z in records if z[0]==mode),'total':sum(z[0]==mode for z in records),'min':min(z[1] for z in records if z[0]==mode),'worst':sorted([z[1:] for z in records if z[0]==mode])[:5]} for mode in ('aligned','offset','offset_opposite')}
    return out

def main(path):
    fixtures={'candidate':path,'phase83':ROOT/'orthography_phase83/alphabet83004.json','phase88':ROOT/'orthography_phase88/alphabet88006.json','phase90':ROOT/'phase90/90010/alphabet90.json','phase91':ROOT/'phase91/91006/alphabet91.json'};banks={k:load(p) for k,p in fixtures.items()};fonts={}
    for n in P.NAMES:
        family,file=subprocess.check_output(['fc-match','-f','%{family}\n%{file}',n],text=True).splitlines();assert n in family,(n,family);fonts[n]={'family':family,'sha256':hashlib.sha256(Path(file).read_bytes()).hexdigest()};b=P.control(n,58);banks[n]=b[:,:,:b.shape[-1]//2*2]
    out={'fonts':fonts,'banks':{}}
    for n,a in banks.items():
        p=pair_summary(a);v=nuisance(a);r={'pairs':p,'nuisance':v};out['banks'][n]=r
        if n in ('candidate',*P.NAMES):r['conditioned_3x3']=conditioned(a)
        if n=='phase91':r['known_visual_pairs']={i+j:p['matrix'][CH.index(i)][CH.index(j)] for group in ('gn9','pez','djw5') for i in group for j in group if i<j}
        print(n,p['min'],v['dominant']['wrong'],flush=True)
    floor=out['banks']['candidate']['pairs']['min'];out['reference_pair_counts_below_candidate_floor']={n:int((np.asarray(r['pairs']['matrix'])[np.triu_indices(36,1)]<floor).sum()) for n,r in out['banks'].items()};out['note']='Structural distance and position stress are uncalibrated diagnostics; control counts are not validated false rejection rates.';(path.parent/'regressions.json').write_text(json.dumps(out,indent=2))
if __name__=='__main__':main(Path(sys.argv[1]))
