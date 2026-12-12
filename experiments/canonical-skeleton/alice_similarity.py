"""Frozen ALICE developmental geometry comparison. No recognition admission."""
import csv
import hashlib
import io
import json
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np
from scipy.optimize import minimize
from scipy.stats import rankdata
from alice_prescore import ROOT, MANIFEST, fetch, design, design_groups, hash_matrix

SOURCE=ROOT/"results/alice-prescore/alice-prescore-20261212-02/source.json"
SOURCE_BLOB="a996f7ada3948fc428a183a5461e0154b7befafa"
CHANNELS=("spatial","local","amount","optical_mask","optical_luma","rgb","pixel_mask")
MODELS=("learned","equal","shuffled",*CHANNELS,"uniform")

def load_source():
    b=SOURCE.read_bytes()
    if hashlib.sha1(f"blob {len(b)}\0".encode()+b).hexdigest()!=SOURCE_BLOB:raise ValueError("source blob")
    j=json.loads(b)
    if j["source"]!=MANIFEST or j["human_outcome_values_read"] or j["protected_outcomes_read"]:raise ValueError("source status")
    if j["labels"]!=[f"{i:02d}" for i in range(1,31)]:raise ValueError("label map")
    ds=[]
    for k in CHANNELS:
        m=j["matrices"][k]
        d=np.asarray(m["values"],dtype=np.float64)
        if d.shape!=(30,30) or hash_matrix(d)!=m["sha256"] or not np.isfinite(d).all() or np.any(d<0) or not np.allclose(d,d.T):raise ValueError("matrix")
        ds.append(d)
    return j,np.stack(ds)

def split(groups,readers,r,o,training):
    chosen={}
    for key,items in sorted(groups.items()):
        held=readers[key[0]]%3==r
        if held==training:continue
        ids=sorted(i for i in items if o is None or (i%3!=o)==training)
        if len(ids)<3:continue
        chosen[key]=ids
    return chosen

def group_features(ds,ids):
    a,b=np.triu_indices(len(ids),1)
    i=np.asarray(ids)[a]-1;j=np.asarray(ids)[b]-1
    x=ds[:,i,j].T.copy()
    mu=x.mean(axis=0)
    zero=mu<=1e-12
    x[:,~zero]/=mu[~zero]
    x[:,zero]=1
    return x,np.column_stack((i+1,j+1)),zero

def coords_for(raw,selection):
    out=defaultdict(dict)
    rows=csv.reader(io.StringIO(raw.decode("utf-8-sig")))
    if next(rows)!=MANIFEST["trial"]["header"]:raise ValueError("schema")
    allowed={k:set(v) for k,v in selection.items()}
    for row in rows:
        if not row:continue
        u,t,i=row[:3];key=(u,int(t));i=int(i)
        if key not in allowed or i not in allowed[key]:continue
        # Do not parse x/y for any nonselected reader or identity.
        xy=np.array([float(row[3]),float(row[4])],dtype=float)
        if not np.isfinite(xy).all() or i in out[key]:raise ValueError("coordinate integrity")
        out[key][i]=xy
    for k,v in selection.items():
        if set(out[k])!=set(v):raise ValueError("missing selected coordinate")
    return out

def response(coords,ids):
    xy=np.stack([coords[i] for i in ids])
    a,b=np.triu_indices(len(ids),1)
    y=np.linalg.norm(xy[a]-xy[b],axis=1)
    if not np.isfinite(y).all():raise ValueError("nonfinite distance")
    if y.mean()<=1e-12:return None
    return y/y.mean()

def fit(rows,shuffled=False):
    rng=np.random.Generator(np.random.PCG64(18607))
    q=np.zeros((3,3));b=np.zeros(3);n=0
    for x,y in rows:
        z=x[:,:3]
        if shuffled:y=rng.permutation(y)
        q+=z.T@z/len(y);b+=z.T@y/len(y);n+=1
    if not n:raise ValueError("empty fit")
    q/=n;b/=n
    f=lambda w:float(w@q@w-2*b@w)
    g=lambda w:2*(q@w-b)
    res=minimize(f,np.ones(3)/3,jac=g,method="SLSQP",bounds=[(0,1)]*3,constraints=[{"type":"eq","fun":lambda w:w.sum()-1,"jac":lambda w:np.ones(3)}],options={"ftol":1e-12,"maxiter":1000})
    if not res.success or abs(res.x.sum()-1)>1e-8 or min(res.x)<-1e-8:raise ValueError("fit failed")
    return res.x

def predictions(x,w,s):
    return np.column_stack((x[:,:3]@w,x[:,:3].mean(axis=1),x[:,:3]@s,x,np.ones(len(x))))

def rank_corr(x,y):
    a=rankdata(x);b=rankdata(y);a-=a.mean();b-=b.mean()
    den=np.linalg.norm(a)*np.linalg.norm(b)
    return float(a@b/den) if den>0 else 0.

