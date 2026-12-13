"""Pinned headers and static code; published Figshare landing-page metadata only."""
import ast
import hashlib
import json
import re
import subprocess
import sys
import tempfile
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from html.parser import HTMLParser
from pathlib import Path, PurePosixPath

from cross_disciplinary_source import SOURCES
from learned_identity_source import metadata_url
from learned_identity_schema import csv_schema, masked
from recognition_sources import audit_osf, file_meta, get

ROOT=Path(__file__).parent
PRIOR=ROOT/"results/cross-disciplinary-source/cross-disciplinary-source-20261213-01/source.json"
PRIOR_BLOB="a84f4514be43470a53262960d05f125d69d0c653"
PRIOR_SHA="024b1a3b12f4d1f5bd6cc79cd1f7ebab3d52dd4e558b49fd156817380f92ac37"
SELECTED={"antoun_shape":{"ztwc9","96j7m"},
          "long_drawings":{"p24fx","3bjtd","wsefv","8stb4","h9tkx"}}
SHARES={"xie_data":"https://leicester.figshare.com/s/8d820fa0eaccf82b29f0",
        "xie_analysis":"https://leicester.figshare.com/s/61d7083416c7ef42a849"}
SCHEMA=re.compile(r"(?i)(?:target|stim|choice|response|resp|answer|correct|category|label|image|trial|subject|participant|session|block|shape|drawing|option|distractor|file|geometry|morph|feedback|condition|recognition|guess)")
SAFE_EXT={".py",".r",".m",".js",".jl",".txt",".md",".rmd",".rds",".rdata",".rproj",".psyexp",".ipynb",".csv",".pdf",".xlsx",".mat",".zip",".json",".html"}

def require(ok,msg):
    if not ok: raise ValueError(msg)

def manifest():
    b=PRIOR.read_bytes()
    require(hashlib.sha1(b"blob "+str(len(b)).encode()+bytes(1)+b).hexdigest()==PRIOR_BLOB and
            hashlib.sha256(b).hexdigest()==PRIOR_SHA,"prior pin")
    j=json.loads(b)
    require(j["status"]=="CROSS_DISCIPLINARY_METADATA_ONLY" and not j["human_outcome_values_read"] and
            not j["protected_outcomes_read"] and not j["stimuli_downloaded"],"prior status")
    selected=[]
    for name,ids in SELECTED.items():
        inv=j["sources"][name]["inventory"]
        require(inv["complete"] and not inv["errors"] and not inv["outcomes_read"],"inventory status")
        files=[dict(m,source=name) for m in inv["files"] if m["public_file_id"] in ids]
        require(len(files)==len(ids) and {m["public_file_id"] for m in files}==ids,"selected membership")
        for m in files:
            require(m["node"]==SOURCES[name][0] and m["extension"] in {".py",".csv"} and
                    type(m["size"]) is int and 0<m["size"]<=5_000_000 and
                    re.fullmatch(r"[0-9a-f]{64}",m["sha256"]),"file pin")
        selected.extend(files)
    require(sum(m["size"] for m in selected)<=7_000_000,"byte bound")
    return j,selected

def download(m,root):
    q=urllib.parse.urlsplit(SOURCES[m["source"]][2]).query
    url=f'https://osf.io/download/{m["public_file_id"]}/'+("?" + q if q else "")
    p=root/m["public_file_id"]
    subprocess.run(["curl","--fail","--silent","--show-error","--location","--proto","=https",
                    "--proto-redir","=https","--max-time","45","--max-filesize",str(m["size"]),
                    "--output",str(p),url],check=True,capture_output=True)
    raw=p.read_bytes()
    require(len(raw)==m["size"] and hashlib.sha256(raw).hexdigest()==m["sha256"],"source size/hash")
    return raw

def py_schema(raw):
    require(len(raw)<=50_000,"static code bound")
    tree=ast.parse(raw.decode("utf-8-sig"))
    signals=[]
    fields=set()
    for n in ast.walk(tree):
        if isinstance(n,(ast.Name,ast.Attribute)):
            name=n.id if isinstance(n,ast.Name) else n.attr
            if SCHEMA.search(name) and re.fullmatch(r"[A-Za-z_][A-Za-z_0-9]{0,79}",name):
                signals.append((n.lineno,name))
        elif isinstance(n,ast.Constant) and isinstance(n.value,str):
            # Only masked schema-like literal field labels; no paths or data values.
            if len(n.value)<=80 and re.fullmatch(r"[A-Za-z][A-Za-z_0-9 ]*",n.value) and SCHEMA.search(n.value):
                hint=masked(n.value)
                if hint: fields.add(hint)
    return {"static_signals":[{"line":i,"identifier":s} for i,s in sorted(set(signals))[:250]],
            "masked_field_literals":sorted(fields),"source_executed":False}

def inspect_file(m,root):
    meta={k:m[k] for k in ("source","public_file_id","extension","size","sha256")}
    try:
        raw=download(m,root)
        details=csv_schema(raw)[0] if m["extension"]==".csv" else py_schema(raw)
        return dict(meta,**details)
    except Exception as e:
        return dict(meta,exception=type(e).__name__)

