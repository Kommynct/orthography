"""Human ambiguity feature learning, fixed source-matched MLP and RTNet transfer."""
import hashlib,json,tempfile
from pathlib import Path
import numpy as np
from scipy.ndimage import gaussian_filter
from scipy.special import softmax,expit,logsumexp
from scipy.io import loadmat
import pyarrow.parquet as pq
from ambiguity_lineage import HF,HF_BASE,REV,SOFT,verified
from rtnet_geometry_audit import get_mnist,idx_images,idx_labels
from rtnet_noise import bank,background,pool,recover,simulate,RANGES
from rtnet_density import blocks,scores
from rtnet_density_run import evaluate,compare
from rtnet_resolution_run import json_scalar
from rtnet_source_audit import SPECS,download
from rtnet_schedule_audit import CONDITIONS
from rtnet_run import gate,source_images,read_choices,published_sample,sample_summary
from rtnet_choice import balanced_folds
from soft_digits_transfer import read_design,read_eligible,weighted_density,LINEAGE,LINEAGE_SHA,TRAIN_IMAGE_SHA,TRAIN_LABEL_SHA

MODELS={"hard_noise":("original",True,False),
        "mode_noise":("majority",True,False),
        "soft_noise":("weighted",True,False),
        "soft_equal_noise":("equal",True,False),
        "soft_clean":("weighted",False,False),
        "soft_uncertainty_noise":("weighted",True,True)}
LEAD="soft_noise_mlp_bias/factorial"
CONTROLS=("hard_noise_mlp_bias/factorial","mode_noise_mlp_bias/factorial",
          "deformation_bias/factorial","density_14_bias/factorial","density_7_bias/factorial",
          "matched_original_density14_bias/factorial","soft_weighted_density14_bias/factorial")
SEED=186231
WIDTH=96
EPOCHS=35
BATCH=128
LR=.002
L2=.0001

def features(x):
    z=gaussian_filter(np.asarray(x,dtype=np.float32),(0,.7,.7))
    return blocks(z,14).reshape(len(z),-1)

def views(clean,seed):
    rng=np.random.default_rng(seed)
    a=[clean]
    for span in RANGES:
        v=simulate(clean,span,rng)
        a.append(recover(v,np.full(len(v),span/2),np.full(len(v),span)))
    return np.concatenate([features(v) for v in a])

def init(dim,seed,width=WIDTH):
    rng=np.random.default_rng(seed)
    return [rng.normal(0,np.sqrt(2/(dim+width)),(dim,width)).astype(np.float32),
            np.zeros(width,np.float32),
            rng.normal(0,np.sqrt(2/(width+13)),(width,13)).astype(np.float32),
            np.zeros(13,np.float32)]

def forward(params,x):
    w,b,v,c=params
    h=np.tanh(x@w+b)
    return h,h@v+c

def loss_grad(params,x,target,u,clean,aux):
    w,b,v,c=params
    h,z=forward(params,x)
    p=softmax(z[:,:11],axis=1)
    loss=float(np.mean(logsumexp(z[:,:11],axis=1)-(target*z[:,:11]).sum(axis=1)))
    dz=np.zeros_like(z)
    dz[:,:11]=(p-target)/len(x)
    if aux and np.any(clean):
        r=expit(z[clean,11:])
        diff=r-u[clean]
        # Fixed .25 times mean squared error, over clean rows only.
        loss+=float(.25*np.mean(diff**2))
        dz[clean,11:]=(.25/len(r))*diff*r*(1-r)
    dh=(dz@v.T)*(1-h*h)
    grad=[x.T@dh+L2*w,dh.sum(axis=0),h.T@dz+L2*v,dz.sum(axis=0)]
    loss+=float(.5*L2*((w*w).sum()+(v*v).sum()))
    return loss,grad

