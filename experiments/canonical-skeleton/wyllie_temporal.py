"""Frozen Wyllie role-choice development. Never reads protected data."""
import hashlib,json,math,re,sys,tempfile
from collections import Counter,defaultdict
from pathlib import Path
import numpy as np
from scipy.optimize import minimize
from scipy.special import expit,logsumexp,softmax
from wyllie_design import download,projection,seq,design_admission,SHA

ROOT=Path(__file__).parent
SOURCE=ROOT/"results/recognition-source/recognition-source-wyllie-20261212-05/source.json"
SEED=186
NF=5
OUTCOME_ACCESS_STARTED=False

def integer(s):
    if not re.fullmatch(r"[+-]?\d+(?:\.0+)?",str(s)):raise ValueError("noninteger response")
    return int(float(s))
def response(r,e):
    c=integer(r["Response"]);a=r["Accuracy"]
    a={"TRUE":1,"FALSE":0,"true":1,"false":0}.get(a,a)
    a=integer(a)
    t=integer(r["Target"]);p=integer(r["Target Position"])-1;u=integer(seq(r)[p+1].removeprefix("LETTER_"))
    if not 0<=c<16 or a not in (0,1) or a!=int(c==t):raise ValueError("response/accuracy semantics")
    if c==t:return 0
    if c==u:return 1
    if e==3:raise ValueError("binary response outside pair")
    if f"LETTER_{c}" in seq(r):raise ValueError("nonstream foil response membership")
    if (t<8)==(u<8)==(c<8):raise ValueError("four-choice language allocation")
    return 2
def prepare(rows,e):
    rows=[r for r in rows if r.get("Block Title")=="EXPERIMENT"]
    adm=design_admission(rows)
    expected={1:(3860,40,80,0,120),2:(3600,20,60,0,120),3:(3200,20,160,160,95)}[e]
    if tuple(adm[k] for k in ("rows","groups","blocks","fixed_pair_blocks","distinct_unordered_pairs"))!=expected or adm["failures"]:
        raise ValueError("source admission changed")
    key=lambda r:(r["Subject"],r["Block"],r["Trial"])
    if len({key(r) for r in rows})!=len(rows):raise ValueError("duplicate trial keys")
    groups=defaultdict(set)
    for r in rows:groups[r["Native Language"]].add(r["Subject"])
    ids={k:i for i,k in enumerate(sorted({r["Subject"] for r in rows}))}
    fold={k:i%NF for lang in sorted(groups) for i,k in enumerate(sorted(groups[lang]))}
    if sum(map(len,groups.values()))!=len(ids):raise ValueError("reader language changes")
    d=[]
    for r in rows:
        t=int(r["Target"]);p=int(r["Target Position"])-1;s=seq(r);u=int(s[p+1].removeprefix("LETTER_"))
        h=int(r["Native Language"]=="H");ft=int((t<8)==bool(h));fu=int((u<8)==bool(h))
        dt=r.get("Distractor Type","-");cue=int(dt!="-");di=int(r["Distractor Letter"]) if cue else -1
        d.append((ids[r["Subject"]],fold[r["Subject"]],t,u,h,ft,fu,p+1,cue,int(cue and (di<8)==bool(h)),
                  int(di==t),int(di==u),int(s.count("LETTER_"+str(t))>1),int(s.count("LETTER_"+str(u))>1),
                  int((t<8)==(u<8)),di))
    d=np.asarray(d,dtype=int)
    return rows,d,adm
def features(d,e,model,rng_seed=SEED):
    n=len(d);base=[np.ones(n)]
    if e==1:base.extend([d[:,4],d[:,2]<8,d[:,3]<8])
    if e==3:base.append(d[:,14])
    fam=d[:,5:7].copy();pos=d[:,7].copy()
    rng=np.random.default_rng(rng_seed)
    if model in ("shuffled_familiarity","shuffled_position"):
        for h in np.unique(d[:,4]):
            for same in np.unique(d[d[:,4]==h,14]) if e==3 else [-1]:
                i=np.flatnonzero((d[:,4]==h)&((d[:,14]==same) if e==3 else True))
                j=rng.permutation(i)
                if model=="shuffled_familiarity":fam[i]=fam[j]
                else:pos[i]=pos[j]
    joint=model not in ("base","familiarity","position","distractor")
    if joint or model=="familiarity":base.extend([fam[:,0],fam[:,1]])
    if joint or model=="position":base.extend([pos==10,pos==12])
    if e==2 and (joint or model=="distractor"):base.extend(d[:,8:14].T)
    return np.column_stack(base).astype(float)
