"""Bounded published-source inventory, no response payload or stimulus download."""
import json
import re
import sys
import urllib.parse
from pathlib import Path

from recognition_sources import audit_osf, get

SOURCES = {
    "jacoby": ("gt724", "https://doi.org/10.1038/s41598-024-70163-6",
               "https://osf.io/gt724/?view_only=5d5e3d33ab324a82aea3af17db7a577b"),
    "diel": ("zsnkr", "https://doi.org/10.1371/journal.pone.0273861",
             "https://osf.io/zsnkr/"),
}

def metadata_url(url, share):
    p = urllib.parse.urlsplit(url)
    if (p.scheme != "https" or p.netloc != "api.osf.io" or p.fragment or
        not re.fullmatch(r"/v2/(?:nodes/[a-z0-9]{5,24}/(?:children|files/osfstorage)(?:/[a-zA-Z0-9_-]+)*/?|files/[a-zA-Z0-9_-]+/files/?)", p.path)):
        raise ValueError("not a metadata collection")
    published = urllib.parse.parse_qs(urllib.parse.urlsplit(share).query).get("view_only", [])
    query = urllib.parse.parse_qsl(p.query, keep_blank_values=True)
    previous = [v for k,v in query if k == "view_only"]
    if previous and previous != published:
        raise ValueError("unexpected share token")
    if published and not previous:
        query.append(("view_only", published[0]))
    return urllib.parse.urlunsplit((p.scheme,p.netloc,p.path,urllib.parse.urlencode(query),""))

def inspect(fetch=get):
    sources = {}
    for name, (root, article, share) in SOURCES.items():
        try:
            inventory = audit_osf(root, fetch=lambda u:fetch(metadata_url(u, share)))
            sources[name] = {"article":article, "inventory":inventory}
        except Exception as exc:
            sources[name] = {"article":article, "exception":type(exc).__name__}
    complete = all(v.get("inventory",{}).get("complete",False) for v in sources.values())
    return {"status":"LEARNED_IDENTITY_METADATA_ONLY" if complete else "LEARNED_IDENTITY_METADATA_PARTIAL",
            "sources":sources,"human_outcome_values_read":False,"protected_outcomes_read":False,
            "stimuli_downloaded":False,"independent_qualified":False}

if __name__ == "__main__":
    Path(sys.argv[1]).write_text(json.dumps(inspect(),indent=2,allow_nan=False)+"\n")
