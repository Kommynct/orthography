import hashlib,io,json,re,sys,zipfile
from pathlib import Path
import numpy as np
from PIL import Image
from scipy.ndimage import binary_closing,label
from scipy.spatial.distance import cdist
from scipy.special import logsumexp
import torch
from inference import Dino,MEAN,STD,vectors
from experiment178 import CHUNKS,POOLS
from score import context,load_partition,logprobs,TGRID,LGRID,STAGES,rankvalues,summarize,boot,write,digest
from geometry import GROUPS,ZIP_SHA

@torch.inference_mode()
def extract(path,out,weights):
    assert digest(path)==ZIP_SHA
    m,rows,bm=context(out);meta=[];rgb=[];masks=[];review={}
    with zipfile.ZipFile(path) as z:
        for g,n in GROUPS.items():
            zz=zipfile.ZipFile(io.BytesIO(z.read(n)))
            fs={int(re.search(r'trial-(\d+)',p).group(1)):p for p in zz.namelist() if re.search(r'trial-(\d+)',p) and not p.startswith('__MACOSX')}
            for fam,offset in [('ziggerins',0),('greebles',103)]:
                for k in [51+offset,72+offset]:
                    f=fs[k];assert 'limit-20000' in f
                    b=zz.read(f);a=np.array(Image.open(io.BytesIO(b)).convert('RGB'));assert a.shape==(687,900,3)
                    lab,_=label(binary_closing(np.ptp(a,axis=2)>25,iterations=2));cnt=np.bincount(lab.ravel());cnt[0]=0;comps=[]
                    for j in np.flatnonzero(cnt>500):
                        yy,xx=np.where(lab==j);comps.append((int(xx.min()),int(yy.min()),int(xx.max())+1,int(yy.max())+1,int(j)))
                    comps.sort(key=lambda t:(t[1]>=380,t[0]));assert len(comps)==6 and sum(c[1]<380 for c in comps)==3
                    ix=[]
                    for x0,y0,x1,y1,j in comps:
                        cx=(x0+x1-1)//2;cy=(y0+y1-1)//2;L=cx-112;T=cy-112;R=L+224;B=T+224
                        assert 0<=L<=x0<x1<=R<=900 and 0<=T<=y0<y1<=B<=687
                        obj=lab[T:B,L:R]==j;other=np.isin(lab[T:B,L:R],[p[4] for p in comps if p[4]!=j]);pad=np.zeros((224,224),bool);pad[max(0,y0-T-8):min(224,y1-T+8),max(0,x0-L-8):min(224,x1-L+8)]=1
                        assert not np.any(other&pad)
                        crop=a[T:B,L:R].copy();crop[~pad]=255
                        small=np.asarray(Image.fromarray((obj*255).astype(np.uint8)).resize((96,96),Image.Resampling.BOX),dtype=np.float64)/255
                        assert small.max()==1 and small.min()==0
                        ix.append(len(rgb));rgb.append(crop);masks.append(small);meta.append({'group':g,'family':fam,'trial':k,'sha256':hashlib.sha256(b).hexdigest(),'bbox':[x0,y0,x1,y1],'crop':[L,T,R,B],'adjacent':int(other.sum())})
                    review[g,fam,k]=ix
    assert len(rgb)==48
    r=np.array(rgb);u,inv=np.unique(r.reshape(len(r),-1),axis=0,return_inverse=True);imgs=u.reshape(-1,224,224,3)
    torch.set_num_threads(4);torch.set_num_interop_threads(1);d=Dino(weights)
    def prep(x):return (torch.from_numpy(x.copy()).permute(0,3,1,2).float()/255-MEAN)/STD
    test=prep(imgs[:2]);y=d(test);par=float((y-d(test,explicit=True)).abs().max());du=d(test[:1].expand(2,-1,-1,-1));dup=float((du[0]-du[1]).abs().max());assert max(par,dup)<2e-4
    feat={k:[] for k in ('cls','mean','spatial')}
    for i in range(0,len(imgs),16):
        for k,v in vectors(d(prep(imgs[i:i+16]))).items():
            assert float((v.double().norm(dim=1)-1).abs().max())<1e-6;feat[k].append(v.numpy())
    np.savez(out/'review179.npz',mask=np.array(masks),**{k:np.concatenate(v)[inv] for k,v in feat.items()})
    write(out/'review179.json',{'reviews':meta,'groups':[{ 'group':g,'family':fam,'trial':k,'crops':v} for (g,fam,k),v in review.items()],'unique_rgb':len(imgs),'parity':par,'duplicate':dup,'feature_sha256':digest(out/'review179.npz')})
    print('review',len(r),'unique',len(imgs),'parity',par,'duplicate',dup,'sha',digest(out/'review179.npz'),flush=True)

