"""Crossed reader/base-image development evaluation for RTNet.

Pure evaluator: receives previously verified registered pixels and actual
selected responses. The separate acquisition adapter must enforce provenance,
published exclusions and source-layout parity before calling evaluate().
"""
from collections import defaultdict
import numpy as np
from rtnet_choice import (K, EPS, balanced_folds, visual_features, visual_scores,
    fit_readout, predict_readout, metrics, repeat_consistency)

MODELS = (
    ("pixel_centroid", "factorial"),
    ("multiscale_centroid", "factorial"),
    ("multiscale_ridge", "factorial"),
    ("multiscale_kernel", "factorial"),
    ("multiscale_kernel", "common"),
    ("multiscale_kernel", "interaction"),
    ("multiscale_kernel", "factorial_no_lapse"),
    ("permuted_kernel", "factorial"),
)
BASELINE = "multiscale_ridge/factorial"
LEAD = "multiscale_kernel/factorial"

def validate(images, image_labels, image_bases, difficult, speed, image_idx,
             subjects, responses, repeats):
    image_labels=np.asarray(image_labels,dtype=int)
    image_bases=np.asarray(image_bases)
    difficult,speed=np.asarray(difficult,dtype=int),np.asarray(speed,dtype=int)
    image_idx,subjects,responses,repeats=map(np.asarray,(image_idx,subjects,responses,repeats))
    n=len(images); m=len(image_idx)
    if any(x.shape!=(n,) for x in (image_labels,image_bases,difficult,speed)):
        raise ValueError("image metadata shape mismatch")
    if any(x.shape!=(m,) for x in (subjects,responses,repeats)):
        raise ValueError("trial metadata shape mismatch")
    if (set(image_labels.tolist())!=set(range(K)) or
            not np.isin(responses,np.arange(K)).all() or
            not np.isin(difficult,[0,1]).all() or not np.isin(speed,[0,1]).all() or
            not np.isin(repeats,[0,1]).all() or
            image_idx.dtype.kind not in "iu" or np.any(image_idx<0) or np.any(image_idx>=n)):
        raise ValueError("invalid choice/design IDs")
    groups=defaultdict(set)
    for base,y in zip(image_bases,image_labels): groups[base].add(int(y))
    if any(len(v)!=1 for v in groups.values()):
        raise ValueError("base identity inconsistent across variants")
    return image_labels,image_bases,difficult,speed,image_idx,subjects,responses,repeats

def crossfit_visual(features, labels, folds, outer, model, n_folds):
    """Held queries are never included in the visual template training set.

    Inner cross-fit prevents self-template advantage in human calibration.
    """
    z=np.full((len(features),K),np.nan)
    for inner in range(n_folds):
        if inner==outer: continue
        train=(folds!=outer)&(folds!=inner)
        query=folds==inner
        z[query]=visual_scores(features[train],labels[train],features[query],model)
    train=folds!=outer
    z[~train]=visual_scores(features[train],labels[train],features[~train],model)
    if not np.isfinite(z).all(): raise ValueError("incomplete cross-fitted evidence")
    return z

def partitions(reader_fold, image_fold, n_folds=5):
    seen=np.zeros(len(reader_fold),dtype=int)
    for rf in range(n_folds):
        for bf in range(n_folds):
            train=(reader_fold!=rf)&(image_fold!=bf)
            test=(reader_fold==rf)&(image_fold==bf)
            if not train.any() or not test.any():
                raise ValueError("empty crossed fold")
            seen[test]+=1
            yield rf,bf,train,test
    if not np.all(seen==1): raise ValueError("crossed test coverage not exactly once")

def group_calibration(p,y,r,groups):
    risk=1-p[np.arange(len(y)),y]
    err=y!=r
    items=[]
    for g in np.unique(groups):
        m=groups==g
        items.append({"n":int(m.sum()),"observed":float(err[m].mean()),
                      "predicted":float(risk[m].mean())})
    # No participant IDs exported; compare rate error and spread.
    return {"groups":len(items),"mean_abs_error":float(np.mean(
                [abs(x["observed"]-x["predicted"]) for x in items])),
            "observed_quantiles":np.quantile([x["observed"] for x in items],[0,.25,.5,.75,1]).tolist(),
            "predicted_quantiles":np.quantile([x["predicted"] for x in items],[0,.25,.5,.75,1]).tolist()}

def repeat_indices(subjects, image_idx, repeats):
    pairs=defaultdict(dict)
    for i,(s,k,rep) in enumerate(zip(subjects,image_idx,repeats)):
        key=(s,k)
        if rep in pairs[key]: raise ValueError("duplicate presentation/repeat")
        pairs[key][rep]=i
    complete=[(v[0],v[1]) for v in pairs.values() if set(v)=={0,1}]
    if not complete: raise ValueError("no verified repeats")
    a,b=np.array(complete,dtype=int).T
    return a,b,len(pairs)-len(complete)

def losses(p,y,r):
    i=np.arange(len(y)); pr=p[i,r]; py=p[i,y]; wrong=y!=r
    conditional=np.divide(pr,1-py,out=np.zeros(len(y)),where=(1-py)>0)
    return np.stack((-np.log(np.maximum(pr,EPS)),
                     np.where(wrong,-np.log(np.maximum(conditional,EPS)),0),
                     (p*p).sum(axis=1)-2*pr+1),axis=1)

