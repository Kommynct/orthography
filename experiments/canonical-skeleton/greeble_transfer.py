"""Frozen developmental transfer from VCS sorting to Greeble open-key naming."""
import ast
import csv
import hashlib
import json
import re
import sys
import tempfile
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter
from scipy.special import expit, logsumexp
from scipy.spatial.distance import cdist
from vcs_metric import A, normal, optimize, raster, sorting, require, ci
from vcs_source import MANIFEST, FILES, SORT, acquire
from geometry_observer import optical_distances
from learned_identity_design import audit_csv, identity, number, FIELDS, LOOPS, LOOP_FIELDS, P
from learned_identity_closure import verified_json
from recognition_source_followup import download

MODELS=("learned","shuffled","equal","optical","exact","constant")
EPS=1e-12

def pooled(m):
    blur=gaussian_filter(m,2)
    gx,gy=np.gradient(blur)
    return np.array([x.reshape(9,10,9,10).mean(axis=(1,3)).ravel() for x in (m,blur,gx,gy,np.hypot(gx,gy))])

def weights(f,s,shuffle=False):
    _,a,b,y=s.T
    if shuffle:
        ids=np.unique(np.r_[a,b]);perm=np.arange(len(f))
        perm[ids]=np.random.default_rng(186).permutation(ids)
        a,b=perm[a],perm[b]
    x=(f[a]-f[b])**2/f.shape[1]
    def fun(v):
        z=v[0]-x@v[1:];e=(expit(z)-y)/len(y);w=v[1:];c=w-w.mean()
        return (np.mean(np.logaddexp(0,z)-y*z)+.02*np.mean(c*c)+.002*np.mean(w*w),
                np.r_[e.sum(),-x.T@e+(.04*c+.004*w)/len(w)])
    return optimize(fun,np.r_[0.,np.ones(f.shape[1])],[(-30,30)]+[(0,100)]*f.shape[1])[1:]

def greeble_mask(m,p):
    with Image.open(p) as im:
        require(im.mode=="L" and list(im.size)==m["size_px"],"image parity")
        x=np.asarray(im,dtype=float)/255
    bg=np.median(np.r_[x[0,:],x[-1,:],x[1:-1,0],x[1:-1,-1]])
    m=np.abs(x-bg)
    m=np.asarray(Image.fromarray(m.astype(np.float32)).resize((90,90),Image.Resampling.LANCZOS)).clip(0,1)
    require(m.any() and np.isfinite(m).all(),"image foreground")
    return m,float(bg)

def representation(assets,byid,root,frozen=None):
    with ThreadPoolExecutor(max_workers=12) as ex:
        src=sorted(ex.map(raster,MANIFEST["assets"]))
    require([a for a,_ in src]==list(A),"VCS assets")
    f=np.array([pooled(m) for _,m in src])
    center=f.mean(axis=0);f-=center
    scale=np.maximum(np.sqrt(np.mean(f*f,axis=(0,2),keepdims=True)),1e-8)
    f=(f/scale).reshape(360,-1)
    if frozen is None:
        s,_=sorting(acquire(FILES[SORT]));require(len(s)==17010,"VCS sort count")
        learned=weights(f,s);shuffled=weights(f,s,True);n=len(s)
    else:
        require(scale.ravel().tolist()==frozen["training_feature_scale"],"frozen scale mismatch")
        require(frozen["sorting_pairs"]==17010,"frozen sorting count")
        learned=np.asarray(frozen["learned_weights"],float);shuffled=np.asarray(frozen["shuffled_weights"],float);n=frozen["sorting_pairs"]
        require(learned.shape==shuffled.shape==(f.shape[1],) and np.isfinite(learned).all() and np.isfinite(shuffled).all() and np.min(learned)>=0 and np.min(shuffled)>=0,"frozen weight parity")
    masks=[];background=[]
    for a in assets:
        m=byid[a["id"]];require(m["sha256"]==a["sha256"],"asset manifest")
        x,b=greeble_mask(a,download(m,root));masks.append(x);background.append(b)
    g=((np.array([pooled(m) for m in masks])-center)/scale).reshape(len(masks),-1)
    d={k:normal(cdist(g*np.sqrt(w),g*np.sqrt(w),"sqeuclidean")) for k,w in
       (("learned",learned),("shuffled",shuffled),("equal",np.ones(g.shape[1])))}
    d["optical"]=optical_distances({str(i):m for i,m in enumerate(masks)},labels=[str(i) for i in range(len(masks))])
    d["exact"]=1-np.eye(len(masks));d["constant"]=np.zeros_like(d["exact"])
    proof={"sorting_pairs":n,"training_feature_scale":scale.ravel().tolist(),
           "learned_weights":learned.tolist(),"shuffled_weights":shuffled.tolist(),
           "background_min":min(background),"background_max":max(background),
           "distance_sha256":{k:hashlib.sha256(np.asarray(v,dtype="<f8").tobytes()).hexdigest() for k,v in d.items()}}
    return d,proof

