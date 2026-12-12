"""E4 eight-way memory response prediction: development only."""
import hashlib,io,json,sys,tempfile,zipfile
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from PIL import Image
from scipy.optimize import minimize
from scipy.special import softmax
from geometry_observer import optical_distances
from ngiam_mat import project_structs
from recognition_source_followup import download
from ngiam_source import PRIOR,ROOT

DESIGN=ROOT/"results/recognition-source/recognition-source-ngiam-20261212-05/source.json"
ASSETS=ROOT/"results/recognition-source/recognition-source-ngiam-20261212-01/source.json"
SEED=186
OUTCOME_ACCESS_STARTED=False
DIRECT=("task","wheel","geometry","position","joint","joint_shuffled_geometry","joint_shuffled_position")
MIX=("retrieval","retrieval_uniform","retrieval_shuffled_geometry","retrieval_shuffled_position")
MODELS=DIRECT+MIX
COMPARATORS=("joint","wheel","retrieval_uniform","retrieval_shuffled_geometry","retrieval_shuffled_position")
CODES=np.arange(8)
WHEEL=np.minimum(abs(CODES[:,None]-CODES[None,:]),8-abs(CODES[:,None]-CODES[None,:]))/4
PERM=np.random.default_rng(SEED).permutation(8)

def rank_inverse(a):
    a=np.asarray(a)
    if a.ndim!=2 or a.shape[1]!=6 or not np.array_equal(np.sort(a,axis=1),np.broadcast_to(np.arange(1,7),a.shape)):
        raise ValueError("invalid complete response-order permutation")
    return np.argsort(a,axis=1)

def geometry(path):
    specs=json.loads(ASSETS.read_text())["assets"]
    refs={s["path"]:s for s in specs}
    masks={}
    with zipfile.ZipFile(path) as z:
        for i in range(1,9):
            name=f"E4_resizedStim/E4_{i}.png";b=z.read(name)
            if hashlib.sha256(b).hexdigest()!=refs[name]["sha256"]:raise ValueError("source asset hash")
            with Image.open(io.BytesIO(b)) as im:
                if im.mode!="RGBA" or im.size!=(127,127):raise ValueError("source image shape")
                a=np.asarray(im,dtype=np.float32)/255
                mask=a[:,:,3]*(1-a[:,:,:3].mean(axis=2))
                im90=Image.fromarray(np.rint(mask*255).astype(np.uint8)).resize((90,90),Image.Resampling.LANCZOS)
                masks[str(i)]=np.asarray(im90,dtype=np.float32)/255
    d=optical_distances(masks,labels=[str(i) for i in range(1,9)])
    return d,{"coverage":[float(v.mean()) for v in masks.values()],"distance":d.tolist(),"wheel_distance_correlation":float(np.corrcoef(d[np.triu_indices(8,1)],WHEEL[np.triu_indices(8,1)])[0,1]),"shuffle":PERM.tolist()}

def read_one(m,files,tmp):
    path=download(files[m["id"]],tmp)
    d,_=project_structs(path,{"data":{"thisCondition","thisSession","allShapes","allItemLocationsX","allItemLocationsY","allShapeResponses","allResponseOrders"}})
    d=d["data"];c=m["condition"]
    if int(d["thisCondition"].item())!=c or int(d["thisSession"].item())!=m["session"]:raise ValueError("source condition")
    if any(d[k].shape!=(150,6) for k in ("allShapes","allItemLocationsX","allItemLocationsY","allShapeResponses","allResponseOrders")):raise ValueError("array shape")
    x=d["allShapes"];r=d["allShapeResponses"]
    if not np.isfinite(r).all() or np.any((r<1)|(r>8)|(r!=np.floor(r))):raise ValueError("invalid response code")
    if not np.isfinite(x).all() or np.any((x<1)|(x>8)|(x!=np.floor(x))) or np.any(np.diff(np.sort(x,axis=1),axis=1)==0):raise ValueError("shape design")
    x=x.astype(int)-1;r=r.astype(int)-1
    if np.bincount(x.ravel(),minlength=8).tolist()!=m["shape_counts"]:raise ValueError("target opportunity mismatch")
    ranks=rank_inverse(d["allResponseOrders"])
    xy=np.stack((d["allItemLocationsX"],d["allItemLocationsY"]),axis=-1)
    if not np.isfinite(xy).all():raise ValueError("position design")
    # Each row: target first, remaining five in source item order.
    inds=np.array([[i]+[j for j in range(6) if i!=j] for i in range(6)])
    shapes=x[:,inds].reshape(-1,6)
    dist=np.linalg.norm(xy[:,:,None,:]-xy[:,None,:,:],axis=3)
    dist=dist[:,np.arange(6)[:,None],inds].reshape(-1,6)[:,1:]/500
    n=len(shapes)
    return {"group":np.full(n,m["group"],int),"condition":np.full(n,c-2,int),"rank":ranks.ravel(),
            "target":x.ravel(),"response":r.ravel(),"shapes":shapes,"dist":dist}

