"""Frozen HOBJ one-shot accuracy/timeout evaluation on disjoint object pairs and workers."""
import csv
import hashlib
import itertools
import json
import re
import sys
import tempfile
from pathlib import Path

import numpy as np
from scipy.optimize import minimize
from scipy.special import logsumexp
from learning_design import read_pinned
from hobj_design import load_csv,META,META_BLOB

ROOT=Path(__file__).parent
INPUT=ROOT/"hobj-learning-input.json"
DESIGN=ROOT/"results/hobj-design/hobj-design-20261212-01"
DESIGN_BLOB="3384210ef5a1bedda8359885dea09d60a59d66f5"
ARCHIVE_HASH="cb8a8ddf92e109701718c57dcab90c3908568c1ec7f0ed3d33ca42c860eb7e6a"
VISUAL=("oracle_margin","support_mean_margin","all_prior_mean_margin","support_nearest_margin","all_prior_nearest_margin")
MODELS=("optical","dinov2")
NAMES=("prior","trial","history")+tuple(m+"_"+f for m in MODELS for f in VISUAL)
LEAD=NAMES.index("dinov2_all_prior_mean_margin")
K=9
DRAWS=2000

def require(ok,msg):
    if not ok:raise ValueError(msg)

def sha(b):return hashlib.sha256(b).hexdigest()

def verify_npz(folder,meta):
    p=folder/meta["file"]
    require(p.parent==folder and p.suffix==".npz" and sha(p.read_bytes())==meta["sha256"],"stage archive hash")
    out={}
    with np.load(p,allow_pickle=False) as z:
        require(set(z.files)==set(meta["arrays"]),"array inventory")
        for k,m in meta["arrays"].items():
            a=z[k]
            require(list(a.shape)==m["shape"] and a.dtype.str==m["dtype"] and np.isfinite(a).all() and
                    sha(np.ascontiguousarray(a).tobytes())==m["sha256"],"stage array hash")
            out[k]=a
    return out

def preflight():
    q=json.loads(INPUT.read_text())
    require(set(q)=={"prescore_id","source_blob","stage_hashes","protocol_version"} and q["protocol_version"]==1,"input manifest")
    require(re.fullmatch(r"hobj-prescore-[a-z0-9_-]{4,40}",q["prescore_id"]),"prescore id")
    folder=ROOT/"results/hobj-prescore"/q["prescore_id"]
    d=read_pinned(folder/"source.json",q["source_blob"])
    require(d["status"]=="FROZEN_IMAGE_AND_HISTORY_ONLY" and d["design_blob"]==DESIGN_BLOB and
            not d["human_outcome_values_read"] and not d["protected_outcomes_read"],"prescore status")
    require(d["source_archive"]["sha256"]==ARCHIVE_HASH and d["asset_verification"]["verified_members"]==17106 and
            d["image_count"]==3904 and d["one_shot_trials"]==50940,"asset coverage")
    require(set(d["stages"])=={"design","optical","dinov2"} and q["stage_hashes"]=={k:v["sha256"] for k,v in d["stages"].items()},
            "pinned stage hashes")
    g=verify_npz(folder,d["stages"]["design"])
    original=read_pinned(DESIGN/"source.json",DESIGN_BLOB)
    p=DESIGN/"design.npz"
    require(sha(p.read_bytes())==original["design"]["sha256"]==d["design_sha256"],"original design")
    with np.load(p,allow_pickle=False) as z:
        old=z["oneshot"]
    order=np.lexsort((old[:,3],old[:,2]))
    records=g["records"]
    require(records.shape==(50940,6) and np.array_equal(records,old[order]),"source row order")
    require(np.array_equal(np.sort(records[:,0]),np.arange(len(records))),"source row coverage")
    m=DESIGN/"images.json"
    require(sha(m.read_bytes())==original["images"]["manifest_sha256"],"original image manifest")
    assets=json.loads(m.read_text())
    local=np.array([i for i,a in enumerate(assets) if a["manifest_id"]=="69c5ebc1eb5e5146a1253dd0"],np.int32)
    require(len(local)==3904 and np.array_equal(local,g["local_asset_indices"]),"selected source assets")
    require(len(d["selected_assets"])==3904 and [x["asset_index"] for x in d["selected_assets"]]==local.tolist(),"decoded asset index")
    require(all(re.fullmatch(r"[0-9a-f]{64}",x[k]) for x in d["selected_assets"] for k in ("source_rgb_sha256","resized_rgb_sha256")),"decoded hashes")
    member=g["pair_members"];pair=g["trial_pair"];pos=g["trial_position"];cat=g["trial_category"]
    require(member.shape==(32,122) and np.array_equal(np.sort(member.ravel()),np.arange(3904)),"disjoint pair members")
    require(np.all((pair>=0)&(pair<32)) and np.all((pos>=0)&(pos<122)) and np.array_equal(cat,(pos>=61).astype(np.int8)),"trial category positions")
    require(np.array_equal(local[member[pair,pos]],records[:,4]),"trial to image linkage")
    supports=g["support_positions"]
    require(supports.shape==(32,2) and np.all((supports>=0)&(supports<122)),"support index")
    for pi,pair_names in enumerate(d["pairs"]):
        for side,name in enumerate(pair_names):
            rows=[assets[local[x]] for x in member[pi,side*61:(side+1)*61]]
            require(all(a["category"]==name for a in rows) and sum(a["transformation"]=="original" for a in rows)==1,"pair ancestry")
            require(assets[local[member[pi,supports[pi,side]]]]["transformation"]=="original","support identity")
    h=g["history"]
    require(h.shape==(50940,4) and np.array_equal(h[:,0],records[:,3]),"history trial position")
    c=cat.reshape(-1,20)
    for t in range(20):
        same=(c[:,:t]==c[:,t,None]).sum(axis=1);other=t-same
        require(np.array_equal(h[t::20,1],same) and np.array_equal(h[t::20,2],other) and
                np.array_equal(h[t::20,3],(same>0)&(other>0)),"history uses past only")
    arrays={}
    for model in MODELS:
        v=verify_npz(folder,d["stages"][model])
        emb=v["embeddings"];gram=v["pair_cosines"];features=v["trial_visual"]
        require(emb.shape[0]==3904 and gram.shape==(32,122,122) and features.shape==(50940,5),"visual array shape")
        require(np.allclose(gram,gram.transpose(0,2,1),atol=1e-6) and np.max(np.abs(gram))<=1.00001,"pair cosine")
        require(np.all(features[records[:,3]==0,1:]==0) and np.max(np.abs(features))<=2.00001,"history feature bounds")
        oracle=gram[pair,pos,supports[pair,cat]]-gram[pair,pos,supports[pair,1-cat]]
        require(np.allclose(features[:,0],oracle,atol=1e-6),"oracle margin")
        arrays[model]=features
    return q,d,g,assets,arrays