def shuffled_distance(mat):
    rng=np.random.default_rng(SEED)
    perm=np.r_[rng.permutation(8),8+rng.permutation(8)]
    if len(set(perm))!=16:raise ValueError("shuffle bijection")
    return mat[np.ix_(perm,perm)]
def design_x(d,e,model,mat,shuf):
    x=features(d,e,model)
    geom=model in ("joint_geometry","binding_geometry","shuffled_geometry","shuffled_binding_geometry")
    if not geom:return x,x
    dis=(shuf if model.startswith("shuffled") else mat)[d[:,2],d[:,3]]
    g=np.column_stack((x,dis))
    return (x,g) if "binding" in model else (g,g)
def direct_loss(b,x,y,k):
    z=np.column_stack((np.zeros(len(x)),x@b.reshape(x.shape[1],k-1)))
    lp=z-logsumexp(z,axis=1,keepdims=True)
    bb=b.reshape(x.shape[1],k-1)
    err=np.exp(lp)-y
    g=x.T@err[:,1:];g[1:]+=bb[1:]
    return -float(np.sum(y*lp))+.5*float(np.sum(bb[1:]**2)),g.ravel()
def mixture(b,x,z):
    a=b[:x.shape[1]];c=b[x.shape[1]:]
    q=expit(x@a);s=expit(z@c)
    guess=np.array([.25,.25,.5])
    latent=np.column_stack((1-s,s,np.zeros(len(s))))
    p=q[:,None]*latent+(1-q[:,None])*guess
    return p,q,s,latent,guess
def mix_loss(b,x,z,y):
    p,q,s,latent,guess=mixture(b,x,z)
    p=np.clip(p,1e-12,1)
    a=b[:x.shape[1]];c=b[x.shape[1]:]
    err=-y/p
    gq=np.sum(err*(latent-guess),axis=1)*q*(1-q)
    gs=(err[:,1]-err[:,0])*q*s*(1-s)
    ga=x.T@gq;gc=z.T@gs;ga[1:]+=a[1:];gc[1:]+=c[1:]
    return -float(np.sum(y*np.log(p)))+.5*float(np.sum(a[1:]**2)+np.sum(c[1:]**2)),np.r_[ga,gc]
def fitted(x,z,y,model,k):
    mix="binding" in model
    if mix:
        init=np.zeros(x.shape[1]+z.shape[1]);init[0]=1;init[x.shape[1]]=-1
        fun=lambda b:mix_loss(b,x,z,y)
    else:
        init=np.zeros(x.shape[1]*(k-1));fun=lambda b:direct_loss(b,x,y,k)
    r=minimize(fun,init,jac=True,method="L-BFGS-B",options={"maxiter":300,"ftol":1e-10,"gtol":1e-6})
    if not r.success or not np.isfinite(r.fun) or not np.isfinite(r.x).all():raise RuntimeError("frozen optimizer failed")
    return r.x
def prediction(b,x,z,model,k):
    if "binding" in model:return mixture(b,x,z)[0]
    return softmax(np.column_stack((np.zeros(len(x)),x@b.reshape(x.shape[1],k-1))),axis=1)
def folds(d):
    a=np.minimum(d[:,2]%4,d[:,3]%4);b=np.maximum(d[:,2]%4,d[:,3]%4)
    for f in range(NF):
        for i in range(4):
            for j in range(i,4):
                te=(d[:,1]==f)&(a==i)&(b==j)
                if not te.any():continue
                tr=(d[:,1]!=f)&~np.isin(d[:,2]%4,[i,j])&~np.isin(d[:,3]%4,[i,j])
                if not tr.any():raise ValueError("empty training fold")
                if set(d[tr,0])&set(d[te,0]) or set(d[tr,2:4].ravel())&set(d[te,2:4].ravel()):raise ValueError("fold leakage")
                yield tr,te
def conditional(p):
    return p[:,1:]/np.maximum(p[:,1:].sum(axis=1,keepdims=True),1e-12)
