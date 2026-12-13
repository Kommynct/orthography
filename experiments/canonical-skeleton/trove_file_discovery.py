"""Bounded public OSF Trove file metadata discovery, no file downloads."""
import hashlib
import json
import re
import sys
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import urlencode, urlsplit
from urllib.request import Request, build_opener, HTTPRedirectHandler

from recognition_sources import role_info

ENDPOINT = "https://share.osf.io/trove/index-card-search"
FILE_TYPE = "https://osf.io/vocab/2022/File"
PAGE_SIZE = 20
LEDGERS = ("history/DATA.md", "history/DATA-ARCHIVE-20261213-PRESCORE.md")
QUERIES = (
    ("control", "fileName", "codebook"),
    ("crowding", "fileName,filePath", "crowding | flanker | uncrowded"),
    ("masking", "fileName,filePath", "masking | tachistoscope | backwardmask"),
    ("identification", "fileName,filePath", "identification | optotype | visualspan"),
    ("glyph", "fileName,filePath", "glyph | falsefont | novelletter | artificialscript"),
    ("choice", "fileName,filePath", "4afc | 6afc | 8afc | 10afc | confusion"),
    ("crowding_project", "isContainedBy.title", 'crowding | "visual span" | "letter identification"'),
    ("symbol_project", "isContainedBy.title", '"symbol recognition" | "shape identification" | "optotype"'),
    ("learning_project", "isContainedBy.title", '"artificial orthography" | "novel symbols" | "visual expertise"'),
    ("degradation_project", "isContainedBy.title", '"visual masking" | "visual identification" | "peripheral recognition"'),
)

class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None

def query_url(path, terms):
    if path not in {q[1] for q in QUERIES}:
        raise ValueError("unknown search field")
    return ENDPOINT + "?" + urlencode({
        "cardSearchFilter[resourceType]": FILE_TYPE,
        "cardSearchText[" + path + "]": terms,
        "page[size]": PAGE_SIZE,
        "acceptMediatype": "application/vnd.api+json",
    })

def get(url):
    u = urlsplit(url)
    if u.scheme != "https" or u.netloc != "share.osf.io" or u.path != "/trove/index-card-search":
        raise ValueError("metadata endpoint only")
    req = Request(url, headers={"Accept": "application/vnd.api+json",
                                "User-Agent": "orthography-metadata-audit/1"})
    with build_opener(NoRedirect()).open(req, timeout=15) as response:
        raw = response.read(5_000_001)
        if len(raw) > 5_000_000:
            raise ValueError("metadata size bound")
        return json.loads(raw)

def literals(obj, key):
    return [v["@value"] for v in obj.get(key, []) if isinstance(v, dict)
            and isinstance(v.get("@value"), str)]

def iris(obj, key):
    return [v["@id"] for v in obj.get(key, []) if isinstance(v, dict)
            and isinstance(v.get("@id"), str)]

def osf_id(iri):
    m = re.fullmatch(r"https://osf\.io/([a-z0-9]{5,24})/?", iri)
    return m.group(1) if m else None

def ledger_matches(terms, ledgers):
    return sorted({t for t in terms if len(t) >= 5 and any(
        re.search(r"(?<![a-z0-9])" + re.escape(t.casefold()) + r"(?![a-z0-9])", l)
        for l in ledgers)})

def project_record(parent, ledgers):
    pid = osf_id(parent.get("@id", ""))
    if not pid:
        return None
    title = next(iter(literals(parent, "title")), "")[:500]
    surnames = sorted({s[:120] for c in parent.get("creator", []) if isinstance(c, dict)
                       for s in literals(c, "foaf:familyName")})
    dois = sorted({s for s in literals(parent, "identifier") + iris(parent, "sameAs")
                   if re.match(r"https://doi\.org/10\.", s, re.I)})
    terms = [pid, title, *surnames, *(d[16:] for d in dois)]
    return {"id": pid, "title": title, "author_surnames": surnames[:50], "dois": dois,
            "ledger_string_matches": ledger_matches(terms, ledgers)}