def antoun_file_types(prior,fetch=get):
    # Reinspect metadata only, so "other" can be classified without opening payloads.
    original={m["public_file_id"]:m for m in prior["sources"]["antoun_shape"]["inventory"]["files"]}
    types={}
    root,_,share=SOURCES["antoun_shape"]
    def capture(url):
        j=fetch(metadata_url(url,share))
        for v in j.get("data",[]):
            a=v.get("attributes",{})
            if a.get("kind")!="file": continue
            m=file_meta(v,root,[])
            ident=m["public_file_id"]
            require(ident in original and m["size"]==original[ident]["size"] and
                    m["sha256"]==original[ident]["sha256"],"Antoun file pin")
            suffix=PurePosixPath(a.get("name","")).suffix.lower()
            types[ident]={"extension":suffix if suffix in SAFE_EXT else "other",
                          "role_hints":original[ident]["role_hints"]}
        return j
    inv=audit_osf(root,fetch=capture)
    require(inv["complete"] and set(types)==set(original),"Antoun inventory parity")
    return types

def allowed_landing(url):
    p=urllib.parse.urlsplit(url)
    return (p.scheme=="https" and p.netloc in {"leicester.figshare.com","figshare.com","www.figshare.com"} and
            not p.username and not p.password and
            (re.fullmatch(r"/s/[a-f0-9]{20}/?",p.path) or
             re.fullmatch(r"/articles/(?:[A-Za-z0-9_-]+/){1,5}[0-9]+(?:/[0-9]+)?/?",p.path)))

class LandingRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,req,fp,code,msg,headers,newurl):
        if not allowed_landing(newurl):
            raise ValueError("non-landing redirect")
        return super().redirect_request(req,fp,code,msg,headers,newurl)

class Landing(HTMLParser):
    def __init__(self):
        super().__init__()
        self.meta={}
        self.files=set()
        self.in_title=False
        self.title=[]
    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        if tag=="title": self.in_title=True
        if tag=="meta":
            key=a.get("name") or a.get("property")
            val=a.get("content","")
            if key in {"og:title","citation_title","citation_doi","og:type"} and len(val)<=300:
                self.meta[key]=val
        for key in ("href","content"):
            v=a.get(key,"")
            m=re.search(r"/(?:ndownloader/)?files/([0-9]{1,12})(?:[/?#]|$)",v)
            if m: self.files.add(int(m[1]))
    def handle_endtag(self,tag):
        if tag=="title": self.in_title=False
    def handle_data(self,data):
        if self.in_title and len("".join(self.title))<300: self.title.append(data)

def landing_schema(raw):
    require(len(raw)<=4_000_000,"landing size")
    html=raw.decode("utf-8",errors="replace")
    p=Landing()
    p.feed(html)
    # Candidate IDs only; verify against explicit archive metadata before any download.
    ids=sorted(set(int(v) for v in re.findall(r'"(?:articleId|article_id)"\s*:\s*(\d{1,12})\b',html)))[:40]
    return {"metadata":p.meta,"title":"".join(p.title)[:300],"article_id_candidates":ids,
            "linked_file_id_candidates":sorted(p.files)[:100],"html_sha256":hashlib.sha256(raw).hexdigest()}

def probe_landing(url):
    require(url in SHARES.values() and allowed_landing(url),"registered landing only")
    opener=urllib.request.build_opener(LandingRedirect)
    req=urllib.request.Request(url,headers={"Accept":"text/html","User-Agent":"Mozilla/5.0"})
    with opener.open(req,timeout=25) as res:
        require(allowed_landing(res.geturl()) and res.headers.get_content_type()=="text/html","landing response type")
        raw=res.read(4_000_001)
        return {"http":res.status,**landing_schema(raw)}

def inspect():
    prior,files=manifest()
    report={"status":"CROSS_DISCIPLINARY_SCHEMA_PARTIAL","prior_blob":PRIOR_BLOB,
            "files":[],"human_outcome_values_read":False,"protected_outcomes_read":False,
            "stimuli_downloaded":False,"independent_qualified":False}
    with tempfile.TemporaryDirectory() as tmp, ThreadPoolExecutor(max_workers=4) as pool:
        report["files"]=list(pool.map(lambda m:inspect_file(m,Path(tmp)),files))
    try: report["antoun_file_types"]=antoun_file_types(prior)
    except Exception as e: report["antoun_metadata_error"]=type(e).__name__
    report["published_landing_pages"]={}
    for name,url in SHARES.items():
        try: report["published_landing_pages"][name]=probe_landing(url)
        except urllib.error.HTTPError as e: report["published_landing_pages"][name]={"http":e.code}
        except Exception as e: report["published_landing_pages"][name]={"exception":type(e).__name__}
    if all("exception" not in x for x in report["files"]) and "antoun_file_types" in report:
        report["status"]="CROSS_DISCIPLINARY_SCHEMA_ONLY"
    return report

if __name__=="__main__":
    Path(sys.argv[1]).write_text(json.dumps(inspect(),indent=2,allow_nan=False)+"\n")
