"""RTNet crossed repeated-choice development comparison; no clean-test access."""
import hashlib,json,tempfile
from pathlib import Path
import numpy as np
from scipy.io import loadmat
from rtnet_run import gate,source_images,read_choices,published_sample
from rtnet_source_audit import SPECS,download
from rtnet_schedule_audit import CONDITIONS
from rtnet_geometry_audit import get_mnist,idx_images,idx_labels
from rtnet_noise import bank
from rtnet_density import scores
from rtnet_resolution import MODES,states_for,fit,predict,recovery
from rtnet_choice import K,balanced_folds,metrics,repeat_consistency
from rtnet_evaluate import partitions,repeat_indices,paired_bootstrap,group_calibration

BASE="deformation_independent"
LEAD="resolution_shared"

def pair_bootstrap(loss,reader,base,n=1000):
    _,a=np.unique(reader,return_inverse=True); _,b=np.unique(base,return_inverse=True)
    na,nb=int(a.max())+1,int(b.max())+1
    num=np.zeros((na,nb)); den=np.zeros((na,nb))
    np.add.at(num,(a,b),loss); np.add.at(den,(a,b),1)
    rng=np.random.default_rng(18612)
    rw=rng.multinomial(na,np.full(na,1/na),size=n)
    bw=rng.multinomial(nb,np.full(nb,1/nb),size=n)
    out={}
    for name,w,v in (("reader",rw,np.ones_like(bw)),("base",np.ones_like(rw),bw),("crossed",rw,bw)):
        top=np.einsum("is,it,st->i",w,v,num,optimize=True)
        bot=np.einsum("is,it,st->i",w,v,den,optimize=True)
        out[name]={"valid":int((bot>0).sum()),"draws":n,
                   "delta_ci":np.quantile(top[bot>0]/bot[bot>0],[.025,.975]).tolist()}
    return out

def evaluate(y,bases,d,s,sub,visual):
    ix,reader,r,rep=(sub[k] for k in ("image","subject","response","repeat"))
    a,b,missing=repeat_indices(reader,ix,rep)
    if missing or len(a)*2!=len(ix) or not np.array_equal(ix[a],ix[b]) or not np.array_equal(reader[a],reader[b]):
        raise ValueError("incomplete pair sample")
    pi=ix[a]; pr=reader[a]; target=y[pi]
    rf=balanced_folds(pr,"reader",5); bf=balanced_folds(bases,"base",5)
    parts=list(partitions(rf,bf[pi],5))
    out={}; predictions={}; joint_losses={}
    row=np.arange(len(a))
    for mode in MODES:
        state=states_for(visual,mode)
        pp=np.full((len(a),K),np.nan); jj=np.full((len(a),K,K),np.nan); fits=[]
        for rr,bb,train,test in parts:
            train_img=bf!=bb
            counts=np.zeros((len(y),K,K),dtype=int)
            np.add.at(counts,(pi[train],r[a[train]],r[b[train]]),1)
            assert not counts[~train_img].any()
            f=fit(state[train_img],d[train_img],s[train_img],counts[train_img],mode)
            pp[test],jj[test]=predict(state[pi[test]],d[pi[test]],s[pi[test]],f)
            fits.append({"reader_fold":rr,"base_fold":bb,**f})
        if not np.isfinite(jj).all(): raise ValueError("missing joint predictions")
        p=np.empty((len(ix),K)); p[a]=pp; p[b]=pp
        m=metrics(p,y[ix],r); diag=np.trace(jj,axis1=1,axis2=2)
        joint_loss=-np.log(jj[row,r[a],r[b]])
        m.update(pair_nll=float(joint_loss.mean()),
                 pair_brier=float(((jj*jj).sum(axis=(1,2))-2*jj[row,r[a],r[b]]+1).mean()),
                 predicted_joint_agreement=float(diag.mean()),
                 predicted_joint_same_wrong=float((diag-jj[row,target,target]).mean()),
                 repeat=repeat_consistency(pp,pp,target,r[a],r[b]),
                 reader_calibration=group_calibration(p,y[ix],r,reader),
                 base_calibration=group_calibration(p,y[ix],r,bases[ix]),
                 response_order_marginals={"first":(np.bincount(r[a],minlength=K)/len(a)).tolist(),
                                           "second":(np.bincount(r[b],minlength=K)/len(b)).tolist()},
                 fold_fits=fits)
        if mode!=BASE:
            m["marginal_vs_deformation"]=paired_bootstrap(p,predictions[BASE],y[ix],r,reader,bases[ix])
            m["joint_vs_deformation"]=pair_bootstrap(joint_loss-joint_losses[BASE],pr,bases[pi])
        predictions[mode]=p; joint_losses[mode]=joint_loss; out[mode]=m
        print("PAIR_MODEL_COMPLETE",mode,m["full_nll"],m["pair_nll"],flush=True)
    q=out[LEAD]; control=out[BASE]
    criteria={"full_nll":q["full_nll"]<control["full_nll"],"wrong_nll":q["wrong_nll"]<control["wrong_nll"],
              "brier":q["brier"]<=control["brier"],"severe_recall":q["top10_recall"]>=control["top10_recall"],
              "worst_pair":q["worst_observed_pair"]["abs_error"]<=control["worst_observed_pair"]["abs_error"],
              "max_pair":q["max_pair_abs_error"]<=control["max_pair_abs_error"],
              "below_uniform_wrong":q["wrong_nll"]<np.log(7),
              **{f"joint_vs_{n}":q["pair_nll"]<out[n]["pair_nll"] for n in (BASE,"deformation_exchangeable","resolution_independent","resolution_exchangeable")}}
    return {"models":out,"pairs":len(a),"folds":len(parts),"lead_criteria":criteria,"development_success":all(criteria.values())}

