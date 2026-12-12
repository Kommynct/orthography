"""E6 contextual shape-choice development; no independent qualification."""
import csv
import hashlib
import io
import json
import re
import sys
import tempfile
import zipfile
from collections import Counter
from pathlib import Path

import numpy as np
from PIL import Image
from scipy.optimize import minimize
from scipy.special import logsumexp, softmax

from geometry_observer import optical_distances
from loaiza_design_audit import design_rows, MISSING
from recognition_source_followup import download

ROOT=Path(__file__).parent
SOURCE=ROOT/"results/recognition-source/recognition-source-20261212-06"
PRIOR=ROOT/"results/recognition-source/recognition-source-20261212-05/source.json"
MODELS=("intercept","task","geometry","task_geometry","target_loss","binding","shuffled_binding")
COMPARATORS=("task","task_geometry","target_loss","shuffled_binding")
CUES=("no-cue","1 retro-cue\n(focus)","2 retro-cues\n(switch)")
FAMILIES=("abstract","concrete")
N=504
SEED=186
NF=5
OUTCOME_ACCESS_STARTED=False

def integer(s):
    if not re.fullmatch(r"[+-]?\d+(?:\.0+)?",str(s)):raise ValueError("noninteger design/response")
    return int(float(s))

def fold(kind,x):
    return int.from_bytes(hashlib.sha256((kind+":"+str(x)).encode()).digest()[:8],"big")%NF

def normalize_design(path):
    rows=[];keys=set();groups=Counter();pairs=Counter();cue_mismatch=0
    for r in design_rows(path):
        if r["block"]!="test":continue
        fam=FAMILIES.index(r["ltmCond"]);cue=CUES.index(r["retroCueCond"])
        n=integer(r["setSize"]);order=integer(r["blockOrder"]);trial=integer(r["trial"])
        if not 2<=n<=9 or order not in (1,2) or not 1<=trial<=150:raise ValueError("schedule domain")
        if integer(r["RI"])!=(3500 if cue==2 else 2250):raise ValueError("delay mapping")
        ids=tuple(integer(r[k]) for k in ("test_1targ","test_2lure","test_3new"))
        study=[integer(r[f"study_shapes{i}"]) for i in range(1,n+2)]
        if len(set(study))!=n+1 or not all(0<=x<N for x in study):raise ValueError("study identity domain")
        if ids[0] not in study[:n] or ids[1] not in study[:n] or ids[2]!=study[n] or len(set(ids))!=3:
            raise ValueError("offer membership")
        if any(r.get(f"study_shapes{i}","") not in MISSING for i in range(n+2,11)):raise ValueError("study array tail")
        ti,li=study.index(ids[0]),study.index(ids[1])
        color=float(r["test_col"]);target_color=float(r[f"study_colors{ti+1}"])
        if not np.isfinite(color) or not np.isclose(color,target_color,rtol=0,atol=1e-8):raise ValueError("cue color mismatch")
        a,b=(integer(r[k]) for k in ("retroCueItem1","retroCueItem2"))
        prev=integer(r["lure_cued1"])
        if cue==0:
            if (a,b)!=(-1,-1) or prev!=-1:raise ValueError("no-cue mapping")
        elif cue==1:
            if (a,b)!=(ti,-1) or prev!=-1:raise ValueError("focus mapping")
        elif not (0<=a<n and a!=ti and b==ti and prev in (0,1) and (prev!=1 or a==li) and (n!=2 or prev==1)):
            raise ValueError("switch mapping")
        actual_prev=int(cue==2 and a==li)
        cue_mismatch+=int(cue==2 and prev!=actual_prev)
        neighbor=integer(r["lure_neighbor"])
        if neighbor not in (0,1):raise ValueError("neighbor label")
        key=(r["ID"],order,trial)
        if key in keys:raise ValueError("duplicate retained trial")
        keys.add(key);groups[r["ID"]]+=1
        for j in ids[1:]:pairs[(fam,ids[0],j)]+=1
        rows.append((key,fam,cue,n,order,neighbor,actual_prev,*ids))
    if cue_mismatch!=1308:raise ValueError("frozen source cue-label discrepancy")
    if len(rows)!=18000 or len(groups)!=60 or set(groups.values())!={300}:raise ValueError("frozen cohort")
    if Counter(r[2] for r in rows)!={0:6000,1:6000,2:6000}:raise ValueError("cue schedule")
    hist=Counter(pairs.values())
    if hist!={1:33430,2:1238,3:30,4:1}:raise ValueError("frozen offer opportunities")
    reader={k:i for i,k in enumerate(sorted(groups))}
    records=np.asarray([[reader[r[0][0]],fold("loaiza-reader",r[0][0]),*r[1:]] for r in rows],dtype=int)
    return records,[r[0] for r in rows],{"readers":len(groups),"test_rows":len(rows),"pair_offer_histogram":dict(hist),
        "source_cue_assignment_label_disagreements":cue_mismatch,"cue_feature":"realized earlier cue position","source_only_design_validated":True,"reader_identifiers_exported":False}