def file_record(meta, ledgers):
    if not set(iris(meta, "resourceType")) & {"File", FILE_TYPE}:
        raise ValueError("non-file card")
    fid = osf_id(meta.get("@id", ""))
    names = literals(meta, "fileName")
    paths = literals(meta, "filePath")
    if not fid or len(names) != 1:
        raise ValueError("missing file identity")
    name = names[0]
    ext, hints = role_info(name)
    for path in paths:
        hints += role_info(path)[1]
    checksums = sorted({v.rsplit(":", 1)[-1].lower()
                        for ver in meta.get("osf:hasFileVersion", []) if isinstance(ver, dict)
                        for v in iris(ver, "dcterms:requires")
                        if re.fullmatch(r"urn:checksum:sha-256::[a-fA-F0-9]{64}", v)})
    parents = [p for obj in meta.get("isContainedBy", []) + meta.get("hasRoot", [])
               if isinstance(obj, dict) and (p := project_record(obj, ledgers))]
    return {"id": fid, "name_sha256": hashlib.sha256(name.encode()).hexdigest(),
            "extension": ext, "role_hints": sorted(set(hints)),
            "sha256_versions": checksums, "projects": parents,
            "file_id_ledger_matches": ledger_matches([fid], ledgers)}

def parse_page(doc, ledgers, limit=PAGE_SIZE):
    data = doc["data"]
    if data.get("type") != "index-card-search":
        raise ValueError("search type")
    total = data["attributes"]["totalResultCount"]
    if not isinstance(total, (int, str)) or isinstance(total, bool):
        raise ValueError("total count")
    result_refs = data.get("relationships", {}).get("searchResultPage", {}).get("data", [])
    if not isinstance(result_refs, list) or len(result_refs) > limit:
        raise ValueError("result page bound")
    included = {(r["type"], r["id"]): r for r in doc.get("included", [])}
    records = []
    for ref in result_refs:
        result = included[("search-result", ref["id"])]
        card = result["relationships"]["indexCard"]["data"]
        meta = included[("index-card", card["id"])]["attributes"]["resourceMetadata"]
        records.append(file_record(meta, ledgers))
    if isinstance(total, int) and (total < len(records) or (total and not records)):
        raise ValueError("inconsistent search count")
    return total, records

def discover(ledgers, fetch=get):
    queries, files = [], {}
    stop = None
    for label, field, terms in QUERIES:
        entry = {"id": label, "field": field, "terms": terms}
        queries.append(entry)
        if stop:
            entry.update(status="not_attempted", reason=stop)
            continue
        try:
            total, rows = parse_page(fetch(query_url(field, terms)), ledgers)
            entry.update(status="ok", total=total, retrieved=len(rows),
                         complete=isinstance(total, int) and total == len(rows))
            for row in rows:
                fid = row["id"]
                if fid not in files:
                    files[fid] = dict(row, queries=[])
                elif files[fid]["name_sha256"] != row["name_sha256"]:
                    raise ValueError("changing file identity")
                files[fid]["queries"].append(label)
        except HTTPError as exc:
            entry.update(status="http_error", http_status=exc.code)
            if exc.code in (401, 403, 429):
                stop = "provider_access_or_rate_limit"
        except (OSError, ValueError, KeyError, TypeError) as exc:
            entry.update(status="error", error=type(exc).__name__)
    project_ids = {p["id"] for f in files.values() for p in f["projects"]}
    return {"queries": queries, "files": list(files.values()),
            "unique_files": len(files), "unique_project_ids": len(project_ids),
            "control_positive": queries[0].get("status") == "ok" and bool(queries[0].get("retrieved"))}

def main():
    root = Path(__file__).resolve().parents[2]
    raw = [(root / name).read_bytes() for name in LEDGERS]
    result = discover([r.decode("utf-8").casefold() for r in raw])
    result.update(status="TROVE_FILE_INDEX_METADATA_ONLY",
                  ledger_sha256={name: hashlib.sha256(r).hexdigest() for name, r in zip(LEDGERS, raw)},
                  participant_payloads_downloaded=False, human_outcome_values_interpreted=False,
                  protected_outcomes_read=False, independent_qualified=False)
    Path(sys.argv[1]).write_text(json.dumps(result, indent=2, allow_nan=False) + "\n")

if __name__ == "__main__":
    main()
