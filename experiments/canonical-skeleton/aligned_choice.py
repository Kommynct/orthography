"""Frozen cross-family choice likelihoods; no training on held-family outcomes."""
import csv
import hashlib
import io
import json
import re
import sys
import tempfile
from pathlib import Path
from urllib.parse import quote

import numpy as np
from scipy.special import softmax
from aligned_source import ROOT,M,HEADER,download,git_blob,project
from aligned_mapping import key

SOURCE=ROOT/"results/aligned-source/aligned-source-20261212-01/source.json"
MAPPING=ROOT/"results/aligned-mapping/aligned-mapping-20261212-02/source.json"
SOURCE_BLOB="04220b43f278aeb0e51145940b1cb7118a93ddad"
MAPPING_BLOB="58105b5cdfb2f15a68232f7966a649d2c6f585d8"
DOMAINS=("edge","silhouette","sketch")
FAMILY=np.array([0,0,1])
FAMILY_NAMES=("shape","sketch")
CATEGORIES=tuple(M["categories"])
K=len(CATEGORIES)
CHANNELS=("dreamsim","dinov2","optical")
MODELS=CHANNELS+("uniform","response_prior","target_prior")
BETAS=np.array([0,.125,.25,.5,1,2,3,4,6,8,12,16,24,32,48,64,96,128,192,256])
LAPSES=np.array([.001,.01,.025,.05,.1,.2,.35,.5,.75])
MISSING={"","NaN","nan","NA","na"}
EPS=1e-12

def require(ok,msg):
    if not ok:raise ValueError(msg)

def load_json(path,blob):
    b=path.read_bytes()
    require(git_blob(b)==blob,"source blob mismatch")
    return json.loads(b)

def hash_matrix(a):
    return hashlib.sha256(np.ascontiguousarray(a,dtype="<f4").tobytes()).hexdigest()

def load_prescore():
    inp=json.loads((ROOT/"aligned-choice-input.json").read_text())
    require(set(inp)=={"prescore_id","source_blob","npz_sha256"},"input manifest")
    require(re.fullmatch(r"aligned-prescore-[a-z0-9_-]{4,40}",inp["prescore_id"]) is not None,"prescore ID")
    require(re.fullmatch(r"[0-9a-f]{40}",inp["source_blob"]) is not None and re.fullmatch(r"[0-9a-f]{64}",inp["npz_sha256"]) is not None,"input hashes")
    path=ROOT/"results/aligned-prescore"/inp["prescore_id"]
    src=load_json(SOURCE,SOURCE_BLOB)
    mapping=load_json(MAPPING,MAPPING_BLOB)
    ps=load_json(path/"source.json",inp["source_blob"])
    require(ps["status"]=="FROZEN_IMAGE_ONLY" and not ps["human_outcome_values_read"] and not ps["protected_outcomes_read"],"prescore status")
    require(ps["source_blob"]==SOURCE_BLOB and ps["mapping_blob"]==MAPPING_BLOB and ps["categories"]==list(CATEGORIES),"prescore linkage")
    require(not src["human_outcome_values_read"] and not mapping["human_outcome_values_read"],"source status")
    require(len(ps["rows"])==1120,"prescore rows")
    expected={}
    for d in DOMAINS:
        for a in src["domains"][d]["assets"]:
            k=(d,key(a["name"]))
            require(k not in expected,"duplicate asset")
            expected[k]=(a["category"],a["sha256"],a["member"])
    lookup={}
    for i,r in enumerate(ps["rows"]):
        k=(r["domain"],r["key"])
        require(k not in lookup and expected[k]==(r["category"],r["image_sha256"],r["member"]),"prescore asset mismatch")
        require(r["family"]==FAMILY_NAMES[FAMILY[DOMAINS.index(r["domain"])]],"prescore family")
        lookup[k]=i
    require(set(lookup)==set(expected),"asset coverage")
    b=(path/"prescore.npz").read_bytes()
    require(hashlib.sha256(b).hexdigest()==ps["prescore_sha256"]==inp["npz_sha256"],"prescore NPZ hash")
    with np.load(io.BytesIO(b),allow_pickle=False) as z:
        proto=z["prototype_mask"]
        require(proto.dtype==np.bool_ and proto.shape==(1120,) and int(proto.sum())==ps["prototype_count"]==560,"prototype split")
        for name in CHANNELS[:2]:
            a=z[name+"_embeddings"]
            require(a.shape==(1120,768) and np.isfinite(a).all() and hash_matrix(a)==ps["features"][name]["sha256"],"embedding hash")
        distances={}
        for family in FAMILY_NAMES:
            for name in CHANNELS:
                k=name+"_from_"+family
                a=z[k]
                require(a.shape==(1120,K) and np.isfinite(a).all() and np.all(a>=0) and hash_matrix(a)==ps["distance_matrices"][k]["sha256"],"distance hash")
                distances[k]=a.astype(np.float64)
    # Reproduce the predetermined family/category alternate-token split.
    for family in FAMILY_NAMES:
        for c in CATEGORIES:
            ix=[i for i,r in enumerate(ps["rows"]) if r["family"]==family and r["category"]==c]
            keys=sorted({ps["rows"][i]["key"] for i in ix})
            chosen=set(keys[::2])
            require(len(keys)==(10 if family=="shape" else 50),"category inventory")
            require(all(bool(proto[i])==(ps["rows"][i]["key"] in chosen) for i in ix),"prototype membership")
    return src,mapping,ps,lookup,proto,distances,inp

