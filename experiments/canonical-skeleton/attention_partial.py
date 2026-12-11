"""Conditional nonempty-set prediction of retained AttentionMNIST letter sequences."""
import ast, hashlib, io, json, re, tempfile, zipfile
from pathlib import Path, PurePosixPath
import numpy as np
from PIL import Image
from scipy.optimize import minimize
from scipy.special import expit
from ambiguity_lineage import ATT,ATT_COMMIT,ATT_REPO,verified,metadata_kind,group_for
from attention_schedule import coordinate
from rtnet_resolution_run import json_scalar

K=26
H,W=25,27
HERE=Path(__file__).resolve().parent
AUDIT=HERE/"results/soft-digits-transfer/soft-transfer-20261211-01/attention-schedule.json"
GROUPS=("EMNIST_UPPERCASE","EMNIST_LOWERCASE")
MODELS=("history","centroid","exemplar","exemplar_feedback")
LEAD="exemplar_feedback"

def parse_set(raw,letters):
    if not isinstance(raw,str) or not raw.strip() or len(raw)>512:
        raise ValueError("candidate set type")
    s=raw.strip()
    # Exact one-character alphabet tokens; delimiters have no identity meaning.
    # Accept literal list/tuple/set of strings, or concatenated/delimited symbols.
    vals=None
    if s[0] in "[{(":
        try:
            v=ast.literal_eval(s)
            if isinstance(v,(list,tuple,set)):
                vals=list(v)
        except (ValueError,SyntaxError): pass
        if vals is None:
            if s[-1]!={"[":"]","{":"}","(":")"}[s[0]]: raise ValueError("unmatched set delimiter")
            s=s[1:-1]
    if vals is None:
        if not re.fullmatch(r"["+letters+r"\s,;|'\"]+",s):
            raise ValueError("unverified candidate-set grammar")
        vals=[v for v in s if v in letters]
    if (not vals or any(not isinstance(v,str) or len(v)!=1 or v not in letters for v in vals)
            or len(set(vals))!=len(vals)):
        raise ValueError("invalid candidate members")
    out=np.zeros(K,dtype=bool)
    out[[letters.index(v) for v in vals]]=True
    return out

def glimpse(x,y):
    # Audit proves row-first (x=1..25, y=1..27), native one-based indices.
    # The paper's 50x50 display patch corresponds to a 5x5 native neighborhood.
    r,c=coordinate(x),coordinate(y)
    if not (r.is_integer() and c.is_integer() and 1<=r<=H and 1<=c<=W):
        raise ValueError("invalid one-based coordinate")
    r,c=int(r)-1,int(c)-1
    a=np.zeros((H,W),bool)
    a[max(0,r-2):min(H,r+3),max(0,c-2):min(W,c+3)]=True
    return a.reshape(-1)

def load_images(path):
    lookup={g:{} for g in GROUPS}
    with zipfile.ZipFile(path) as z:
        members=[m for m in z.infolist() if not m.is_dir()]
        if len(members)>5000 or sum(m.file_size for m in members)>100000000: raise ValueError("ZIP bounds")
        for m in members:
            rel=PurePosixPath(m.filename)
            if rel.is_absolute() or ".." in rel.parts or "\\" in m.filename: raise ValueError("unsafe archive")
            raw=z.read(m)
            if metadata_kind(rel,raw): continue
            g=group_for(rel)
            if g not in GROUPS: continue
            if rel.suffix.lower() not in (".jpeg",".jpg",".png"): raise ValueError("unexpected stimulus member")
            with Image.open(io.BytesIO(raw)) as img:
                if (img.width,img.height,img.mode,img.format)!=(W,H,"L","JPEG"):
                    raise ValueError("locked stimulus geometry")
                a=np.asarray(img,dtype=np.float32).reshape(-1)/255
            if rel.stem in lookup[g]: raise ValueError("duplicate stimulus")
            lookup[g][rel.stem]=a
    if any(len(v)!=390 for v in lookup.values()): raise ValueError("stimulus count")
    return lookup

