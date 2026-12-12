"""Frozen developmental 8AFC comparison on Fumpered Exp1 only."""
import hashlib
import io
import json
import sys
import tempfile
import zipfile
from pathlib import Path

import numpy as np
from scipy.io import loadmat
from scipy.special import softmax
from fumpered_texture import ROOT,REF,TEST,URL,FUMPERED_SIZE,FUMPERED_SHA,matrix_hash
from materials_schema import members,path_id
from orthography_materials_audit import retrieve

SOURCE=ROOT/"results/fumpered-texture/fumpered-texture-20261212-01/source.json"
SOURCE_BLOB="0b61b8ed44cb843d3a2e01b07f2e97fb65c9eac9"
DATA_ID="e9020ce6bc0e704d6370e39dda7f4b0395faa4d5d7ab4b1ba0e7411bfcaf1acb"
DATA_SHA="2e1e20a3318125bb36599ecf125cabb2b85a9cb13687d7d3a77960f1b82036bc"
CHANNELS=("texture_equal","hog_pooled","lbp","hog_registered","optical_mask","optical_luma",
          "pixel_mask","pixel_luma","contour_spatial","contour_local","contour_amount")
MODELS=CHANNELS+("uniform","response_prior")
BETAS=np.array([0,.125,.25,.5,1,2,3,4,6,8,12,16,24,32,48,64])
LAPSES=np.array([.001,.01,.025,.05,.1,.2,.35,.5,.75])
EPS=1e-12

def require(ok,msg):
    if not ok:raise ValueError(msg)

def source():
    b=SOURCE.read_bytes()
    require(hashlib.sha1(f"blob {len(b)}\0".encode()+b).hexdigest()==SOURCE_BLOB,"prescore blob")
    s=json.loads(b)
    require(s["reference_labels"]==REF and s["target_labels"]==TEST and s["behavioral_arrays_opened"]==0 and not s["protected_outcomes_read"],"prescore status")
    require(set(s["matrices"])==set(CHANNELS),"matrix inventory")
    d={}
    for name in CHANNELS:
        m=s["matrices"][name];v=np.array(m["values"],float)
        require(v.shape==(56,8) and np.isfinite(v).all() and (v>=0).all() and matrix_hash(v)==m["sha256"],"matrix hash")
        d[name]=v
    return d

def data(path):
    with zipfile.ZipFile(path) as z:
        eligible=[m for m,q in members(z) if path_id(m.filename)==DATA_ID]
        require(len(eligible)==1 and eligible[0].file_size==1330,"data member")
        b=z.read(eligible[0])
        require(hashlib.sha256(b).hexdigest()==DATA_SHA,"data hash")
    a=loadmat(io.BytesIO(b),variable_names=["allSubjs"])["allSubjs"]
    require(a.shape==(56,6,16),"array shape")
    return a.transpose(2,0,1).reshape(896,6)

def schedule(a):
    # Project documented design fields only. No response/correctness indexing.
    x=a[:,:4]
    if not np.isfinite(x).all() or not np.equal(x,np.floor(x)).all():
        return {"valid":False,"reason":"nonintegral design"},None
    x=x.astype(np.int64)
    q=x.reshape(16,56,4)
    fields=("order","trial_id","test_shape","class")
    domains={k:np.unique(x[:,i]).tolist() for i,k in enumerate(fields)}
    pairset={(b,t) for b in range(1,8) for t in range(1,9)}
    coverage=all(set(map(tuple,v[:,2:4]))==pairset for v in q)
    consistent=True;mapping={}
    for block in q:
        if len(set(block[:,1]))!=56:consistent=False
        for _,i,b,t in block:
            pair=(int(b),int(t))
            if i in mapping and mapping[i]!=pair:consistent=False
            mapping[i]=pair
    consistent=consistent and len(mapping)==56 and len(set(mapping.values()))==56
    order=all(set(v[:,0])==set(range(1,57)) for v in q)
    out={"valid":bool(coverage and consistent and order),"domains":domains,
         "complete_pair_coverage":bool(coverage),"consistent_trial_id":bool(consistent),
         "complete_order_permutation":bool(order),"archive_blocks":16,"reader_groups":8,
         "archive_opportunities":896,"paper_opportunities":1792,
         "design_sha256":hashlib.sha256(np.ascontiguousarray(x,dtype="<i8").tobytes()).hexdigest(),
         "human_response_values_interpreted":False}
    if not out["valid"]:return out,None
    reader=np.repeat(np.arange(8),112)
    base=x[:,2]-1;target=x[:,3]-1
    return out,np.column_stack((reader,base,target,base*8+target))