def normalize_response(response,bits,ids):
    if response in MISSING:
        if not (all(v in MISSING for v in bits) or all(integer(v)==0 for v in bits)):raise ValueError("omission coding")
        return 3
    val=integer(response)
    if val not in ids:raise ValueError("choice outside offered ids")
    j=ids.index(val)
    if [integer(v) for v in bits]!=[int(i==j) for i in range(3)]:raise ValueError("recall indicators disagree")
    return j

def load_outcomes(path,design,keys):
    result=[]
    with path.open(encoding="utf-8-sig",newline="") as f:
        reader=csv.reader(f);h=next(reader)
        columns={k:h.index(k) for k in ("ID","blockOrder","trial","block","response","recall_targ","recall_lure","recall_new")}
        for vals in reader:
            if vals[columns["block"]]!="test":continue
            i=len(result)
            if i>=len(keys):raise ValueError("extra outcome row")
            key=(vals[columns["ID"]],integer(vals[columns["blockOrder"]]),integer(vals[columns["trial"]]))
            if key!=keys[i]:raise ValueError("outcome/design order")
            result.append(normalize_response(vals[columns["response"]],
                [vals[columns[k]] for k in ("recall_targ","recall_lure","recall_new")],
                tuple(design[i,8:11])))
    if len(result)!=len(design):raise ValueError("incomplete outcomes")
    return np.asarray(result,dtype=int)

def asset_geometry(archive):
    manifest=json.loads((SOURCE/"e6-image-manifest.json").read_text())
    spec=json.loads((SOURCE/"source.json").read_text())
    if hashlib.sha256((SOURCE/"e6-image-manifest.json").read_bytes()).hexdigest()!=spec["archive"]["image_manifest_sha256"]:
        raise ValueError("asset manifest mismatch")
    matrices=[];reports=[]
    with zipfile.ZipFile(archive) as z:
        for family in ("abst","conc"):
            by={v["number"]:v for v in manifest if v["condition"]==family}
            masks={};coverage=[];edges=[]
            for idx in range(N):
                m=by[idx+1];b=z.read(m["path"])
                if hashlib.sha256(b).hexdigest()!=m["sha256"]:raise ValueError("image hash")
                with Image.open(io.BytesIO(b)) as im:
                    if im.mode!="RGBA" or im.size!=(148,148):raise ValueError("asset raster")
                    a=np.asarray(im.getchannel("A"),dtype=np.float32)/255
                    aperture=1-a
                    if not (aperture.min()<.05 and aperture.max()>.95 and .001<aperture.mean()<.999):
                        raise ValueError("nontrivial alpha aperture required")
                    coverage.append(float(aperture.mean()))
                    edges.append(float(np.mean(np.concatenate((aperture[0],aperture[-1],aperture[:,0],aperture[:,-1])))))
                    m90=Image.fromarray(np.rint(aperture*255).astype(np.uint8)).resize((90,90),Image.Resampling.LANCZOS)
                    masks[str(idx)]=np.asarray(m90,dtype=np.float32)/255
            d=optical_distances(masks,labels=[str(i) for i in range(N)])
            if d.shape!=(N,N) or not np.allclose(d,d.T):raise ValueError("geometry dimensions")
            matrices.append(d)
            reports.append({"family":family,"n":len(masks),"native_pixels":148,"proxy_pixels":90,
                "aperture_fraction_quantiles":np.quantile(coverage,[0,.25,.5,.75,1]).tolist(),
                "aperture_edge_fraction_quantiles":np.quantile(edges,[0,.5,1]).tolist(),
                "distance_quantiles":np.quantile(d[np.triu_indices(N,1)],[0,.05,.5,.95,1]).tolist()})
    return np.stack(matrices),reports