def subset(a,ix):
    return {k:v[ix] for k,v in a.items()}

def features(a,d,rank):
    n=len(a["target"])
    target=a["target"];shapes=a["shapes"]
    present=np.zeros((n,8),bool);present[np.arange(n)[:,None],shapes]=True
    t=target[:,None]==CODES
    swap=present&~t
    dist=a["dist"]
    shuffled=a["shuffled"]
    sp=np.zeros((n,8));sps=np.zeros((n,8))
    for x,v in ((sp,dist),(sps,shuffled)):
        x[np.arange(n)[:,None],shapes[:,1:]]=v-v.mean(axis=1,keepdims=True)
    strata=a["condition"]*6+a["rank"] if rank else a["condition"]
    return dict(a,stratum=strata,targetmask=t,swapmask=swap,wheel=WHEEL[target],geometry=d[target],
                geometry_shuffled=d[PERM[target][:,None],PERM[None,:]],position=sp,position_shuffled=sps)

def direct_names(model):
    return {"task":(),"wheel":("wheel",),"geometry":("wheel","geometry"),"position":("wheel","position"),
            "joint":("wheel","geometry","position"),"joint_shuffled_geometry":("wheel","geometry_shuffled","position"),
            "joint_shuffled_position":("wheel","geometry","position_shuffled")}[model]

def direct_prob(a,b,model,S):
    n=len(a["target"]);w=b[:2*S].reshape(S,2)[a["stratum"]]
    z=w[:,0,None]*a["targetmask"]+w[:,1,None]*a["swapmask"]
    for k,v in zip(direct_names(model),b[2*S:]):z-=v*a[k]
    return softmax(z,axis=1)

def direct_loss(a,b,model,S):
    p=direct_prob(a,b,model,S);i=np.arange(len(p));r=a["response"]
    ll=-np.log(np.maximum(p[i,r],1e-15)).sum()+.5*np.dot(b,b)
    p[i,r]-=1
    g=np.zeros(len(b))
    for j,key in enumerate(("targetmask","swapmask")):
        g[j:2*S:2]=np.bincount(a["stratum"],weights=np.sum(p*a[key],axis=1),minlength=S)
    for j,k in enumerate(direct_names(model)):g[2*S+j]=-np.sum(p*a[k])
    return float(ll),g+b

def retrieval_parts(a,b,model,S,d):
    z=b[:2*S].reshape(S,2)[a["stratum"]]
    w=softmax(np.column_stack((z,np.zeros(len(z)))),axis=1)
    beta,gamma=b[2*S:2*S+2]
    D=d[PERM[:,None],PERM[None,:]] if model=="retrieval_shuffled_geometry" else d
    q=softmax(-beta*D-gamma*WHEEL,axis=1)
    spatial=a["shuffled"] if model=="retrieval_shuffled_position" else a["dist"]
    if model=="retrieval_uniform":v=np.full(spatial.shape,.2)
    else:v=softmax(-b[-1]*spatial,axis=1)
    return w,q,v,D,spatial

def retrieval_prob(a,b,model,S,d):
    w,q,v,_,_=retrieval_parts(a,b,model,S,d)
    return w[:,0,None]*q[a["target"]]+w[:,1,None]*np.einsum("ni,nij->nj",v,q[a["shapes"][:,1:]])+w[:,2,None]/8

