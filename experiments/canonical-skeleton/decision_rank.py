"""Yeon/Rahnev Exp3: first-choice inference, conditional second-choice evidence."""
import hashlib,json,tempfile
from pathlib import Path
import numpy as np
from scipy.io import loadmat
from scipy.optimize import minimize
from scipy.special import ndtr,ndtri,roots_hermitenorm
from scipy.stats import qmc
from rtnet_source_audit import download

HERE=Path(__file__).resolve().parent
AUDIT=HERE/"results/decision-context/decision-context-20261212-01/source.json"
AUDIT_SHA="60df23efb279f0c5a9732c60847cab777cff958a5e743bdbf577033ce6f1c54c"
SOURCE=("sdr43",1901,"3ddcb8dfbe9c3d1098ac172a107a5ccbdc9851b25e45ea1ff54f192479ffbc86")
K=6
NODES,W=roots_hermitenorm(64)
W=W/np.sqrt(2*np.pi)
SIGMA=np.array([0.,.25,.5,1.,2.,4.,8.,16.])
LEAD="noisy_retained_rank"
EPS=1e-12
SEED=186251
MASK=~np.eye(K,dtype=bool)
# A second guess is observed only when first was wrong. First choice is excluded.
VALID=np.broadcast_to(MASK[:, :, None],(K,K,K))&np.broadcast_to(MASK[None,:,:],(K,K,K))
OFFER=np.broadcast_to(MASK[None,:,:],(K,K,K))
TARGET=np.broadcast_to(np.eye(K,dtype=bool)[:,None,:],(K,K,K))

def read_counts(path):
    a=loadmat(path,variable_names=["data"],simplify_cells=True)["data"]
    f=np.asarray(a["respPattern_cond1"])
    s=np.asarray(a["respPattern_cond2"])
    acc=np.asarray(a["acc"])
    if f.shape!=(10,K,K) or s.shape!=(10,K,K,K) or acc.shape!=(10,2): raise ValueError("source shape")
    if not all(v.dtype.kind in "iu" and np.all(v>=0) for v in (f,s)): raise ValueError("count type")
    f=f.astype(np.int64); s=s.astype(np.int64)
    if not np.all(f.sum(axis=(1,2))==3000): raise ValueError("nominal first trial count mismatch")
    if np.any(s[:,~VALID]) or np.any(s.sum(axis=3)>f): raise ValueError("invalid conditional second count")
    n=s.sum(axis=(1,2,3))
    if np.any(n<=0): raise ValueError("empty second sample")
    first=np.trace(f,axis1=1,axis2=2)/f.sum(axis=(1,2))
    second=s[:,TARGET].sum(axis=1)/n
    if not np.allclose(np.c_[first,second],acc,atol=1e-8,rtol=1e-7): raise ValueError("author accuracy disagreement")
    return f,s,{"readers":10,"first_choices":int(f.sum()),"second_choices":int(s.sum()),
                "first_accuracy":float(first.mean()),"second_accuracy":float(second.mean()),
                "conditional_offer_fraction":float(s.sum()/(f.sum()-np.trace(f,axis1=1,axis2=2).sum())),
                "raw_per_reader_counts_exported":False,"first_second_axis_verified":True,
                "author_accuracy_agrees":True}

def top(mu):
    z=mu[:,None]+NODES[None,:]
    c=ndtr(z[:,:,None]-mu[None,None,:])
    for j in range(K): c[j,:,j]=1.
    p=np.prod(c,axis=2)@W
    return p/p.sum()

def rank(mu):
    # Integral over second order statistic. Independent normal activations;
    # integrate f_j(z)*(1-F_i(z))*product other F(z).
    out=np.zeros((K,K))
    for j in range(K):
        z=mu[j]+NODES
        c=ndtr(z[:,None]-mu[None,:])
        for i in range(K):
            if i==j: continue
            other=[k for k in range(K) if k not in (i,j)]
            out[i,j]=W@((1-c[:,i])*np.prod(c[:,other],axis=1))
    row=out.sum(axis=1)
    if np.max(np.abs(row-top(mu)))>1e-6: raise ValueError("rank quadrature not normalized")
    return out/row[:,None]

def fit_first(counts):
    means=[]; fits=[]; pred=[]
    for row in counts:
        def objective(x):
            p=top(np.r_[0.,x])
            return -np.dot(row+.5,np.log(np.maximum(p,EPS)))/(row.sum()+K/2)
        res=minimize(objective,np.zeros(K-1),method="L-BFGS-B",bounds=[(-6,6)]*(K-1),
                     options={"ftol":1e-13,"gtol":1e-7,"maxiter":200})
        if not res.success or not np.isfinite(res.fun): raise ValueError("first choice fit")
        mu=np.r_[0.,res.x]; means.append(mu); pred.append(top(mu))
        fits.append({"mean":mu.tolist(),"objective":float(res.fun),"boundary":bool(np.any(np.abs(res.x)>5.999)),
                     "iterations":int(res.nit)})
    return np.stack(means),np.stack(pred),fits