def task_design(d):
    # Columns: reader index, reader fold, family, cue, n, order, neighbor, prior lure, target/lure/new.
    return np.column_stack((np.ones(len(d)),d[:,2]==0,d[:,3]==1,d[:,3]==2,
                           (d[:,4]-4)/3,d[:,5]-1,d[:,6],d[:,7]))

def distance_arrays(d,mat,perm=None):
    ids=d[:,8:11] if perm is None else perm[d[:,8:11]]
    return mat[d[:,2,None,None],ids[:,:,None],ids[:,None,:]]

def shuffle_ids():
    folds=np.array([fold("loaiza-shape",i) for i in range(N)])
    p=np.arange(N);rng=np.random.default_rng(SEED)
    for f in range(NF):
        i=np.flatnonzero(folds==f);p[i]=rng.permutation(i)
    if not np.array_equal(folds[p],folds):raise ValueError("shuffle crossed source folds")
    return p

def penalty(b):
    return .5*float(np.square(b[1:]).sum())

def direct_prob(x,d,flat,geom):
    b=flat[:x.shape[1]*2].reshape(x.shape[1],2)
    z=np.column_stack((np.zeros(len(x)),x@b))
    if geom:z-=flat[-1]*d[:,0,:]
    return softmax(z,axis=1)

def direct_loss(flat,x,d,y,geom):
    b=flat[:x.shape[1]*2].reshape(x.shape[1],2)
    z=np.column_stack((np.zeros(len(x)),x@b))
    if geom:z-=flat[-1]*d[:,0,:]
    lp=z-logsumexp(z,axis=1,keepdims=True)
    err=np.exp(lp)-y
    g=x.T@err[:,1:];g[1:]+=b[1:]
    grad=g.ravel()
    if geom:grad=np.r_[grad,-np.sum(err*d[:,0,:])]
    return -float(np.sum(y*lp))+penalty(b),grad

def mixture_parts(x,d,flat,nstates):
    b=flat[:-1].reshape(x.shape[1],nstates-1)
    beta=flat[-1]
    w=softmax(np.column_stack((np.zeros(len(x)),x@b)),axis=1)
    q=np.full((len(x),nstates,3),1/3,dtype=float)
    q[:,:nstates-1,:]=softmax(-beta*d[:,:nstates-1,:],axis=2)
    p=np.einsum("ns,nsj->nj",w,q)
    return p,w,q,b

def mixture_loss(flat,x,d,y,nstates):
    p,w,q,b=mixture_parts(x,d,flat,nstates)
    if np.any(p<=0):raise ValueError("nonpositive likelihood")
    posterior=w[:,:,None]*q/p[:,None,:]
    weighted=posterior*y[:,None,:]
    g=x.T@(w-weighted.sum(axis=2))[:,1:]
    g[1:]+=b[1:]
    dd=d[:,:nstates-1,:]
    expected=(q[:,:nstates-1,:]*dd).sum(axis=2)
    gb=np.sum(weighted[:,:nstates-1,:]*(dd-expected[:,:,None]))
    return -float(np.sum(y*np.log(p)))+penalty(b),np.r_[g.ravel(),gb]