def trial_design(root,src,mapping,ps,lookup):
    design=[];records=[]
    info={}
    for di,d in enumerate(DOMAINS):
        info[d]=[]
        for g,f in enumerate(M["domains"][d]["files"]):
            path=root/"trials.csv"
            url=f"https://raw.githubusercontent.com/{M['repo']}/{M['commit']}/"+quote(f["path"],safe="/")
            sha=download(url,path,f["size"])
            raw=path.read_bytes()
            require(git_blob(raw)==f["blob"] and sha==src["domains"][d]["design"][g]["sha256"],"trial source drift")
            design_rows=project(raw)
            reader=csv.DictReader(io.StringIO(raw.decode("utf-8-sig")))
            require(reader.fieldnames==HEADER,"response schema")
            rr=list(reader)
            require(len(rr)==len(design_rows),"row count")
            image_hashes=[]
            expected_group=mapping["domains"][d]["groups"][g]
            for (session,trial,name,category,condition),row in zip(design_rows,rr):
                i=lookup[d,key(name)]
                require(ps["rows"][i]["category"]==category,"trial category linkage")
                design.append((di,g,i,CATEGORIES.index(category)))
                records.append(row)
                image_hashes.append(ps["rows"][i]["image_sha256"])
            require(len(rr)==expected_group["opportunities"]==expected_group["matched"],"group opportunities")
            require(len(set(image_hashes))==expected_group["unique"],"group distinct image count")
            require(hashlib.sha256("\n".join(image_hashes).encode()).hexdigest()==expected_group["asset_order_sha256"],"design order hash")
            info[d].append({"group":g,"opportunities":len(rr),"unique_assets":len(set(image_hashes))})
    d=np.array(design,dtype=np.int64)
    require(d.shape==(8800,4),"total opportunity count")
    return d,records,info

def response_values(records,ix):
    y=[]
    for i in ix:
        v=records[int(i)]["object_response"]
        if v in MISSING:y.append(K)
        elif v in CATEGORIES:y.append(CATEGORIES.index(v))
        else:raise ValueError("undocumented response token")
    return np.array(y,dtype=np.int64)

def folds(d,proto):
    family=FAMILY[d[:,0]]
    for source_family in (0,1):
        for parity in (0,1):
            # Numeric group parity is a conservative exclusion proxy; true
            # reader linkage across source studies is not certified.
            tr=np.flatnonzero((family==source_family)&(~proto[d[:,2]])&(d[:,1]%2!=parity))
            te=np.flatnonzero((family!=source_family)&(d[:,1]%2==parity))
            require(len(tr)>0 and len(te)>0 and len(np.intersect1d(d[tr,2],d[te,2]))==0,"fold coverage")
            require(set(d[tr,3])==set(range(K)),"calibration category coverage")
            yield source_family,parity,tr,te

def grid(d):
    q=softmax(-BETAS[:,None,None]*d[None,:,:],axis=-1)
    return ((1-LAPSES[None,:,None,None])*q[:,None,:,:]+LAPSES[None,:,None,None]/K).reshape(-1,len(d),K)

