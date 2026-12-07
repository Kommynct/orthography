"""Independent learned-script phonetic likelihood, not full visual report."""
import argparse
import collections
import hashlib
import io
import itertools
import json
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd
from PIL import Image
from scipy.optimize import minimize, check_grad
from scipy.special import logsumexp

from contextual_benchmark import feat, pair_feats

ARCHIVE="1c2a6178c84fb574fd62ee67ec49a210b9266a8602125a63e4df68159b939d95"
SOURCE_TABLE="52716d938994f4eecceca4aa288cd52d66100731db15da037cdf79b7ca860940"
STIMULI="7ea92ba92ebeb3d0d91608ec62a9d42720a507749d41aa624f39db48277fb29b"
KINDS={"baseline":[],"native":[0],"shape_context":[4],"combined":[0,4]}


def sha(b):
    return hashlib.sha256(b).hexdigest()


def load(path):
    raw=Path(path).read_bytes()
    if sha(raw)!=ARCHIVE:
        raise ValueError("archive identity")
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        tab=z.read("Data and Analyses/OrthographyTraining_ReadAloud.csv")
        st=z.read("Stimuli and Procedure/Stimuli.zip")
    if sha(tab)!=SOURCE_TABLE or sha(st)!=STIMULI:
        raise ValueError("source identity")
    d=pd.read_csv(io.BytesIO(tab),encoding="latin1",low_memory=False)
    d=d[~d.Subject.astype(str).isin(["317","318"])].copy()
    if len(d)!=75648 or d.Subject.nunique()!=48:
        raise ValueError("included roster")
    roles={}
    for _,g in d.groupby("Experiment"):
        for i,p in enumerate(sorted(g.Subject.unique())):
            roles[p]=["dev","dev","dev","cal","eval"][i%5]
    d["role"]=d.Subject.map(roles)
    words=sorted(set(d.Aud))
    held=sorted(words,key=lambda w:sha(("phase124-rstle:"+w).encode()))[:12]
    trainwords=sorted(set(words)-set(held))
    if len(words)!=48 or any(len(set(w[i] for w in trainwords))!=8 for i in range(3)):
        raise ValueError("target coverage")
    return d[d.Experiment=="Exp2"],words,held,zipfile.ZipFile(io.BytesIO(st))


def runs(x):
    x=np.r_[False,x,False]
    return list(zip(np.where(~x[:-1]&x[1:])[0],np.where(x[:-1]&~x[1:])[0]))


