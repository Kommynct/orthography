"""Public source inventory for named familiar-family mechanism candidates."""
import hashlib
import json
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

from learned_identity_source import metadata_url
from non_latin_provenance import ARTICLE, PREDECESSOR, article_url, metadata
from public_recognition_discovery import ENDPOINTS, LEDGERS, ROOT, NoRedirect, fetch
from recognition_sources import audit_osf, get, role_info

OSF = {"scaltritti": ("gqstj", "10.3758/s13414-021-02273-6"),
       "frey": ("kxqyg", "10.1038/s41598-026-38243-x")}
WIENS_DOI = "10.17045/sthlmuni.26879077"
WIENS_ID = 26879077
WIENS_PAPER = "10.1016/j.neuropsychologia.2026.109371"
MARKERS = re.compile(r"scaltritti|gqstj|02273-6|dufau|wiens|26879077|nm001132|109371|frey|kxqyg|38243-x", re.I)


def require(ok, message):
    if not ok:
        raise ValueError(message)


def failure(exc):
    return {"exception": type(exc).__name__,
            **({"http": exc.code} if isinstance(exc, urllib.error.HTTPError) else {})}


def osf_inventory(name, getter=get):
    node, paper = OSF[name]
    base = "https://api.osf.io/v2/nodes/" + node + "/"
    project = getter(base)["data"]
    a = project["attributes"]
    require(project["id"] == node and a["public"] is True, "public exact project")
    inv = audit_osf(node, fetch=lambda u: getter(metadata_url(u, "https://osf.io/" + node + "/")))
    relation = project.get("relationships", {}).get("license", {}).get("links", {}).get("related", {})
    link = relation.get("href") if isinstance(relation, dict) else relation
    license_meta = None
    if isinstance(link, str):
        p = urllib.parse.urlsplit(link)
        if (p.scheme == "https" and p.netloc == "api.osf.io"
                and re.fullmatch(r"/v2/licenses/[a-zA-Z0-9_-]+/?", p.path)
                and not p.query and not p.fragment):
            try:
                lic = getter(link)["data"]
                license_meta = {"id": lic["id"], "name": lic.get("attributes", {}).get("name")}
            except Exception as exc:
                license_meta = failure(exc)
    return {"paper": paper, "root": node, "title": str(a.get("title", ""))[:500],
            "license": license_meta, "inventory": inv}


def wiens_record(fetcher=fetch):
    query = {"query": 'doi:"' + WIENS_DOI + '"', "page[size]": 10,
             "page[number]": 1,
             "fields[dois]": "titles,url,types,relatedIdentifiers"}
    j = fetcher(ENDPOINTS["datacite"] + "?" + urllib.parse.urlencode(query))
    matches = [row for row in j.get("data", [])
               if str(row.get("id", "")).lower() == WIENS_DOI]
    require(len(matches) == 1, "exact DOI registration")
    a = matches[0]["attributes"]
    p = urllib.parse.urlsplit(a.get("url", ""))
    require(p.scheme == "https" and p.hostname and
            (p.hostname == "figshare.com" or p.hostname.endswith(".figshare.com")) and
            not p.username and not p.password and not p.fragment and
            p.path.startswith("/articles/") and
            re.search(r"/" + str(WIENS_ID) + r"(?:/\d+)?/?$", p.path),
            "DOI-verified Figshare record")
    return {"doi": WIENS_DOI, "landing_url": urllib.parse.urlunsplit(
                (p.scheme, p.netloc, p.path, "", "")),
            "title": str(a.get("titles", [{}])[0].get("title", ""))[:500]}


def figshare_metadata(url):
    expected = "https://api.figshare.com/v2/articles/" + str(WIENS_ID)
    require(url == expected, "exact article metadata only")
    req = urllib.request.Request(url, headers={"Accept": "application/json"})
    with urllib.request.build_opener(NoRedirect).open(req, timeout=25) as res:
        require(res.status == 200 and res.geturl() == url, "exact metadata endpoint")
        raw = res.read(4_000_001)
    require(len(raw) <= 4_000_000, "metadata bound")
    return json.loads(raw)