def retrieval_loss(a,b,model,S,d):
    w,q,v,D,spatial=retrieval_parts(a,b,model,S,d)
    r=a["response"];t=a["target"];o=a["shapes"][:,1:]
    qt=q[t,r];qo=q[o,r[:,None]]
    z=np.column_stack((qt,np.sum(v*qo,axis=1),np.full(len(r),1/8)))
    prob=np.sum(w*z,axis=1)
    if np.any(prob<=0):raise ValueError("nonpositive probability")
    post=w*z/prob[:,None]
    g=np.zeros(len(b))
    for i in range(2):g[i:2*S:2]=np.bincount(a["stratum"],weights=w[:,i]-post[:,i],minlength=S)
    for j,M in enumerate((D,WHEEL)):
        derivative=q*((q*M).sum(axis=1)[:,None]-M)
        dp=w[:,0]*derivative[t,r]+w[:,1]*np.sum(v*derivative[o,r[:,None]],axis=1)
        g[2*S+j]=-np.sum(dp/prob)
    if model!="retrieval_uniform":
        dv=v*(np.sum(v*spatial,axis=1,keepdims=True)-spatial)
        g[-1]=-np.sum(w[:,1]*np.sum(dv*qo,axis=1)/prob)
    return float(-np.log(prob).sum()+.5*np.dot(b,b)),g+b

def fit(a,model,S,d):
    if model in DIRECT:
        n=len(direct_names(model));fun=lambda b:direct_loss(a,b,model,S)
    else:
        n=2+int(model!="retrieval_uniform");fun=lambda b:retrieval_loss(a,b,model,S,d)
    b=np.r_[np.zeros(2*S),np.ones(n)]
    res=minimize(fun,b,jac=True,method="L-BFGS-B",bounds=[(-12,12)]*(2*S)+[(0,24)]*n,
                 options={"maxiter":250,"ftol":1e-9,"gtol":1e-5})
    if not res.success or not np.isfinite(res.fun):raise RuntimeError("frozen fit failed "+model)
    return res.x

def predict(a,b,m,S,d):
    return direct_prob(a,b,m,S) if m in DIRECT else retrieval_prob(a,b,m,S,d)

def metrics(a,p):
    i=np.arange(len(p));t=a["target"];r=a["response"];wrong=r!=t
    full=-np.log(p[i,r]);error=1-p[i,t]
    if not wrong.any():raise ValueError("no errors")
    wl=-np.log(p[i[wrong],r[wrong]]/error[wrong])
    pairs=[];cross=[];conditions=[]
    for c in np.unique(a["stratum"]):
        ix=a["stratum"]==c
        conditions.append({"stratum":int(c),"n":int(ix.sum()),"observed":float(wrong[ix].mean()),"predicted":float(error[ix].mean()),"abs_error":float(abs(wrong[ix].mean()-error[ix].mean()))})
    for k in range(8):
        for j in range(8):
            if k==j:continue
            ix=t==k
            if ix.sum()>=20:
                o=float((r[ix]==j).mean());pr=float(p[ix,j].mean())
                pairs.append({"target":k+1,"rival":j+1,"n":int(ix.sum()),"observed":o,"predicted":pr,"abs_error":abs(o-pr)})
            for c in np.unique(a["stratum"]):
                ix=(t==k)&(a["stratum"]==c)
                if ix.sum()>=20:cross.append(float(abs((r[ix]==j).mean()-p[ix,j].mean())))
    k=max(1,int(np.ceil(len(pairs)/10)))
    def top(key):
        return {(x["target"],x["rival"]) for x in sorted(pairs,key=lambda x:(-x[key],x["target"],x["rival"]))[:k]}
    return {"n":len(r),"wrong":int(wrong.sum()),"full_nll":float(full.mean()),"wrong_nll":float(wl.mean()),
            "brier":float(np.square(p-np.eye(8)[r]).sum(axis=1).mean()),"actual_error":float(wrong.mean()),"pred_error":float(error.mean()),
            "absolute_bias":float(abs(wrong.mean()-error.mean())),"max_pair_error":max(v["abs_error"] for v in pairs),
            "max_condition_error":max(v["abs_error"] for v in conditions),"max_crossed_pair_error":max(cross),
            "severe_recall":len(top("observed")&top("predicted"))/k,"pairs":pairs,"conditions":conditions},full,wl

