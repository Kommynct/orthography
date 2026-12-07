import argparse
import collections
import hashlib
import io
import json
from pathlib import Path
import zipfile

import numpy as np
import openpyxl
from scipy.optimize import minimize
from scipy.special import logsumexp
from xls_source import sheets

N = 22
MODELS = 'ABCDE'
RIDGES = (2, 12, 48)


def partition(keys, prefix, ndev, ncal):
    keys = sorted(keys, key=lambda x: hashlib.sha256((prefix + str(x).strip()).encode()).digest())
    return {k: 0 if i < ndev else 1 if i < ndev + ncal else 2 for i, k in enumerate(keys)}


def load(archive, reader_role, item_role):
    _, _, raw = next(sheets(archive, 'Experiment 2/Exp2_RawData.xls'))
    with zipfile.ZipFile(archive) as z:
        def worksheet(name, sheet):
            w = openpyxl.load_workbook(io.BytesIO(z.read('Experiment 2/' + name)), read_only=True, data_only=True)
            s = w[sheet]; s.reset_dimensions()
            return list(s.values)[1:]
        stimuli = worksheet('Stimuli_Exp2.xlsx', 'Experiment')
        included = {r[0] for r in worksheet('quest_Exp2.xlsx', 'questRAC_B') if r[1] == 1}
    meta = {r[2]: r for r in stimuli}
    rp = partition(included, 'phase125-reader:', 6, 3)
    ip = {}
    for kind in sorted({r[1] for r in stimuli}):
        ip.update(partition([r[2] for r in stimuli if r[1] == kind], 'phase125-item:', 24, 8))
    assert len(rp) == 13 and len(ip) == 80
    data, readers, items, audit = [], [], [], collections.Counter()
    seen = set()
    for r in raw[1:]:
        if r[15] != 'Experiment' or r[0] not in included or rp[r[0]] != reader_role or ip[r[7]] != item_role:
            continue
        audit['raw'] += 1
        if r[5] != 0:
            audit['fixation_break'] += 1; continue
        if r[11] not in range(1, N+1):
            audit['invalid_or_missing_response'] += 1; continue
        right, target, left = map(int, r[7].split(','))
        vf = int(r[19]); far = right if vf else left
        assert r[8] == target and (r[9],r[10]) == ((right,left) if vf else (left,right))
        assert r[17] == .1 and r[18] == 5 and r[16] > 0
        stim = meta[r[7]]; word = int(stim[1] == 'crowded familiar')
        assert r[6] == 1+word and r[3] == 2+word
        response = int(r[11]); typ = 1 if response == target else 2 if response == r[9] else 3 if response == r[10] else 4
        assert r[12] == int(response == target) and r[14] == typ
        trial = (r[0],r[7],r[1]); assert trial not in seen; seen.add(trial)
        data.append([target-1,left-1,right-1,far-1,response-1,vf,np.log(r[16]),r[1],word,np.log1p(stim[13]),np.log1p(stim[9]),np.log1p(stim[5])])
        readers.append(r[0]); items.append(r[7]); audit['valid'] += 1
    return np.array(data), np.array(readers), np.array(items), dict(audit)


def features(data, model, mu, sd):
    t,l,r,f,y = data[:,:5].astype(int).T
    k = np.arange(N)[None,:]
    c = k == t[:,None]
    lm = (k == l[:,None]) & ~c; rm = (k == r[:,None]) & ~c; fm = (k == f[:,None]) & ~c
    x = (data[:,5:] - mu) / sd
    # Keep the binary predictors uncentered; scales for continuous columns are development-only.
    x[:,[0,3]] = data[:,[5,8]]
    feats = [c.astype(float),*(c * x[:,i,None] for i in range(3))]
    if model == 'B': feats += [lm.astype(float)+rm]
    if model in 'CDE': feats += [lm.astype(float),rm.astype(float),fm.astype(float)]
    if model in 'DE': feats += [c*x[:,i,None] for i in range(3,7)]
    if model == 'E': feats += [m*x[:,i,None] for m in (lm,rm) for i in range(3,7)]
    return np.stack(feats,axis=-1),t,y,c,lm,rm,fm


def evaluate(theta, packed, ridge=0, gradient=False):
    X,t,y,*_ = packed
    bias = theta[:N]; pair = theta[N:N+N*N].reshape(N,N); w = theta[N+N*N:]
    logits = bias[None,:]+pair[t]+np.einsum('nck,k->nc',X,w)
    logp = logits-logsumexp(logits,axis=1,keepdims=True)
    if not gradient: return logp
    nll = -logp[np.arange(len(y)),y].sum()
    d = np.exp(logp); d[np.arange(len(y)),y] -= 1
    gpair = np.zeros((N,N)); np.add.at(gpair,t,d)
    grad = np.r_[d.sum(axis=0),gpair.ravel(),np.einsum('nc,nck->k',d,X)]
    penalty = theta.copy(); penalty[N+N*N] = 0
    return nll+ridge/2*(penalty@penalty), grad+ridge*penalty