def state(value):
    # CSV lexical spellings of Boolean fields; empty is explicitly absent.
    if value in ("False","false","0","0.0"):return 0
    if value in ("True","true","1","1.0"):return 1
    if value=="":return 2
    raise ValueError("undocumented Boolean response-field encoding")

def read_outcomes(p,records,assets):
    loc=np.full(len(records),-1,np.int32);loc[records[:,0]]=np.arange(len(records))
    y=np.full(len(records),-1,np.int8)
    with p.open(encoding="utf-8-sig",newline="") as f:
        rd=csv.reader(f,strict=True);header=next(rd)
        fields=("trial","image_id","perf","timed_out")
        require(len(header)==len(set(header)) and set(fields)<=set(header),"behavior schema")
        it,ii,ip,io=[header.index(k) for k in fields]
        n=0
        for i,row in enumerate(rd):
            require(i<len(loc) and len(row)==len(header),"behavior row width/count")
            j=loc[i];require(j>=0 and y[j]<0,"row mapping")
            require(row[ii]==assets[records[j,4]]["image_id"] and row[it] in (str(records[j,3]),str(float(records[j,3]))),"row design identity")
            # Joint state preserves recorded perf even on timeout; no imputed response.
            y[j]=state(row[ip])*3+state(row[io])
            n+=1
    require(n==len(records) and np.all(y>=0),"outcome row coverage")
    return y

def split(g):
    w=g["records"][:,1];p=g["trial_pair"];wp=g["worker_parity"];pp=g["pair_parity"]
    require(np.all(np.isin(wp,[0,1])) and np.all(np.isin(pp,[0,1])),"split parity")
    require(all(len(set(wp[w==v]))==1 for v in set(w)) and all(len(set(pp[p==v]))==1 for v in set(p)),"group parity")
    held=np.zeros(len(w),np.int8);out=[]
    for a,b in itertools.product(range(2),repeat=2):
        train=np.flatnonzero((wp!=a)&(pp!=b));test=np.flatnonzero((wp==a)&(pp==b))
        require(len(train)>100 and len(test)>100 and not set(w[train])&set(w[test]) and not set(p[train])&set(p[test]),"crossed split")
        held[test]+=1;out.append((a,b,train,test))
    require(np.all(held==1),"held coverage")
    return out

