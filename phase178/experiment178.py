import json, sys, hashlib
from pathlib import Path
import numpy as np
from scipy.special import logsumexp, softmax
from scipy.spatial.distance import cdist
from score import context, load_partition, logprobs, TGRID, LGRID, STAGES, rankvalues, summarize, boot, write, digest

N=884
CHUNKS=[(a,min(a+128,N)) for a in range(0,N,128)]
POOLS=(.25,1.,4.)

def local_cost(patch, weight, temperature):
    assert patch.shape[0]==3 and patch.shape[1:]==weight.shape
    independent=np.einsum('cgp,gp->cg',patch,weight)
    prob=softmax(-patch/temperature,axis=0)
    competitive=-temperature*np.log(np.einsum('cgp,gp->cg',prob,weight))
    return independent,competitive

def make_costs(out, rows):
    masks=np.load(out/'rasters.npz')['mask']
    # The 96px silhouette is in the same crop coordinate frame as RGB patches.
    occupancy=masks.reshape(-1,16,6,16,6).mean((2,4)).reshape(-1,256)
    inv=None; feats={k:[] for k in ('cls','mean','spatial')}; hashes={}
    for a,b in CHUNKS:
        p=out/f'features178-{a}-{b}.npz'; z=np.load(p); hashes[p.name]=digest(p)
        if inv is None:inv=z['inv']
        assert np.array_equal(inv,z['inv']) and len(z['cls'])==b-a
        for k in feats:feats[k].append(z[k])
    feats={k:np.concatenate(v)[inv] for k,v in feats.items()}
    tokens=feats['spatial'].reshape(len(inv),256,384)*16
    assert len(inv)==936 and np.max(abs(np.linalg.norm(tokens.astype(np.float64),axis=-1)-1))<1e-6
    def patchdist(q,g):
        return np.maximum(0,2-2*np.einsum('qpf,gpf->qgp',tokens[q],tokens[g],optimize=True)).astype(np.float64)
    blocks=[]; fit_patch=[]; weights_cache={}
    for r in rows:
        q,g=r['choices'],r['gallery'];p=patchdist(q,g);occ=occupancy[g]
        key=tuple(g)
        if key not in weights_cache:
            fg=occ/occ.sum(1,keepdims=True);sp=fg.copy()
            if len(g)>3:
                assert len(g)==18
                d=patchdist(g,g)
                other=np.arange(len(g))//3
                d[other[:,None]==other[None,:]]=np.inf
                specificity=d.min(1)
                w=occ*specificity
                w=np.divide(w,w.sum(1,keepdims=True),out=fg.copy(),where=w.sum(1,keepdims=True)>0)
                sp=(w+fg)/2
            weights_cache[key]=(fg,sp)
        fg,sp=weights_cache[key]
        assert np.max(abs(fg.sum(1)-1))<1e-12 and np.max(abs(sp.sum(1)-1))<1e-12
        if r['family']=='ziggerins':
            z=p[:,occ>0];fit_patch.append(z[z>0])
        blocks.append((p,fg,sp))
    temperature=.25*float(np.median(np.concatenate(fit_patch)));assert temperature>0
    costs={k:[] for k in ('cls','mean','spatial','foreground','specificity','foreground_competition','specificity_competition')}
    perm=[2,0,1];invperm=np.argsort(perm);pp=np.arange(255,-1,-1)
    for r,(p,fg,sp) in zip(rows,blocks):
        q,g=r['choices'],r['gallery']
        for k in ('cls','mean','spatial'):costs[k].append(cdist(feats[k][q],feats[k][g],'sqeuclidean'))
        for name,w in [('foreground',fg),('specificity',sp)]:
            a,b=local_cost(p,w,temperature)
            aa,bb=local_cost(p[perm][:,:,pp],w[:,pp],temperature)
            assert np.allclose(aa[invperm],a,rtol=0,atol=1e-12) and np.allclose(bb[invperm],b,rtol=0,atol=1e-12)
            costs[name].append(a);costs[name+'_competition'].append(b)
        if len(g)==3:
            assert np.array_equal(costs['foreground'][-1],costs['specificity'][-1])
        assert all(np.isfinite(v[-1]).all() and (v[-1]>=-1e-12).all() for v in costs.values())
    return costs,{'chunks':hashes,'patch_temperature':temperature,'fit_patch_count':sum(map(len,fit_patch))}

def pool(costs,t):
    if t is None:return np.array([x.min(1) for x in costs])
    return np.array([-t*(logsumexp(-x/t,axis=1)-np.log(x.shape[1])) for x in costs])

