"""Frozen VCS developmental comparison; see VCS_METRIC_PROTOCOL.md."""
import hashlib
import io
import json
import sys
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter
from scipy.optimize import minimize
from scipy.special import expit, softmax
from scipy.spatial.distance import cdist
from geometry_observer import optical_distances
from vcs_source import MANIFEST, FILES, SORT, DISCRIM, MEMORY, acquire, projection, angle, number

EPS=1e-12
MODELS=("learned","shuffled","equal","optical","angular","constant")
A=np.arange(1,361)
C=np.minimum(abs(A[:,None]-A),360-abs(A[:,None]-A))/90
B=((A+4)//10-1)%36
BIN=np.eye(36)[B]

def require(ok,msg):
    if not ok:raise ValueError(msg)

def idx(s):
    a=angle(s);require(a is not None,"unknown stimulus")
    return a-1

def missing(s):
    return s.strip().lower() in ("","na","nan","null")

def group(rows):
    g={v:i for i,v in enumerate(sorted({r[0] for r in rows}))}
    return np.asarray([[g[r[0]],*r[1:]] for r in rows],int)

def sorting(raw):
    g=defaultdict(dict)
    for r,s,c in projection(raw,("subjCode","Item","cluster_IDs")):
        a=idx(s);require(a not in g[r] and not missing(c),"sorting row")
        g[r][a]=c
    require(len(g)==27,"sorting groups")
    rows=[]
    for r,d in g.items():
        require(sorted(d)==list(range(9,360,10)),"sorting items")
        rows.extend((r,a,b,int(d[a]==d[b])) for a in sorted(d) for b in sorted(d) if a<b)
    return group(rows),0

def discrimination(raw):
    rows=[];omit=0
    for r,t,l,rr,k,y in projection(raw,("subjCode","top_stim","left_stim","right_stim","correct_resp","response")):
        t,l,rr=map(idx,(t,l,rr))
        require(l!=rr and t in (l,rr),"discrimination design")
        side=int(t==rr);require(k==("right" if side else "left"),"correct side")
        if missing(y):omit+=1;continue
        require(y in ("left","right"),"unresolved discrimination response code")
        rows.append((r,t,l if side else rr,int(y!=k),side))
    require(len(rows)+omit==36085,"discrimination count")
    return group(rows),omit

def memory(raw):
    rows=[];omit=0
    for r,k,phase,t,s,rot,y,u in projection(raw,("subject","trial_kind","phase","target_stimulus","slider_stimulus","rotation_adjustment","response","response_unadjusted")):
        require(phase=="response" and k in ("delayed","undelayed"),"memory condition")
        t,s=map(idx,(t,s));rot=number(rot)
        require(rot is not None and (rot+90)%360==(s+1)%360,"wheel start")
        if missing(y) and missing(u):omit+=1;continue
        y,u=map(number,(y,u))
        require(y is not None and u is not None and 0<=y<=360 and 0<=u<=359,"memory response domain")
        require(y%360==(u+rot)%360,"wheel response mapping")
        rows.append((r,t,(y-1)%360,s,int(k=="delayed")))
    require(len(rows)+omit==6000,"memory count")
    return group(rows),omit

def raster(a):
    b=acquire(a["transparent"])
    with Image.open(io.BytesIO(b)) as im:
        require(im.size==(360,360) and im.mode=="LA","PNG geometry")
        la=np.asarray(im,dtype=np.float64)/255
        m=(1-la[:,:,0])*la[:,:,1]
    m=np.asarray(Image.fromarray(m.astype(np.float32)).resize((90,90),Image.Resampling.LANCZOS)).clip(0,1)
    require(m.any(),"empty foreground")
    return a["angle"],m

def representation():
    with ThreadPoolExecutor(max_workers=12) as pool:
        items=sorted(pool.map(raster,MANIFEST["assets"]))
    require([a for a,_ in items]==list(A),"asset coverage")
    masks=[m for _,m in items]
    features=[]
    for m in masks:
        blur=gaussian_filter(m,2)
        gx,gy=np.gradient(blur)
        features.append([x.reshape(9,10,9,10).mean(axis=(1,3)).ravel() for x in (m,blur,gx,gy,np.hypot(gx,gy))])
    f=np.asarray(features,float)
    f-=f.mean(axis=0)
    f/=np.maximum(np.sqrt(np.mean(f*f,axis=(0,2),keepdims=True)),1e-8)
    f=f.reshape(360,-1)
    d=optical_distances({str(a):m for a,m in items},labels=[str(a) for a in A])
    return f,d

def normal(d):
    require(np.isfinite(d).all() and d.min()>=-1e-9,"invalid distance")
    d=np.maximum(d,0);np.fill_diagonal(d,0)
    q=d[np.triu_indices(len(d),1)];q=q[q>EPS]
    require(len(q)>0,"constant metric")
    return d/np.median(q)

def optimize(fun,start,bounds):
    opt=minimize(fun,start,jac=True,method="L-BFGS-B",bounds=bounds,options={"maxiter":500,"ftol":1e-10,"gtol":1e-6})
    require(opt.success and np.isfinite(opt.x).all(),"optimization failed: "+str(opt.message))
    return opt.x

def train_metric(f,s,shuffle=False,seed=186):
    _,a,b,y=s.T
    if shuffle:
        ids=np.unique(np.r_[a,b]);perm=np.arange(360)
        perm[ids]=np.random.default_rng(seed).permutation(ids)
        a,b=perm[a],perm[b]
    x=(f[a]-f[b])**2/f.shape[1]
    def fun(v):
        z=v[0]-x@v[1:];e=(expit(z)-y)/len(y);w=v[1:];c=w-w.mean()
        return (np.mean(np.logaddexp(0,z)-y*z)+.02*np.mean(c*c)+.002*np.mean(w*w),
                np.r_[e.sum(),-x.T@e+(.04*c+.004*w)/len(w)])
    v=optimize(fun,np.r_[0.,np.ones(f.shape[1])],[(-30,30)]+[(0,100)]*f.shape[1])
    return normal(cdist(f*np.sqrt(v[1:]),f*np.sqrt(v[1:]),"sqeuclidean"))

def split(s,r,k,exclude_rival):
    t=(s[:,1]//10)%4
    train=(s[:,0]%3!=r)&(t!=k)
    if exclude_rival:train&=(s[:,2]//10)%4!=k
    test=(s[:,0]%3==r)&(t==k)
    require(train.any() and test.any() and not np.any(train&test),"empty/overlapping fold")
    return train,test

def logistic(train,test,d,side=False):
    def matrix(s):
        x=np.c_[np.ones(len(s)),-d[s[:,1],s[:,2]]]
        if side:x=np.c_[x,s[:,4]-.5]
        return x
    x=matrix(train);y=train[:,3]
    def fun(v):
        z=x@v;e=(expit(z)-y)/len(y)
        return np.mean(np.logaddexp(0,z)-y*z)+1e-6*np.dot(v,v),x.T@e+2e-6*v
    v=optimize(fun,np.zeros(x.shape[1]),[(-30,30),(0,100)]+([(-30,30)] if side else []))
    return expit(matrix(test)@v).clip(EPS,1-EPS)

def mem_features(s,d):
    return np.stack((-d[s[:,1]],-C[s[:,3]],np.eye(360)[s[:,1]]),axis=2)

def memory_fit(train,test,d):
    result=np.empty((len(test),360))
    for k in (0,1):
        tr=train[train[:,4]==k];te=test[test[:,4]==k]
        require(len(tr)>0 and len(te)>0,"memory condition coverage")
        x=mem_features(tr,d);y=tr[:,2];n=len(y);i=np.arange(n)
        def fun(v):
            q=softmax(x@v[:3],axis=1);qy=q[i,y];p=(1-v[3])*qy+v[3]/360
            w=(1-v[3])*qy/p
            dx=x[i,y]-np.einsum("ij,ijk->ik",q,x)
            return -np.log(p).mean()+1e-6*np.dot(v[:3],v[:3]),np.r_[-(w[:,None]*dx).mean(axis=0)+2e-6*v[:3],-np.mean((1/360-qy)/p)]
        v=optimize(fun,[1.,0.,0.,.02],[(0,100),(-30,30),(-20,20),(.001,.5)])
        q=softmax(mem_features(te,d)@v[:3],axis=1)
        result[test[:,4]==k]=(1-v[3])*q+v[3]/360
    require(np.allclose(result.sum(axis=1),1),"memory normalization")
    return result

def tails(y,p,t,r):
    # y and p are per-row actual/expected wrong choices; all target/rival opportunities counted.
    keys=t*360+r
    pairs=[]
    for key in np.unique(keys):
        mask=keys==key
        if mask.sum()>=20:pairs.append((int(key),float(y[mask].mean()),float(p[mask].mean())))
    require(len(pairs)>0,"no directed tails")
    arr=np.array(pairs);n=max(1,int(np.ceil(len(arr)*.1)))
    actual=set(arr[np.argsort(-arr[:,1],kind="stable")[:n],0]);pred=set(arr[np.argsort(-arr[:,2],kind="stable")[:n],0])
    return {"eligible_pairs":len(pairs),"max_directed_error":float(abs(arr[:,1]-arr[:,2]).max()),"severe_recall":len(actual&pred)/n}

def binary_stats(s,p,tail=False):
    y=s[:,3];loss=-(y*np.log(p)+(1-y)*np.log1p(-p))
    out={"nll":float(loss.mean()),"brier":float(np.mean((y-p)**2)),"abs_bias":float(abs(y.mean()-p.mean())),"actual_positive":int(y.sum()),"predicted_positive_rate":float(p.mean())}
    if tail:out.update(tails(y,p,s[:,1],s[:,2]))
    return out,loss,None

def memory_stats(s,p):
    i=np.arange(len(s));y=s[:,2];t=s[:,1];wrong=y!=t;pe=1-p[i,t]
    loss=-np.log(p[i,y]);wl=np.full(len(y),np.nan);wl[wrong]=-np.log(p[i[wrong],y[wrong]]/pe[wrong])
    pb=p@BIN;yb=B[y];tb=B[t];pairs=[]
    for a in np.unique(tb):
        mask=tb==a
        if mask.sum()>=20:
            for b in range(36):
                if a!=b:pairs.append((a*36+b,float(np.mean(yb[mask]==b)),float(pb[mask,b].mean())))
    arr=np.array(pairs);n=max(1,int(np.ceil(len(arr)*.1)))
    real=set(arr[np.argsort(-arr[:,1],kind="stable")[:n],0]);pred=set(arr[np.argsort(-arr[:,2],kind="stable")[:n],0])
    out={"nll":float(loss.mean()),"wrong_nll":float(np.nanmean(wl)),"brier":float(np.mean(1+(p*p).sum(axis=1)-2*p[i,y])),"abs_bias":float(abs(wrong.mean()-pe.mean())),"actual_wrong":int(wrong.sum()),"predicted_wrong_rate":float(pe.mean()),"eligible_pairs":len(arr),"max_directed_error":float(abs(arr[:,1]-arr[:,2]).max()),"severe_recall":len(real&pred)/n}
    return out,loss,wl

def ci(g,a,b):
    delta=a-b
    mask=np.isfinite(delta);g=g[mask];delta=delta[mask]
    require(len(delta)>0,"no paired scores")
    ids=np.unique(g);s=np.array([delta[g==i].sum() for i in ids]);n=np.array([(g==i).sum() for i in ids])
    draws=np.random.default_rng(186).integers(len(ids),size=(500,len(ids)))
    v=s[draws].sum(axis=1)/n[draws].sum(axis=1)
    return [float(x) for x in np.quantile(v,[.025,.975])]

def compare(s,stats,losses,wrong,tail):
    out={}
    for name in MODELS[1:]:
        delta=ci(s[:,0],losses["learned"],losses[name]);rec={"nll_delta_ci95":delta}
        checks=[delta[1]<0]
        if wrong is not None:
            w=ci(s[:,0],wrong["learned"],wrong[name]);rec["wrong_nll_delta_ci95"]=w;checks.append(w[1]<0)
        if tail:
            for key,sgn in (("max_directed_error",1),("abs_bias",1),("severe_recall",-1)):
                v=sgn*(stats["learned"][key]-stats[name][key]);rec[key+"_adverse_delta"]=v;checks.append(v<=0)
        rec["passes_all"]=bool(all(checks));out[name]=rec
    return out

def main(path):
    raw={p:acquire(FILES[p]) for p in (SORT,DISCRIM,MEMORY)}
    s,so=sorting(raw[SORT]);d,do=discrimination(raw[DISCRIM]);m,mo=memory(raw[MEMORY])
    f,opt=representation()
    fixed={"equal":normal(cdist(f,f,"sqeuclidean")),"optical":opt,"angular":C,"constant":np.zeros((360,360))}
    datasets={"sorting":s,"discrimination":d,"memory":m}
    preds={k:{m:np.full((len(v),360) if k=="memory" else len(v),np.nan) for m in MODELS} for k,v in datasets.items()}
    counts={k:np.zeros(len(v),int) for k,v in datasets.items()}
    for r in range(3):
        for k in range(4):
            masks={name:split(v,r,k,name!="memory") for name,v in datasets.items()}
            st=s[masks["sorting"][0]]
            dist={**fixed,"learned":train_metric(f,st),"shuffled":train_metric(f,st,True,186+r*4+k)}
            for name,v in datasets.items():
                tr,te=masks[name];counts[name][te]+=1
                for model in MODELS:
                    preds[name][model][te]=memory_fit(v[tr],v[te],dist[model]) if name=="memory" else logistic(v[tr],v[te],dist[model],name=="discrimination")
            print("fold",r,k,flush=True)
    out={"status":"DEVELOPMENT_EXPOSED","independent_qualified":False,"protected_outcomes_read":False,"source_commit":MANIFEST["commit"],"source_sha256":{p:hashlib.sha256(v).hexdigest() for p,v in raw.items()},"folds":12,"tasks":{}}
    for name,v in datasets.items():
        require(np.all(counts[name]==1),"cross-fold coverage")
        st={};ls={};ws={}
        for model,p in preds[name].items():
            require(np.isfinite(p).all(),"unscored row")
            st[model],ls[model],ws[model]=memory_stats(v,p) if name=="memory" else binary_stats(v,p,name=="discrimination")
        comps=compare(v,st,ls,ws if name=="memory" else None,name!="sorting")
        out["tasks"][name]={"n":len(v),"reader_groups":len(np.unique(v[:,0])),"omissions":{"sorting":so,"discrimination":do,"memory":mo}[name],"models":st,"lead_vs_controls":comps,"lead_passes":all(c["passes_all"] for c in comps.values())}
    Path(path).write_text(json.dumps(out,indent=2,allow_nan=False)+"\n")

if __name__=="__main__":main(sys.argv[1])