def designs(g,visual):
    t=g["records"][:,3]
    require(np.all((t>=0)&(t<20)),"trial position range")
    # Exact trial indicators subsume phase; history adds only prior counts.
    trial=np.eye(20,dtype=np.float64)[t,1:]
    history=np.column_stack((trial,g["history"][:,1:]))
    out=[None,trial,history]
    for m in MODELS:
        for j in range(len(VISUAL)):
            out.append(np.column_stack((history,visual[m][:,j])))
    return out

def fit_predict(y,x,train,test):
    prior=(np.bincount(y[train],minlength=K)+.5)/(len(train)+K*.5)
    if x is None:return np.broadcast_to(prior,(len(test),K)).copy(),{"prior":prior.tolist()}
    a=x[train].astype(np.float64);mean=a.mean(axis=0);sd=a.std(axis=0);sd=np.where(sd>1e-12,sd,1.)
    a=(a-mean)/sd
    # Collapse exactly identical covariates to sufficient counts.
    vals,inv=np.unique(a,axis=0,return_inverse=True)
    C=np.zeros((len(vals),K),np.float64)
    np.add.at(C,(inv,y[train]),1)
    X=np.column_stack((np.ones(len(vals)+1),np.vstack((vals,np.zeros(vals.shape[1])))))
    C=np.vstack((C,np.full((1,K),.5)));n=C.sum(axis=1)
    shape=(X.shape[1],K)
    def objective(v):
        w=v.reshape(shape);logits=X@w;logp=logits-logsumexp(logits,axis=1,keepdims=True)
        loss=-np.sum(C*logp)+.5*np.sum(w[1:]**2)
        grad=X.T@(np.exp(logp)*n[:,None]-C);grad[1:]+=w[1:]
        return float(loss),grad.ravel()
    init=np.zeros(shape);init[0]=np.log(prior)-np.log(prior).mean()
    opt=minimize(objective,init.ravel(),jac=True,method="L-BFGS-B",options={"maxiter":1500,"gtol":1e-7,"ftol":1e-12})
    require(opt.success and np.isfinite(opt.x).all() and np.max(np.abs(opt.jac))<.03,"regularized multinomial convergence")
    w=opt.x.reshape(shape);a=(x[test]-mean)/sd
    logits=w[0]+a@w[1:];p=np.exp(logits-logsumexp(logits,axis=1,keepdims=True))
    require(np.isfinite(p).all() and np.all(p>0) and np.allclose(p.sum(axis=1),1,atol=1e-9),"probability normalization")
    return p,{"training_mean":mean.tolist(),"training_sd":sd.tolist(),"coefficients":w.tolist(),
              "objective":float(opt.fun),"max_gradient":float(np.max(np.abs(opt.jac)))}

def ci(delta,groups,seed):
    ids,ix=np.unique(groups,return_inverse=True)
    require(len(ids)>1,"group bootstrap")
    count=np.bincount(ix);sums=np.bincount(ix,weights=delta);rng=np.random.default_rng(seed)
    draw=rng.integers(0,len(ids),size=(DRAWS,len(ids)))
    return np.quantile(sums[draw].sum(axis=1)/count[draw].sum(axis=1),[.025,.975]).tolist()