def json_scalar(value):
    if isinstance(value,np.generic): return value.item()
    raise TypeError(f"Unsupported JSON value: {type(value).__name__}")

def main(output):
    gate()
    with tempfile.TemporaryDirectory() as t:
        root=Path(t); paths={}; sources={}
        for name,spec in SPECS.items(): paths[name],sources[name]=download(root,name,*spec)
        tr,sources["train_images"]=get_mnist(root,"train-images-idx3-ubyte.gz")
        tl,sources["train_labels"]=get_mnist(root,"train-labels-idx1-ubyte.gz")
        clean,labels=bank(idx_images(tr,60000),idx_labels(tl,60000))
        images,y,bases,d,s,key_map=source_images(paths)
        mat=loadmat(paths["images"])["mnist"]
        flat=np.concatenate([mat[c][0,0] for c in CONDITIONS])
        visual,stats=scores(clean,labels,images,flat)
        result={"status":"RTNET_RESOLUTION_DEVELOPMENT_ONLY","sources":sources,
                "protected_outcomes_read":False,"clean_test_images_read":False,"alphabet_synthesis_paused":True,
                "independent_qualified":False,"recovery":recovery(visual,d,s),"cohorts":{}}
        a=read_choices(paths["behavior"],key_map,y,bases,d,s)
        args=(a["subject"],s[a["image"]],a["rt"],a["confidence"],a["response"]==y[a["image"]])
        co=[published_sample(*args,apply_accuracy=v) for v in (False,True)]
        assert not np.any(co[1][0]&~co[0][0])
        for (keep,meta),n,acc in zip(co,(60,57),(0,3)):
            if (meta["included_readers"]!=n or meta["included_trials"]!=n*960 or
                meta["speed_instruction_exclusions"]!=2 or meta["confidence_floor_exclusions"]!=0 or
                meta["confidence_ceiling_exclusions"]!=2 or meta["accuracy_exclusions"]!=acc or
                meta["literal_accuracy_violations_after_speed"]!=3):
                raise ValueError("locked cohort mismatch")
            z=evaluate(y,bases,d,s,{k:v[keep] for k,v in a.items()},visual)
            z["inclusion"]=meta
            # Exact old conventional baselines use identical source/cohort/fold definitions.
            old=json.loads((Path(__file__).parent/"results/rtnet-density/rtnet-density-20261211-01/summary.json").read_text())
            for name in ("multiscale_ridge/factorial","multiscale_centroid/factorial"):
                c=old["cohorts"][meta["accuracy_policy"]]["models"][name]; q=z["models"][LEAD]
                z["lead_criteria"].update({name+"_full":q["full_nll"]<c["full_nll"],name+"_wrong":q["wrong_nll"]<c["wrong_nll"],
                   name+"_brier":q["brier"]<=c["brier"],name+"_recall":q["top10_recall"]>=c["top10_recall"],
                   name+"_worst":q["worst_observed_pair"]["abs_error"]<=c["worst_observed_pair"]["abs_error"],
                   name+"_max":q["max_pair_abs_error"]<=c["max_pair_abs_error"]})
            z["development_success"]=all(z["lead_criteria"].values())
            result["cohorts"][meta["accuracy_policy"]]=z
    output=Path(output); output.write_text(json.dumps(result,indent=2,allow_nan=False,default=json_scalar)+"\n")
    sha=hashlib.sha256(output.read_bytes()).hexdigest()
    compact={k:v for k,v in result.items() if k!="cohorts"}; compact["cohorts"]={}
    lines=["# RTNet resolution and repeat dependence — development only","","Full result SHA256: "+sha,
           "Exchangeable pair model; latent states not established biological mechanisms. No independent qualification."]
    keys=("full_nll","wrong_nll","brier","pair_nll","pair_brier","observed_error","predicted_error","top10_recall","top10_error_coverage",
          "worst_observed_pair","max_pair_abs_error","repeat","predicted_joint_agreement","predicted_joint_same_wrong","response_order_marginals")
    for name,z in result["cohorts"].items():
        c={k:v for k,v in z.items() if k!="models"}; c["models"]={}; compact["cohorts"][name]=c
        lines.extend(["","## "+name,"","| Model | Full NLL | Wrong NLL | Pair NLL | Recall | Max pair error |",
                      "|---|---:|---:|---:|---:|---:|"])
        for m,v in z["models"].items():
            entry={k:v[k] for k in keys}
            for k in ("marginal_vs_deformation","joint_vs_deformation"):
                if k in v: entry[k]=v[k]
            entry["boundary_fits"]=sum(f["boundary"] for f in v["fold_fits"])
            entry["min_fisher_eigenvalue"]=min(min(f["fisher_eigenvalues"]) for f in v["fold_fits"])
            for k in ("gate_easy","gate_difficult","rho"):
                if k in v["fold_fits"][0]: entry["mean_"+k]=float(np.mean([f[k] for f in v["fold_fits"]]))
            c["models"][m]=entry
            lines.append(f"| {m} | {v['full_nll']:.6f} | {v['wrong_nll']:.6f} | {v['pair_nll']:.6f} | {v['top10_recall']:.3f} | {v['max_pair_abs_error']:.6f} |")
        lines.extend(["","Fixed lead success: "+str(z["development_success"])])
    compact["result_sha256"]=sha
    (output.parent/"summary.json").write_text(json.dumps(compact,indent=2,allow_nan=False,default=json_scalar)+"\n")
    (output.parent/"REPORT.md").write_text("\n".join(lines)+"\n")
    print("RESULT_SHA256",sha)

if __name__=="__main__":
    import sys
    main(sys.argv[1])
