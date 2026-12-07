"""Phase124 contextual human comparison; not a recognition or synthesis objective."""
import argparse
import ast
import hashlib
import io
import itertools
import json
import zipfile
from collections import Counter
from pathlib import Path

import cairosvg
import numpy as np
import pandas as pd
from lxml import etree
from PIL import Image
from scipy.optimize import linear_sum_assignment, minimize
from scipy.special import logsumexp
from skimage.measure import find_contours

N = 128
ARCHIVE = "0a337050a31afd986eaaf8b77ec92023d565a23c506aacd94c5035ed555ae75f"
TABLE = "9677f0ff3a6bffd1ac8eaa660141bc001a96bd2651e862aaf190363679f5c399"
WEBSITE = "f3a4e4069f4dc74f6741a13aeac293c2218b1e49c63f9660ead4ae0f2697fe8c"
KINDS = ("native", "physical", "centroid", "shape_context", "combined", "context_modulated")


def sha(b):
    return hashlib.sha256(b).hexdigest()


def asset(s, f, c):
    return f"website/{s}/characters/{f}_{s}_{c.split('.',1)[1].lower()}.svg"


def load(path):
    raw = Path(path).read_bytes()
    if sha(raw) != ARCHIVE:
        raise ValueError("archive identity")
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        data = z.read("data.zip")
        website = z.read("website.zip")
    W = zipfile.ZipFile(io.BytesIO(website))
    with zipfile.ZipFile(io.BytesIO(data)) as D:
        table = D.read("csv/raw-data-preprocessed_tall.csv")
    if sha(table) != TABLE or sha(website) != WEBSITE:
        raise ValueError("source identity")
    d = pd.read_csv(io.BytesIO(table))
    d["chars"] = d.triplet.map(ast.literal_eval)
    keys = d[["script","typeface","triplet","chars"]].drop(columns=["chars"]).drop_duplicates().copy()
    keys["chars"] = keys.triplet.map(ast.literal_eval)
    if len(d) != 96376 or len(keys) != 1568 or d.pid.nunique() != 1721:
        raise ValueError("source extent")
    if d.duplicated(["pid","triplet"]).any() or any(y not in t for y,t in zip(d.response,d.chars)):
        raise ValueError("response provenance")
    if not (d.groupby("pid").size()==56).all() or not (d.groupby("pid").script.nunique()==1).all():
        raise ValueError("reader assignments")
    for s in ("latin","cyrillic","devanagari"):
        source = W.read(f"website/{s}/triplets.js").decode()
        seq = [ast.literal_eval(line.rstrip().rstrip(",")) for line in source.splitlines() if line.startswith("['")]
        site = {(f.rsplit("_",1)[0],tuple(sorted(t))) for f,_,ts in seq for t in ts}
        actual = {(f,tuple(sorted(c.split(".",1)[1].lower() for c in t)))
                  for f,t in keys[keys.script==s][["typeface","chars"]].itertuples(index=False,name=None)}
        if site != actual:
            raise ValueError("website stimulus lists")
    d["role"] = ""
    for (_, _), g in d.groupby(["script","typeface"]):
        roles = {p:("dev" if i%5<3 else "cal" if i%5==3 else "eval") for i,p in enumerate(sorted(g.pid.unique()))}
        d.loc[g.index,"role"] = g.pid.map(roles)
    if not (d.groupby("pid").role.nunique()==1).all():
        raise ValueError("reader leakage")
    return d,keys,W