def fitted(x,d,y,model,fixed_beta=None):
    mix=model in ("binding","shuffled_binding","target_loss")
    geom=model in ("geometry","task_geometry")
    states=2 if model=="target_loss" else 3
    if mix:
        size=x.shape[1]*(states-1)+1
        init=np.zeros(size);init[-1]=4.0 if fixed_beta is None else fixed_beta
        bounds=[(None,None)]*(size-1)+[(0,24) if fixed_beta is None else (fixed_beta,fixed_beta)]
        fun=lambda p:mixture_loss(p,x,d,y,states)
    else:
        size=x.shape[1]*2+int(geom);init=np.zeros(size)
        bounds=[(None,None)]*size
        if geom:bounds[-1]=(0,24)
        fun=lambda p:direct_loss(p,x,d,y,geom)
    r=minimize(fun,init,jac=True,bounds=bounds,method="L-BFGS-B",
               options={"maxiter":250,"ftol":1e-10,"gtol":1e-6})
    if not r.success or not np.isfinite(r.fun) or not np.isfinite(r.x).all():
        raise RuntimeError("fixed likelihood fit failed: "+model)
    return r.x,{"objective":float(r.fun),"iterations":int(r.nit),
                  "beta":float(r.x[-1]) if mix or geom else None}

def predict(x,d,p,model):
    if model in ("binding","target_loss","shuffled_binding"):
        out,w,_,_=mixture_parts(x,d,p,2 if model=="target_loss" else 3)
        return out,w.mean(axis=0).tolist()
    return direct_prob(x,d,p,model in ("geometry","task_geometry")),None

def recovery():
    rng=np.random.default_rng(SEED)
    n=30000;x=np.column_stack((np.ones(n),rng.uniform(-1,1,n)))
    points=rng.normal(size=(n,3,3))
    d=np.linalg.norm(points[:,:,None,:]-points[:,None,:,:],axis=3)
    truth=np.array([-1.3,-.7,.45,-.4,4.])
    prob,_,_,_=mixture_parts(x,d,truth,3)
    # Probability-level recovery isolates optimization/identifiability; sampled recovery checks finite N.
    exact,_=fitted(x,d,prob,"binding")
    sampled=(rng.random(n)[:,None]>np.cumsum(prob,axis=1)).sum(axis=1)
    onehot=np.eye(3)[sampled]
    est,_=fitted(x,d,onehot,"binding")
    exact_err=float(np.max(np.abs(exact-truth)));sample_err=float(abs(est[-1]-truth[-1]))
    if exact_err>.15 or sample_err>1.0:raise ValueError("synthetic mixture recovery")
    return {"true_beta":4.,"expected_probability_fit":exact.tolist(),"sampled_fit":est.tolist(),
        "expected_max_parameter_error":exact_err,"sampled_beta_error":sample_err,"passed":True}

def choose_design(x,model):
    return x[:,:1] if model in ("intercept","geometry") else x