def costs(out,rows):
    f=json.loads((out/'freeze178.json').read_text());assert digest(out/'metadata.json')==f['metadata_sha256'] and digest(out/'rasters.npz')==f['raster_sha256']
    rm=json.loads((out/'review179.json').read_text());assert digest(out/'review179.npz')==rm['feature_sha256'];rev=np.load(out/'review179.npz');maps={(r['group'],r['family'],r['trial']):r['crops'] for r in rm['groups']}
    inv=None;parts={k:[] for k in ('cls','mean','spatial')}
    for a,b in CHUNKS:
        p=out/f'features178-{a}-{b}.npz';assert digest(p)==f['audit']['chunks'][p.name];z=np.load(p)
        if inv is None:inv=z['inv']
        assert np.array_equal(inv,z['inv'])
        for k in parts:parts[k].append(z[k])
    feat={k:np.concatenate(v)[inv] for k,v in parts.items()};m=np.load(out/'rasters.npz')['mask'];feat['pixel']=m.reshape(len(m),-1)
    result={}
    for k,x in feat.items():
        y=rev[k] if k!='pixel' else rev['mask'].reshape(48,-1);pairs=[]
        for r in rows:
            old=cdist(x[r['choices']],x[r['gallery']],'sqeuclidean');review=[v for (g,fam,t),v in maps.items() if (g,fam)==(r['group'],r['family']) and t<r['item']];assert len(review)==(0 if r['stage']=='learning' else 1 if r['item']<(72 if r['family']=='ziggerins' else 175) else 2)
            new=cdist(x[r['choices']],y[sum(review,[])],'sqeuclidean') if review else old[:,:0];last=new[:,-6:] if review else old
            combined=np.concatenate([old,new],axis=1);weights=np.concatenate([np.full(old.shape[1],3.),np.full(new.shape[1],20/6)])
            assert (combined>=0).all() and np.isfinite(combined).all();pairs.append((old,last,combined,weights))
        result[k]=pairs
    return result

def pooled(x,t,w=None):
    if t is None:return x.min(1)
    if w is None:w=np.ones(x.shape[1])
    a=np.log(w/w.sum());return -t*logsumexp(a[None,:]-x/t,axis=1)

