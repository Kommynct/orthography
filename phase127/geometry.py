import hashlib, io, itertools, json, sys, zipfile
from pathlib import Path
import numpy as np
from PIL import Image
from scipy.io import loadmat
from scipy.optimize import linear_sum_assignment, minimize
from scipy.special import expit, logsumexp
from skimage.measure import find_contours

A='DHKNORSVZ'; N=128
DATA='7126418658fe921ecde894e9e93a46d2100eefd4bf76c86184392bc067c3f613'
ASSETS='b6d3487af10cff7a239460399f1def960a200e9180e007da7a2956f6dd9406b6'
MER={(1,0):0,(-1,0):1,(0,1):2,(0,-1):3}
PAIRS=np.array([[p for p in itertools.combinations([j for j in range(9) if j!=i],2)] for i in range(9)])
KINDS=('baseline','native','physical','structural','combined','pool','lapse','swap')

def sha(b):return hashlib.sha256(b).hexdigest()

def source(data,assets):
    assert sha(Path(data).read_bytes())==DATA and sha(Path(assets).read_bytes())==ASSETS
    rows=[]; hashes=[]; total=0; valid=0
    with zipfile.ZipFile(data) as z:
        for n in sorted(p for p in z.namelist() if p.endswith('.mat')):
            b=z.read(n);hashes.append(hashlib.sha1(f'blob {len(b)}\0'.encode()+b).hexdigest())
            for o in loadmat(io.BytesIO(b),simplify_cells=True)['oo']:
                xy=np.array(o['eccentricityXYDeg'],dtype=int); e=int(np.linalg.norm(xy)); m=MER[tuple(xy//e)]
                assert o['alphabet']==A and o['getAlphabetFromDisk']==1 and o['targetHeightOverWidth']==1 and o['wordLength']==3 and o['task']=='identify' and o['durationSec']==.15
                assert sum(t['gazeOk'] for t in o['trialData'])==35
                for t in o['trialData']:
                    total+=1; assert len(t['targets'])==1 and abs(t['spacingDeg']-1.4*t['targetDeg'])<1e-12
                    if t['gazeOk']:
                        valid+=1;rows.append((o['observer'],o['session'],e,m,t['targets'],t['responses'],t['spacingDeg'],t['targetDeg'],t['targetScores'],t['responseScores']))
    assert len(hashes)==196 and sha(' '.join(hashes).encode())=='395598ed675c40dba38e4d26bcba7a6682aca3287c1bbf84aa993fa67c04e483' and (total,valid)==(30106,27440)
    readers=sorted({r[0] for r in rows},key=lambda s:sha(('phase126-reader:'+s).encode())); assert len(readers)==49
    roles={r:i for i,r in enumerate(readers)};x=[]
    for r,s,e,m,t,y,sp,w,ts,rs in rows:
        i=roles[r]
        if not ((i<29 and s==1 and e==5) or (29<=i<39 and s==2)):continue
        # No response values inspected in reserved cells until score.
        x.append((i,s,e,m,A.index(t),A.index(y),np.log(sp/e),w,int(bool(ts)),int(bool(rs))))
    with zipfile.ZipFile(assets) as z:
        arr={}
        for n in z.namelist():
            if not n.endswith('.png'):continue
            a=np.asarray(Image.open(io.BytesIO(z.read(n))));a=a if a.ndim==2 else a[:,:,1];assert a.shape==(1024,1024)
            arr[Path(n).stem]=1-a.astype(float)/255
        assert set(arr)==set(A+'Xb')
        y,xp=np.where(np.any(list(arr.values()),axis=0)); assert (xp.min(),y.min(),xp.max()+1,y.max()+1)==(0,0,1024,1024)
    return np.array(x),np.stack([arr[k].reshape(N,8,N,8).mean((1,3)) for k in A])

def hist(im):
    seg=np.concatenate([np.stack((c[:-1],c[1:]),1) for c in find_contours(np.pad(im,1),.5)])
    length=np.linalg.norm(seg[:,1]-seg[:,0],axis=1);seg=seg[length>0];length=length[length>0]
    cum=np.r_[0,np.cumsum(length)];u=(np.arange(64)+.5)*cum[-1]/64;j=np.searchsorted(cum,u,side='right')-1
    p=seg[j,0]+((u-cum[j])/length[j])[:,None]*(seg[j,1]-seg[j,0]);d=p[None]-p[:,None];r=np.linalg.norm(d,axis=2);off=~np.eye(64,dtype=bool)
    rb=np.searchsorted([.25,.5,1,2],r/r[off].mean(),side='right');ab=np.floor((np.arctan2(d[:,:,0],d[:,:,1])+np.pi)*12/(2*np.pi)).astype(int)%12
    return np.stack([np.bincount((rb*12+ab)[i,off[i]],minlength=60) for i in range(64)])/63

def geometry(im):
    F=np.fft.fft2(im); diff=abs(F[:,None]-F[None,:])**2/N**2
    raw=diff.sum((2,3)); assert np.allclose(raw,((im[:,None]-im[None,:])**2).sum((2,3)))
    off=~np.eye(9,dtype=bool);raw/=np.median(raw[off]); h=[hist(i) for i in im]; sc=np.zeros((9,9))
    for i,j in itertools.combinations(range(9),2):
        a=h[i][:,None];b=h[j][None];cost=.5*((a-b)**2/(a+b+1e-15)).sum(2);u,v=linear_sum_assignment(cost);sc[i,j]=sc[j,i]=cost[u,v].mean()
    sc/=np.median(sc[off]); grid=np.linspace(np.log(.03),np.log(15),160); phys=[]
    for ang in np.exp(grid):
        fy,fx=np.meshgrid(np.fft.fftfreq(N,d=ang/N),np.fft.fftfreq(N,d=ang/N),indexing='ij');f=np.hypot(fx,fy)
        radial=373.08*(1/np.cosh(np.minimum((f/4.1726)**.7786,700))-.8493/np.cosh(np.minimum(f/1.3625,700)))
        ob=1-(1-np.exp(-np.maximum(0,f-3.48)/13.57))*np.sin(2*np.arctan2(fy,fx))**2
        phys.append(np.sum(diff*(radial*ob/217.3*(60*ang/N))**2,axis=(2,3)))
    phys=np.array(phys);phys/=np.median(np.array([np.interp(0,grid,phys[:,i,j]) for i,j in itertools.combinations(range(9),2)]))
    assert all(np.allclose(a,a.T) and np.allclose(a.diagonal(),0) and np.all(a[off]>0) for a in [raw,sc,*phys])
    return raw,sc,grid,phys

def prepare(r,g):
    raw,sc,grid,phys=g;t=r[:,4].astype(int);y=r[:,5].astype(int);m=r[:,3].astype(int);s=r[:,6];w=np.log(r[:,7]);n=len(t);k=np.arange(9)
    assert np.all((t==y)==r[:,8]) and np.all(r[:,8]==r[:,9]);assert w.min()>=grid[0] and w.max()<=grid[-1]
    c=t[:,None]==k;cov=np.column_stack([np.ones(n),s,np.eye(4)[m,1:]])
    X=np.concatenate([np.broadcast_to(np.eye(9)[None,:,1:],(n,9,8)),c[:,:,None]*cov[:,None,:]],2)
    ix=np.searchsorted(grid,w)-1;ix=np.clip(ix,0,len(grid)-2);f=(w-grid[ix])/(grid[ix+1]-grid[ix]);d=(1-f[:,None])*phys[ix,t]+f[:,None]*phys[ix+1,t]
    return dict(r=r,t=t,y=y,c=c,X=X,s=s,n=n,raw=raw[t],phys=d,sc=sc[t],fd=raw[PAIRS[t]].mean(2),raw_all=raw,cov=cov)

def model(b,d,kind,grad=False):
    X,t,y,n,s=d['X'],d['t'],d['y'],d['n'],d['s'];ii=np.arange(n); base=X@b[:13]
    dist={'baseline':[], 'native':[d['raw']], 'physical':[d['phys']], 'structural':[d['sc']], 'combined':[d['raw'],d['sc']]}
    if kind in dist:
        ds=dist[kind];z=base.copy()
        for i,a in enumerate(ds):z-=b[13+i]*a
        lp=z-logsumexp(z,axis=1,keepdims=True);p=np.exp(lp)
        if not grad:return lp
        e=p.copy();e[ii,y]-=1
        return -lp[ii,y].sum(),np.r_[np.einsum('nk,nkp->p',e,X),[-np.sum(e*a) for a in ds]]
    beta,a,slope=b[13:]; u=expit(a-slope*s);mix=(2/3)*u;dm=(2/3)*u*(1-u)
    if kind=='pool':
        dt=d['raw'][:,None,:];delta=d['fd']-dt;D=dt+mix[:,None,None]*delta
        z=base[:,None,:]-beta*D;lp=z-logsumexp(z,axis=2,keepdims=True);ly=lp[ii,:,y];logresp=logsumexp(ly,axis=1)-np.log(28)
        if not grad:return logsumexp(lp,axis=1)-np.log(28)
        resp=np.exp(ly-logsumexp(ly,axis=1,keepdims=True));e=np.exp(lp);e[ii,:,y]-=1;e*=resp[:,:,None]
        gm=-beta*np.sum(e*delta,axis=(1,2))*dm
        return -logresp.sum(),np.r_[np.einsum('nk,nkp->p',e.sum(1),X),-np.sum(e*D),gm.sum(),-gm@s]
    z=base-beta*d['raw'];lp=z-logsumexp(z,axis=1,keepdims=True);p=np.exp(lp)
    if kind=='lapse':q=np.full_like(p,1/9)
    else:
        bias=np.r_[0,b[:8]];adv=d['cov']@b[8:13]
        logits=bias[None,None,:]+adv[:,None,None]*np.eye(9)[None]-beta*d['raw_all'][None]
        flp=logits-logsumexp(logits,axis=2,keepdims=True);fp=np.exp(flp);q=(fp.sum(1)-fp[ii,t])/8
    out=(1-mix[:,None])*p+mix[:,None]*q; logp=np.log(out)
    if not grad:return logp
    v=out[ii,y]; rp=(1-mix)*p[ii,y]/v;err=p.copy();err[ii,y]-=1;err*=rp[:,None]
    g=np.r_[np.einsum('nk,nkp->p',err,X),-np.sum(err*d['raw'])]
    if kind=='swap':
        mass=mix[:,None]*fp[ii,:,y]/(8*v[:,None]);mass[ii,t]=0
        ferror=fp.copy();ferror[ii,:,y]-=1;ferror*=mass[:,:,None]
        g[:8]+=ferror.sum((0,1))[1:];g[8:13]+=d['cov'].T@np.einsum('nii->n',ferror);g[13]-=np.sum(ferror*d['raw_all'])
    gm=-(q[ii,y]-p[ii,y])/v*dm
    return -logp[ii,y].sum(),np.r_[g,gm.sum(),-gm@s]

def fit(d,kind,ridge):
    n=13+(0 if kind=='baseline' else 2 if kind=='combined' else 3 if kind in ('pool','lapse','swap') else 1)
    b=np.zeros(n); b[8]=1
    if n>13:b[13]=1
    if n==16:b[14]=-1;b[15]=1
    bounds=[(None,None)]*13+([(0,None)]*(n-13) if n!=16 else [(0,None),(-10,10),(0,10)])
    def fun(w):
        v,g=model(w,d,kind,True);p=w.copy();p[8]=0
        return v+ridge/2*(p@p),g+ridge*p
    rng=np.random.default_rng(127);v=rng.normal(size=n);v/=np.linalg.norm(v);h=1e-5;f,g=fun(b);fd=(fun(b+h*v)[0]-fun(b-h*v)[0])/(2*h)
    assert abs(fd-g@v)<1e-5,(kind,fd,g@v)
    r=minimize(fun,b,jac=True,bounds=bounds,method='L-BFGS-B',options={'maxiter':180,'ftol':1e-10,'gtol':1e-6})
    if not r.success:raise RuntimeError((kind,r.message))
    return r.x

def score(lp,d):
    p=np.exp(lp);n=d['n'];ii=np.arange(n);t,y=d['t'],d['y'];correct=t==y;pc=p[ii,t]; loss=-lp[ii,y];ce=-np.log(np.where(correct,pc,1-pc));w=~correct
    assert np.max(abs(p.sum(1)-1))<1e-10
    return dict(n=n,nll=float(loss.mean()),correct_nll=float(ce.mean()),wrong_nll=float((loss[w]-ce[w]).mean()),actual=float(correct.mean()),pred=float(pc.mean()),brier=float(((pc-correct)**2).mean()))

def empirical(dev,test):
    t,y=dev['t'],dev['y'];X=np.column_stack([dev['cov'],np.eye(9)[t,1:]]);Y=t==y
    def fun(b):
        z=X@b;p=expit(z);v=b.copy();v[0]=0
        return np.sum(np.logaddexp(0,z)-Y*z)+2*(v@v),X.T@(p-Y)+4*v
    res=minimize(fun,np.zeros(X.shape[1]),jac=True,method='L-BFGS-B');assert res.success
    counts=np.ones((9,9));np.fill_diagonal(counts,0);np.add.at(counts,(t[~Y],y[~Y]),1);counts/=counts.sum(1,keepdims=True)
    q=test['t'];p=expit(np.column_stack([test['cov'],np.eye(9)[q,1:]])@res.x);P=(1-p[:,None])*counts[q];P[np.arange(len(q)),q]=p
    return np.log(P)

def main():
    stage,data,assets,out,*opt=sys.argv[1:];out=Path(out);out.mkdir(exist_ok=True,parents=True)
    if stage=='prepare':
        rows,im=source(data,assets);raw,sc,grid,phys=geometry(im);np.savez_compressed(out/'prepared.npz',rows=rows,raw=raw,sc=sc,grid=grid,phys=phys);print('prepared',rows.shape,'width range',rows[:,7].min(),rows[:,7].max());return
    z=np.load(out/'prepared.npz');rows=z['rows'];g=tuple(z[k] for k in ['raw','sc','grid','phys'])
    dev=rows[rows[:,0]<19];cal=rows[(rows[:,0]>=19)&(rows[:,0]<29)];assert len(dev)==2660 and len(cal)==1400
    if stage=='fit':
        fold=int(opt[0]);kind=opt[1];a=prepare(dev if fold==-1 else dev[dev[:,4]%3!=fold],g);b=prepare(cal if fold==-1 else cal[cal[:,4]%3!=fold],g)
        runs=[]
        for ridge in [2,12]:
            w=fit(a,kind,ridge);sc=score(model(w,b,kind),b);runs.append((sc['nll'],ridge,w.tolist(),sc))
        q=min(runs,key=lambda x:x[0]);r={'ridge':q[1],'weights':q[2],'cal':q[3],'grid':[[r[1],r[0]] for r in runs]}
        (out/f'fit_{fold}_{kind}.json').write_text(json.dumps(r,indent=2)+'\n');print(fold,kind,q[0],flush=True)
    elif stage=='freeze':
        record={}
        for fold in [-1,0,1,2]:
            models={k:json.loads((out/f'fit_{fold}_{k}.json').read_text()) for k in KINDS}
            record[str(fold)]={'models':models,'selected_geometry':min(KINDS[1:5],key=lambda k:models[k]['cal']['nll']),'selected_all':min(KINDS,key=lambda k:models[k]['cal']['nll'])}
        (out/'calibration.json').write_text(json.dumps(record,indent=2)+'\n')
        print(json.dumps({f:{'geometry':d['selected_geometry'],'all':d['selected_all'],'nll':{k:v['cal']['nll'] for k,v in d['models'].items()}} for f,d in record.items()},indent=2))
    else:
        assert stage=='eval';record=json.loads((out/'calibration.json').read_text());results={};evalrows=rows[rows[:,0]>=29]
        for ecc in [5,10]:
            rr=evalrows[evalrows[:,2]==ecc];assert len(rr)==1400
            for mode in ['same','held_target']:
                d=prepare(rr,g);pred={k:np.empty((len(rr),9)) for k in (*KINDS,'selected_geometry','selected_all')}
                for fold in ([-1] if mode=='same' else [0,1,2]):
                    idx=np.ones(len(rr),bool) if fold==-1 else rr[:,4]%3==fold;x=prepare(rr[idx],g);f=record[str(fold)]
                    for k in pred:
                        kind=f[k] if k.startswith('selected_') else k;pred[k][idx]=model(np.array(f['models'][kind]['weights']),x,kind)
                if mode=='same':pred['empirical']=empirical(prepare(dev,g),d)
                scores={};ii=np.arange(len(rr));y=d['y'];base=-pred['baseline'][ii,y]
                for k,lp in pred.items():
                    q=score(lp,d);delta=base+lp[ii,y];q['reader_gains']=[float(delta[rr[:,0]==r].mean()) for r in np.unique(rr[:,0])];q['target_gains']=[float(delta[d['t']==t].mean()) for t in range(9)];scores[k]=q
                results[f'{mode}_{ecc}']=scores
        (out/'evaluation.json').write_text(json.dumps(results,indent=2)+'\n')
        for k,v in results.items():print(k,[(m,round(q['nll'],6),round(q['correct_nll'],6),round(q['wrong_nll'],6)) for m,q in v.items()])

if __name__=='__main__':main()