def noise_samples(seed,m=16):
    u=qmc.Sobol(d=2*K,scramble=True,seed=seed).random_base2(m)
    x=ndtri(np.clip(u,1e-10,1-1e-10))
    return x[:,:K],x[:,K:]

def noise_bank(means,seed,m=16):
    z,e=noise_samples(seed,m)
    out=np.empty((len(SIGMA),K,K,K),float)
    for t,mu in enumerate(means):
        out[0,t]=rank(mu)
        score=z+mu; first=score.argmax(axis=1)
        rows=np.arange(len(first))
        for g,sig in enumerate(SIGMA[1:],1):
            v=score+sig*e; v[rows,first]=-np.inf
            second=v.argmax(axis=1)
            n=np.bincount(first*K+second,minlength=K*K).reshape(K,K).astype(float)
            # Monte Carlo continuity correction, only allowed alternatives.
            n+=.5*MASK
            out[g,t]=n/n.sum(axis=1,keepdims=True)
    return out

def controls(means,first,train_second):
    u=OFFER.astype(float)/5
    strategic=OFFER.astype(float)*np.where(TARGET,2.,1.)
    strategic/=strategic.sum(axis=2,keepdims=True)
    redrawn=np.empty((K,K,K))
    for t,mu in enumerate(means):
        for f in range(K):
            keep=np.arange(K)!=f
            a=mu[keep]
            # Five-option new Gaussian draw, not multinomial ratio assumption.
            z=a[:,None]+NODES[None,:]
            c=ndtr(z[:,:,None]-a[None,None,:])
            for j in range(len(a)): c[j,:,j]=1.
            v=np.prod(c,axis=2)@W
            redrawn[t,f]=0.
            redrawn[t,f,keep]=v/v.sum()
    renorm=OFFER*first[:,None,:]
    renorm/=renorm.sum(axis=2,keepdims=True)
    empirical=(train_second+OFFER.astype(float))
    empirical/=empirical.sum(axis=2,keepdims=True)
    return {"summary_random":u,"summary_strategic":strategic,
            "fresh_gaussian_draw":redrawn,"restricted_first_probability":renorm,
            "empirical_conditional":empirical}

def nll(p,c):
    return float(-(c*np.log(np.maximum(p,EPS))).sum()/max(1,c.sum()))

def grid_fit(bank,c):
    vals=np.array([nll(p,c) for p in bank])
    ix=int(vals.argmin())
    return ix,vals.tolist()

def mixture_fit(components,c):
    # Contrast: retained vs random vs strategic retrieval. Two independent
    # simplex coordinates; boundary fits allowed and explicitly reported.
    a,b,d=components
    def obj(x):
        p=a*x[0]+b*x[1]+d*(1-x.sum())
        q=np.maximum(p,EPS)
        value=-(c*np.log(q)).sum()/c.sum()
        grad=-np.array([(c*(a-d)/q).sum(),(c*(b-d)/q).sum()])/c.sum()
        return float(value),grad
    r=minimize(obj,[1/3,1/3],jac=True,method="SLSQP",bounds=[(0,1)]*2,
               constraints=[{"type":"ineq","fun":lambda x:1-x.sum(),"jac":lambda x:-np.ones(2)}],
               options={"maxiter":100,"ftol":1e-12})
    if not r.success: raise ValueError("retrieval mixture fit")
    w=np.maximum(np.r_[r.x,1-r.x.sum()],0); w/=w.sum()
    p=np.einsum("i,itfs->tfs",w,np.stack(components))
    # Fisher on conditional membership; context frequencies fixed at observed opportunities.
    opportunities=c.sum(axis=2,keepdims=True)
    g=np.stack([a-d,b-d],axis=-1)
    J=(g*np.sqrt(opportunities/np.maximum(p,EPS))[...,None]).reshape(-1,2)
    eigen=np.linalg.eigvalsh(J.T@J/max(1,c.sum()))
    return p,{"weights":w.tolist(),"fisher_eigenvalues":eigen.tolist(),"boundary":bool(np.min(w)<1e-6)}