def word_cells(T,p):
    a=1-np.asarray(Image.open(io.BytesIO(T.read(p))).convert("L"),dtype=float)/255
    a[a<.02]=0
    rr=runs((a>.5).any(0))
    if len(rr)!=4 or a.shape!=(112,320):
        raise ValueError("geometry")
    out=[]
    for j,(l,r) in enumerate(rr):
        left=max(0,l-2)
        right=min(a.shape[1],r+2)
        if j:left=max(left,(rr[j-1][1]+l)//2)
        if j<3:right=min(right,(r+rr[j+1][0])//2)
        cell=np.zeros((128,128))
        x0=(128-(r-l))//2-(l-left)
        cell[8:120,x0:x0+right-left]=a[:,left:right]
        out.append(cell)
    return out


def geometry(T,words):
    paths=[p for p in T.namelist() if "/OrthMedium/" in p and p.endswith(".jpg")]
    if len(paths)!=384:
        raise ValueError("word source count")
    cells=collections.defaultdict(list)
    for p in paths:
        lab,s=Path(p).stem.rsplit("_",1)
        labs=list(lab[:3])+[lab[3:]]
        for l,a in zip(labs,word_cells(T,p)):
            cells[s,l].append(a)
    if len(cells)!=40 or sum(map(len,cells.values()))!=1536:
        raise ValueError("source geometry coverage")
    proto={k:np.median(v,axis=0) for k,v in cells.items()}
    same=[]
    wrong=0
    for k,v in cells.items():
        p=proto[k]
        rivals=[b for a,b in proto.items() if a[0]==k[0] and a!=k]
        for im in v:
            e=np.sum((im-p)**2)/np.sum(im**2)
            same.append(e)
            wrong+=int(e>=min(np.sum((im-b)**2)/np.sum(im**2) for b in rivals))
    Cs=sorted(set(w[0] for w in words))
    Vs=sorted(set(w[1] for w in words))
    labels=sorted({k[1] for k in cells if len(k[1])==1})
    f={k:feat(v) for k,v in proto.items() if len(k[1])==1}
    F={s:{(a,b):pair_feats(f[s,a],f[s,b]) for a in labels for b in labels} for s in ["G","H"]}
    scale=np.median(np.stack([F["G"][a,b] for L in [Cs,Vs] for a,b in itertools.combinations(L,2)]),axis=0)
    return F,scale,[Cs,Vs,Cs],{"wrong_nearest":wrong,"within_identity_error_quantiles":np.quantile(same,[0,.5,.95,1]).tolist()}


def prepare(rows,kind,F,scale,roleset):
    sel=KINDS[kind]
    labels=roleset[0]+roleset[1]
    label_index={c:i for i,c in enumerate(labels)}
    valid=rows.apply(lambda r:r.Vis.startswith(r.Aud+"S") and r.Vis.endswith("_"+r.Language),axis=1)
    good=rows[valid]
    missing=int(good.ParticipantResponse.isna().sum())
    good=good[good.ParticipantResponse.notna()].copy()
    def classify(y):
        if y=="no response":return 2
        if len(y)==3 and all(y[i] in roleset[i] for i in range(3)):return 1
        return 3
    good["category"]=good.ParticipantResponse.map(classify)
    n=len(good)
    ng=4+len(sel)
    ns=19+len(sel)
    G=np.zeros((n,ng))
    G[:,0]=1
    G[:,1]=(good.Session.to_numpy()-1)/8
    G[:,2]=good.Systematic
    G[:,3]=(good.Block.to_numpy()-1)/3
    X=np.zeros((n,3,8,ns))
    y=np.zeros((n,3),dtype=int)
    cat=good.category.to_numpy(dtype=int)
    ex=good.Aud.eq(good.ParticipantResponse).to_numpy()
    for i,(s,w,r) in enumerate(good[["Language","Aud","ParticipantResponse"]].itertuples(index=False,name=None)):
        mins=[]
        for j,L in enumerate(roleset):
            ds=np.stack([F[s][w[j],c]/scale for c in L])
            for k,c in enumerate(L):
                X[i,j,k,label_index[c]]=1
                if c==w[j]:
                    X[i,j,k,16]=1
                    X[i,j,k,17]=G[i,1]
                    X[i,j,k,18]=float(j==1)
            if sel:
                X[i,j,:,19:]=-ds[:,sel]
                mins.append(ds[[c!=w[j] for c in L]][:,sel].min(0))
            if cat[i]==1:y[i,j]=L.index(r[j])
        if sel:G[i,4:]=np.mean(mins,axis=0)
    return {"G":G,"X":X,"y":y,"cat":cat,"exact":ex,"reader":good.Subject.to_numpy(),
            "n":n,"missing":missing,"mismatch_rows":int((~valid).sum()),
            "author_acc_mismatch":int(np.sum(ex.astype(int)!=good.Acc.to_numpy())),
            "ng":ng,"ns":ns,"kind":kind}


def obj(b,data,ridge,center,grad=True):
    G,X,y,cat,exact=[data[k] for k in ["G","X","y","cat","exact"]]
    n,ng=data["n"],data["ng"]
    H=b[:ng*3].reshape(ng,3)
    beta=b[ng*3:]
    h=G@H
    u=np.column_stack((h[:,0],np.zeros(n),h[:,1],h[:,2]))
    lg=u-logsumexp(u,axis=1,keepdims=True)
    pg=np.exp(lg)
    l=X@beta
    l-=logsumexp(l,axis=2,keepdims=True)
    ps=np.exp(l)
    ii=np.arange(n)[:,None]
    jj=np.arange(3)[None,:]
    cvc=l[ii,jj,y].sum(1)
    v=lg[np.arange(n),cat].copy()
    v[cat==1]+=cvc[cat==1]
    vv=v.copy()
    vv[exact]=np.logaddexp(v[exact],lg[exact,0])
    resp=np.eye(4)[cat]
    resp[exact,0]=np.exp(lg[exact,0]-vv[exact])
    resp[exact,1]=np.exp(v[exact]-vv[exact])
    delta=b-center
    loss=-vv.sum()+.5*ridge*np.dot(delta,delta)
    if not grad:return vv,pg,ps
    gg=G.T@(pg-resp)[:,[0,2,3]]
    sp=ps.copy()
    sp[ii,jj,y]-=1
    sp*=resp[:,1,None,None]
    gs=np.einsum("njk,njkp->p",sp,X)
    return loss,np.r_[gg.ravel(),gs]+ridge*delta


def fit(data,ridge,center=None,adapt=False):
    n=data["ng"]*3+data["ns"]
    if center is None:center=np.zeros(n)
    bounds=[(None,None)]*n
    for i in range(data["ng"]*3+19,n):bounds[i]=(0,None)
    if adapt:
        free=set(range(4*3,data["ng"]*3))|set(range(data["ng"]*3+19,n))
        bounds=[b if i in free else (center[i],center[i]) for i,b in enumerate(bounds)]
    r=minimize(lambda b:obj(b,data,ridge,center),center,jac=True,method="L-BFGS-B",
               bounds=bounds,options={"maxiter":250,"ftol":1e-11,"gtol":1e-6})
    if not np.isfinite(r.fun):raise ValueError("bad fit")
    return r.x,{"iterations":r.nit,"success":bool(r.success),"objective":float(r.fun)}


def score(b,data):
    v,g,p=obj(b,data,0,np.zeros_like(b),False)
    pc=(p*data["X"][:,:,:,16]).sum(2).prod(1)
    ep=g[:,0]+g[:,1]*pc
    result={"n":data["n"],"missing":data["missing"],"bad_mapping":data["mismatch_rows"],
            "acc_mismatch":data["author_acc_mismatch"],"nll":float(-v.mean()),"events":{}}
    for name,actual,pred in [("exact",data["exact"],ep),("no_response",data["cat"]==2,g[:,2]),("other",data["cat"]==3,g[:,3])]:
        result["events"][name]={"observed":float(actual.mean()),"predicted":float(pred.mean()),"brier":float(np.mean((actual-pred)**2))}
    return result


def calibrate(exp,held,F,scale,roleset):
    def group(role,script):
        return exp[(exp.role==role)&(exp.Language==script)&~exp.Aud.isin(held)]
    dev=group("dev","G")
    cal=group("cal","G")
    fixture=prepare(dev.iloc[:30],"shape_context",F,scale,roleset)
    b=np.random.default_rng(124).normal(0,.1,fixture["ng"]*3+fixture["ns"])
    err=check_grad(lambda x:obj(x,fixture,1,np.zeros_like(x))[0],lambda x:obj(x,fixture,1,np.zeros_like(x))[1],b)
    grid={}
    for kind in KINDS:
        a=prepare(dev,kind,F,scale,roleset)
        c=prepare(cal,kind,F,scale,roleset)
        vals=[]
        for lam in [1,12]:
            b,info=fit(a,lam)
            vals.append({"ridge":lam,"beta":b.tolist(),"fit":info,"dev":score(b,a),"cal":score(b,c)})
        grid[kind]=vals
    best={k:min(v,key=lambda x:(x["cal"]["nll"],-x["ridge"])) for k,v in grid.items()}
    selected=min((k for k in best if k!="baseline"),key=lambda k:best[k]["cal"]["nll"])
    center=np.array(best[selected]["beta"])
    ha=prepare(group("dev","H"),selected,F,scale,roleset)
    hc=prepare(group("cal","H"),selected,F,scale,roleset)
    ag=[]
    for lam in [2,12]:
        b,info=fit(ha,lam,center,True)
        ag.append({"ridge":lam,"beta":b.tolist(),"fit":info,"dev":score(b,ha),"cal":score(b,hc)})
    return {"selected":selected,"baseline":best["baseline"],"fixed":best[selected],
            "adapted":min(ag,key=lambda x:(x["cal"]["nll"],-x["ridge"])),
            "grid":grid,"adapt_grid":ag,"gradient_check":err,"held_words":held}


def evaluate(exp,held,F,scale,roleset,frozen):
    if frozen["held_words"]!=held or not np.allclose(frozen["scale"],scale,rtol=1e-10,atol=1e-10):
        raise ValueError("frozen source geometry")
    out={}
    for split,mask in [("readerOnly",~exp.Aud.isin(held)),("joint",exp.Aud.isin(held))]:
        rr=exp[(exp.role=="eval")&(exp.Language=="H")&mask]
        A=prepare(rr,"baseline",F,scale,roleset)
        B=prepare(rr,frozen["selected"],F,scale,roleset)
        methods={k:(np.array(frozen[k]["beta"]),A if k=="baseline" else B) for k in ["baseline","fixed","adapted"]}
        scores={k:score(b,data) for k,(b,data) in methods.items()}
        vv={k:obj(b,data,0,np.zeros_like(b),False)[0] for k,(b,data) in methods.items()}
        deltas={k:sorted(float(np.mean((v-vv["baseline"])[A["reader"]==p])) for p in sorted(set(A["reader"]))) for k,v in vv.items()}
        out[split]={"models":scores,"paired_reader_gain":deltas,"readers":len(set(A["reader"]))}
    return out


def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("archive")
    ap.add_argument("--frozen",type=Path)
    ap.add_argument("--output",type=Path,required=True)
    a=ap.parse_args()
    exp,words,held,T=load(a.archive)
    F,scale,roleset,audit=geometry(T,words)
    out=evaluate(exp,held,F,scale,roleset,json.loads(a.frozen.read_text())) if a.frozen else calibrate(exp,held,F,scale,roleset)
    out.update(scale=scale.tolist(),geometry_audit=audit,archive_sha256=ARCHIVE)
    a.output.write_text(json.dumps(out,indent=2,allow_nan=False)+"\n")


if __name__=="__main__":
    main()
