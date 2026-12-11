"""RTNet source-only orientation and method audit; no response interpretation."""
from collections import Counter
import gzip
import hashlib
import json
from pathlib import Path
import re
import shutil
import struct
import subprocess
import tempfile
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET

import numpy as np
from scipy.io import loadmat
from rtnet_source_audit import SPECS, download
from rtnet_schedule_audit import CONDITIONS, condition, design_rows, PlainText

BASE_URL="https://ossci-datasets.s3.amazonaws.com/mnist/"
MNIST={
    "train-labels-idx1-ubyte.gz":("d53e105ee54ea40749a09fcbcd1e9432",100000),
    "t10k-labels-idx1-ubyte.gz":("ec29112dd5afa0611ce80d1b7f02629c",30000),
    "train-images-idx3-ubyte.gz":("f68b3c2dcbeaaa9fbdd348bbdeb94873",12000000),
    "t10k-images-idx3-ubyte.gz":("9fb629c4189551a2d022fa330f9573f3",2500000),
}
DOI="10.1038/s41562-024-01914-8"

def get_mnist(root,name):
    md5,limit=MNIST[name]
    p=root/name
    subprocess.run(["curl","--fail","--silent","--show-error","--location","--proto","=https",
        "--proto-redir","=https","--max-time","90","--max-filesize",str(limit),
        "--output",str(p),BASE_URL+name],check=True)
    raw=p.read_bytes()
    if len(raw)>limit or hashlib.md5(raw,usedforsecurity=False).hexdigest()!=md5:
        raise ValueError("MNIST original resource integrity failed")
    return p,{"url":BASE_URL+name,"md5":md5,"sha256":hashlib.sha256(raw).hexdigest(),"bytes":len(raw)}

def idx_labels(p,n):
    with gzip.open(p,"rb") as f: raw=f.read(n+9)
    if len(raw)!=n+8 or struct.unpack(">II",raw[:8])!=(2049,n):
        raise ValueError("invalid MNIST label IDX")
    return np.frombuffer(raw[8:],dtype=np.uint8)

def idx_images(p,n):
    with gzip.open(p,"rb") as f: raw=f.read(n*784+17)
    if len(raw)!=n*784+16 or struct.unpack(">IIII",raw[:16])!=(2051,n,28,28):
        raise ValueError("invalid MNIST image IDX")
    return np.frombuffer(raw[16:],dtype=np.uint8).reshape(n,28,28)

def label_matches(bases, targets, sources):
    matches=[]
    for split,y in sources.items():
        for offset in (0,1):
            ix=bases-offset
            valid=(ix>=0)&(ix<len(y))
            n=int(np.sum(y[ix[valid]]==targets[valid]))
            matches.append({"split":split,"offset":offset,"in_range":int(valid.sum()),
                            "matching_labels":n,"n":len(bases)})
    return matches

def central_pool(x):
    if x.shape[1:]!=(256,256): raise ValueError("expected square source raster")
    c=x[:,86:170,86:170].astype(float)
    return c.reshape(len(c),28,3,28,3).mean(axis=(2,4))

def correlation(a,b):
    a=np.asarray(a,dtype=float).reshape(len(a),-1)
    b=np.asarray(b,dtype=float).reshape(len(b),-1)
    a-=a.mean(axis=1,keepdims=True)
    b-=b.mean(axis=1,keepdims=True)
    den=np.linalg.norm(a,axis=1)*np.linalg.norm(b,axis=1)
    if np.any(den<=0): raise ValueError("degenerate source comparison")
    return np.sum(a*b,axis=1)/den

def orientation(flat, clean):
    if flat.shape!=(len(clean),65536):
        raise ValueError("unexpected flat image storage")
    x=flat.reshape(-1,256,256)
    c=correlation(central_pool(x),clean)
    f=correlation(central_pool(x.transpose(0,2,1)),clean)
    win="C" if c.mean()>f.mean() else "F"
    w,v=(c,f) if win=="C" else (f,c)
    margin=w-v
    return {"C_mean":float(c.mean()),"F_mean":float(f.mean()),
            "C_fraction_wins":float(np.mean(c>f)),"F_fraction_wins":float(np.mean(f>c)),
            "winner":win,"winner_mean":float(w.mean()),"mean_margin":float(margin.mean()),
            "winner_fraction":float(np.mean(margin>0)),
            "verified":bool(w.mean()>=.25 and margin.mean()>=.15 and np.mean(margin>0)>=.9),
            "C_by_condition":[float(a.mean()) for a in np.array_split(c,4)],
            "F_by_condition":[float(a.mean()) for a in np.array_split(f,4)]}