def fit(x,target,u,clean,aux,seed,epochs=EPOCHS,width=WIDTH):
    x=np.asarray(x,np.float32); target=np.asarray(target,np.float32); u=np.asarray(u,np.float32)
    center=float(x.mean()); scale=max(float(x.std()),1e-5)
    x=(x-center)/scale
    params=init(x.shape[1],seed,width)
    m=[np.zeros_like(v) for v in params]; v=[np.zeros_like(a) for a in params]
    rng=np.random.default_rng(seed+1); step=0
    for ep in range(epochs):
        order=rng.permutation(len(x))
        for i in range(0,len(x),BATCH):
            ix=order[i:i+BATCH]; step+=1
            _,g=loss_grad(params,x[ix],target[ix],u[ix],clean[ix],aux)
            for j in range(len(params)):
                m[j]=.9*m[j]+.1*g[j]; v[j]=.999*v[j]+.001*g[j]**2
                params[j]-=LR*(m[j]/(1-.9**step))/(np.sqrt(v[j]/(1-.999**step))+1e-8)
    value,_=loss_grad(params,x,target,u,clean,aux)
    if not np.isfinite(value) or not all(np.isfinite(p).all() for p in params): raise ValueError("nonfinite fit")
    return params,center,scale,{"epochs":epochs,"steps":step,"final_objective":value,
                                "parameter_count":sum(p.size for p in params)}

def predict(model,x):
    p,mean,scale,_=model
    h,z=forward(p,(x-mean)/scale)
    if not np.isfinite(z).all(): raise ValueError("nonfinite sensory logits")
    return z

def fit_models(clean,targets,u,seed):
    noisy=views(clean,seed)
    clean_features=features(clean)
    repeated=np.tile(clean_features,(3,1))
    # Equal number of updates in all contrasts; clean-only control repeats
    # the same source images instead of synthetic degraded views.
    flags=np.r_[np.ones(len(clean),bool),np.zeros(2*len(clean),bool)]
    out={}
    for name,(label,noise,aux) in MODELS.items():
        out[name]=fit(noisy if noise else repeated,np.tile(targets[label],(3,1)),
                      np.tile(u,(3,1)),flags,aux,seed)
    return out

def clean_metrics(z,truth,y,u):
    p=.99*softmax(z[:,:11],axis=1)+.01/11
    obs=np.stack([truth[y==k].mean(axis=0) for k in range(10)])
    pre=np.stack([p[y==k].mean(axis=0) for k in range(10)])
    mask=np.ones((10,11),bool); mask[np.arange(10),np.arange(10)]=False
    return {"composition_cross_entropy":float(np.mean(-(truth*np.log(p)).sum(axis=1))),
            "composition_brier":float(np.mean(((p-truth)**2).sum(axis=1))),
            "max_directed_ambiguity_error":float(np.max(np.abs(obs-pre)[mask])),
            "rejection_mse":float(np.mean((p[:,10]-truth[:,10])**2)),
            "uncertainty_head_mse":np.mean((expit(z[:,11:])-u)**2,axis=0).tolist(),
            "observed_ambiguity":obs.tolist(),"predicted_ambiguity":pre.tolist()}

def crossfit(ids,x,labels,targets,u):
    folds=balanced_folds(ids,"soft-digit-original",5)
    pred={k:np.full((len(x),13),np.nan,np.float32) for k in MODELS}
    fits={k:[] for k in MODELS}
    for k in range(5):
        test=folds==k; train=~test
        mods=fit_models(x[train],{n:t[train] for n,t in targets.items()},u[train],SEED+k)
        q=features(x[test])
        for n,m in mods.items():
            pred[n][test]=predict(m,q); fits[n].append(m[3])
        print("MLP_SOURCE_FOLD",k,flush=True)
    if any(not np.isfinite(v).all() for v in pred.values()): raise ValueError("incomplete source predictions")
    out={}
    for n,z in pred.items():
        m=clean_metrics(z,targets["weighted"],labels,u)
        if not MODELS[n][2]: m.pop("uncertainty_head_mse")
        m["fits"]=fits[n]; out[n]=m
    return out

