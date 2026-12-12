"""Prequential category learning, developmental only."""
import hashlib,itertools,json,math,re,sys,tempfile
from collections import Counter,defaultdict
from pathlib import Path
import numpy as np
from scipy.optimize import minimize
from scipy.special import expit,softmax,logsumexp
from sfu_archive_design import PRIOR,ROOT,fetch_file,project,DESIGN,int_label,numeric,label
from sfu_design_join import load_design,exact_maps,CATEGORIES

OUTCOME_ACCESS_STARTED=False
ALPHA=.5
SEED=186
MODELS=("prior","exemplar","naive_bayes","global_pair","hierarchical","joint_rule","static_rule","shuffled_rule")
BITS=np.array(list(itertools.product((0,1),repeat=3)),dtype=int)
def partitions():
    pairs=[tuple(BITS[:,i]*2+BITS[:,j]) for i,j in itertools.combinations(range(3),2)]
    local=[]
    for r in range(3):
        a,b=[i for i in range(3) if i!=r]
        for p,q in ((a,b),(b,a)):
            local.append(tuple(BITS[:,r]*2+np.where(BITS[:,r]==0,BITS[:,p],BITS[:,q])))
    if len(set(pairs+local))!=9:raise ValueError("partition collision")
    return np.asarray(pairs),np.asarray(local)
PAIR,LOCAL=partitions()
PERM=np.random.default_rng(SEED).permutation(8)
def bank(model):
    if model=="prior":return np.zeros((1,8),int),np.ones(1)
    if model=="exemplar":return np.arange(8)[None,:],np.ones(1)
    if model=="global_pair":return PAIR,np.full(3,1/3)
    if model=="hierarchical":return LOCAL,np.full(6,1/6)
    a=np.r_[PAIR,LOCAL];p=np.r_[np.full(3,1/6),np.full(6,1/12)]
    return (a[:,PERM] if model=="shuffled_rule" else a),p

def prequential(x,y,model):
    n=len(x);result=np.zeros((n,4));mass=np.zeros(n)
    if model=="naive_bayes":
        counts=np.full((4,3,2),ALPHA);prior=np.full(4,ALPHA)
        for i,(code,c) in enumerate(zip(x,y)):
            bits=BITS[code]
            evidence=prior/prior.sum()
            for k,b in enumerate(bits):
                evidence*=counts[:,k,b]/counts[:,k,:].sum(axis=1)
            result[i]=evidence/evidence.sum()
            prior[c]+=1
            for k,b in enumerate(bits):counts[c,k,b]+=1
        return result,mass
    a,w=bank(model);p=np.log(w);counts=np.full((len(a),8,4),ALPHA)
    idx=np.arange(len(a))
    for i,(code,c) in enumerate(zip(x,y)):
        b=a[:,code];v=counts[idx,b,:];v=v/v.sum(axis=1,keepdims=True)
        posterior=softmax(p)
        result[i]=posterior@v
        if len(a)==9:mass[i]=posterior[3:].sum()
        if model!="static_rule":
            p+=np.log(v[:,c]);p-=logsumexp(p)
        counts[idx,b,c]+=1
    return result,mass

def load(path,e):
    global OUTCOME_ACCESS_STARTED
    design=load_design(path);m=exact_maps(design)
    exp={"Feedback2":(140,29663,19472,124),"Feedback3":(99,20862,13501,89)}[e]
    complete={s for s,g in design.items() if set(range(1,145)).issubset(g)}
    if (m["groups"],m["rows"],m["first144_recorded_rows"],len(complete))!=exp:raise ValueError("source cohort changed")
    # Response selection occurs only after verified source design. Do not export keys.
    OUTCOME_ACCESS_STARTED=True
    response={}
    for s,t,c,a in project(path,("Subject","TrialID","Response","TrialAccuracy")):
        t=int_label(t)
        if t>144:continue
        if c not in CATEGORIES:raise ValueError("unsupported selected category")
        acc={"TRUE":1,"FALSE":0,"true":1,"false":0}.get(a,a)
        acc=numeric(acc)
        if acc not in (0,1) or acc!=int(c==design[s][t][1]):raise ValueError("accuracy/choice mismatch")
        if (s,t) in response:raise ValueError("duplicate response")
        response[(s,t)]=CATEGORIES.index(c)
    rows=[];pred={m:[] for m in MODELS};masses={m:[] for m in ("joint_rule","shuffled_rule","static_rule")}
    readers=sorted(design);fold={}
    for condition in (1,9):
        rr=[s for s in readers if s in complete and design[s][1][2]==condition]
        fold.update({s:i%5 for i,s in enumerate(rr)})
    for i,s in enumerate(readers):
        g=design[s];n=min(144,max(g));ts=list(range(1,n+1))
        if any(t not in g for t in ts):raise ValueError("noncontiguous prefix")
        c=g[1][2];x=np.array([4*g[t][0][0]+2*g[t][0][1]+g[t][0][2] for t in ts])
        y=np.array([CATEGORIES.index(g[t][1]) for t in ts])
        r=np.array([response[(s,t)] for t in ts])
        if any(g[t][2]!=c for t in ts):raise ValueError("prefix condition changed")
        rows.extend(zip([i]*n,[fold.get(s,-1)]*n,ts,[c]*n,x,y,r))
        for model in MODELS:
            p,w=prequential(x,y,model)
            pred[model].append(p)
            if model in masses:masses[model].append(w)
    d=np.array(rows,dtype=int)
    if len(response)!=len(d):raise ValueError("response count mismatch")
    return d,{k:np.concatenate(v) for k,v in pred.items()},{k:np.concatenate(v) for k,v in masses.items()}