def fit(path,out):
    m,rows,bm=context(out);_,rr,y=load_partition(path,m,rows,bm,'fit');counts=np.zeros((len(rows),3),int);np.add.at(counts,(rr,y),1)
    isfit=np.array([r['family']=='ziggerins' for r in rows]);st=np.array([r['stage'] for r in rows]);costs,audit=make_costs(out,rows)
    models={};pred={}
    for name,c in costs.items():
        a=np.concatenate([v.ravel() for v,keep in zip(c,isfit) if keep]);scale=float(np.median(a[a>0]));assert scale>0
        # Stage-specific selection among non-min pooling temperatures; min remains a separate control.
        for label,temps in [('min',[None]),('pool',[scale*t for t in POOLS])]:
            options=[]
            for t in temps:
                d=pool(c,t);s=float(np.median(d[isfit][d[isfit]>0]));assert s>0
                options.append((t,s,d/s))
            p=np.empty((len(rows),3));detail={}
            for stage in STAGES:
                mask=st==stage;fitmask=mask&isfit;candidates=[]
                for i,(pt,s,d) in enumerate(options):
                    for t in TGRID:
                        for l in LGRID:
                            lp=logprobs(d[fitmask],t,l);nll=-float((counts[fitmask]*lp).sum())/counts[fitmask].sum();candidates.append((nll,i,t,l))
                nll,i,t,l=min(candidates);pt,s,d=options[i];p[mask]=logprobs(d[mask],t,l)
                detail[stage]={'pool_temperature':pt,'distance_scale':s,'temperature':t,'lapse':l,'fit_nll':nll}
            k=name+'_'+label;pred[k]=p;models[k]=detail
    pred['uniform']=np.full((len(rows),3),-np.log(3))
    assert all(np.max(abs(logsumexp(p,axis=1)))<1e-10 for p in pred.values())
    np.savez(out/'predictions178.npz',**pred)
    f={'source_sha256':digest(Path(__file__)),'feature_source_sha256':digest(Path(__file__).with_name('features178.py')),'dataset_sha256':digest(path),'metadata_sha256':digest(out/'metadata.json'),'raster_sha256':digest(out/'rasters.npz'),'prediction_sha256':digest(out/'predictions178.npz'),'fit_trials':len(rr),'models':models,'audit':audit}
    write(out/'freeze178.json',f);print(json.dumps(f,sort_keys=True),flush=True)

def evaluate(path,out):
    f=json.loads((out/'freeze178.json').read_text())
    assert f['source_sha256']==digest(Path(__file__)) and f['prediction_sha256']==digest(out/'predictions178.npz') and f['metadata_sha256']==digest(out/'metadata.json') and f['dataset_sha256']==digest(path)
    m,rows,bm=context(out);ri,rr,y=load_partition(path,m,rows,bm,'eval');assert len(rr)==9504
    correct=np.array([rows[i]['correct'] for i in rr]);st=np.array([rows[i]['stage'] for i in rr]);item=np.array([rows[i]['item'] for i in rr]);group=np.array([rows[i]['group'] for i in rr]);pred=dict(np.load(out/'predictions178.npz'));vals={k:rankvalues(p,rr,y,correct) for k,p in pred.items()}
    masks={'all':np.ones(len(rr),bool),'learning':st=='learning','membership':st=='membership'}
    for g in m['groups']:masks[g+'_membership']=(group==g)&(st=='membership')
    results={};details={}
    for name,mask in masks.items():
        results[name]={};details[name]={}
        for model,p in pred.items():
            s,d=summarize(vals[model],p,rr,y,rows,mask);results[name][model]=s;details[name][model]=d
            if name in ('all','membership'):
                bases=['uniform','spatial_min']
                if model.endswith('_pool'):bases.append(model.replace('_pool','_min'))
                if 'specificity' in model:bases.append(model.replace('specificity','foreground'))
                if '_competition' in model:bases.append(model.replace('_competition',''))
                s['paired']={}
                for base in set(bases)-{model}:
                    delta=vals[model]-vals[base];delta[:,3]=vals[model][:,3]
                    s['paired'][base]={'wrong_nll':float(delta[mask,4].sum()/s['wrong']),'wrong_rank':float(delta[mask,5].sum()/s['wrong']),'reader_ci':boot(delta,ri,mask),'item_ci':boot(delta,item,mask)}
    # Previous frozen RGB baseline values, rounded to six decimals; tolerance reflects original precision.
    for k,expected in {'cls_min':(.761467,.699842,.526753),'mean_min':(.760328,.696486,.530409),'spatial_min':(.758896,.710094,.496012)}.items():
        v=results['all'][k];actual=[v['full_nll'],v['wrong_nll'],v['wrong_rank']];assert np.max(abs(np.array(actual)-expected))<1e-5,(k,actual,expected)
    write(out/'results178.json',{'freeze_sha256':digest(out/'freeze178.json'),'subsets':results,'item_detail':details})
    for name in ['all','membership','learning']:
        print(name,flush=True)
        for k,v in results[name].items():print(k,*[round(v[t],6) for t in ('full_nll','wrong_nll','wrong_rank','absolute_wrong_l1_per_trial','tail_rank_macro')],flush=True)

if __name__=='__main__':
    mode,path,out=sys.argv[1:];{'fit':fit,'eval':evaluate}[mode](Path(path),Path(out))