def fit(g,i,y):
    valid=y<K
    require(valid.any(),"no calibration choices")
    nll=-np.log(np.maximum(g[:,i[valid],y[valid]],EPS)).mean(axis=1)
    ix=int(np.argmin(nll));b,l=divmod(ix,len(LAPSES))
    return g[ix],{"beta":float(BETAS[b]),"lapse":float(LAPSES[l]),"selected_choice_training_nll":float(nll[ix])}

def probabilities(distances,d,source_family,tr,te,y):
    valid=y<K;require(valid.any(),"no calibration choices")
    family=FAMILY_NAMES[source_family]
    q=(np.sum(~valid)+.5)/(len(y)+1.)
    probs=[];params={}
    for name in CHANNELS:
        m=distances[name+"_from_"+family]
        v,par=fit(grid(m),d[tr,2],y)
        probs.append(v[d[te,2]])
        params[name]=par
    prior=np.bincount(y[valid],minlength=K).astype(float)+1
    prior/=prior.sum()
    target_prior=np.ones((K,K),float)
    np.add.at(target_prior,(d[tr[valid],3],y[valid]),1)
    target_prior/=target_prior.sum(axis=1,keepdims=True)
    probs.extend([np.full((len(te),K),1/K),np.tile(prior,(len(te),1)),target_prior[d[te,3]]])
    pred=np.concatenate((np.stack(probs)*(1-q),np.full((len(MODELS),len(te),1),q)),axis=2)
    require(np.allclose(pred.sum(axis=2),1) and np.all(pred>0),"probability normalization")
    return pred,{"fits":params,"omission_probability":float(q),"response_prior":prior.tolist(),"target_prior":target_prior.tolist()}

def score(y,p,target):
    i=np.arange(len(y));omitted=y==K;wrong=(y<K)&(y!=target)
    full=-np.log(p[i,y])
    cond=np.zeros(len(y))
    wrong_prob=(1-p[i,target]-p[:,K]).clip(0,1)
    cond[wrong]=-np.log(p[i[wrong],y[wrong]]/np.maximum(wrong_prob[wrong],EPS))
    ac=[];pr=[];keys=[]
    for t in range(K):
        subset=target==t
        require(subset.any(),"held category coverage")
        for r in range(K):
            if r==t:continue
            keys.append((t,r));ac.append(np.mean(y[subset]==r));pr.append(p[subset,r].mean())
    ac=np.array(ac);pr=np.array(pr)
    severe=min(24,int(np.count_nonzero(ac>0)))
    severe_actual=set(np.argsort(-ac,kind="stable")[:severe]);severe_pred=set(np.argsort(-pr,kind="stable")[:severe])
    metrics={"opportunities":len(y),"wrong_responses":int(wrong.sum()),"missing_response_fields":int(omitted.sum()),
             "full_nll":float(full.mean()),"wrong_choice_nll":float(cond[wrong].mean()) if wrong.any() else None,
             "actual_wrong_probability":float(wrong.mean()),"predicted_wrong_probability":float(wrong_prob.mean()),
             "absolute_wrong_bias":float(abs(wrong.mean()-wrong_prob.mean())),
             "actual_missing_probability":float(omitted.mean()),"predicted_missing_probability":float(p[:,K].mean()),
             "max_directed_error":float(np.max(abs(ac-pr))),
             "severe_k":severe,"severe_recall":len(severe_actual&severe_pred)/severe if severe else None,
             "pairs":[{"target":CATEGORIES[t],"response":CATEGORIES[r],"actual":float(a),"predicted":float(b)}
                       for (t,r),a,b in zip(keys,ac,pr)]}
    return metrics,full,cond,wrong