def paired_bootstrap(p, baseline, y, r, subject, base, n_boot=1000):
    """Reader-, base-, and crossed-cluster resampling for paired loss deltas."""
    diff=losses(p,y,r)-losses(baseline,y,r)
    wrong=(y!=r).astype(float)
    _,s=np.unique(subject,return_inverse=True)
    _,b=np.unique(base,return_inverse=True)
    ns,nb=int(s.max())+1,int(b.max())+1
    sums=np.zeros((ns,nb,3)); den=np.zeros((ns,nb,3))
    np.add.at(sums,(s,b),diff)
    np.add.at(den,(s,b),np.stack((np.ones(len(y)),wrong,np.ones(len(y))),axis=1))
    rng=np.random.default_rng(18612)
    sw=rng.multinomial(ns,np.full(ns,1/ns),size=n_boot)
    bw=rng.multinomial(nb,np.full(nb,1/nb),size=n_boot)
    result={}
    for name,ws,wb in (("reader",sw,np.ones_like(bw)),("base",np.ones_like(sw),bw),("crossed",sw,bw)):
        # n_boot*ns*nb bounded by the verified RTNet archive size.
        numer=np.einsum("is,it,stc->ic",ws,wb,sums,optimize=True)
        denom=np.einsum("is,it,stc->ic",ws,wb,den,optimize=True)
        delta=np.divide(numer,denom,out=np.full_like(numer,np.nan),where=denom>0)
        valid=np.isfinite(delta).all(axis=1)
        result[name]={"valid":int(valid.sum()),"draws":n_boot,
            "full_nll_delta_ci":np.quantile(delta[valid,0],[.025,.975]).tolist() if valid.any() else None,
            "wrong_nll_delta_ci":np.quantile(delta[valid,1],[.025,.975]).tolist() if valid.any() else None,
            "brier_delta_ci":np.quantile(delta[valid,2],[.025,.975]).tolist() if valid.any() else None}
    return result

def evaluate(images,image_labels,image_bases,difficult,speed,image_idx,subjects,responses,repeats,
             n_folds=5,n_boot=1000):
    y_img,bases,d,s,ix,readers,r,rep=validate(images,image_labels,image_bases,difficult,speed,
                                                 image_idx,subjects,responses,repeats)
    y=y_img[ix]
    rf=balanced_folds(readers,"reader",n_folds)
    bf=balanced_folds(bases,"base",n_folds)
    parts=list(partitions(rf,bf[ix],n_folds))
    a,b,incomplete=repeat_indices(readers,ix,rep)
    # Image variants, repeats and all related presentations have identical
    # base fold. Every model is fit independently on the same training rows.
    pred={"uniform":np.full((len(ix),K),1/K)}
    fits={}
    features={False:visual_features(images,False),True:visual_features(images,True)}
    for representation,readout in MODELS:
        name=representation+"/"+readout
        pred[name]=np.full((len(ix),K),np.nan)
        fits[name]=[]
        for outer in range(n_folds):
            z=crossfit_visual(features[representation!="pixel_centroid"],y_img,bf,outer,
                              representation,n_folds)
            for rr,bb,train,test in parts:
                if bb!=outer: continue
                # Restrict calibration data and evidence scale to training
                # base images; held readers' responses never enter counts.
                train_img=bf!=bb
                counts=np.zeros((len(images),K),dtype=int)
                np.add.at(counts,(ix[train],r[train]),1)
                assert not counts[~train_img].any()
                fit=fit_readout(z[train_img],d[train_img],s[train_img],
                                counts[train_img],readout)
                pred[name][test]=predict_readout(z[ix[test]],d[ix[test]],s[ix[test]],fit)
                fits[name].append({"reader_fold":rr,"base_fold":bb,**fit})
        if not np.isfinite(pred[name]).all(): raise ValueError("missing held prediction")
    out={}
    for name,p in pred.items():
        m=metrics(p,y,r)
        m["reader_calibration"]=group_calibration(p,y,r,readers)
        m["base_calibration"]=group_calibration(p,y,r,bases[ix])
        m["target_calibration"]=group_calibration(p,y,r,y)
        m["condition_calibration"]=group_calibration(p,y,r,2*d[ix]+s[ix])
        m["conditions"]={}
        for dd in (0,1):
            for ss in (0,1):
                test=(d[ix]==dd)&(s[ix]==ss)
                if test.any():
                    m["conditions"][f"noise{dd}_speed{ss}"]=metrics(p[test],y[test],r[test])
        m["repeat"]=repeat_consistency(p[a],p[b],y[a],r[a],r[b])
        m["repeat"]["incomplete_pairs"]=incomplete
        if name!=BASELINE:
            m["paired_vs_conventional"]=paired_bootstrap(p,pred[BASELINE],y,r,readers,bases[ix],n_boot)
        if name in fits: m["fold_fits"]=fits[name]
        out[name]=m
    candidate,control=out[LEAD],out[BASELINE]
    tests={
        "full_nll":candidate["full_nll"]<control["full_nll"],
        "conditional_wrong_nll":candidate["wrong_nll"] is not None and control["wrong_nll"] is not None
                    and candidate["wrong_nll"]<control["wrong_nll"],
        "brier":candidate["brier"]<=control["brier"],
        "severe_recall":candidate["top10_recall"] is not None and control["top10_recall"] is not None
                    and candidate["top10_recall"]>=control["top10_recall"],
        "worst_observed_pair":candidate["worst_observed_pair"]["abs_error"]<=control["worst_observed_pair"]["abs_error"],
        "max_pair_abs_error":candidate["max_pair_abs_error"]<=control["max_pair_abs_error"]}
    return {"status":"RTNET_DEVELOPMENT_ONLY","independent_qualified":False,
            "solver_qualified":False,"alphabet_synthesis_paused":True,
            "source_family_uncertainty":"Not estimable from a single familiar-digit source",
            "folds":len(parts),"trial_count":len(ix),"reader_count":len(np.unique(readers)),
            "base_count":len(np.unique(bases)),"models":out,
            "lead_comparison":{"lead":LEAD,"baseline":BASELINE,"criteria":tests,
                               "development_success":all(tests.values())}}