def bounded(url,limit=10000000,timeout=18):
    req=urllib.request.Request(url,headers={"User-Agent":"orthography-public-source/1.0","Accept":"*/*"})
    with urllib.request.urlopen(req,timeout=timeout) as f:
        raw=f.read(limit+1)
        final=f.geturl()
    if len(raw)>limit: raise ValueError("public source over bound")
    return raw,final

def html_text(raw):
    parser=PlainText()
    parser.feed(raw.decode("utf-8",errors="replace"))
    return "\n".join(" ".join(x.split()) for x in "".join(parser.parts).splitlines() if x.strip())

def snippets(text):
    # Compact short search snippets, not a copy of the paper.
    # Exclusion rule is prioritized; source hash and URL retained for review.
    normalized=" ".join(text.split())
    patterns={
        "exclusion":r"\b(?:exclud\w*|discard\w*|remov\w*)\b",
        "participants":r"\b(?:64|sixty.four)\s+(?:human\s+)?participants",
        "analyzed":r"\b(?:60|sixty)\s+(?:human\s+)?participants",
        "display":r"6\.06|visual angle",
        "resize":r"84\s*(?:×|x|by)\s*84|84\s*pixels",
        "noise":r"uniform\s+(?:random\s+)?noise|uniform distribution",
        "normalize":r"normaliz\w*",
        "repeat":r"presented twice|960\s+trials|two times",
        "response":r"(?:digits|numbers)\s+(?:1|one)\s*(?:to|–|-|through)\s*(?:8|eight)",
    }
    d={}
    for k,pattern in patterns.items():
        ms=list(re.finditer(pattern,normalized,re.I))
        d[k]={"count":len(ms)}
        # Only short exclusion context is exported for precise rule inspection;
        # other design information is represented as matched markers and counts.
        if k=="exclusion":
            relevant=[]
            for m in ms:
                s=normalized[max(0,m.start()-65):m.end()+95]
                if re.search(r"particip|subject|reader|human",s,re.I):
                    relevant.append(s)
            d[k]["contexts"]=relevant[:3]
        elif ms:
            d[k]["matched_terms"]=list(dict.fromkeys(m.group(0) for m in ms))[:8]
    return d

def methods(root):
    out=[]
    def record(url,raw,final,kind,text=None):
        item={"url":url,"final_url":final,"bytes":len(raw),
              "sha256":hashlib.sha256(raw).hexdigest(),"kind":kind}
        if text is not None:
            item["text_length"]=len(text)
            item["methods_markers"]=snippets(text)
            item["title_present"]="RTNet" in text
        out.append(item)
        return item
    def fail(url,e):
        out.append({"url":url,"status":"unavailable","error":str(e)[:160]})
    nature="https://www.nature.com/articles/s41562-024-01914-8"
    try:
        raw,final=bounded(nature)
        record(nature,raw,final,"publisher-html",html_text(raw))
    except (OSError,ValueError) as e: fail(nature,e)
    idurl="https://pmc.ncbi.nlm.nih.gov/tools/idconv/api/v1/articles/?"+urllib.parse.urlencode(
        {"ids":DOI,"format":"json"})
    pmc=None
    try:
        raw,final=bounded(idurl,1000000)
        d=json.loads(raw)
        item=record(idurl,raw,final,"doi-id-converter")
        matches=[v for v in d.get("records",[]) if v.get("doi","").lower()==DOI]
        if len(matches)==1 and re.fullmatch(r"PMC\d+",matches[0].get("pmcid","")):
            pmc=matches[0]["pmcid"]
        item["pmcid"]=pmc
    except (OSError,ValueError) as e: fail(idurl,e)
    if pmc:
        for url,kind in [(f"https://pmc.ncbi.nlm.nih.gov/articles/{pmc}/","pmc-html"),
                         (f"https://www.ebi.ac.uk/europepmc/webservices/rest/{pmc}/fullTextXML","pmc-xml")]:
            try:
                raw,final=bounded(url)
                if kind=="pmc-xml":
                    node=ET.fromstring(raw)
                    # XML method sections, including nested paragraphs.
                    parts=[]
                    for sec in node.findall(".//sec"):
                        title=sec.findtext("title","")
                        if re.search(r"method|participant|stimuli|procedure|apparatus|human experiment",title,re.I):
                            parts.extend("".join(p.itertext()) for p in sec.findall(".//p"))
                    txt="\n".join(parts)
                else: txt=html_text(raw)
                record(url,raw,final,kind,txt)
            except (OSError,ValueError,ET.ParseError) as e: fail(url,e)
    cross="https://api.crossref.org/works/"+DOI
    try:
        raw,final=bounded(cross,2000000)
        d=json.loads(raw).get("message",{})
        item=record(cross,raw,final,"crossref-metadata")
        item["title"]=d.get("title")
        item["published"]=d.get("published")
        item["public_links"]=[{"URL":x.get("URL"),"content-type":x.get("content-type")} for x in d.get("link",[])]
    except (OSError,ValueError) as e: fail(cross,e)
    pdf=nature+".pdf"
    if shutil.which("pdftotext"):
        try:
            raw,final=bounded(pdf,15000000)
            if not raw.startswith(b"%PDF-"): raise ValueError("not public PDF payload")
            fp=root/"published.pdf"; fp.write_bytes(raw)
            txt=subprocess.check_output(["pdftotext","-layout",str(fp),"-"],text=True,timeout=20)
            record(pdf,raw,final,"publisher-pdf",txt)
        except (OSError,ValueError,subprocess.SubprocessError) as e: fail(pdf,e)
    else: out.append({"url":pdf,"status":"pdftotext unavailable; no new dependency"})
    return out