def load_dataset(path,images,letters,expected):
    rows=json.loads(path.read_text(encoding="utf-8-sig"))
    if len(rows)!=expected: raise ValueError("locked sequence count")
    # First verify design-only joins, labels, complete episode schedules, coordinates.
    keys=sorted(images)
    keyix={k:i for i,k in enumerate(keys)}
    lab=np.full(len(keys),-1,dtype=int)
    for row in rows:
        k=keyix[row["Stimuli"]]; t=letters.index(row["Label"])
        if lab[k]>=0 and lab[k]!=t: raise ValueError("inconsistent target")
        lab[k]=t
        if set(row["Data"])!={f"Glimpse_{i}" for i in range(1,13)}: raise ValueError("incomplete sequence")
        for e in row["Data"].values(): glimpse(e["x-coordinate"],e["y-coordinate"])
    if np.any(lab<0) or not np.all(np.bincount(lab,minlength=K)==15):
        raise ValueError("target inventory")
    n=12*len(rows)
    stim=np.empty(n,dtype=int); episode=np.tile(np.arange(12),len(rows))
    m=np.empty((n,H*W),dtype=bool); new=np.empty_like(m)
    cur=np.empty((n,K),bool); prev=np.empty_like(cur)
    for seq,row in enumerate(rows):
        k=keyix[row["Stimuli"]]
        revealed=np.zeros(H*W,bool); last=np.zeros(K,bool)
        for i in range(12):
            j=12*seq+i; e=row["Data"][f"Glimpse_{i+1}"]
            patch=glimpse(e["x-coordinate"],e["y-coordinate"])
            stim[j]=k; new[j]=patch&~revealed; revealed|=patch; m[j]=revealed
            prev[j]=last
            cur[j]=parse_set(e["Class"],letters)
            last=cur[j].copy()
        # Publication retained only sequences whose final set includes target.
        if not cur[12*seq+11,lab[k]]: raise ValueError("published retention rule not reproduced")
    return {"keys":keys,"images":np.stack([images[k] for k in keys]),"labels":lab,
            "stim":stim,"episode":episode,"mask":m,"new":new,"prev":prev,"cur":cur}

def folds(data):
    # Exactly three held stimuli per identity; no response-dependent partitioning.
    out=np.empty(len(data["keys"]),int)
    for k in range(K):
        ids=np.flatnonzero(data["labels"]==k)
        order=sorted(ids,key=lambda j:hashlib.sha256(("Attention-v1|"+data["keys"][j]).encode()).digest())
        for i,j in enumerate(order): out[j]=i%5
    return out

def history(data):
    m,new,prev,ep=(data[k] for k in ("mask","new","prev","episode"))
    n=len(ep)
    def broad(v): return np.broadcast_to(v[:,None],(n,K))
    return np.stack([prev,broad(prev.sum(axis=1)/K),broad(ep/11),
                     broad(m.mean(axis=1)),broad(new.mean(axis=1)),prev*(ep[:,None]/11)],axis=2).astype(np.float32)