def measure(d,y,p,e):
    n=len(y);wrong=y!=0;k=p.shape[1]
    ll=-np.log(np.clip(p[np.arange(n),y],1e-12,1))
    brier=np.square(p-np.eye(k)[y]).sum(axis=1)
    wp=1-p[:,0];bins=[]
    for a in np.array_split(np.argsort(wp),10):
        if len(a):bins.append({"n":int(len(a)),"observed":float(wrong[a].mean()),"predicted":float(wp[a].mean())})
    cond=defaultdict(list);pairs=defaultdict(list)
    for i,r in enumerate(d):
        cond[(int(r[4]),int(r[2]<8),int(r[3]<8),int(r[7]),int(r[15]>=0),int(r[9]),int(r[14]))].append(i)
        pairs[(int(r[2]),int(r[3]))].append(i)
    cr=[]
    for key,a in sorted(cond.items()):
        if len(a)<20:continue
        obs=np.bincount(y[a],minlength=k)/len(a);pred=p[a].mean(axis=0)
        cr.append({"key":list(key),"n":len(a),"observed":obs.tolist(),"predicted":pred.tolist(),"max_error":float(np.max(abs(obs-pred)))})
    dr=[]
    for key,a in sorted(pairs.items()):
        if len(a)<10:continue
        obs=float(np.mean(y[a]==1));pred=float(p[a,1].mean())
        dr.append({"pair":list(key),"n":len(a),"observed":obs,"predicted":pred,"error":abs(obs-pred)})
    if not dr or not cr:raise ValueError("no supported risk groups")
    top=max(1,math.ceil(len(dr)*.1))
    observed=sorted(dr,key=lambda r:(-r["observed"],r["pair"]))[:top]
    predicted=sorted(dr,key=lambda r:(-r["predicted"],r["pair"]))[:top]
    recall=len({tuple(r["pair"]) for r in observed}&{tuple(r["pair"]) for r in predicted})/top
    wll=None;wb=None
    if k>2:
        cp=conditional(p[wrong]);wy=y[wrong]-1
        wll=-np.log(np.clip(cp[np.arange(len(wy)),wy],1e-12,1))
        wb=float(np.square(cp-np.eye(k-1)[wy]).sum(axis=1).mean())
    m={"full_nll":float(ll.mean()),"full_brier":float(brier.mean()),"wrong_nll":None if wll is None else float(wll.mean()),
       "wrong_brier":wb,"actual_wrong_rate":float(wrong.mean()),"predicted_wrong_rate":float(wp.mean()),
       "absolute_wrong_bias":float(abs(wp.mean()-wrong.mean())),"max_condition_error":max(r["max_error"] for r in cr),
       "max_pair_error":max(r["error"] for r in dr),"severe_recall":recall,"supported_pairs":len(dr),
       "condition_roles":cr,"pair_risks":dr,"calibration":bins}
    return m,ll,wll
def intervals(d,y,a,b):
    groups=np.unique(d[:,0]);gp=np.minimum(d[:,2]%4,d[:,3]%4)*4+np.maximum(d[:,2]%4,d[:,3]%4)
    pair=np.unique(gp);rng=np.random.default_rng(SEED);result=[]
    wrong=y!=0
    for _ in range(500):
        rw=np.bincount(rng.choice(groups,len(groups)),minlength=int(groups.max())+1)
        pw=np.bincount(rng.choice(pair,len(pair)),minlength=16)
        w=rw[d[:,0]]*pw[gp]
        if w.sum()==0:continue
        full=float(np.average(a[1]-b[1],weights=w))
        cw=None
        if a[2] is not None and w[wrong].sum():cw=float(np.average(a[2]-b[2],weights=w[wrong]))
        result.append((full,cw))
    full=np.quantile([r[0] for r in result],[.025,.975]).tolist()
    cw=[r[1] for r in result if r[1] is not None]
    return {"full_nll_delta_ci95":full,"wrong_nll_delta_ci95":np.quantile(cw,[.025,.975]).tolist() if cw else None,"replicates":len(result)}
def compare(d,y,a,b):
    ci=intervals(d,y,a,b);am,bm=a[0],b[0]
    checks={"full_nll":ci["full_nll_delta_ci95"][1]<0,
            "wrong_nll":ci["wrong_nll_delta_ci95"] is None or ci["wrong_nll_delta_ci95"][1]<0,
            "absolute_wrong_bias":am["absolute_wrong_bias"]<=bm["absolute_wrong_bias"],
            "max_condition_error":am["max_condition_error"]<=bm["max_condition_error"],
            "max_pair_error":am["max_pair_error"]<=bm["max_pair_error"],
            "severe_recall":am["severe_recall"]>=bm["severe_recall"]}
    return {**ci,"checks":checks,"admitted":all(checks.values())}