def key(raw):
    s=raw.strip()
    if s.lower() in ("","none","na","nan","[]"):return None
    # Source stores the last single key. Three printable nonspace tokens
    # identified by the aggregate grammar audit are outside the name set.
    try:x=ast.literal_eval(s)
    except (SyntaxError,ValueError):x=None
    if isinstance(x,(list,tuple)):
        require(len(x)==1 and isinstance(x[0],str),"response encoding")
        s=x[0]
    elif isinstance(x,str):s=x
    require(bool(re.fullmatch(r"[A-Za-z0-9_]+",s)) or
            0<len(s)<=40 and all(c.isprintable() and not c.isspace() for c in s),"response encoding")
    return s

def load_choices(p,table,classes,reader):
    fields=(*FIELDS,"expName",*(l+"."+k for l in LOOPS for k in LOOP_FIELDS),"key_resp_17.keys","key_resp_17.corr")
    out=[]
    with p.open(encoding="utf-8-sig",newline="") as f:
        rr=csv.reader(f);h=next(rr)
        require(all(h.count(k)==1 for k in fields),"response schema")
        cols={k:h.index(k) for k in fields}
        for row in rr:
            if not row:continue
            require(len(row)==len(h),"row width")
            active=[l for l in LOOPS if row[cols[l+".thisN"]].strip() and row[cols[l+".ran"]] not in ("","0","0.0")]
            if not active:continue
            require(len(active)==1,"loop overlap")
            d={k:row[cols[k]] for k in FIELDS}
            l=active[0];i=number(row[cols[l+".thisIndex"]])
            require(row[cols["expName"]]=="creeples52" and 0<=i<len(table) and identity(d)==table[i],"response row design")
            raw=key(row[cols["key_resp_17.keys"]])
            c=row[cols["key_resp_17.corr"]].strip()
            if c.lower() in ("","none","na","nan"):
                require(raw is None,"missing correctness")
            else:require(number(c)==int(raw==table[i][3]),"stored correctness mismatch")
            y=classes.index(raw) if raw in classes else classes.index("omission" if raw is None else "other")
            out.append((reader,i,y))
    require(len(out)==120,"response opportunity count")
    return out

def scores(v,d,groups,n_gallery):
    beta=v[0]
    named=[];der=[]
    for ids in groups:
        x=d[:,ids];z=-beta*x
        a=logsumexp(z,axis=1)
        named.append(a-np.log(n_gallery));der.append(-np.sum(x*np.exp(z-a[:,None]),axis=1))
    z=np.column_stack([*named,*[np.full(len(d),a) for a in v[1:]]])
    dz=np.zeros((len(d),len(groups)+3,4))
    dz[:,:len(groups),0]=np.column_stack(der)
    dz[:,-3:,:][:,:,1:]=np.eye(3)[None,:,:]
    lp=z-logsumexp(z,axis=1,keepdims=True)
    return lp,dz

def fit(train,d,groups,classes):
    counts=np.zeros((len(d),len(classes)))
    np.add.at(counts,(train[:,1],train[:,2]),1)
    n=counts.sum();require(n>0,"empty fit")
    def fun(v):
        lp,dz=scores(v,d,groups,sum(map(len,groups)))
        residual=np.exp(lp)*counts.sum(axis=1,keepdims=True)-counts
        return -np.sum(counts*lp)/n+1e-6*np.dot(v,v),np.einsum("ij,ijk->k",residual,dz)/n+2e-6*v
    v=optimize(fun,[1.,-2.,-5.,-5.],[(0,100)]+[(-30,30)]*3)
    return scores(v,d,groups,sum(map(len,groups)))[0],v.tolist()

def masks(rows,subfamily,r,f):
    fam=subfamily[rows[:,1]]
    tr=(rows[:,0]%3!=r)&(fam!=f);te=(rows[:,0]%3==r)&(fam==f)
    require(tr.any() and te.any() and not np.any(tr&te),"invalid split")
    return tr,te