def fit(path,out):
    m,rows,bm=context(out);_,rr,y=load_partition(path,m,rows,bm,'fit');counts=np.zeros((len(rows),3),int);np.add.at(counts,(rr,y),1);isfit=np.array([r['family']=='ziggerins' for r in rows]);st=np.array([r['stage'] for r in rows]);raw=costs(out,rows)
    models={};pred={}
    for k,rs in raw.items():
        for name,col,weighted,pooling in [('old_min',0,False,False),('latest_min',1,False,False),('combined_min',2,False,False),('old_pool',0,False,True),('combined_pool',2,False,True),('duration_pool',2,True,True)]:
            a=np.concatenate([v[col].ravel() for v,keep in zip(rs,isfit) if keep]);s=float(np.median(a[a>0]));ts=[None] if not pooling else [s*t for t in POOLS];options=[]
            for t in ts:
                d=np.array([pooled(v[col],t,v[3] if weighted else None) for v in rs]);scale=float(np.median(d[isfit][d[isfit]>0]));options.append((t,scale,d/scale))
            p=np.empty((len(rows),3));detail={}
            for stage in STAGES:
                mask=st==stage;fm=mask&isfit;candidates=[]
                for i,(pt,scale,d) in enumerate(options):
                    for t in TGRID:
                        for l in LGRID:
                            lp=logprobs(d[fm],t,l);nll=-float((counts[fm]*lp).sum())/counts[fm].sum();candidates.append((nll,i,t,l))
                nll,i,t,l=min(candidates);pt,scale,d=options[i];p[mask]=logprobs(d[mask],t,l);detail[stage]={'pool_temperature':pt,'scale':scale,'temperature':t,'lapse':l,'fit_nll':nll}
            key=k+'_'+name;pred[key]=p;models[key]=detail
    pred['uniform']=np.full((len(rows),3),-np.log(3));assert all(np.max(abs(logsumexp(p,axis=1)))<1e-10 for p in pred.values());np.savez(out/'predictions179.npz',**pred)
    write(out/'freeze179.json',{'source_sha256':digest(Path(__file__)),'phase178_freeze_sha256':digest(out/'freeze178.json'),'review_metadata_sha256':digest(out/'review179.json'),'review_feature_sha256':digest(out/'review179.npz'),'dataset_sha256':digest(path),'prediction_sha256':digest(out/'predictions179.npz'),'fit_trials':len(rr),'models':models})
    print('freeze',digest(out/'freeze179.json'),'pred',digest(out/'predictions179.npz'),flush=True)

def evaluate(path,out):
    f=json.loads((out/'freeze179.json').read_text());assert f['source_sha256']==digest(Path(__file__)) and f['prediction_sha256']==digest(out/'predictions179.npz') and f['dataset_sha256']==digest(path)
    m,rows,bm=context(out);ri,rr,y=load_partition(path,m,rows,bm,'eval');correct=np.array([rows[i]['correct'] for i in rr]);st=np.array([rows[i]['stage'] for i in rr]);items=np.array([rows[i]['item'] for i in rr]);pred=dict(np.load(out/'predictions179.npz'));vals={k:rankvalues(p,rr,y,correct) for k,p in pred.items()}
    masks={'all':np.ones(len(rr),bool),'membership':st=='membership','block1':(st=='membership')&(items<175),'block2':(st=='membership')&(items>175)};results={};details={}
    for name,mask in masks.items():
        results[name]={};details[name]={}
        for k,p in pred.items():
            s,d=summarize(vals[k],p,rr,y,rows,mask);results[name][k]=s;details[name][k]=d
            if name=='membership' and k!='uniform':
                rep=k.split('_')[0];base=rep+('_old_pool' if k.endswith('_pool') else '_old_min');bases={base,'uniform'}-{k};s['paired']={}
                if k.endswith('_duration_pool'):bases.add(rep+'_combined_pool')
                for b in sorted(bases):
                    delta=vals[k]-vals[b];delta[:,3]=vals[k][:,3]
                    s['paired'][b]={'wrong_nll':float(delta[mask,4].sum()/s['wrong']),'wrong_rank':float(delta[mask,5].sum()/s['wrong']),'reader_ci':boot(delta,ri,mask),'item_ci':boot(delta,items,mask)}
    for k,v in {'pixel_old_min':(.772616,.749461,.479395),'cls_old_min':(.761467,.699842,.526753),'mean_old_min':(.760328,.696486,.530409),'spatial_old_min':(.758896,.710094,.496012)}.items():
        a=results['all'][k];assert max(abs(np.array([a['full_nll'],a['wrong_nll'],a['wrong_rank']])-v))<1e-5,(k,a,v)
    write(out/'results179.json',{'freeze_sha256':digest(out/'freeze179.json'),'subsets':results,'item_detail':details});print('membership')
    for k,v in results['membership'].items():print(k,*[round(v[t],6) for t in ('full_nll','wrong_nll','wrong_rank','absolute_wrong_l1_per_trial','tail_rank_macro')],flush=True)

if __name__=='__main__':
    mode,path,out,*a=sys.argv[1:];path=Path(path);out=Path(out)
    if mode=='extract':extract(path,out,Path(a[0]))
    else:{'fit':fit,'eval':evaluate}[mode](path,out)
