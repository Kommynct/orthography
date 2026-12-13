"""Exact public schema checks for the newly resolved recognition archives."""
import hashlib,json,re,subprocess,sys,tempfile,urllib.parse,urllib.request
from html.parser import HTMLParser
from pathlib import Path
from public_recognition_followup import migrated,allowed,NoRedirect,XIE_SHARES
from public_recognition_discovery import normalize,LEDGERS
from learned_identity_schema import csv_schema,masked
from peto_source_schema import workbook_structure

ROOT=Path(__file__).resolve().parents[2]
PRIOR=Path(__file__).parent/"results/public-recognition-followup/public-recognition-followup-20261213-01/source.json"
BLOB="fb9f49a5e10e77bf58383ffd4c18093be9598884"
FILES={14452640:"Participant_visualspan_RawAccuracy.xlsx",14452634:"MATLAB script visual span"}
MAX_BYTES=8_000_000

def require(ok,message):
    if not ok:raise ValueError(message)

def manifest():
    raw=PRIOR.read_bytes()
    require(hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()==BLOB,"prior blob")
    j=json.loads(raw)
    require(not j["human_outcome_values_read"] and not j["protected_outcomes_read"] and
            not j["stimuli_downloaded"],"prior status")
    inv=j["osf"]["6ej8g"]
    require(inv["complete"] and not inv["errors"] and len(inv["files"])==inv["file_count"]==8,"inventory")
    for f in inv["files"]:
        require(f["node"]=="6ej8g" and f["extension"]==".csv" and
                re.fullmatch(r"[a-z0-9]{5,24}",f["public_file_id"] or "") and
                re.fullmatch(r"[a-f0-9]{64}",f["sha256"] or "") and
                type(f["size"]) is int and 0<f["size"]<=MAX_BYTES,"file pin")
    require(sum(f["size"] for f in inv["files"])<=MAX_BYTES,"total bound")
    for url,ident in zip(XIE_SHARES,FILES):
        x=j["xie"][url]
        require(x["status"]=="LANDING_METADATA_ONLY" and x["metadata"]["og:title"]==FILES[ident]
                and x["linked_file_id_candidates"]==[ident],"published file link")
    return j,inv["files"]

class Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links=[]
        self.title=None
    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        if tag=="meta" and a.get("property")=="og:title":
            self.title=a.get("content")
        for key in ("href","content"):
            v=a.get(key)
            if isinstance(v,str):self.links.append(v)

def file_link(base,raw,ident):
    require(len(raw)<=4_000_000 and ident in FILES,"landing bound")
    parser=Links()
    parser.feed(raw.decode("utf-8",errors="replace"))
    require(parser.title==FILES[ident],"title parity")
    links=set()
    for value in parser.links:
        url=urllib.parse.urljoin(base,value)
        p=urllib.parse.urlsplit(url)
        if (p.scheme=="https" and p.netloc in {"figshare.le.ac.uk","leicester.figshare.com","figshare.com",
                                                "www.figshare.com","api.figshare.com","ndownloader.figshare.com"}
            and not p.username and not p.password and not p.fragment
            and re.fullmatch(r"/(?:ndownloader/)?files/"+str(ident)+r"/?",p.path)):
            # The exact author-linked file, never a fabricated URL or query.
            links.add(url)
    require(len(links)==1,"exact linked file")
    return links.pop()

def download(url,path,cap):
    subprocess.run(["curl","--fail","--silent","--show-error","--location","--max-redirs","3",
                    "--proto","=https","--proto-redir","=https","--max-time","45",
                    "--max-filesize",str(cap),"--output",str(path),url],check=True,capture_output=True)
    require(0<path.stat().st_size<=cap,"download bound")
    return path.read_bytes()

def xie_file(url,ident,root):
    base=migrated(url)
    token=urllib.parse.urlsplit(url).path.rsplit("/",1)[-1]
    req=urllib.request.Request(base,headers={"Accept":"text/html","User-Agent":"Mozilla/5.0"})
    with urllib.request.build_opener(NoRedirect).open(req,timeout=20) as res:
        require(res.status==200 and allowed(res.geturl(),token) and res.headers.get_content_type()=="text/html","landing parity")
        link=file_link(base,res.read(4_000_001),ident)
    p=root/str(ident)
    raw=download(link,p,MAX_BYTES)
    result={"file_id":ident,"source_title":FILES[ident],"size":len(raw),"sha256":hashlib.sha256(raw).hexdigest(),
            "link_host":urllib.parse.urlsplit(link).hostname,"exact_published_link":True,
            "preexisting_file_checksum":False}
    if ident==14452640:
        require(raw.startswith(b"PK\x03\x04"),"xlsx signature")
        result.update(workbook_structure(p))
    else:
        require(len(raw)<=200_000 and b"\0" not in raw,"script text bound")
        src=raw.decode("utf-8-sig")
        fields=set()
        for line in src.splitlines():
            # No script execution or source values exported.
            for word in re.findall(r"[A-Za-z_][A-Za-z0-9_]{0,80}",line):
                if re.search(r"(?i)accura|correct|response|resp|target|character|letter|stim|font|trigram|participant|subject|trial|xls|readtable|choice|position",word):
                    fields.add(word)
        result.update({"schema_identifiers":sorted(fields)[:250],"code_executed":False})
    return result

def inspect():
    j,files=manifest()
    out={"status":"NEW_RECOGNITION_SCHEMA_ONLY","prior_blob":BLOB,"osf":[],"xie":[],
         "human_outcome_values_read":False,"protected_outcomes_read":False,"stimuli_downloaded":False,
         "independent_qualified":False}
    with tempfile.TemporaryDirectory() as t:
        root=Path(t)
        for f in files:
            ident=f["public_file_id"]
            try:
                p=root/ident
                raw=download("https://osf.io/download/"+ident+"/",p,f["size"])
                require(len(raw)==f["size"] and hashlib.sha256(raw).hexdigest()==f["sha256"],"source parity")
                schema,_=csv_schema(raw)
                out["osf"].append({"id":ident,"sha256":f["sha256"],"size":f["size"],**schema})
            except Exception as e:
                out["osf"].append({"id":ident,"exception":type(e).__name__})
        for url,ident in zip(XIE_SHARES,FILES):
            try:out["xie"].append(xie_file(url,ident,root))
            except Exception as e:out["xie"].append({"file_id":ident,"exception":type(e).__name__})
    if any("exception" in v for v in out["osf"]+out["xie"]):out["status"]="NEW_RECOGNITION_SCHEMA_PARTIAL"
    return out

if __name__=="__main__":
    Path(sys.argv[1]).write_text(json.dumps(inspect(),indent=2,allow_nan=False)+"\n")