def render_exact(W,path):
    raw=W.read(path)
    root=etree.fromstring(raw,parser=etree.XMLParser(resolve_entities=False,no_network=True))
    allowed={"svg","defs","symbol","path","use"}
    for node in root.iter():
        if not isinstance(node.tag,str) or etree.QName(node.tag).localname not in allowed:
            raise ValueError("unsupported SVG element")
        for a,v in node.attrib.items():
            if ("href" in a and not v.startswith("#")) or "url(" in v or "http://" in v or "https://" in v:
                raise ValueError("external reference")
    if root.get("viewBox")!="0 0 250 250":
        raise ValueError("unexpected cell")
    rawpng=cairosvg.svg2png(bytestring=raw,output_width=N,output_height=N,unsafe=False)
    a=np.asarray(Image.open(io.BytesIO(rawpng)).convert("RGBA"),dtype=float)/255
    return a[:,:,3]*(1-a[:,:,:3].mean(2))


def context_hist(im,n=64):
    segments=[]
    for c in find_contours(im,.5):
        if not np.allclose(c[0],c[-1]):
            raise ValueError("open boundary")
        segments.append(np.stack((c[:-1],c[1:]),axis=1))
    seg=np.concatenate(segments)
    length=np.linalg.norm(seg[:,1]-seg[:,0],axis=1)
    seg=seg[length>0]
    length=length[length>0]
    cum=np.r_[0,np.cumsum(length)]
    t=(np.arange(n)+.5)*cum[-1]/n
    j=np.searchsorted(cum,t,side="right")-1
    p=seg[j,0]+((t-cum[j])/length[j])[:,None]*(seg[j,1]-seg[j,0])
    delta=p[None,:,:]-p[:,None,:]
    rad=np.linalg.norm(delta,axis=2)
    off=~np.eye(n,dtype=bool)
    scale=rad[off].mean()
    rb=np.searchsorted([.25,.5,1,2],rad/scale,side="right")
    ab=np.floor((np.arctan2(delta[:,:,0],delta[:,:,1])+np.pi)*12/(2*np.pi)).astype(int)%12
    idx=rb*12+ab
    h=np.stack([np.bincount(idx[i,off[i]],minlength=60) for i in range(n)])/(n-1)
    if not np.allclose(h.sum(1),1):
        raise ValueError("histogram normalization")
    return h


def sc_cost(a,b):
    q=a[:,None,:]
    r=b[None,:,:]
    c=.5*np.sum((q-r)**2/(q+r+1e-15),axis=2)
    i,j=linear_sum_assignment(c)
    return c[i,j].mean()


def weight(angle):
    y,x=np.meshgrid(np.fft.fftfreq(N,d=angle/N),np.fft.fftfreq(N,d=angle/N),indexing="ij")
    f=np.hypot(x,y)
    radial=373.08*(1/np.cosh((f/4.1726)**.7786)-.8493/np.cosh(f/1.3625))
    oblique=1-(1-np.exp(-np.maximum(0,f-3.48)/13.57))*np.sin(2*np.arctan2(y,x))**2
    return (radial*oblique/217.3*(60*angle/N))**2


WEIGHTS=[weight(.5),weight(2)]
Y,X=np.meshgrid(np.arange(N),np.arange(N),indexing="ij")
FY,FX=np.meshgrid(np.fft.fftfreq(N),np.fft.fftfreq(N),indexing="ij")


def feat(a):
    if a.sum()<=0 or np.any(a[[0,-1],:]) or np.any(a[:,[0,-1]]):
        raise ValueError("empty or clipped")
    F=np.fft.fft2(a)
    cen=(np.sum(a*X)/a.sum(),np.sum(a*Y)/a.sum())
    C=F*np.exp(2j*np.pi*(FX*(cen[0]-N/2)+FY*(cen[1]-N/2)))/np.linalg.norm(a)
    if abs(np.sum(abs(F)**2)/N**2-np.sum(a*a))>=1e-8:
        raise ValueError("Parseval")
    return F,C,context_hist(a)


def pair_feats(a,b):
    fa,ca,ha=a
    fb,cb,hb=b
    q=abs(fa-fb)**2/N**2
    return np.array([q.sum(),*(np.sum(q*w) for w in WEIGHTS),np.sum(abs(ca-cb)**2)/N**2,sc_cost(ha,hb)])