def stats(groups,reader_count):
    # groups: reader index, 1-based pairs, outcome vector, predictions.
    by_reader=defaultdict(list);object_removed=defaultdict(list);measures=[]
    for r,p,y,x in groups:
        e=x-y[:,None]
        loss=e**2
        m=np.stack((loss.mean(axis=0),np.abs(e).mean(axis=0),[rank_corr(x[:,j],y) for j in range(x.shape[1])]))
        measures.append(m);by_reader[r].append(m[0])
        for i in range(1,31):
            keep=(p!=i).all(axis=1)
            if keep.any():object_removed[i].append(loss[keep].mean(axis=0))
    if not measures:raise ValueError("empty evaluation")
    m=np.mean(measures,axis=0)
    if len(by_reader)!=reader_count:raise ValueError("reader coverage")
    ids=sorted(by_reader)
    summed=np.array([np.sum(by_reader[i],axis=0) for i in ids])
    counts=np.array([len(by_reader[i]) for i in ids])
    rng=np.random.Generator(np.random.PCG64(18608))
    ix=rng.integers(len(ids),size=(2000,len(ids)))
    boot=summed[ix].sum(axis=1)/counts[ix].sum(axis=1)[:,None]
    delta=boot[:,[0]]-boot
    obj=np.array([np.mean(v,axis=0) for v in object_removed.values()])
    od=obj[:,[0]]-obj
    models={}
    for k,name in enumerate(MODELS):
        models[name]={"mse":float(m[0,k]),"mae":float(m[1,k]),"rank":float(m[2,k]),"learned_minus_model_mse_ci":np.quantile(delta[:,k],[.025,.975]).tolist(),"learned_minus_model_delete_one_object_range":[float(od[:,k].min()),float(od[:,k].max())]}
    passed=all(v["learned_minus_model_mse_ci"][1]<0 and m[1,0]<=m[1,k] and m[2,0]>=m[2,k] for k,v in enumerate(models.values()) if k!=0)
    return {"groups":len(groups),"readers":len(ids),"pair_opportunities":sum(len(g[2]) for g in groups),"models":models,"developmental_admission":bool(passed)}

def evaluate(raw,ds,groups,readers,out,kind):
    held_objects=(None,) if kind=="reader_only" else range(3)
    results=[];info=[]
    for r in range(3):
        for o in held_objects:
            train=split(groups,readers,r,o,True);test=split(groups,readers,r,o,False)
            train_xy=coords_for(raw,train)
            fit_rows=[];degenerate_train=0
            for key,ids in train.items():
                y=response(train_xy[key],ids)
                if y is None:degenerate_train+=1;continue
                x,_,_=group_features(ds,ids)
                fit_rows.append((x,y))
            w=fit(fit_rows);s=fit(fit_rows,True)
            del train_xy,fit_rows
            # Persist actual held predictions and pair order before held coordinates are interpreted.
            pred=[];pairs=[];offsets=[0];reader_indices=[];zero=np.zeros(len(CHANNELS),dtype=int)
            keys=list(test)
            for key in keys:
                x,p,z=group_features(ds,test[key]);zero+=z
                a=predictions(x,w,s)
                pred.append(a);pairs.append(p);offsets.append(offsets[-1]+len(a));reader_indices.append(readers[key[0]])
            label=f"{kind}-r{r}-o{'all' if o is None else o}"
            fn=out/(label+".npz")
            np.savez_compressed(fn,predictions=np.concatenate(pred),pairs=np.concatenate(pairs),offsets=offsets,reader_indices=reader_indices,trial_ids=[k[1] for k in keys],weights=w,shuffled_weights=s,models=MODELS)
            digest=hashlib.sha256(fn.read_bytes()).hexdigest()
            held_xy=coords_for(raw,test)
            excluded=0
            for key,p,a in zip(keys,pairs,pred):
                y=response(held_xy[key],test[key])
                if y is None:excluded+=1;continue
                results.append((readers[key[0]],p,y,a))
            info.append({"fold":label,"weights":w.tolist(),"shuffled_weights":s.tolist(),"training_groups":len(train),"test_groups":len(test),"training_degenerate":degenerate_train,"test_degenerate":excluded,"test_zero_mean_channel_counts":dict(zip(CHANNELS,zero.tolist())),"prediction_archive":fn.name,"prediction_sha256":digest})
    return {**stats(results,len(readers)),"folds":info}

def same_design(a,b):
    return json.loads(json.dumps(a))==b

def main(dest):
    out=Path(dest).parent
    source,ds=load_source()
    raw=fetch(MANIFEST["trial"])
    if not same_design(design(raw),source["design"]):raise ValueError("design drift")
    _,_,groups,_,_,_=design_groups(raw)
    readers={u:k for k,u in enumerate(sorted({u for u,t in groups}))}
    res={"status":"DEVELOPMENT_EXPOSED_SIMILARITY_ONLY","independent_qualified":False,"protected_outcomes_read":False,"source_blob":SOURCE_BLOB,"design":source["design"],"crossed":evaluate(raw,ds,groups,readers,out,"crossed"),"reader_only":evaluate(raw,ds,groups,readers,out,"reader_only")}
    Path(dest).write_text(json.dumps(res,indent=2,allow_nan=False)+"\n")

if __name__=="__main__":main(sys.argv[1])