def stats(logp, packed, readers, items, baseline=None):
    _,t,y,c,lm,rm,fm=packed; p=np.exp(logp); row=np.arange(len(y)); loss=-logp[row,y]
    # Expose correct, left-only, right-only, both-flankers, other; no double counting.
    cat=np.stack((c,lm&~rm,rm&~lm,lm&rm,~(c|lm|rm)),axis=-1)
    catp=np.einsum('nc,ncg->ng',p,cat); actual=cat[row,y]; correct=actual[:,0]
    pc=catp[:,0]; wrong=~correct
    bce=-np.log(np.where(correct,pc,1-pc))
    result=dict(n=len(y),nll=float(loss.mean()),correct_nll=float(bce.mean()),wrong_conditional_nll=float((loss[wrong]-bce[wrong]).mean()),observed=actual.mean(0).tolist(),predicted=catp.mean(0).tolist(),category_brier=float(np.mean(np.sum((catp-actual)**2,axis=1))),correct_brier=float(np.mean((pc-correct)**2)),far_observed=float(fm[row,y].mean()),far_predicted=float((p*fm).sum(1).mean()))
    if baseline is not None:
        delta=-baseline[row,y]-loss
        for name,g in [('reader',readers),('item',items)]:
            d=np.array([delta[g==v].mean() for v in np.unique(g)])
            result[name+'_paired']={'groups':len(d),'improved':int((d>0).sum()),'mean':float(d.mean()),'min':float(d.min()),'max':float(d.max())}
    return result


def main():
    p=argparse.ArgumentParser();p.add_argument('archive');p.add_argument('stage',choices=['fit','eval']);p.add_argument('output');args=p.parse_args()
    out=Path(args.output);out.mkdir(parents=True,exist_ok=True)
    if args.stage=='fit':
        d,dr,di,da=load(args.archive,0,0); cal,cr,ci,ca=load(args.archive,1,1)
        mu=d[:,5:].mean(0); sd=d[:,5:].std(0);sd[sd==0]=1
        report={'development':da,'calibration':ca,'mu':mu.tolist(),'sd':sd.tolist(),'models':{}}
        weights={}
        for m in MODELS:
            X=features(d,m,mu,sd);C=features(cal,m,mu,sd);zero=np.zeros(N+N*N+X[0].shape[-1]); fits=[]
            # Directional derivative at deterministic nonzero vector.
            rng=np.random.default_rng(125); v=rng.normal(size=len(zero));v/=np.linalg.norm(v); q=rng.normal(0,.1,len(zero)); h=1e-5
            a,g=evaluate(q,X,2,True);fd=(evaluate(q+h*v,X,2,True)[0]-evaluate(q-h*v,X,2,True)[0])/(2*h);assert abs(fd-g@v)<1e-5
            for ridge in RIDGES:
                res=minimize(evaluate,zero,args=(X,ridge,True),jac=True,method='L-BFGS-B',options={'maxiter':500,'ftol':1e-11,'gtol':1e-6})
                assert res.success, res.message
                ll=evaluate(res.x,C);s=stats(ll,C,cr,ci);fits.append((s['nll'],ridge,res.x,s))
            best=min(fits,key=lambda z:z[0]);weights[m]=best[2]
            report['models'][m]={'selected_ridge':best[1],'calibration':best[3],'grid':[{ 'ridge':z[1],'nll':z[0]} for z in fits]}
        report['selected_context_model']=min('BCDE',key=lambda m:report['models'][m]['calibration']['nll'])
        np.savez(out/'weights.npz',mu=mu,sd=sd,**weights)
        report['weights_sha256']=hashlib.sha256((out/'weights.npz').read_bytes()).hexdigest()
        (out/'calibration.json').write_text(json.dumps(report,indent=2)+'\n'); print(json.dumps(report))
    else:
        frozen=json.loads((out/'calibration.json').read_text());assert hashlib.sha256((out/'weights.npz').read_bytes()).hexdigest()==frozen['weights_sha256']
        w=np.load(out/'weights.npz');mu,sd=w['mu'],w['sd'];report={'selected_context_model':frozen['selected_context_model'],'weights_sha256':frozen['weights_sha256'],'splits':{}}
        for name,rr,ir in [('reader_only',2,0),('joint',2,2),('item_only',0,2)]:
            d,readers,items,audit=load(args.archive,rr,ir);scores={};base=evaluate(w['A'],features(d,'A',mu,sd))
            for m in MODELS:
                f=features(d,m,mu,sd);scores[m]=stats(evaluate(w[m],f),f,readers,items,base)
            report['splits'][name]={'audit':audit,'models':scores}
        (out/'evaluation.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report))

if __name__=='__main__': main()