def metrics(p,c):
    # p and c [reader,target,observed-first,second]. Every score conditional
    # on a second choice having been offered after this observed first.
    n=c.sum()
    exp=p*c.sum(axis=3,keepdims=True)
    ce=nll(p,c)
    wrong=c.copy(); wrong[:,TARGET]=0
    wp=p.copy(); wp[:,TARGET]=0
    wp/=np.maximum(wp.sum(axis=3,keepdims=True),EPS)
    brier=float(((c.sum(axis=3)*(p*p).sum(axis=3))-2*(c*p).sum(axis=3)+c.sum(axis=3)).sum()/n)
    obs=c.sum(axis=(0,2)); pre=exp.sum(axis=(0,2)); den=obs.sum(axis=1)
    obs=obs/den[:,None]; pre=pre/den[:,None]
    errors=np.abs(obs-pre); err=errors[MASK]
    worst=np.unravel_index(np.argmax(np.where(MASK,errors,-1)),errors.shape)
    # Severe cells determined by observed conditional directed error risk, not labels.
    eligible=np.flatnonzero(MASK.ravel())
    ids=eligible[np.argsort(-obs.ravel()[eligible],kind="stable")[:10]]
    chosen=eligible[np.argsort(-pre.ravel()[eligible],kind="stable")[:10]]
    count=c.sum(axis=0); pred=exp.sum(axis=0); opp=count.sum(axis=2)
    mask=VALID&(opp[:,:,None]>=20)
    tri=np.abs(count-pred)/np.maximum(opp[:,:,None],1)
    return {"conditional_second_nll":ce,"conditional_wrong_nll":nll(wp,wrong),"brier":brier,
            "observed_accuracy":float(c[:,TARGET].sum()/n),"predicted_accuracy":float(exp[:,TARGET].sum()/n),
            "max_directed_error":float(err.max()),"top10_recall":len(set(ids)&set(chosen))/10,
            "worst_directed":{"target":int(worst[0]+1),"second":int(worst[1]+1),
                              "observed":float(obs[worst]),"predicted":float(pre[worst])},
            "max_triple_error_min20_opportunities":float(tri[mask].max()) if np.any(mask) else None,
            "conditional_directed_observed":obs.tolist(),"conditional_directed_predicted":pre.tolist()}

def paired_ci(p,control,c,seed=SEED):
    numer=(-c*(np.log(np.maximum(p,EPS))-np.log(np.maximum(control,EPS)))).sum(axis=(1,2,3))
    den=c.sum(axis=(1,2,3))
    rng=np.random.default_rng(seed)
    w=rng.multinomial(len(c),np.full(len(c),1/len(c)),size=4000)
    return np.quantile((w@numer)/(w@den),[.025,.975]).tolist()

def recovery(bank,counts,components,seed=SEED+19):
    rng=np.random.default_rng(seed); opp=counts.sum(axis=2).astype(int)
    # Fixed source-design opportunity sizes; synthetic counts only, not evidence.
    def simulate(p):
        out=np.empty((K,K,K),dtype=int)
        for t in range(K):
            for f in range(K): out[t,f]=rng.multinomial(opp[t,f],p[t,f])
        return out
    grid={}
    for ix in (0,3,5,7):
        selected=[grid_fit(bank,simulate(bank[ix]))[0] for _ in range(30)]
        grid[str(SIGMA[ix])]={"exact_grid_recovery":float(np.mean(np.asarray(selected)==ix)),
                             "selected_histogram":np.bincount(selected,minlength=len(SIGMA)).tolist()}
    mix={}
    for weights in ((1.,0.,0.),(0.,1.,0.),(0.,0.,1.),(.3,.4,.3)):
        p=np.einsum("i,itfs->tfs",weights,np.stack(components))
        w=np.array([mixture_fit(components,simulate(p))[1]["weights"] for _ in range(30)])
        mix[str(weights)]={"median_estimate":np.median(w,axis=0).tolist(),
                          "mean_abs_parameter_error":np.mean(np.abs(w-np.array(weights)),axis=0).tolist()}
    return {"grid":grid,"retrieval_mixture":mix,"synthetic_only":True}