def compare(a,lead,other):
    ids,inv=np.unique(a["group"],return_inverse=True);n=len(ids);wrong=a["target"]!=a["response"]
    f=np.bincount(inv,weights=lead[1]-other[1],minlength=n);fc=np.bincount(inv,minlength=n)
    w=np.bincount(inv[wrong],weights=lead[2]-other[2],minlength=n);wc=np.bincount(inv[wrong],minlength=n)
    ix=np.random.default_rng(SEED).integers(0,n,(500,n))
    fci=np.quantile(f[ix].sum(axis=1)/fc[ix].sum(axis=1),[.025,.975]).tolist()
    wci=np.quantile(w[ix].sum(axis=1)/wc[ix].sum(axis=1),[.025,.975]).tolist()
    x,y=lead[0],other[0]
    checks={"full":bool(fci[1]<0),"wrong":bool(wci[1]<0),"recall":x["severe_recall"]>=y["severe_recall"]}
    for key in ("max_pair_error","max_condition_error","max_crossed_pair_error","absolute_bias"):checks[key]=x[key]<=y[key]
    return {"full_delta_ci95":fci,"wrong_delta_ci95":wci,"checks":checks,"admitted":all(checks.values())}

def evaluate(data,d,rank):
    a=features(data,d,rank);S=12 if rank else 2
    predictions={m:np.empty((len(a["target"]),8)) for m in MODELS}
    seen=np.zeros(len(a["target"]),int);params={m:[] for m in MODELS}
    for rf in range(5):
        for tf in range(4):
            test=(a["group"]%5==rf)&(a["target"]//2==tf)
            train=(a["group"]%5!=rf)&(a["target"]//2!=tf)
            if not test.any() or not train.any():raise ValueError("empty crossed fold")
            tr=subset(a,train);te=subset(a,test)
            for model in MODELS:
                b=fit(tr,model,S,d);predictions[model][test]=predict(te,b,model,S,d);params[model].append(b.tolist())
            seen[test]+=1
    if not np.all(seen==1):raise ValueError("fold coverage")
    scores={m:metrics(a,p) for m,p in predictions.items()}
    comparisons={m:compare(a,scores["retrieval"],scores[m]) for m in COMPARATORS}
    return {"folds":20,"models":{m:v[0] for m,v in scores.items()},"comparisons":comparisons,"lead_admitted":all(x["admitted"] for x in comparisons.values()),"parameters":params}

def main(out):
    global OUTCOME_ACCESS_STARTED
    source=json.loads(DESIGN.read_text())
    if source["status"]!="SOURCE_DESIGN_ONLY" or source["groups"]!=30 or source["trials_by_condition"]!={"1":9000,"2":9000,"3":9000}:raise ValueError("source admission")
    prior=json.loads(PRIOR.read_text())["ngiam_whole_report"]["files"]
    files={m["public_file_id"]:m for m in prior}
    chosen=[m for m in source["files"] if m["condition"] in (2,3)]
    if len(chosen)!=120 or any(m["status"]!="VERIFIED" or m["sha256"]!=files[m["id"]]["sha256"] for m in chosen):raise ValueError("source file mapping")
    with tempfile.TemporaryDirectory() as t:
        tmp=Path(t);d,geom=geometry(download(files["7wkgr"],tmp))
        OUTCOME_ACCESS_STARTED=True
        with ThreadPoolExecutor(max_workers=8) as pool:
            rows=list(pool.map(lambda m:read_one(m,files,tmp),chosen))
    data={k:np.concatenate([r[k] for r in rows]) for k in rows[0]}
    if len(data["target"])!=108000:raise ValueError("complete response denominator")
    rng=np.random.default_rng(SEED)
    data["shuffled"]=np.take_along_axis(data["dist"],np.argsort(rng.random(data["dist"].shape),axis=1),axis=1)
    if not np.array_equal(np.sort(data["shuffled"],axis=1),np.sort(data["dist"],axis=1)):raise ValueError("position shuffle")
    result={"status":"DEVELOPMENT_EXPOSED","protected_outcomes_read":False,"independent_qualified":False,
            "raw_outcomes_exported":False,"shape_responses":len(data["target"]),"geometry":geom,
            "rank_conditioned":evaluate(data,d,True),"rank_free":evaluate(data,d,False)}
    Path(out).write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")
if __name__=="__main__":main(sys.argv[1])