def responses(a,indices,design):
    # Only designated training or held subset is interpreted.
    y=a[indices,4];c=a[indices,5]
    require(np.isfinite(y).all() and np.equal(y,np.floor(y)).all() and np.all((y>=1)&(y<=8)),"undocumented response/omission encoding")
    y=y.astype(int)-1
    require(np.isfinite(c).all() and np.array_equal(c,(y==design[indices,2]).astype(int)),"correctness code")
    return y

def probabilities(d):
    # Grid order is the frozen tie rule, not selected using held outcomes.
    q=softmax(-BETAS[:,None,None]*d[None,:,:],axis=2)
    return ((1-LAPSES[None,:,None,None])*q[:,None,:,:]+LAPSES[None,:,None,None]/8).reshape(-1,56,8)

def fit(grid,t,y):
    z=-np.log(grid[:,t,y]).mean(axis=1)
    i=int(np.argmin(z));b,l=divmod(i,len(LAPSES))
    return grid[i],{"beta":float(BETAS[b]),"lapse":float(LAPSES[l]),"training_nll":float(z[i])}

def folds(design):
    for r in range(2):
        for b in range(7):
            train=np.flatnonzero((design[:,0]%2!=r)&(design[:,1]!=b))
            test=np.flatnonzero((design[:,0]%2==r)&(design[:,1]==b))
            require(len(train)==384 and len(test)==64,"fold coverage")
            yield r,b,train,test

def score(y,p,design):
    target=design[:,2];i=np.arange(len(y));wrong=y!=target
    full=-np.log(p[i,y])
    conditional=np.zeros(len(y));conditional[wrong]=-np.log(p[i[wrong],y[wrong]]/np.maximum(1-p[i[wrong],target[wrong]],EPS))
    actual=[];pred=[];keys=[]
    for t in range(8):
        subset=target==t
        require(int(subset.sum())==112,"target coverage")
        for r in range(8):
            if r==t:continue
            keys.append([t+1,r+1]);actual.append(float(np.mean(y[subset]==r)));pred.append(float(p[subset,r].mean()))
    ac=np.array(actual);pr=np.array(pred)
    top_a=set(np.argsort(-ac,kind="stable")[:6]);top_p=set(np.argsort(-pr,kind="stable")[:6])
    wp=1-p[i,target]
    result={"full_nll":float(full.mean()),"wrong_choice_nll":float(conditional[wrong].mean()),
            "actual_wrong_probability":float(wrong.mean()),"predicted_wrong_probability":float(wp.mean()),
            "absolute_wrong_bias":float(abs(wrong.mean()-wp.mean())),
            "max_directed_error":float(np.max(abs(ac-pr))),"severe_recall":len(top_a&top_p)/6,
            "directed_pairs":[{"target":k[0],"response":k[1],"actual":a,"predicted":b} for k,a,b in zip(keys,actual,pred)]}
    return result,full,conditional,wrong

def intervals(full,conditional,wrong,readers):
    n=8
    f=np.stack([full[:,readers==i].sum(axis=1) for i in range(n)],axis=1)
    w=np.stack([conditional[:,readers==i].sum(axis=1) for i in range(n)],axis=1)
    wn=np.array([wrong[readers==i].sum() for i in range(n)])
    boot=np.random.Generator(np.random.PCG64(18619)).integers(n,size=(2000,n))
    f=f[:,boot].sum(axis=2)/(112*n)
    denom=wn[boot].sum(axis=1)
    keep=denom>0
    require(keep.any(),"no wrong choices in bootstrap")
    w=w[:,boot[keep]].sum(axis=2)/denom[keep]
    return {name:{"full":np.quantile(f[0]-f[k],[.025,.975]).tolist(),
                  "wrong":np.quantile(w[0]-w[k],[.025,.975]).tolist()}
            for k,name in enumerate(MODELS)}