def geometry(W,keys):
    fixture=np.zeros((N,N))
    fixture[37:65,40:72]=1
    fixture[44:55,48:60]=0
    a=feat(fixture)
    b=feat(np.roll(np.roll(fixture,7,0),-11,1))
    z=pair_feats(a,b)
    if not (z[0]>0 and z[3]<1e-20 and z[4]<1e-12 and np.max(pair_feats(a,a))<1e-15):
        raise ValueError("geometry fixture")
    g={}
    for (s,f),t in keys.groupby(["script","typeface"]):
        chars=sorted(set(itertools.chain.from_iterable(t.chars)))
        if len(chars)!=8 or len(t)!=56:
            raise ValueError("factorial")
        h={c:feat(render_exact(W,asset(s,f,c))) for c in chars}
        g[s,f]={p:pair_feats(h[p[0]],h[p[1]]) for p in itertools.combinations(chars,2)}
    scales=np.median(np.stack([v for (s,f),q in g.items() if s=="latin" for v in q.values()]),axis=0)
    return g,scales,z.tolist()


def make_table(rows):
    arr=rows.groupby(["script","typeface","triplet","response"]).size().unstack(fill_value=0)
    out=[]
    for (s,f,t),g in arr.iterrows():
        chars=ast.literal_eval(t)
        out.append((s,f,tuple(chars),np.array([g.get(c,0) for c in chars],dtype=float)))
    return out


def fit_cat(X,Y,lam,nonneg=False):
    K=X.shape[-1]
    penalty=np.eye(K)*lam
    def fun(b):
        u=X@b
        lp=u-logsumexp(u,axis=1,keepdims=True)
        value=-(Y*lp).sum()+.5*b@penalty@b
        grad=np.einsum("nc,nck->k",Y.sum(1)[:,None]*np.exp(lp)-Y,X)+penalty@b
        return value,grad
    r=minimize(fun,np.zeros(K),jac=True,method="L-BFGS-B",bounds=[(0,None)]*K if nonneg else None,
               options={"maxiter":500,"ftol":1e-12,"gtol":1e-7})
    if not r.success or not np.isfinite(r.fun):
        raise ValueError(str(r.message))
    return r.x


def probs(X,b):
    u=X@b
    return np.exp(u-logsumexp(u,axis=1,keepdims=True))


def metrics(Y,p):
    n=Y.sum()
    return {"n":int(n),"nll":float(-(Y*np.log(p)).sum()/n),
            "majority_agreement":float(np.mean(Y[np.arange(len(Y)),p.argmax(1)]==Y.max(1))),
            "individual_agreement":float(Y[np.arange(len(Y)),p.argmax(1)].sum()/n),
            "multiclass_brier":float((Y.sum(1)*(p*p).sum(1)+Y.sum(1)-2*(Y*p).sum(1)).sum()/n)}


def design(tab,geoms,scales):
    X=np.stack([[geoms[s,f][tuple(sorted(t[:j]+t[j+1:]))]/scales for j in range(3)] for s,f,t,_ in tab])
    Y=np.stack([x[3] for x in tab])
    return X,Y


def features(x,kind):
    if kind=="native": return -x[:,:,:1]
    if kind=="physical": return -x[:,:,:3]
    if kind=="centroid": return -x[:,:,3:4]
    if kind=="shape_context": return -x[:,:,4:]
    if kind=="combined": return -x
    if kind=="context_modulated":
        r=x.max(1)-x.min(1)
        h=(r/(1+r))[:,None,:]
        return np.concatenate((-x*(1-h),-x*h),axis=2)
    raise ValueError(kind)


