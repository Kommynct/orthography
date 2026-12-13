"""Metadata only from the explicit reader-facing share published by Pető et al."""
import hashlib
import json
import re
import sys
import urllib.parse
from pathlib import Path

from recognition_sources import audit_osf, get

ROOT=Path(__file__).parent
PRIOR=ROOT/"results/recognition-source/recognition-source-20261212-01/source.json"
PRIOR_BLOB="1a350f9f7db3d10e217d29e7ebbceb282226e32f"
ARTICLE="https://doi.org/10.1007/s10339-024-01244-7"
PUBLISHED_SHARE="https://osf.io/kb9qc/?view_only=fef32cc58a9b46b5993b657b408b54d7"
NODE="kb9qc"


def share_url(url):
    p=urllib.parse.urlsplit(url)
    # Only OSF API file/child collections returned by the source inventory.
    if (p.scheme!="https" or p.netloc!="api.osf.io" or p.fragment or
        not re.fullmatch(r"/v2/(?:nodes/[a-z0-9]{5,24}/(?:children|files/osfstorage)(?:/[a-zA-Z0-9_-]+)*/?|files/[a-zA-Z0-9_-]+/files/?)",p.path)):
        raise ValueError("metadata endpoint outside published share")
    key=urllib.parse.parse_qs(urllib.parse.urlsplit(PUBLISHED_SHARE).query)["view_only"][0]
    q=urllib.parse.parse_qsl(p.query,keep_blank_values=True)
    old=[v for k,v in q if k=="view_only"]
    if old and old!=[key]:
        raise ValueError("unexpected share token")
    if not old:
        q.append(("view_only",key))
    return urllib.parse.urlunsplit((p.scheme,p.netloc,p.path,urllib.parse.urlencode(q),""))


def inspect(fetch=get):
    raw=PRIOR.read_bytes()
    if hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()!=PRIOR_BLOB:
        raise ValueError("prior metadata blob")
    before=json.loads(raw)["peto"]
    if before["root"]!=NODE or before["complete"] or before["file_count"]!=0 or \
       {e.get("http") for e in before["errors"]}!={401} or before["outcomes_read"]:
        raise ValueError("prior metadata status")
    current=audit_osf(NODE,fetch=lambda u:fetch(share_url(u)))
    # No payloads, raw filenames, participant identifiers, or outcome fields are exported.
    return {"status":"PUBLISHED_SHARE_METADATA_ONLY" if current["complete"] else "PUBLISHED_SHARE_METADATA_PARTIAL",
            "article":ARTICLE,"prior_blob":PRIOR_BLOB,"prior_http":[401,401],
            "scope":"published root, its folder listings and public children only",
            "inventory":current,"human_outcome_values_read":False,"protected_outcomes_read":False,
            "independent_qualified":False}


if __name__=="__main__":
    try:
        report=inspect()
    except Exception as e:
        report={"status":"PUBLISHED_SHARE_METADATA_FAILED","exception":type(e).__name__,
                "human_outcome_values_read":False,"protected_outcomes_read":False,"independent_qualified":False}
    Path(sys.argv[1]).write_text(json.dumps(report,indent=2,allow_nan=False)+"\n")