def tail(rows,p,correct,named,targets,rivals):
    pairs=[]
    for t in targets:
        mask=rows[:,1]==t;n=int(mask.sum())
        if n<20:continue
        for j in rivals:
            if j==correct[t]:continue
            observed=int(np.sum(rows[mask,2]==j))
            pairs.append({"target_index":int(t),"response_key_index":int(j),"opportunities":n,"wrong_choices":observed,
                          "observed":observed/n,"predicted":float(p[mask,j].mean())})
    supported=[x for x in pairs if x["wrong_choices"]>=5]
    k=min(len(supported),int(np.ceil(len(pairs)*.1)))
    rank=lambda x:(x["target_index"],x["response_key_index"])
    actual={rank(x) for x in sorted(supported,key=lambda x:(-x["observed"],rank(x)))[:k]}
    pred={rank(x) for x in sorted(pairs,key=lambda x:(-x["predicted"],rank(x)))[:k]}
    return {"eligible_pairs":len(pairs),"supported_pairs_ge5":len(supported),"severe_count":k,
            "max_directed_error":max((abs(x["observed"]-x["predicted"]) for x in pairs),default=None),
            "severe_recall":len(actual&pred)/k if k else None,"pairs":pairs}

def stats(rows,lp,correct,classes,table):
    p=np.exp(lp);i=np.arange(len(rows));y=rows[:,2];t=rows[:,1];c=correct[t];omit=len(classes)-1
    loss=-lp[i,y];wrong=(y!=c)&(y!=omit)
    wloss=np.full(len(rows),np.nan)
    masked=lp.copy();masked[i,c]=-np.inf;masked[:,omit]=-np.inf
    wloss[wrong]=-(lp[i[wrong],y[wrong]]-logsumexp(masked[wrong],axis=1))
    risk=np.exp(logsumexp(masked,axis=1))
    names=list(range(len(classes)-3))
    multiplicity=Counter(x[3] for x in table)
    unique=[j for j in names if multiplicity[classes[j]]==1]
    nt=[j for j,k in enumerate(correct) if k in names];ut=[j for j,k in enumerate(correct) if k in unique]
    result={"full_nll":float(loss.mean()),"wrong_nll":float(np.nanmean(wloss)) if wrong.any() else None,
            "actual_wrong":int(wrong.sum()),"actual_omitted":int((y==omit).sum()),
            "predicted_wrong_rate":float(risk.mean()),"actual_wrong_rate":float(wrong.mean()),
            "absolute_wrong_bias":float(abs(wrong.mean()-risk.mean())),
            "absolute_omission_bias":float(abs((y==omit).mean()-p[:,omit].mean())),
            "brier":float(np.mean(1+(p*p).sum(axis=1)-2*p[i,y])),
            "named_tails":tail(rows,p,correct,names,nt,names),"unique_tails":tail(rows,p,correct,names,ut,unique)}
    return result,loss,wloss

def comparison(rows,s,ls,ws):
    out={}
    for model in MODELS[1:]:
        rec={"intervals":{},"checks":{}}
        for name,a,b in (("full",ls["learned"],ls[model]),("wrong",ws["learned"],ws[model])):
            for dim,j in (("reader",0),("target",1)):
                k=name+"_"+dim
                interval=ci(rows[:,j],a,b) if np.isfinite(a-b).any() else None
                rec["intervals"][k]=interval
                rec["checks"][k]=interval is not None and interval[1]<0
        for k in ("absolute_wrong_bias","brier"):
            rec["checks"][k]=s["learned"][k]<=s[model][k]
        for cohort in ("named_tails","unique_tails"):
            a=s["learned"][cohort];b=s[model][cohort]
            rec["checks"][cohort+"_max_error"]=a["max_directed_error"] is not None and a["max_directed_error"]<=b["max_directed_error"]
            rec["checks"][cohort+"_recall"]=a["severe_recall"] is not None and b["severe_recall"] is not None and a["severe_recall"]>=b["severe_recall"]
        rec["passes_all"]=all(rec["checks"].values());out[model]=rec
    return out

def load_frozen_distances(archive,previous,table,classes,correct):
    require(archive["status"]=="PRESCORE_ONLY" and not archive["human_outcome_values_read"] and not archive["protected_outcomes_read"],"prescore provenance")
    require(archive["original_prescore_blob"]=="2fdf7872d43b3860e96b6458ef03d52e5c0ebfb1","original prescore blob")
    require(archive["target_ids"]==[t[2] for t in table] and archive["classes"]==classes and archive["correct_key"]==correct.tolist(),"prescore target and key parity")
    require(archive["prescore"]==previous["prescore"],"original proof mismatch")
    require(set(archive["distances"])==set(MODELS) and set(archive["prior_distance_hash_matches"])==set(MODELS) and all(archive["prior_distance_hash_matches"].values()),"prescore coverage")
    d={}
    for k,v in archive["distances"].items():
        x=np.asarray(v,dtype="<f8")
        require(x.shape==(len(table),len(table)) and np.isfinite(x).all() and (x>=0).all() and np.allclose(x,x.T,rtol=0,atol=1e-12) and np.allclose(np.diag(x),0,rtol=0,atol=1e-12),"distance domain")
        require(hashlib.sha256(x.tobytes()).hexdigest()==previous["prescore"]["distance_sha256"][k],"distance hash mismatch")
        d[k]=x
    return d