def evaluate(a,design,distances,outdir):
    grids={k:probabilities(v) for k,v in distances.items()}
    pred=np.empty((len(MODELS),896,8));y=np.full(896,-1);seen=np.zeros(896,int)
    fold_info=[]
    for r,b,tr,te in folds(design):
        train_y=responses(a,tr,design)
        pred_fold=[];parameters={}
        for k in CHANNELS:
            v,par=fit(grids[k],design[tr,3],train_y)
            pred_fold.append(v[design[te,3]])
            parameters[k]=par
        prior=(np.bincount(train_y,minlength=8)+1)/(len(train_y)+8)
        pred_fold.extend([np.full((len(te),8),1/8),np.tile(prior,(len(te),1))])
        v=np.stack(pred_fold)
        require(np.allclose(v.sum(axis=2),1) and (v>0).all(),"probability normalization")
        fn=outdir/f"pred-r{r}-b{b}.npz"
        np.savez_compressed(fn,predictions=v,indices=te,models=MODELS)
        fold_info.append({"reader_fold":r,"base":b+1,"train_count":len(tr),"test_count":len(te),
                          "parameters":parameters,"prior":prior.tolist(),"prediction_file":fn.name,
                          "prediction_sha256":hashlib.sha256(fn.read_bytes()).hexdigest()})
        y[te]=responses(a,te,design);pred[:,te]=v;seen[te]+=1
    require(np.all(seen==1) and np.all(y>=0),"held coverage")
    wrong=y!=design[:,2]
    require(wrong.any(),"no wrong choices")
    scored=[score(y,p,design) for p in pred]
    models={k:s[0] for k,s in zip(MODELS,scored)}
    ci=intervals(np.stack([s[1] for s in scored]),np.stack([s[2] for s in scored]),wrong,design[:,0])
    lead=models[MODELS[0]];checks={}
    for k in MODELS[1:]:
        m=models[k];iv=ci[k]
        checks[k]={"full_superiority":iv["full"][1]<0,"wrong_superiority":iv["wrong"][1]<0,
                   "bias_noninferior":lead["absolute_wrong_bias"]<=m["absolute_wrong_bias"],
                   "tail_noninferior":lead["max_directed_error"]<=m["max_directed_error"],
                   "recall_noninferior":lead["severe_recall"]>=m["severe_recall"]}
    return {"models":models,"paired_reader_intervals":ci,"checks":checks,
            "developmental_admission":all(all(v.values()) for v in checks.values()),
            "wrong_responses":int(wrong.sum()),"opportunities":896,"omissions":0,"folds":fold_info}

def main(dest):
    dest=Path(dest)
    report={"status":"PRE_RESPONSE","independent_qualified":False,"protected_outcomes_read":False,
            "source_prescore_blob":SOURCE_BLOB,"human_outcome_values_read":False}
    try:
        distances=source()
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/"source.zip";retrieve(URL,p,FUMPERED_SIZE,"sha256",FUMPERED_SHA)
            a=data(p)
            design,s=schedule(a)
            report["design"]=design
            (dest.parent/"design.json").write_text(json.dumps(design,indent=2,allow_nan=False)+"\n")
            if s is None:
                report["status"]="DESIGN_REJECTED"
            else:
                # Mark exposure conservatively even if an outcome parser fails.
                report["status"]="DEVELOPMENT_EXPOSED"
                report["human_outcome_values_read"]=True
                report.update(evaluate(a,s,distances,dest.parent))
    except Exception as e:
        report["exception"]=type(e).__name__
        report["error"]=str(e)[:160]
        report["status"]="FAILED_AFTER_RESPONSE_ACCESS" if report["human_outcome_values_read"] else "FAILED_BEFORE_RESPONSE_ACCESS"
    dest.write_text(json.dumps(report,indent=2,allow_nan=False)+"\n")
if __name__=="__main__":main(sys.argv[1])