def bootstrap(full,cond,wrong,groups):
    unique=np.unique(groups);n=len(unique)
    f=np.stack([full[:,groups==g].sum(axis=1) for g in unique],axis=1)
    w=np.stack([cond[:,groups==g].sum(axis=1) for g in unique],axis=1)
    total=np.array([(groups==g).sum() for g in unique])
    errors=np.array([wrong[groups==g].sum() for g in unique])
    samples=np.random.Generator(np.random.PCG64(18620)).integers(n,size=(2000,n))
    fs=f[:,samples].sum(axis=2)/total[samples].sum(axis=1)
    wn=errors[samples].sum(axis=1);keep=wn>0
    ws=w[:,samples[keep]].sum(axis=2)/wn[keep] if keep.any() else None
    return {name:{"full":np.quantile(fs[0]-fs[j],[.025,.975]).tolist(),
                  "wrong":np.quantile(ws[0]-ws[j],[.025,.975]).tolist() if ws is not None else None,
                  "nonempty_wrong_bootstraps":int(keep.sum())} for j,name in enumerate(MODELS)}

def evaluate(d,records,proto,distances,outdir):
    predictions=np.empty((len(MODELS),len(d),K+1))
    y=np.full(len(d),-1);coverage=np.zeros(len(d),int);details=[]
    for family,parity,tr,te in folds(d,proto):
        train_y=response_values(records,tr)
        pred,params=probabilities(distances,d,family,tr,te,train_y)
        name=f"pred-{FAMILY_NAMES[family]}-{parity}.npz"
        path=outdir/name
        np.savez_compressed(path,indices=te,predictions=pred,models=MODELS)
        details.append({"source_family":FAMILY_NAMES[family],"held_parity":parity,"train_count":len(tr),"test_count":len(te),
                        "prediction_file":name,"sha256":hashlib.sha256(path.read_bytes()).hexdigest(),**params})
        y[te]=response_values(records,te)
        predictions[:,te]=pred;coverage[te]+=1
    require(np.all(coverage==1) and np.all(y>=0),"held coverage")
    results={}
    for di,domain in enumerate(DOMAINS):
        ix=np.flatnonzero(d[:,0]==di)
        scored=[score(y[ix],p[ix],d[ix,3]) for p in predictions]
        models={k:s[0] for k,s in zip(MODELS,scored)}
        ci=bootstrap(np.stack([s[1] for s in scored]),np.stack([s[2] for s in scored]),scored[0][3],d[ix,1])
        lead=models["dreamsim"];checks={}
        for k in MODELS[1:]:
            m=models[k];v=ci[k]
            checks[k]={"full_superiority":bool(v["full"][1]<0),"wrong_superiority":bool(v["wrong"] is not None and v["wrong"][1]<0),
                       "bias_noninferior":bool(lead["absolute_wrong_bias"]<=m["absolute_wrong_bias"]),
                       "tail_noninferior":bool(lead["max_directed_error"]<=m["max_directed_error"]),
                       "severe_noninferior":bool(lead["severe_recall"] is not None and m["severe_recall"] is not None and lead["severe_recall"]>=m["severe_recall"])}
        results[domain]={"groups":int(len(np.unique(d[ix,1]))),"models":models,"paired_group_intervals":ci,
                         "checks":checks,"developmental_admission":all(all(v.values()) for v in checks.values())}
    return {"domains":results,"folds":details,"developmental_admission":all(x["developmental_admission"] for x in results.values())}

def main(dest):
    dest=Path(dest)
    report={"status":"PRE_RESPONSE","human_outcome_values_read":False,"protected_outcomes_read":False,"independent_qualified":False}
    try:
        src,m,ps,lookup,proto,distances,inp=load_prescore()
        report["prescore"]=inp
        with tempfile.TemporaryDirectory() as t:
            d,rows,info=trial_design(Path(t),src,m,ps,lookup)
            (dest.parent/"design.json").write_text(json.dumps({"domains":info,"opportunities":len(d),
                "design_sha256":hashlib.sha256(np.ascontiguousarray(d,dtype="<i8").tobytes()).hexdigest()},indent=2)+"\n")
            report.update(status="DEVELOPMENT_EXPOSED",human_outcome_values_read=True)
            report.update(evaluate(d,rows,proto,distances,dest.parent))
    except Exception as e:
        report.update(status="FAILED_AFTER_RESPONSE_ACCESS" if report["human_outcome_values_read"] else "FAILED_BEFORE_RESPONSE_ACCESS",
                      exception=type(e).__name__,error=str(e)[:160])
    dest.write_text(json.dumps(report,indent=2,allow_nan=False)+"\n")
if __name__=="__main__":main(sys.argv[1])