def main(path):
    old=verified_json(P/"training-source-20261212-01/source.json","c822a13c04da9babfb0c0b835a33d8cf246bfcc8")
    closed=verified_json(P/"training-source-20261212-03/source.json","5f30ead4eac539f0d3e727b763c9cd29febc6517")
    design=verified_json(P/"training-source-20261212-04/source.json","bb4b72d4adf33855489b2d0086d67a746a856f59")
    require(design["matched_trials"]==2520 and design["complete_files"]==21,"design archive")
    assets=design["assets"]
    table=[(a["stim"],a["family"],a["individual"],a["correct"]) for a in assets]
    classes=sorted({t[3] for t in table if t[3]!="space"})+["space","other","omission"]
    correct=np.array([classes.index(t[3]) for t in table]);subfamily=np.array([t[1] for t in table])
    groups=[np.flatnonzero(correct==j) for j in range(len(classes)-3)]
    require(len(groups)==14 and sum(map(len,groups))==22,"named gallery")
    byid={x["public_file_id"]:x for x in old["diel_greeble_training"]["files"]}
    ids=sorted({i for s in closed["greeble"]["schemas"] if "key_resp_17.keys" in s["columns"] for i in s["ids"]})
    require(len(ids)==21,"file manifest")
    out={"status":"PRESCORE_ONLY","protected_outcomes_read":False,"independent_qualified":False,
         "human_outcome_values_read":False,"classes":classes,"target_ids":[a["individual"] for a in assets],"correct_key":correct.tolist()}
    try:
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            previous=verified_json(P.parent/"greeble-transfer/greeble-transfer-20261212-01/metrics.json","2fdf7872d43b3860e96b6458ef03d52e5c0ebfb1")
            archive=verified_json(P.parent/"greeble-prescore/greeble-prescore-20261212-01/prescore.json","1f344947c02078e975e876d0d41913304352a176")
            d=load_frozen_distances(archive,previous,table,classes,correct)
            out["prescore"]=archive["prescore"]
            out["prescore_archive_blob"]="1f344947c02078e975e876d0d41913304352a176"
            out["prior_prescore_exact_match"]=True
            paths=[download(byid[i],root) for i in ids]
            for p in paths:require(audit_csv(p,table)["complete"],"design verification")
            # Frozen sensory distances exist before interpreting any Greeble response.
            out.update(status="DEVELOPMENT_EXPOSED",human_outcome_values_read=True)
            rows=np.array([x for r,p in enumerate(paths) for x in load_choices(p,table,classes,r)],int)
        require(len(rows)==2520,"all opportunities")
        predictions={m:np.full((len(rows),len(classes)),np.nan) for m in MODELS};counts=np.zeros(len(rows),int);fits=[]
        for r in range(3):
            for f in range(1,6):
                tr,te=masks(rows,subfamily,r,f);counts[te]+=1
                pars={}
                for m in MODELS:
                    lp,v=fit(rows[tr],d[m],groups,classes);predictions[m][te]=lp[rows[te,1]]
                    pars[m]=v
                fits.append({"reader_fold":r,"subfamily":f,"train":int(tr.sum()),"test":int(te.sum()),"parameters":pars})
        require(np.all(counts==1),"fold coverage")
        st={};ls={};ws={}
        for m,lp in predictions.items():
            require(np.isfinite(lp).all() and np.allclose(np.exp(lp).sum(axis=1),1),"probability coverage")
            st[m],ls[m],ws[m]=stats(rows,lp,correct,classes,table)
        comparisons=comparison(rows,st,ls,ws)
        out.update(n=len(rows),reader_groups=21,folds=fits,models=st,comparisons=comparisons,
                   actual_class_counts=np.bincount(rows[:,2],minlength=len(classes)).tolist(),
                   lead_admitted=all(x["passes_all"] for x in comparisons.values()))
    except Exception as e:
        # Archive exposure even if a parser, optimizer or download fails; never emit raw rows.
        out.update(status="FAILED_DEVELOPMENT_EXPOSED" if out["human_outcome_values_read"] else "FAILED_PRESCORE",
                   exception=type(e).__name__,failure=str(e)[:160],lead_admitted=False)
    Path(path).write_text(json.dumps(out,indent=2,allow_nan=False)+"\n")

if __name__=="__main__":main(sys.argv[1])