def main(output):
    result={"status":"RTNET_GEOMETRY_SOURCE_ONLY","development_only":True,
            "protected_outcomes_read":False,"participant_response_values_examined":False,
            "alphabet_synthesis_paused":True,"sources":{},
            "mnist_pin":"https://github.com/pytorch/vision/blob/4174d08e42fb04453a373a1208bb086913347adf/torchvision/datasets/mnist.py"}
    with tempfile.TemporaryDirectory() as t:
        root=Path(t)
        files={}
        for name,(ident,size,sha) in SPECS.items():
            files[name],result["sources"][name]=download(root,name,ident,size,sha)
        keys={}
        for diff,sat,index,subject,stim,repeat,base in design_rows(files["behavior"]):
            key=(condition(diff,sat),int(index))
            val=(int(base),int(stim))
            if key in keys and keys[key]!=val: raise ValueError("schedule linkage changed")
            keys[key]=val
        order=[(c,i) for c in CONDITIONS for i in range(1,121)]
        if set(keys)!=set(order): raise ValueError("incomplete condition/index schedule")
        bases,y=np.array([keys[k] for k in order],dtype=int).T
        if len(set(bases))!=480: raise ValueError("base inventory changed")
        labels={}
        for prefix,n in (("train",60000),("t10k",10000)):
            name=prefix+"-labels-idx1-ubyte.gz"
            path,result["sources"][name]=get_mnist(root,name)
            labels[prefix]=idx_labels(path,n)
        result["base_label_matches"]=label_matches(bases,y,labels)
        complete=[v for v in result["base_label_matches"] if v["matching_labels"]==v["n"]]
        result["base_index_unique"]=len(complete)==1
        if len(complete)==1:
            match=complete[0]
            name=match["split"]+"-images-idx3-ubyte.gz"
            path,result["sources"][name]=get_mnist(root,name)
            clean=idx_images(path,len(labels[match["split"]]))[bases-match["offset"]]
            m=loadmat(files["images"])["mnist"]
            flat=np.concatenate([m[c][0,0] for c in CONDITIONS],axis=0)
            result["orientation"]=orientation(flat,clean)
            training=m["training_no_noise"][0,0].reshape(-1,256,256)
            nz=training>0
            outside=nz.copy(); outside[:,86:170,86:170]=False
            result["clean_training_support"]={"total_nonzero":int(nz.sum()),
                "outside_84px_center":int(outside.sum())}
            x=flat.reshape(-1,256,256)
            outside=np.ones((256,256),bool); outside[86:170,86:170]=False
            result["stored_noise_surround"]={}
            for i,c in enumerate(CONDITIONS):
                z=x[i*120:(i+1)*120][:,outside]
                result["stored_noise_surround"][c]={"mean":float(z.mean()),"std":float(z.std()),
                    "min":int(z.min()),"max":int(z.max()),
                    "intensity_quantiles":np.quantile(z,[0,.25,.5,.75,1]).tolist()}
        result["public_methods"]=methods(root)
    Path(output).write_text(json.dumps(result,indent=2)+"\n")
    print("GEOMETRY",json.dumps({k:v for k,v in result.items() if k not in ("sources","public_methods")}))
    print("RESULT_SHA256",hashlib.sha256(Path(output).read_bytes()).hexdigest())

if __name__=="__main__":
    import sys
    main(sys.argv[1])