def evaluate(d,y,e,mat):
    k=2 if e==3 else 3
    models=["base","familiarity","position"]+(["distractor"] if e==2 else [])+["joint","shuffled_familiarity","shuffled_position","joint_geometry","shuffled_geometry"]
    if e!=3:models+=["binding","binding_geometry","shuffled_binding_geometry"]
    lead="joint_geometry" if e==3 else "binding_geometry"
    comps=["joint","shuffled_geometry"] if e==3 else ["joint","binding","shuffled_binding_geometry"]
    fs=list(folds(d));seen=np.zeros(len(y),int);sizes=[]
    for tr,te in fs:seen[te]+=1;sizes.append((int(tr.sum()),int(te.sum())))
    if not np.all(seen==1):raise ValueError("nonpartitioned test coverage")
    shuf=shuffled_distance(mat);one=np.eye(k)[y];out={}
    for model in models:
        x,z=design_x(d,e,model,mat,shuf);p=np.full((len(y),k),np.nan)
        for tr,te in fs:
            b=fitted(x[tr],z[tr],one[tr],model,k)
            p[te]=prediction(b,x[te],z[te],model,k)
        if not np.isfinite(p).all() or np.any(p<=0) or not np.allclose(p.sum(axis=1),1):raise ValueError("bad predicted probability")
        out[model]=measure(d,y,p,e)
        print("experiment",e,"model",model,"full NLL",out[model][0]["full_nll"],flush=True)
    comparisons={m:compare(d,y,out[lead],out[m]) for m in comps}
    secondary={a+"_vs_"+b:compare(d,y,out[a],out[b]) for a,b in
               [("familiarity","base"),("position","base"),("joint","shuffled_familiarity"),("joint","shuffled_position")]+([("distractor","base")] if e==2 else [])}
    return {"models":{k:v[0] for k,v in out.items()},"folds":len(fs),"train_range":[min(s[0] for s in sizes),max(s[0] for s in sizes)],
            "test_range":[min(s[1] for s in sizes),max(s[1] for s in sizes)],"counts":np.bincount(y,minlength=k).tolist(),
            "lead":lead,"comparisons":comparisons,"secondary":secondary,"admitted":all(v["admitted"] for v in comparisons.values()),
            "repeat_target":int(d[:,12].sum()),"repeat_post":int(d[:,13].sum()),"cue_matches_target":int(d[:,10].sum()),"cue_matches_post":int(d[:,11].sum())}
def main(output):
    global OUTCOME_ACCESS_STARTED
    source=json.loads(SOURCE.read_text());mat=np.asarray(source["distance_proxy"],float)
    if mat.shape!=(16,16) or not np.isfinite(mat).all() or not np.allclose(mat,mat.T) or np.any(mat<0):raise ValueError("geometry proxy")
    if any(x["edge_luminance"]<.99 for x in source["images"]):raise ValueError("reference registration")
    with tempfile.TemporaryDirectory() as t:
        p=Path(t)/"source.xlsx";download(p)
        design,_=projection(p)
        cert={e:prepare(design[f"Experiment {e}"],e) for e in (1,2,3)}
        # All schedule/geometry certification is complete before Response cells.
        OUTCOME_ACCESS_STARTED=True
        outcomes,_=projection(p,outcomes=True)
        result={}
        for e in (1,2,3):
            rows,d,adm=cert[e]
            actual=[r for r in outcomes[f"Experiment {e}"] if r.get("Block Title")=="EXPERIMENT"]
            if len(rows)!=len(actual) or any({k:v for k,v in b.items() if k not in ("Response","Accuracy")}!=a for a,b in zip(rows,actual)):raise ValueError("outcome design join")
            y=np.asarray([response(r,e) for r in actual],int)
            result[str(e)]={"admission":adm,**evaluate(d,y,e,mat)}
    obj={"status":"DEVELOPMENT_EXPOSED","source_sha256":SHA,"protected_outcomes_read":False,"independent_qualified":False,
         "outcome_values_read":True,"reader_identifiers_exported":False,"raw_outcomes_exported":False,"experiments":result}
    Path(output).write_text(json.dumps(obj,indent=2,allow_nan=False)+"\n")
if __name__=="__main__":main(sys.argv[1])