def masked_geometry(data,train,chunk=384):
    # Templates built ONLY from outer fit stimuli. Each fit stimulus is removed
    # from its own class support; held stimuli cannot enter sensory templates.
    imgs=data["images"]; labs=data["labels"]; si=data["stim"]; y=labs[si]
    n=len(si); support=np.flatnonzero(train); a=imgs[support]; lab=labs[support]
    centers=np.stack([a[lab==k].mean(axis=0) for k in range(K)])
    counts=np.bincount(lab,minlength=K)
    if np.any(counts<2): raise ValueError("insufficient exemplar support")
    c2=centers*centers; a2=a*a
    centroid=np.empty((n,K,2),np.float32); exemplar=np.empty_like(centroid)
    classes=[np.flatnonzero(lab==k) for k in range(K)]
    # Full-source means reconstruct the task's displayed feedback only, never
    # used as sensory templates. Exact display intensity/interpolation unknown.
    display=np.stack([imgs[labs==k].mean(axis=0) for k in range(K)])
    feedback=np.empty((n,K,2),np.float32)
    for start in range(0,n,chunk):
        stop=min(start+chunk,n); sl=slice(start,stop)
        q=imgs[si[sl]]; yy=y[sl]; ss=si[sl]
        prev=data["prev"][sl].astype(np.float32)
        sz=prev.sum(axis=1,keepdims=True)
        bg=(prev@display)/np.maximum(sz,1)
        bg[sz[:,0]==0]=display.mean(axis=0)
        for channel,name in enumerate(("mask","new")):
            mask=data[name][sl].astype(np.float32)
            den=np.maximum(mask.sum(axis=1,keepdims=True),1)
            obs=q*mask
            q2=(obs*q).sum(axis=1,keepdims=True)
            d=np.maximum(q2+mask@c2.T-2*(obs@centers.T),0)/den
            own=np.flatnonzero(train[ss])
            if len(own):
                cl=yy[own]
                leave=(centers[cl]*counts[cl,None]-q[own])/(counts[cl,None]-1)
                d[own,cl]=(mask[own]*(q[own]-leave)**2).sum(axis=1)/den[own,0]
            centroid[sl,:,channel]=-d
            dist=np.maximum(q2+mask@a2.T-2*(obs@a.T),0)/den
            dist[ss[:,None]==support[None,:]]=np.inf
            for k,ix in enumerate(classes):
                exemplar[sl,k,channel]=-dist[:,ix].min(axis=1)
            if channel==0:
                # Similarity to the previous selection-dependent background,
                # conditional on actual history. This is a design-level proxy.
                un=1-mask; uden=np.maximum(un.sum(axis=1,keepdims=True),1)
                bg2=(bg*bg*un).sum(axis=1,keepdims=True)
                feedback[sl,:,0]=-np.maximum(bg2+un@c2.T-2*((bg*un)@centers.T),0)/uden
                if len(own):
                    feedback[start+own,cl,0]=-(un[own]*(bg[own]-leave)**2).sum(axis=1)/uden[own,0]
            else:
                # New revealed evidence relative to the previously visible
                # class-mean background; no hidden target pixels in features.
                delta=(q-bg)*mask
                # Positive alignment with each candidate's expected residual.
                dot=delta@centers.T-(delta*bg).sum(axis=1,keepdims=True)
                feedback[sl,:,1]=dot/den
                if len(own):
                    feedback[start+own,cl,1]=(delta[own]*(leave-bg[own])).sum(axis=1)/den[own,0]
    if not all(np.isfinite(x).all() for x in (centroid,exemplar,feedback)):
        raise ValueError("nonfinite masked evidence")
    return centroid,exemplar,feedback

def set_likelihood(z,observed,target,final):
    # Independent Bernoulli membership conditioned on a nonempty selection.
    # Final retained rows are also conditioned on the true identity included:
    # the target member then carries zero likelihood contribution.
    p=expit(z)
    lp=-np.logaddexp(0,-z)
    lq=-np.logaddexp(0,z)
    raw=-(observed*lp+(~observed)*lq)
    loss=raw.sum(axis=1)
    le=lq.sum(axis=1)
    nonempty=-np.expm1(le)
    if np.any(nonempty<=0): raise ValueError("degenerate nonempty probability")
    marg=p/nonempty[:,None]
    loss+=np.log(nonempty)
    grad=marg-observed
    rr=np.flatnonzero(final)
    if len(rr):
        if not np.all(observed[rr,target[rr]]): raise ValueError("unretained final row")
        loss[rr]=raw[rr].sum(axis=1)-raw[rr,target[rr]]
        grad[rr]=p[rr]-observed[rr]
        grad[rr,target[rr]]=0
        marg[rr]=p[rr]; marg[rr,target[rr]]=1.
    return loss,grad,marg

def fit(features,observed,target,final,train):
    f=np.ascontiguousarray(features[train],dtype=np.float64)
    mean=f.mean(axis=(0,1)); scale=np.maximum(f.std(axis=(0,1)),1e-5)
    f=(f-mean)/scale
    q=features.shape[2]; n=len(f); flat=f.reshape(n*K,q)
    o=observed[train]; t=target[train]; end=final[train]
    def objective(params):
        beta=params[:q]; bias=np.r_[0.,params[q+1:]]
        z=(flat@beta).reshape(n,K)+params[q]+bias
        loss,g,_=set_likelihood(z,o,t,end)
        penalty=.5*np.dot(params,params)
        grad=np.r_[flat.T@g.reshape(-1),g.sum(),g.sum(axis=0)[1:]]
        return (loss.sum()+penalty)/n,(grad+params)/n
    start=np.zeros(q+K)
    start[q]=-2
    opt=minimize(objective,start,jac=True,method="L-BFGS-B",bounds=[(-12,12)]*len(start),
                 options={"maxiter":180,"ftol":1e-9,"gtol":1e-5})
    if not opt.success or not np.isfinite(opt.fun): raise RuntimeError("set likelihood fit did not converge")
    return {"coefficients":opt.x.tolist(),"mean":mean.tolist(),"scale":scale.tolist(),
            "train_objective":float(opt.fun),"iterations":int(opt.nit),
            "gradient_max":float(np.max(np.abs(opt.jac))),"boundary":bool(np.any(np.abs(opt.x)>=11.999))}

