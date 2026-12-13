"""Pinned discovery follow-up: migrated published landing pages and public file metadata only."""
import hashlib,json,re,sys,urllib.error,urllib.parse,urllib.request
from pathlib import Path
from public_recognition_discovery import NoRedirect, XIE_SHARES, LEDGERS, normalize, annotate
from cross_disciplinary_schema import landing_schema
from learned_identity_source import metadata_url
from recognition_sources import audit_osf, get

ROOT=Path(__file__).resolve().parents[2]
PRIOR=Path(__file__).parent/"results/public-recognition-discovery/public-recognition-discovery-20261213-01/source.json"
PRIOR_BLOB="734c0edbaaaf8ab1d0b5613f1d7179206d43f537"
HOST="figshare.le.ac.uk"
OSF=("2xgjt","6ej8g")

def require(ok,message):
    if not ok: raise ValueError(message)

def migrated(url):
    require(url in XIE_SHARES,"published original only")
    return urllib.parse.urlunsplit(("https",HOST,urllib.parse.urlsplit(url).path,"",""))

def allowed(url,token):
    p=urllib.parse.urlsplit(url)
    return (p.scheme=="https" and p.netloc in {HOST,"leicester.figshare.com","figshare.com","www.figshare.com"}
            and not p.query and not p.fragment and not p.username and not p.password
            and (p.path.rstrip("/")=="/s/"+token or
                 re.fullmatch(r"/articles/(?:[A-Za-z0-9_-]+/){1,5}[0-9]+(?:/[0-9]+)?/?",p.path)))

def probe(url):
    current=migrated(url)
    token=urllib.parse.urlsplit(url).path.rsplit("/",1)[-1]
    hops=[]
    opener=urllib.request.build_opener(NoRedirect)
    for _ in range(4):
        require(allowed(current,token),"not registered landing")
        req=urllib.request.Request(current,headers={"Accept":"text/html","User-Agent":"Mozilla/5.0"})
        try:
            with opener.open(req,timeout=20) as res:
                content_type=res.headers.get_content_type()
                hops.append({"host":urllib.parse.urlsplit(current).hostname,"http":res.status,"type":content_type})
                if not allowed(res.geturl(),token) or content_type!="text/html":
                    return {"hops":hops,"status":"NON_LANDING_TYPE","body_read":False}
                b=res.read(4_000_001)
                return {"hops":hops,"status":"LANDING_METADATA_ONLY","body_read":True,**landing_schema(b)}
        except urllib.error.HTTPError as e:
            target=urllib.parse.urljoin(current,e.headers.get("Location","")) if e.headers.get("Location") else ""
            hops.append({"host":urllib.parse.urlsplit(current).hostname,"http":e.code,
                         "redirect_host":urllib.parse.urlsplit(target).hostname if target else None})
            if e.code not in {301,302,303,307,308} or not target or not allowed(target,token) or target==current:
                return {"hops":hops,"status":"UNRESOLVED","body_read":False}
            current=target
    return {"hops":hops,"status":"REDIRECT_LIMIT","body_read":False}

def inspect():
    raw=PRIOR.read_bytes()
    require(hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()==PRIOR_BLOB,"prior blob")
    prior=json.loads(raw)
    require(prior["unique_records"]==198 and len(prior["query_results"])==56 and
            not prior["human_outcome_values_read"] and not prior["protected_outcomes_read"],"prior status")
    require(all(x["http"]==301 and x["redirect_host"]==HOST and x["redirect_kind"]=="share"
                for x in prior["xie_published_share_head"]),"verified migration")
    selected={r["id"]:r for r in prior["records"]}
    for node in OSF:
        require("osf:"+node in selected,"discovered candidate")
        require(not [x for x in selected["osf:"+node]["ledger_matches"] if x!="url:https://doi.org/"],"previously registered candidate")
    # Correct only the spurious bare DOI prefix marker in the exact historical report.
    matches={r["id"]:[x for x in r["ledger_matches"] if x!="url:https://doi.org/"] for r in prior["records"]}
    matches={k:v for k,v in matches.items() if v}
    out={"status":"RECOGNITION_FOLLOWUP_METADATA_ONLY","prior_blob":PRIOR_BLOB,
         "original_marker_count":prior["known_ledger_matches"],"corrected_marker_count":len(matches),
         "corrected_matches":matches,"xie":{},"osf":{},"human_outcome_values_read":False,
         "protected_outcomes_read":False,"stimuli_downloaded":False,"independent_qualified":False}
    for u in XIE_SHARES:
        try: out["xie"][u]=probe(u)
        except (OSError,ValueError) as e: out["xie"][u]={"exception":type(e).__name__}
    for node in OSF:
        try: out["osf"][node]=audit_osf(node,fetch=lambda u:get(metadata_url(u,"https://osf.io/"+node+"/")))
        except (OSError,ValueError) as e: out["osf"][node]={"exception":type(e).__name__}
    return out

if __name__=="__main__":
    Path(sys.argv[1]).write_text(json.dumps(inspect(),indent=2,allow_nan=False)+"\n")