def wiens(fetcher=fetch, getter=figshare_metadata):
    registration = wiens_record(fetcher)
    j = getter("https://api.figshare.com/v2/articles/" + str(WIENS_ID))
    require(j.get("id") == WIENS_ID and str(j.get("doi", "")).lower() == WIENS_DOI,
            "exact article linkage")
    rows = j.get("files", [])
    require(isinstance(rows, list) and len(rows) <= 1200, "metadata file bound")
    files = []
    for f in rows:
        name = f.get("name", "")
        ext, roles = role_info(name)
        # Classify only metadata; do not export filenames or download any EEG.
        tags = set(roles)
        for term in ("log", "eeg", "psychopy", "code", "script", "experiment", "behavior", "behaviour", "readme", "stimuli"):
            if term in name.lower():
                tags.add(term)
        files.append({"id": f.get("id"), "size": f.get("size"), "extension": ext,
                      "role_hints": sorted(tags), "computed_md5": f.get("computed_md5"),
                      "supplied_md5": f.get("supplied_md5"), "is_link_only": f.get("is_link_only")})
    return {"paper": WIENS_PAPER, "registration": registration, "id": WIENS_ID,
            "version": j.get("version"), "title": str(j.get("title", ""))[:500],
            "license": (j.get("license") or {}).get("name"),
            "files": files, "file_count": len(files), "eeg_downloaded": False}


def predecessor(probe=None, landing=metadata):
    # Diagnose the exact DOI redirect without following a PDF or reading outcomes.
    if probe is None:
        def probe():
            req = urllib.request.Request(PREDECESSOR, method="HEAD")
            try:
                with urllib.request.build_opener(NoRedirect).open(req, timeout=15) as res:
                    return res.status, res.headers.get("Location")
            except urllib.error.HTTPError as exc:
                return exc.code, exc.headers.get("Location")
    status, loc = probe()
    result = {"http": status, "body_read": False, "landing": None}
    if status not in (301, 302, 303, 307, 308) or not isinstance(loc, str):
        return result
    p = urllib.parse.urlsplit(urllib.parse.urljoin(PREDECESSOR, loc))
    result["redirect_host"] = p.hostname
    result["redirect_path"] = p.path[:500]
    result["redirect_scheme"] = p.scheme
    if (p.scheme in {"http", "https"} and p.netloc in {"www.jstage.jst.go.jp", "jstage.jst.go.jp"}
            and not p.query and not p.fragment):
        # Only observed J-STAGE article path, upgrading legacy HTTP to HTTPS.
        url = urllib.parse.urlunsplit(("https", p.netloc, p.path, "", ""))
        if article_url(url):
            try:
                result["landing"] = landing(url)
            except Exception as exc:
                result["landing"] = failure(exc)
    return result


def inspect():
    ledgers = {}
    for rel in LEDGERS:
        b = (ROOT / rel).read_bytes()
        ledgers[rel] = {"sha256": hashlib.sha256(b).hexdigest(),
                        "matches": [{"line": i, "terms": sorted(set(x.lower() for x in MARKERS.findall(line)))}
                                    for i, line in enumerate(b.decode("utf-8").splitlines(), 1)
                                    if MARKERS.search(line)]}
    out = {"status": "FAMILIAR_FAMILY_METADATA_ONLY", "ledgers": ledgers, "sources": {},
           "human_outcome_values_read": False, "protected_outcomes_read": False,
           "stimuli_downloaded": False, "independent_qualified": False}
    for name, fn in [(name, lambda name=name: osf_inventory(name)) for name in OSF] + [
            ("wiens", wiens), ("matsuda_predecessor", predecessor)]:
        try:
            out["sources"][name] = fn()
        except Exception as exc:
            out["sources"][name] = failure(exc)
    return out


if __name__ == "__main__":
    Path(sys.argv[1]).write_text(json.dumps(inspect(), ensure_ascii=False,
                                           indent=2, allow_nan=False) + "\n")