def evaluate_folds(d,y,dm,ds):
    x=task_design(d)
    idfold=np.array([fold("loaiza-shape",i) for i in range(N)])
    masks=np.bitwise_or.reduce(1<<idfold[d[:,8:11]],axis=1)
    rf=d[:,1];p={m:np.full((len(d),4),np.nan) for m in MODELS}
    assigned=np.zeros(len(d),int);diagnostics=[];profile=None
    for reader_fold in range(NF):
        for mask in sorted(set(masks)):
            test=(rf==reader_fold)&(masks==mask)
            if not np.any(test):continue
            train=(rf!=reader_fold)&((masks&mask)==0)
            if np.sum(train)<100 or set(d[train,0])&set(d[test,0]) or set(d[train,8:11].ravel())&set(d[test,8:11].ravel()):
                raise ValueError("held reader/shape leakage or support")
            assigned[test]+=1
            responded=train&(y!=3)
            if len(set(y[responded]))!=3:raise ValueError("training response support")
            yt=np.eye(3)[y[responded]]
            # Omission model common to all comparisons; conditional cells are frozen design variables.
            reject=np.zeros(np.sum(test));te=d[test]
            for fam in range(2):
                for cue in range(3):
                    a=train&(d[:,2]==fam)&(d[:,3]==cue)
                    if not np.any(a):a=train
                    reject[(te[:,2]==fam)&(te[:,3]==cue)]=(np.sum(y[a]==3)+.5)/(np.sum(a)+1)
            diag={"reader_fold":reader_fold,"held_shape_fold_mask":int(mask),"train":int(train.sum()),
                  "test":int(test.sum()),"train_responded":int(responded.sum()),"models":{}}
            for model in MODELS:
                xx=choose_design(x,model);dd=ds if model=="shuffled_binding" else dm
                params,info=fitted(xx[responded],dd[responded],yt,model)
                pr,w=predict(xx[test],dd[test],params,model)
                pred=np.column_stack((pr*(1-reject[:,None]),reject))
                if np.any(pred<=0) or not np.allclose(pred.sum(axis=1),1):raise ValueError("probability support")
                p[model][test]=pred
                info["mean_latent_weights"]=w
                diag["models"][model]=info
                if model=="binding" and profile is None:
                    profile={"reader_fold":reader_fold,"held_shape_fold_mask":int(mask),
                             "free_fit":info["objective"],"fixed":[{"beta":b,"objective":fitted(xx[responded],dd[responded],yt,model,b)[1]["objective"]} for b in (.5,1,2,4,8,16)]}
            diagnostics.append(diag)
    if not np.all(assigned==1) or any(not np.isfinite(v).all() for v in p.values()):raise ValueError("incomplete crossed predictions")
    return p,diagnostics,profile

def vectors(y,p):
    r=np.arange(len(y))
    nll=-np.log(p[r,y])
    brier=np.square(p).sum(axis=1)-2*p[r,y]+1
    wrong=(y==1)|(y==2)
    wp=p[:,1:3]/p[:,1:3].sum(axis=1,keepdims=True)
    wnll=np.zeros(len(y));wbrier=np.zeros(len(y))
    wnll[wrong]=-np.log(wp[wrong,y[wrong]-1])
    wbrier[wrong]=np.square(wp[wrong]).sum(axis=1)-2*wp[wrong,y[wrong]-1]+1
    return nll,brier,wnll,wbrier,wrong,p[:,1:3].sum(axis=1)

def metrics(d,y,p,detail=True):
    n,b,wn,wb,w,pr=vectors(y,p)
    ans={"n":len(y),"full_nll":float(n.mean()),"full_brier":float(b.mean()),
         "wrong_nll":float(wn[w].mean()) if np.any(w) else None,"wrong_brier":float(wb[w].mean()) if np.any(w) else None,
         "observed_wrong":float(w.mean()),"predicted_wrong":float(pr.mean()),
         "absolute_wrong_bias":float(abs(w.mean()-pr.mean())),
         "observed_roles":np.bincount(y,minlength=4).astype(float).__truediv__(len(y)).tolist(),
         "predicted_roles":p.mean(axis=0).tolist()}
    if not detail:return ans
    cells=[]
    for fam in range(2):
        for cue in range(3):
            for lo,hi in ((2,3),(4,5),(6,9)):
                mask=(d[:,2]==fam)&(d[:,3]==cue)&(d[:,4]>=lo)&(d[:,4]<=hi)
                if np.sum(mask)<20:continue
                for role in (1,2):
                    obs=float(np.mean(y[mask]==role));pred=float(np.mean(p[mask,role]))
                    cells.append({"family":FAMILIES[fam],"cue":cue,"set_size":[lo,hi],"role":role,"n":int(mask.sum()),
                                  "observed":obs,"predicted":pred,"abs_error":abs(obs-pred)})
    bins={}
    for role in (1,2):
        bins[str(role)]=[{"n":len(i),"observed":float(np.mean(y[i]==role)),"predicted":float(np.mean(p[i,role])),
                          "min":float(np.min(p[i,role])),"max":float(np.max(p[i,role]))}
                         for i in np.array_split(np.argsort(p[:,role],kind="stable"),5)]
    ans.update(max_condition_role_error=max(v["abs_error"] for v in cells),condition_role_cells=cells,risk_bins=bins)
    return ans