def response_map(p,d,b):
    z=np.log(np.maximum(p,1e-15))
    c=(d[:,3]==9).astype(float);u=np.log(d[:,2])/math.log(144)
    beta=np.exp(b[0]+b[1]*c);lapse=expit(b[2]+b[3]*u)
    s=softmax(beta[:,None]*z,axis=1)
    return (1-lapse[:,None])*s+lapse[:,None]/4
def fit(p,d):
    y=d[:,6]
    def obj(b):
        q=response_map(p,d,b)
        return -np.log(np.maximum(q[np.arange(len(y)),y],1e-15)).sum()+.5*np.sum(b*b)
    r=minimize(obj,[0.,0.,-1.,-1.],method="L-BFGS-B",bounds=[(-4,4)]*4,options={"maxiter":150,"ftol":1e-10})
    if not r.success or not np.isfinite(r.fun):raise RuntimeError("calibration optimizer failure")
    return r.x
def conditional(p,d):
    pp=p.copy();pp[np.arange(len(d)),d[:,5]]=0
    pp/=pp.sum(axis=1,keepdims=True)
    return pp
def metrics(d,p):
    n=len(d);t=d[:,5];r=d[:,6];wrong=t!=r
    risk=1-p[np.arange(n),t];ll=-np.log(np.maximum(p[np.arange(n),r],1e-15))
    if not wrong.any():raise ValueError("no wrong choices")
    cp=conditional(p,d);wl=-np.log(np.maximum(cp[wrong,r[wrong]],1e-15))
    pairs=[]
    for x in range(8):
        ix=d[:,4]==x
        if ix.sum()<20:continue
        cats=np.unique(t[ix])
        if len(cats)!=1:raise ValueError("target map not fixed")
        for j in range(4):
            if j==cats[0]:continue
            o=float((r[ix]==j).mean());pr=float(p[ix,j].mean())
            pairs.append({"stimulus":x,"target":int(cats[0]),"rival":j,"n":int(ix.sum()),"observed":o,"predicted":pr,"abs_error":abs(o-pr)})
    cr=[]
    for c in (1,9):
        for b in range(6):
            ix=(d[:,3]==c)&((d[:,2]-1)//24==b)
            if ix.sum()<20:continue
            o=float(wrong[ix].mean());pr=float(risk[ix].mean())
            cr.append({"condition":c,"bin":b+1,"n":int(ix.sum()),"observed":o,"predicted":pr,"abs_error":abs(o-pr)})
    k=max(1,math.ceil(len(pairs)/10))
    a={(x["stimulus"],x["rival"]) for x in sorted(pairs,key=lambda x:(-x["observed"],x["stimulus"],x["rival"]))[:k]}
    b={(x["stimulus"],x["rival"]) for x in sorted(pairs,key=lambda x:(-x["predicted"],x["stimulus"],x["rival"]))[:k]}
    bins=[]
    for ix in np.array_split(np.argsort(risk),10):
        if len(ix):bins.append({"n":int(len(ix)),"observed":float(wrong[ix].mean()),"predicted":float(risk[ix].mean())})
    return {"n":n,"readers":int(len(np.unique(d[:,0]))),"wrong":int(wrong.sum()),"full_nll":float(ll.mean()),"wrong_nll":float(wl.mean()),
            "brier":float(np.square(p-np.eye(4)[r]).sum(axis=1).mean()),"wrong_brier":float(np.square(cp[wrong]-np.eye(4)[r[wrong]]).sum(axis=1).mean()),
            "actual_wrong":float(wrong.mean()),"pred_wrong":float(risk.mean()),"absolute_bias":float(abs(wrong.mean()-risk.mean())),
            "max_pair_error":max(x["abs_error"] for x in pairs),"max_condition_error":max(x["abs_error"] for x in cr),
            "severe_recall":len(a&b)/k,"pair_risks":pairs,"condition_risks":cr,"calibration":bins},ll,wl
def compare(d,a,b):
    ids,inv=np.unique(d[:,0],return_inverse=True);n=len(ids);wrong=d[:,5]!=d[:,6]
    full=np.bincount(inv,weights=a[1]-b[1],minlength=n);fc=np.bincount(inv,minlength=n)
    wr=np.bincount(inv[wrong],weights=a[2]-b[2],minlength=n);wc=np.bincount(inv[wrong],minlength=n)
    sample=np.random.default_rng(SEED).integers(0,n,(500,n))
    f=full[sample].sum(axis=1)/fc[sample].sum(axis=1)
    w=wr[sample].sum(axis=1)/np.maximum(wc[sample].sum(axis=1),1)
    ci=np.quantile(f,[.025,.975]).tolist();wi=np.quantile(w,[.025,.975]).tolist()
    x,y=a[0],b[0]
    checks={"full_nll":bool(ci[1]<0),"wrong_nll":bool(wi[1]<0),"pair":x["max_pair_error"]<=y["max_pair_error"],
            "condition":x["max_condition_error"]<=y["max_condition_error"],"severe_recall":x["severe_recall"]>=y["severe_recall"],"bias":x["absolute_bias"]<=y["absolute_bias"]}
    return {"full_delta_ci95":ci,"wrong_delta_ci95":wi,"checks":checks,"admitted":all(checks.values())}
def summarize(d,pp):
    out={m:metrics(d,p) for m,p in pp.items()}
    lead=out["joint_rule"]
    comps={m:compare(d,lead,out[m]) for m in ("exemplar","global_pair","static_rule","shuffled_rule","naive_bayes","hierarchical")}
    return {"models":{k:v[0] for k,v in out.items()},"comparisons":comps,
            "lead_admitted":all(v["admitted"] for k,v in comps.items() if k!="hierarchical")}
def evaluate(data):
    out={};params={}
    for e,(d,ps,ms) in data.items():
        comp=d[:,1]>=0;part=~comp;dc=d[comp]
        preds={};partial={};params[e]={}
        for m,p in ps.items():
            q=np.empty((len(dc),4));seen=np.zeros(len(dc),int)
            for f in range(5):
                test=dc[:,1]==f;train=~test
                if set(dc[test,0])&set(dc[train,0]):raise ValueError("reader leakage")
                b=fit(p[comp][train],dc[train]);q[test]=response_map(p[comp][test],dc[test],b);seen[test]+=1
            if not np.all(seen==1):raise ValueError("fold coverage")
            preds[m]=q;params[e][m]=fit(p[comp],dc)
            partial[m]=response_map(p[part],d[part],params[e][m])
        out[e]={"complete":summarize(dc,preds),"shorter_prefix":summarize(d[part],partial),
                "rule_mass":{m:{"first24":float(w[comp&(d[:,2]<=24)].mean()),"last24":float(w[comp&(d[:,2]>=121)].mean())} for m,w in ms.items()},
                "full_fit_parameters":{m:b.tolist() for m,b in params[e].items()}}
    for e,(d,ps,_) in data.items():
        other=next(k for k in data if k!=e);comp=d[:,1]>=0
        out[e]["transfer_from_"+other]=summarize(d[comp],{m:response_map(p[comp],d[comp],params[other][m]) for m,p in ps.items()})
    return out
def main(out):
    prior=json.loads(PRIOR.read_text())
    data={}
    with tempfile.TemporaryDirectory() as tmp:
        for i,e in enumerate(("Feedback2","Feedback3")):
            f=prior["files"][i];p=Path(tmp)/f"trial{i}.csv"
            fetch_file(f["url"],p,f["bytes"],f["bytes"],f["sha256"])
            data[e]=load(p,e)
            p.unlink()
    obj={"status":"DEVELOPMENT_EXPOSED","protected_access":False,"independent_qualified":False,"raw_outcomes_exported":False,
         "gaze_values_interpreted":False,"experiments":evaluate(data)}
    Path(out).write_text(json.dumps(obj,indent=2,allow_nan=False)+"\n")
if __name__=="__main__":main(sys.argv[1])