def empirical(d):
    out=[]
    for f,g in d[d.script=="latin"].groupby("typeface"):
        train=make_table(g[g.role=="dev"])
        test=make_table(g[g.role=="eval"])
        if [x[:3] for x in train]!=[x[:3] for x in test]:
            raise ValueError("trial alignment")
        pairs=sorted({tuple(sorted(pair)) for _,_,t,_ in train for pair in itertools.combinations(t,2)})
        X=np.zeros((56,3,28))
        for i,(_,_,t,_) in enumerate(train):
            for j in range(3):
                X[i,j,pairs.index(tuple(sorted(t[:j]+t[j+1:])))]=1
        Y=np.stack([x[3] for x in train])
        Yt=np.stack([x[3] for x in test])
        p=probs(X,fit_cat(X,Y,1))
        q=(Y+1)/(Y.sum(1)[:,None]+3)
        key={t:i for i,(_,_,t,_) in enumerate(train)}
        deltas=[]
        for _,r in g[g.role=="eval"].groupby("pid"):
            deltas.append(float(np.mean([np.log(q[key[tuple(t)],t.index(y)]/p[key[tuple(t)],t.index(y)])
                                         for t,y in zip(r.chars,r.response)])))
        out.append({"font":f,"fixed_pair":metrics(Yt,p),"triplet_specific":metrics(Yt,q),"paired_reader_delta_nll":sorted(deltas)})
    return out


def calibrate(d,g,scales):
    Xd,Yd=design(make_table(d[(d.script=="latin")&(d.role=="dev")]),g,scales)
    Xc,Yc=design(make_table(d[(d.script=="cyrillic")&(d.role=="cal")]),g,scales)
    candidates=[]
    for name in KINDS:
        for lam in [.25,2,12]:
            x=features(Xd,name)
            xc=features(Xc,name)
            beta=fit_cat(x,Yd,lam,True)
            candidates.append({"name":name,"ridge":lam,"beta":beta.tolist(),
                               "dev":metrics(Yd,probs(x,beta)),"cal":metrics(Yc,probs(xc,beta))})
    best={name:min((v for v in candidates if v["name"]==name),key=lambda v:(v["cal"]["nll"],-v["ridge"]))
          for name in KINDS}
    return {"models":best,"grid":candidates,"selected":min(best.values(),key=lambda v:(v["cal"]["nll"],v["name"]))["name"]}


def evaluate(d,g,scales,frozen):
    if not np.allclose(frozen["scales"],scales,rtol=1e-10,atol=1e-10):
        raise ValueError("frozen scales")
    e=d[(d.script=="devanagari")&(d.role=="eval")]
    tab=make_table(e)
    Xt,Yt=design(tab,g,scales)
    p={name:probs(features(Xt,name),np.array(v["beta"])) for name,v in frozen["models"].items()}
    idx={(f,t):i for i,(_,f,t,_) in enumerate(tab)}
    result={}
    for name,q in p.items():
        font={}
        for f in sorted({x[1] for x in tab}):
            ii=[i for i,x in enumerate(tab) if x[1]==f]
            font[f]=metrics(Yt[ii],q[ii])
        delta=[]
        for _,r in e.groupby("pid"):
            delta.append(float(np.mean([np.log(q[idx[f,tuple(t)],t.index(y)]/p["native"][idx[f,tuple(t)],t.index(y)])
                                        for f,t,y in zip(r.typeface,r.chars,r.response)])))
        result[name]={"all":metrics(Yt,q),"byfont":font,"paired_reader_delta_sorted":sorted(delta)}
    return result


def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("archive")
    ap.add_argument("--frozen",type=Path)
    ap.add_argument("--output",type=Path,required=True)
    a=ap.parse_args()
    d,keys,W=load(a.archive)
    g,scales,fixture=geometry(W,keys)
    if a.frozen:
        out={"evaluation":evaluate(d,g,scales,json.loads(a.frozen.read_text()))}
    else:
        out=calibrate(d,g,scales)
        out["empirical"]=empirical(d)
    out.update(scales=scales.tolist(),fixture=fixture,source_archive_sha256=ARCHIVE)
    a.output.write_text(json.dumps(out,indent=2,allow_nan=False)+"\n")


if __name__=="__main__":
    main()
