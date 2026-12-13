"""New source metadata only: numeral confusions and feature conjunction learning."""
import json
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

from recognition_sources import audit_osf, get

GARRETT = "8sgy3"
FIGSHARE = "https://api.figshare.com/v2/articles/21268509"
ALLOWED = {"api.osf.io","api.figshare.com"}

def osf_url(url):
    p=urllib.parse.urlsplit(url)
    if (p.scheme!="https" or p.netloc!="api.osf.io" or p.fragment or
        not re.fullmatch(r"/v2/(?:nodes/[a-z0-9]{5,24}/(?:children|files/osfstorage)(?:/[a-zA-Z0-9_-]+)*/?|files/[a-zA-Z0-9_-]+/files/?)",p.path)):
        raise ValueError("nonmetadata endpoint")
    if "view_only" in urllib.parse.parse_qs(p.query):
        raise ValueError("unexpected access token")
    return url

def fig_get(url):
    if url!=FIGSHARE:
        raise ValueError("unapproved metadata endpoint")
    request=urllib.request.Request(url,headers={"User-Agent":"orthography-source-audit/1","Accept":"application/json"})
    with urllib.request.urlopen(request,timeout=25) as response:
        if response.geturl()!=url:
            raise ValueError("unexpected redirect")
        raw=response.read(4_000_001)
    if len(raw)>4_000_000:
        raise ValueError("metadata size bound")
    return json.loads(raw)

def fig_inventory(fetch=fig_get):
    j=fetch(FIGSHARE)
    if j.get("id")!=21268509 or not isinstance(j.get("files"),list) or len(j["files"])>200:
        raise ValueError("article metadata")
    result=[]
    for f in j["files"]:
        if type(f.get("id")) is not int or type(f.get("size")) is not int or f["size"]<0:
            raise ValueError("invalid file metadata")
        ext=Path(f.get("name","")).suffix.lower()
        if not re.fullmatch(r"\.[a-z0-9]{1,12}",ext):
            ext="other"
        md5=f.get("computed_md5")
        result.append({"id":f["id"],"size":f["size"],"extension":ext,
                       "md5":md5 if isinstance(md5,str) and re.fullmatch(r"[0-9a-f]{32}",md5) else None})
    if len({f["id"] for f in result})!=len(result):
        raise ValueError("duplicate file ID")
    license=j.get("license") or {}
    return {"article_id":j["id"],"version":j.get("version"),"doi":j.get("doi"),
            "license":license.get("name"),"files":result,"file_count":len(result),
            "complete":True,"outcomes_read":False}

def safe_source(fn):
    try:
        return fn()
    except urllib.error.HTTPError as exc:
        return {"http":exc.code,"complete":False,"outcomes_read":False}
    except Exception as exc:
        return {"exception":type(exc).__name__,"complete":False,"outcomes_read":False}

def inspect(osf_fetch=get, fig_fetch=fig_get):
    sources={
        "garrett":safe_source(lambda:audit_osf(GARRETT,fetch=lambda u:osf_fetch(osf_url(u)))),
        "karami":safe_source(lambda:fig_inventory(fig_fetch)),
    }
    return {"status":"NEW_NUMERAL_CONJUNCTION_METADATA_ONLY" if all(x["complete"] for x in sources.values()) else "NEW_NUMERAL_CONJUNCTION_METADATA_PARTIAL",
            "sources":sources,"human_outcome_values_read":False,"protected_outcomes_read":False,
            "stimuli_downloaded":False,"independent_qualified":False}

if __name__=="__main__":
    Path(sys.argv[1]).write_text(json.dumps(inspect(),indent=2,allow_nan=False)+"\n")