def predict(features,observed,target,final,test,fit):
    f=(features[test]-np.asarray(fit["mean"]))/np.asarray(fit["scale"])
    q=f.shape[2]; p=np.asarray(fit["coefficients"])
    z=f@p[:q]+p[q]+np.r_[0.,p[q+1:]]
    loss,_,marg=set_likelihood(z,observed[test],target[test],final[test])
    return loss,marg

def metrics(data,loss,pred):
    y=data["labels"][data["stim"]]; o=data["cur"]; prev=data["prev"]; ep=data["episode"]
    rr=np.arange(len(y)); wrong=np.ones_like(o); wrong[rr,y]=False
    delta=pred-o
    clip=np.clip(pred,1e-12,1-1e-12)
    binary=-(o*np.log(clip)+(~o)*np.log1p(-clip))
    observed=np.stack([o[y==k].mean(axis=0) for k in range(K)])
    predicted=np.stack([pred[y==k].mean(axis=0) for k in range(K)])
    risk=np.abs(observed-predicted); non=np.ones((K,K),bool); np.fill_diagonal(non,False)
    early=ep<11
    return {"set_nll":float(loss.mean()),"early_set_nll":float(loss[early].mean()),
            "final_conditional_set_nll":float(loss[~early].mean()),
            "wrong_membership_brier":float((delta[wrong]**2).mean()),
            "wrong_membership_binary_nll":float(binary[wrong].mean()),
            "max_directed_wrong_membership_error":float(risk[non].max()),
            "directed_membership_observed":observed.tolist(),"directed_membership_predicted":predicted.tolist(),
            "observed_candidate_count":float(o.sum(axis=1).mean()),"predicted_candidate_count":float(pred.sum(axis=1).mean()),
            "observed_expansion":float((o&~prev).sum(axis=1).mean()),
            "predicted_expansion":float((pred*(~prev)).sum(axis=1).mean()),
            "observed_contraction":float((prev&~o).sum(axis=1).mean()),
            "predicted_contraction":float(((1-pred)*prev).sum(axis=1).mean()),
            "episode":[{"episode":k+1,"n":int((ep==k).sum()),"set_nll":float(loss[ep==k].mean()),
                        "observed_size":float(o[ep==k].sum(axis=1).mean()),
                        "predicted_size":float(pred[ep==k].sum(axis=1).mean())} for k in range(12)]}

def cluster_ci(a,b,stim,draws=1000):
    counts=np.bincount(stim); sums=np.bincount(stim,weights=a-b)
    rng=np.random.default_rng(186221)
    w=rng.multinomial(len(counts),np.full(len(counts),1/len(counts)),size=draws)
    return np.quantile((w@sums)/(w@counts),[.025,.975]).tolist()

def evaluate(data):
    f=folds(data); st=data["stim"]; y=data["labels"][st]; ep=data["episode"]; end=ep==11
    hist=history(data); observed=data["cur"]
    loss={n:np.full(len(st),np.nan) for n in MODELS}
    pred={n:np.full(observed.shape,np.nan,dtype=np.float64) for n in MODELS}
    fits={n:[] for n in MODELS}
    for k in range(5):
        train_stim=f!=k; train=train_stim[st]; test=~train
        c,e,b=masked_geometry(data,train_stim)
        models={"history":hist,"centroid":np.concatenate((hist,c),axis=2),
                "exemplar":np.concatenate((hist,e),axis=2),
                "exemplar_feedback":np.concatenate((hist,e,b),axis=2)}
        for name,x in models.items():
            fit_=fit(x,observed,y,end,train)
            a,p=predict(x,observed,y,end,test,fit_)
            loss[name][test]=a; pred[name][test]=p; fits[name].append(fit_)
            print("ATTENTION_FOLD",k,name,flush=True)
    if any(not np.isfinite(loss[n]).all() or not np.isfinite(pred[n]).all() for n in MODELS):
        raise ValueError("incomplete predictions")
    out={n:metrics(data,loss[n],pred[n]) for n in MODELS}
    for n in MODELS:
        out[n]["fold_fits"]=fits[n]
        if n!="history": out[n]["held_stimulus_nll_delta_ci_vs_history"]=cluster_ci(loss[n],loss["history"],st)
        if n!="exemplar": out[n]["held_stimulus_nll_delta_ci_vs_exemplar"]=cluster_ci(loss[n],loss["exemplar"],st)
    criteria={}
    for control in ("history","centroid","exemplar"):
        a,b=out[LEAD],out[control]
        criteria[control]={"nll":a["set_nll"]<b["set_nll"],"wrong_brier":a["wrong_membership_brier"]<=b["wrong_membership_brier"],
                           "directed_risk":a["max_directed_wrong_membership_error"]<=b["max_directed_wrong_membership_error"],
                           "held_stimulus_nll_ci":cluster_ci(loss[LEAD],loss[control],st)[1]<0}
    return {"stimuli":len(f),"sequences":len(st)//12,"episodes":len(st),"folds":5,
            "models":out,"lead":LEAD,"criteria":criteria,"development_success":all(all(v.values()) for v in criteria.values())}