def evaluate(f,s):
    pred={}; fits=[]; first_loss=[]; lead_noise=[]
    for r in range(len(f)):
        keep=np.arange(len(f))!=r
        means,first,fit=fit_first(f[keep].sum(axis=0))
        first_loss.append(nll(first,f[r]))
        bank=noise_bank(means,SEED)
        train=s[keep].sum(axis=0)
        ix,curve=grid_fit(bank,train)
        base=controls(means,first,train)
        components=(bank[0],base["summary_random"],base["summary_strategic"])
        mix,mi=mixture_fit(components,train)
        # Independent scramble for numerical sensitivity at fixed fitted sigma.
        bank2=noise_bank(means,SEED+1)
        valid=VALID&(train.sum(axis=2,keepdims=True)>=20)
        delta=float(np.max(np.abs(bank[ix]-bank2[ix])[valid]))
        base.update({"retained_rank":bank[0],"noisy_retained_rank":bank[ix],
                     "noisy_rank_independent_qmc":bank2[ix],"retrieval_mixture":mix})
        for n,v in base.items(): pred.setdefault(n,[]).append(v)
        fits.append({"first_fit":fit,"first_nll":first_loss[-1],"noise_sigma":float(SIGMA[ix]),
                     "training_noise_curve":curve,"qmc_max_delta_min20":delta,
                     "retrieval_mixture":mi})
        lead_noise.append(SIGMA[ix])
    p={k:np.stack(v) for k,v in pred.items()}
    out={n:metrics(z,s) for n,z in p.items()}
    controls_=("summary_random","summary_strategic","retained_rank","fresh_gaussian_draw",
               "restricted_first_probability","empirical_conditional","retrieval_mixture")
    comp={}
    for n in controls_:
        a,b=out[LEAD],out[n]
        ci=paired_ci(p[LEAD],p[n],s)
        comp[n]={"nll":a["conditional_second_nll"]<b["conditional_second_nll"],
                 "wrong_nll":a["conditional_wrong_nll"]<=b["conditional_wrong_nll"],
                 "brier":a["brier"]<=b["brier"],"max_directed_error":a["max_directed_error"]<=b["max_directed_error"],
                 "recall":a["top10_recall"]>=b["top10_recall"],"reader_bootstrap_nll_delta_ci":ci,
                 "favorable_ci":ci[1]<0}
    means,first,_=fit_first(f.sum(axis=0)); bank=noise_bank(means,SEED)
    c=controls(means,first,s.sum(axis=0))
    rec=recovery(bank,s.sum(axis=0),(bank[0],c["summary_random"],c["summary_strategic"]))
    return {"models":out,"fits":fits,"first_nll_mean":float(np.mean(first_loss)),"reader_folds":len(f),
            "lead":LEAD,"criteria":comp,"development_success":all(all(v for k,v in x.items() if k!="reader_bootstrap_nll_delta_ci") for x in comp.values()),
            "parameter_recovery":rec,"noise_grid":SIGMA.tolist(),
            "qmc_sensitivity_nll_delta":out["noisy_rank_independent_qmc"]["conditional_second_nll"]-out[LEAD]["conditional_second_nll"],
            "mean_noise_sigma":float(np.mean(lead_noise))}

def main(output):
    if hashlib.sha256(AUDIT.read_bytes()).hexdigest()!=AUDIT_SHA: raise ValueError("source audit hash")
    a=json.loads(AUDIT.read_text())["sources"]["decision"]
    code=[x for x in a["public_tree"]["code"] if x["folder"].startswith("Experiment 3/") and x["name"]=="behavioral_responses_cleanup.m"]
    if len(code)!=1 or code[0]["provenance"]["sha256"]!="aa30ca21016fc1e390bf578f24eed5581905a701d57c5e88b270135c3b7e4e46":
        raise ValueError("author response mapping provenance")
    with tempfile.TemporaryDirectory() as t:
        path,source=download(Path(t),"experiment3",*SOURCE)
        first,second,admission=read_counts(path)
        z=evaluate(first,second)
    result={"status":"YEON_RAHNEV_EXPERIMENT3_DEVELOPMENT_ONLY","protected_outcomes_read":False,
            "alphabet_synthesis_paused":True,"independent_qualified":False,
            "source":source,"admission":admission,"result":z,
            "limitations":["Aggregate response tensors; no trial-specific geometry, RT or confidence.",
                           "Second guesses conditional on first wrong and an offered second response.",
                           "Reader holdout within published abundance task, not independent unfamiliar-glyph qualification.",
                           "Gaussian rank and additive noise are task hypotheses, not identified biological mechanisms."]}
    out=Path(output);out.write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")
    digest=hashlib.sha256(out.read_bytes()).hexdigest()
    lines=["# Yeon/Rahnev Experiment 3 — conditional decision evidence","",
           f"{admission['first_choices']} first choices, {admission['second_choices']} conditional second choices; 10 held-reader folds.",
           f"Full SHA256: {digest}","","| Model | Conditional second NLL | Wrong NLL | Brier | Max pair error | Accuracy |",
           "|---|---:|---:|---:|---:|---:|"]
    for n,m in z["models"].items():
        lines.append(f"| {n} | {m['conditional_second_nll']:.6f} | {m['conditional_wrong_nll']:.6f} | {m['brier']:.6f} | {m['max_directed_error']:.6f} | {m['predicted_accuracy']:.6f} |")
    lines.extend(["",f"Observed second accuracy: {admission['second_accuracy']:.6f}.",
                  "Fixed lead success: "+str(z["development_success"]),"",
                  "Task-specific evidence only. No transfer to RTNet or alphabet synthesis."])
    out.with_name("REPORT.md").write_text("\n".join(lines)+"\n")
if __name__=="__main__":
    import sys
    main(sys.argv[1])