def main(output):
    gate()
    if hashlib.sha256(LINEAGE.read_bytes()).hexdigest()!=LINEAGE_SHA: raise ValueError("lineage audit changed")
    output=Path(output)
    result={"status":"SOFT_DIGITS_LEARNED_REPRESENTATION_DEVELOPMENT_ONLY","protected_outcomes_read":False,
            "clean_test_images_read":False,"alphabet_synthesis_paused":True,"independent_qualified":False,
            "synthetic_degradation_is_approximation":True,"hidden_parameter_identifiability":"Not identifiable up to hidden-unit permutations; evaluate predictions, not biological parameters.",
            "sources":{},"cohorts":{}}
    with tempfile.TemporaryDirectory() as td:
        root=Path(td); src=result["sources"]
        tr,src["train_images"]=get_mnist(root,"train-images-idx3-ubyte.gz")
        tl,src["train_labels"]=get_mnist(root,"train-labels-idx1-ubyte.gz")
        if src["train_images"]["sha256"]!=TRAIN_IMAGE_SHA or src["train_labels"]["sha256"]!=TRAIN_LABEL_SHA:
            raise ValueError("original training hash")
        native=idx_images(tr,60000); labels=idx_labels(tl,60000)
        name="image_level.parquet"; size,digest=SOFT[name]
        fp=verified(root,name,f"{HF_BASE}/datasets/{HF}/resolve/{REV}/{name}",size,digest)
        src["soft_digits"]={"revision":REV,"bytes":size,"sha256":digest}
        pf=pq.ParquetFile(fp)
        ids,rows,admission=read_design(pf,native,labels)
        ids,x,y0,targets,u=read_eligible(pf,ids,rows,native,labels)
        result["admission"]=admission
        result["held_source"]=crossfit(ids,x,y0,targets,u)
        output.with_name("held-source.json").write_text(json.dumps(result["held_source"],indent=2,allow_nan=False)+"\n")
        models=fit_models(x,targets,u,SEED+5)
        result["full_source_fits"]={n:v[3] for n,v in models.items()}
        paths={}
        for name,spec in SPECS.items(): paths[name],src[name]=download(root,name,*spec)
        images,y,bases,d,s,key_map=source_images(paths)
        m=loadmat(paths["images"])["mnist"]
        flat=np.concatenate([m[c][0,0] for c in CONDITIONS])
        mean,span,_=background(flat)
        q=features(recover(pool(images),mean,span))
        conventional,_=scores(*bank(native,labels),images,flat)
        visual={k:conventional[k] for k in ("deformation_exemplar","deformation_bias","density_14_bias","density_7_bias")}
        den=weighted_density(x,targets,images,flat)
        visual.update({"matched_original_density14_bias":den["original"],"soft_weighted_density14_bias":den["weighted"]})
        for n,model in models.items():
            # Only actually offered 1..8 logits, no target or clean query input.
            visual[n+"_mlp_bias"]=predict(model,q)[:,1:9]
        result["sensory_top1"]={n:float(np.mean(v.argmax(axis=1)==y)) for n,v in visual.items()}
        a=read_choices(paths["behavior"],key_map,y,bases,d,s)
        args=(a["subject"],s[a["image"]],a["rt"],a["confidence"],a["response"]==y[a["image"]])
        for apply,n,acc in ((False,60,0),(True,57,3)):
            keep,meta=published_sample(*args,apply_accuracy=apply)
            if (meta["included_readers"]!=n or meta["included_trials"]!=n*960 or
                meta["speed_instruction_exclusions"]!=2 or meta["accuracy_exclusions"]!=acc or
                meta["literal_accuracy_violations_after_speed"]!=3 or meta["confidence_floor_exclusions"]!=0 or
                meta["confidence_ceiling_exclusions"]!=2): raise ValueError("locked cohort mismatch")
            sub={k:v[keep] for k,v in a.items()}
            z=evaluate(images,y,bases,d,s,sub,visual)
            z["legacy_density_lead_criteria"]=z.pop("lead_criteria")
            z["legacy_density_development_success"]=z.pop("development_success")
            z["legacy_density_lead"]=z.pop("lead")
            z["lead"]=LEAD; z["lead_criteria"]={k:compare(z["models"][LEAD],z["models"][k]) for k in CONTROLS}
            ci=z["models"][LEAD]["paired_vs_deformation"]["crossed"]
            z["crossed_improvement_vs_deformation"]={k:ci[k+"_delta_ci"][1]<0 for k in ("full_nll","wrong_nll")}
            z["development_success"]=bool(all(all(v.values()) for v in z["lead_criteria"].values())
                and z["models"][LEAD]["wrong_nll"]<np.log(7)
                and all(z["crossed_improvement_vs_deformation"].values()))
            z.update(inclusion=meta,sample_summary=sample_summary(sub,y,d,s))
            result["cohorts"][meta["accuracy_policy"]]=z
    output.write_text(json.dumps(result,indent=2,allow_nan=False,default=json_scalar)+"\n")
    digest=hashlib.sha256(output.read_bytes()).hexdigest()
    lines=["# Learned human ambiguity representation — development only","",
           "Same eligible source and fixed architecture; labels, physical approximation and auxiliary uncertainty ablations. No independent qualification.",
           "",f"Full SHA256: {digest}","","## Held Soft-digits original images","",
           "| Model | Composition CE | Brier | Max ambiguity error | Reject MSE |","|---|---:|---:|---:|---:|"]
    for n,m in result["held_source"].items():
        lines.append(f"| {n} | {m['composition_cross_entropy']:.6f} | {m['composition_brier']:.6f} | {m['max_directed_ambiguity_error']:.6f} | {m['rejection_mse']:.6f} |")
    keys=("full_nll","wrong_nll","brier","observed_error","predicted_error","top10_recall","top10_error_coverage",
          "worst_observed_pair","max_pair_abs_error","directional_asymmetry_mae","zero_observed_expected_errors","repeat",
          "reader_calibration","base_calibration","condition_calibration")
    compact={k:v for k,v in result.items() if k!="cohorts"}; compact["cohorts"]={}
    for name,z in result["cohorts"].items():
        compact["cohorts"][name]={k:v for k,v in z.items() if k!="models"}; compact["cohorts"][name]["models"]={}
        lines.extend(["","## "+name,"","| Model | Full NLL | Wrong NLL | Brier | Recall | Max pair error |",
                      "|---|---:|---:|---:|---:|---:|"])
        for n,m in z["models"].items():
            entry={k:m[k] for k in keys}
            if "paired_vs_deformation" in m: entry["paired_vs_deformation"]=m["paired_vs_deformation"]
            if "fold_fits" in m:
                entry["boundary_fits"]=sum(f["boundary"] for f in m["fold_fits"])
                entry["min_fisher_eigenvalue"]=min(min(f["fisher_eigenvalues"]) for f in m["fold_fits"])
            compact["cohorts"][name]["models"][n]=entry
            lines.append(f"| {n} | {m['full_nll']:.6f} | {m['wrong_nll']:.6f} | {m['brier']:.6f} | {m['top10_recall']:.3f} | {m['max_pair_abs_error']:.6f} |")
        lines.extend(["","Fixed lead success: "+str(z["development_success"])])
    compact["result_sha256"]=digest
    output.with_name("summary.json").write_text(json.dumps(compact,indent=2,allow_nan=False,default=json_scalar)+"\n")
    output.with_name("REPORT.md").write_text("\n".join(lines)+"\n")

if __name__=="__main__":
    import sys
    main(sys.argv[1])