def bootstrap(d,y,p):
    rng=np.random.default_rng(SEED);g=d[:,0];t=d[:,8];ng=len(set(g))
    v={m:vectors(y,p[m]) for m in MODELS};l=v["binding"];w=l[4]
    all_vals={m:[] for m in COMPARATORS}
    for _ in range(400):
        a=rng.multinomial(ng,np.full(ng,1/ng));b=rng.multinomial(N,np.full(N,1/N))
        wt=a[g]*b[t];total=wt.sum();tw=wt@w
        if total==0 or tw==0:continue
        for m in COMPARATORS:
            r=v[m]
            all_vals[m].append([wt@(l[0]-r[0])/total,wt@(l[1]-r[1])/total,wt@(l[2]-r[2])/tw,
                wt@(l[3]-r[3])/tw,abs(wt@(l[5]-w)/total)-abs(wt@(r[5]-w)/total)])
    names=("full_nll","full_brier","wrong_nll","wrong_brier","absolute_wrong_bias")
    return {m:{k:np.quantile(np.asarray(v)[:,i],[.025,.975]).tolist() for i,k in enumerate(names)} for m,v in all_vals.items()}

def main(output):
    global OUTCOME_ACCESS_STARTED
    files={v["public_file_id"]:v for v in json.loads(PRIOR.read_text())["paths"]["files"]}
    rec=recovery()
    with tempfile.TemporaryDirectory() as t:
        root=Path(t)
        path=download(files["z7nc8"],root);archive=download(files["b26tw"],root)
        d,keys,source=normalize_design(path)
        mat,geometry=asset_geometry(archive)
        dm=distance_arrays(d,mat);ds=distance_arrays(d,mat,shuffle_ids())
        # No human choice values have been interpreted before these design and geometry checks.
        OUTCOME_ACCESS_STARTED=True
        y=load_outcomes(path,d,keys)
    p,folds,profile=evaluate_folds(d,y,dm,ds)
    overall={m:metrics(d,y,v) for m,v in p.items()}
    by_family={FAMILIES[f]:{m:metrics(d[d[:,2]==f],y[d[:,2]==f],v[d[:,2]==f],False) for m,v in p.items()} for f in range(2)}
    ci=bootstrap(d,y,p);lead=overall["binding"];checks={}
    betas=[v["models"]["binding"]["beta"] for v in folds]
    for m in COMPARATORS:
        base=overall[m]
        c={k:bool(lead[k]<base[k]) for k in ("full_nll","wrong_nll","full_brier","wrong_brier","absolute_wrong_bias","max_condition_role_error")}
        c.update(full_nll_ci=bool(ci[m]["full_nll"][1]<0),wrong_nll_ci=bool(ci[m]["wrong_nll"][1]<0),
                 no_beta_boundary=all(.00001<b<23.99999 for b in betas),recovery_passed=rec["passed"])
        checks[m]={"checks":c,"passed":all(c.values())}
    result={"status":"LOAIZA_BINDING_DEVELOPMENT_EXPOSED","source":source,"geometry":geometry,"synthetic_recovery":rec,
            "overall":overall,"by_family":by_family,"paired_intervals":ci,"folds":folds,"binding_profile":profile,
            "lead_checks":checks,"development_lead_admitted":all(v["passed"] for v in checks.values()),
            "individual_directed_pair_tail_identifiable":False,"independent_qualified":False,
            "protected_outcomes_read":False,"retained_cohort_conditioned":True}
    Path(output).write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")

if __name__=="__main__":main(sys.argv[1])