STATE=np.arange(K)
EVENTS={"recorded_wrong_non_timeout":(STATE//3==0)&(STATE%3==0),
        "recorded_correct_non_timeout":(STATE//3==1)&(STATE%3==0),
        "timeout_flag":STATE%3==1,
        "missing_field":(STATE//3==2)|(STATE%3==2)}

def score(p,y,g):
    worker=g["records"][:,1];pair=g["trial_pair"];phase=g["records"][:,5]
    L=-np.log(p[:,np.arange(len(y)),y])
    masks={"all":np.ones(len(y),bool),"support":phase==2,"catch":phase==3,"generalization":phase==4}
    W=EVENTS["recorded_wrong_non_timeout"];wrong=W[y]
    pw=p[:,:,W].sum(axis=-1)
    WL=-np.log(np.where(wrong[None,:],pw,1-pw))
    metrics={}
    for j,name in enumerate(NAMES):
        model={}
        for label,mask in masks.items():
            require(mask.any(),"phase support")
            events={}
            for k,e in EVENTS.items():
                actual=float(np.mean(e[y[mask]]));pred=float(np.mean(p[j,mask][:,e].sum(axis=1)))
                events[k]={"actual":actual,"predicted":pred,"absolute_bias":abs(actual-pred)}
            group=pair[mask];count=np.bincount(group,minlength=32);keep=count>=50
            require(keep.any(),"pair-tail support")
            # Pair-wise maximum absolute non-timeout wrong probability deviation.
            a=np.bincount(group,weights=wrong[mask],minlength=32)[keep]/count[keep]
            b=np.bincount(group,weights=pw[j,mask],minlength=32)[keep]/count[keep]
            model[label]={"opportunities":int(mask.sum()),"full_nll":float(L[j,mask].mean()),"wrong_event_nll":float(WL[j,mask].mean()),
                          "state_counts":np.bincount(y[mask],minlength=K).tolist(),"events":events,
                          "supported_pairs":int(keep.sum()),"max_pair_wrong_error":float(np.max(np.abs(a-b)))}
        metrics[name]=model
    checks={};intervals={};lead=metrics[NAMES[LEAD]]
    for j,name in enumerate(NAMES):
        if j==LEAD:continue
        m=metrics[name];v={}
        # Primary full and wrong-event likelihood across all and generalization trials.
        for i,label in enumerate(("all","generalization")):
            mask=masks[label]
            for h,(loss,kind) in enumerate(((L,"full"),(WL,"wrong_event"))):
                v[label+"_"+kind+"_worker"]=ci(loss[LEAD,mask]-loss[j,mask],worker[mask],9401+10*i+h)
                v[label+"_"+kind+"_pair"]=ci(loss[LEAD,mask]-loss[j,mask],pair[mask],9501+10*i+h)
        intervals[name]=v
        checks[name]={"likelihood_superiority":all(x[1]<0 for x in v.values()),
                      "marginal_bias_noninferior":all(lead[phase_name]["events"][k]["absolute_bias"]<=m[phase_name]["events"][k]["absolute_bias"]
                          for phase_name in masks for k in ("recorded_wrong_non_timeout","timeout_flag","missing_field")),
                      "tail_noninferior":all(lead[phase_name]["max_pair_wrong_error"]<=m[phase_name]["max_pair_wrong_error"] for phase_name in masks)}
    return {"lead":NAMES[LEAD],"models":metrics,"paired_intervals":intervals,"checks":checks,
            "developmental_admission":all(all(c.values()) for c in checks.values())}

def main(dest):
    dest=Path(dest)
    report={"status":"PRECHECK","human_outcome_values_read":False,"protected_outcomes_read":False,
            "independent_qualified":False,"highvar_outcomes_read":False,"developmental_admission":False,"folds":[]}
    def save():dest.write_text(json.dumps(report,indent=2,allow_nan=False)+"\n")
    try:
        q,d,g,assets,visual=preflight();folds=split(g);x=designs(g,visual)
        report["input"]=q;report["models"]=list(NAMES)
        report["state_encoding"]="perf false/true/empty x timed_out false/true/empty; index perf*3+timeout; no selected action inferred"
        report["feedback_assumption"]="Previous correct category idealized from feedback and action, not actual human memory; no actual previous responses used."
        meta=read_pinned(META,META_BLOB);m=next(v for v in meta["inventory"]["files"] if v["public_file_id"]=="qvfea")
        require(not meta["human_outcome_values_read"],"source manifest status")
        with tempfile.TemporaryDirectory() as t:
            path=load_csv(m,Path(t))
            report["human_outcome_values_read"]=True;report["status"]="DEVELOPMENT_EXPOSED";save()
            y=read_outcomes(path,g["records"],assets)
            p=np.full((len(NAMES),len(y),K),np.nan,np.float64)
            for a,b,train,test in folds:
                fits=[]
                for j,xx in enumerate(x):
                    pr,fit=fit_predict(y,xx,train,test);p[j,test]=pr;fits.append(fit)
                pred=dest.parent/f"pred-{a}-{b}.npz"
                np.savez_compressed(pred,trial_index=test,probabilities=p[:,test,:])
                report["folds"].append({"worker_parity":a,"pair_parity":b,"train":len(train),"test":len(test),
                                        "file":pred.name,"sha256":sha(pred.read_bytes()),"fits":fits})
                save()
            require(np.isfinite(p).all(),"all held predictions archived")
            report["result"]=score(p,y,g)
            report["developmental_admission"]=report["result"]["developmental_admission"]
    except Exception as e:
        report.update(status="FAILED_AFTER_RESPONSE_ACCESS" if report["human_outcome_values_read"] else "FAILED_BEFORE_RESPONSE_ACCESS",
                      exception=type(e).__name__,error=str(e)[:160],developmental_admission=False)
    save()
if __name__=="__main__":main(sys.argv[1])