def main(output):
    output=Path(output); audit=json.loads(AUDIT.read_text())
    if audit["status"]!="ATTENTION_SCHEDULE_ONLY" or audit["participant_outcome_values_interpreted"]:
        raise ValueError("wrong schedule audit")
    result={"status":"ATTENTION_LETTER_PARTIAL_EVIDENCE_DEVELOPMENT_ONLY","alphabet_synthesis_paused":True,
            "independent_qualified":False,"protected_outcomes_read":False,"digit_responses_interpreted":False,
            "reader_independence_verified":False,"exact_display_feedback_verified":False,
            "retained_success_conditioning":"Final target guaranteed selected; earlier likelihood conditional on retained sequence, not unconditional recognition.",
            "sources":{},"datasets":{}}
    with tempfile.TemporaryDirectory() as t:
        root=Path(t)
        name="Stimuli.zip"; size,sha=ATT[name]
        p=verified(root,name,f"https://raw.githubusercontent.com/{ATT_REPO}/{ATT_COMMIT}/{name}",size,sha,True)
        result["sources"][name]={"git_blob_sha1":sha,"sha256":hashlib.sha256(p.read_bytes()).hexdigest()}
        images=load_images(p)
        for group,file,letters,n in (("EMNIST_UPPERCASE","emnist_uppercase","ABCDEFGHIJKLMNOPQRSTUVWXYZ",4431),
                                      ("EMNIST_LOWERCASE","emnist_lowercase","abcdefghijklmnopqrstuvwxyz",4315)):
            name="Data/"+file+".json"; size,sha=ATT[name]
            a=audit["datasets"][group]
            if a["coordinates"]!=n*12 or a["candidate_bounds"]["25x27_offset1"]!=n*12 or a["unique_stimuli"]!=390:
                raise ValueError("source coordinate gate")
            p=verified(root,name,f"https://raw.githubusercontent.com/{ATT_REPO}/{ATT_COMMIT}/{name}",size,sha,True)
            result["sources"][name]={"git_blob_sha1":sha,"sha256":hashlib.sha256(p.read_bytes()).hexdigest()}
            data=load_dataset(p,images[group],letters,n)
            result["datasets"][group]=evaluate(data)
            # Separate successful group archived if next group fails.
            output.write_text(json.dumps(result,indent=2,allow_nan=False,default=json_scalar)+"\n")
    digest=hashlib.sha256(output.read_bytes()).hexdigest()
    lines=["# AttentionMNIST conditional partial-feature evidence","",
           "Development only. Letter families separate; digits not decoded; no reader identifiers. Final retained rows conditional on target membership.",
           "",f"Full SHA256: {digest}"]
    for group,g in result["datasets"].items():
        lines.extend(["","## "+group,"",f"{g['stimuli']} images, {g['sequences']} retained sequences, {g['episodes']} glimpses.",
                      "| Model | Set NLL | Wrong-member Brier | Max wrong-member risk error |",
                      "|---|---:|---:|---:|"])
        for n,m in g["models"].items():
            lines.append(f"| {n} | {m['set_nll']:.6f} | {m['wrong_membership_brier']:.6f} | {m['max_directed_wrong_membership_error']:.6f} |")
        lines.extend(["","Fixed lead success: "+str(g["development_success"])])
    output.with_name("REPORT.md").write_text("\n".join(lines)+"\n")

if __name__=="__main__":
    import sys
    main(sys.argv[1])
