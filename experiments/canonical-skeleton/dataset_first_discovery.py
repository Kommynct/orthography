"""File-index-first discovery: published archive metadata only, never trial payloads."""
import hashlib
import json
import re
import sys
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import urlencode, urlsplit
from urllib.request import Request, build_opener, HTTPRedirectHandler

from recognition_sources import audit_osf, role_info

HOSTS = ("dataverse.harvard.edu", "dataverse.nl", "borealisdata.ca")
OSF = ("tye24", "e8htb")
PAGE_SIZE = 40
MAX_PAGES = 2
STOP = {401, 403, 429}
QUERIES = (
    ("control", "variableName:response"),
    ("identity", "variableName:target_identity AND variableName:response_identity"),
    ("target_choice", "variableName:target AND variableName:choice AND variableName:trial"),
    ("target_response", "variableName:target AND variableName:response AND variableName:subject"),
    ("trial_response", "variableName:stimulus AND variableName:response AND variableName:trial"),
    ("stim_choice", "variableName:stimulus AND variableName:choice AND variableName:participant"),
    ("letter_response", "variableName:target_letter AND variableName:response"),
    ("flanked", "variableName:target AND variableName:response AND variableName:flanker"),
    ("masked", "variableName:stimulus AND variableName:response AND variableName:mask"),
    ("explicit_answer", "variableName:correct_response AND variableName:response AND variableName:stimulus"),
    ("offers", "variableName:target AND variableName:response AND variableName:alternatives"),
    ("identity_label", 'variableLabel:"stimulus identity" AND variableLabel:response'),
    ("trial_file", 'fileDescription:"trial-level" AND fileDescription:response AND fileDescription:stimulus'),
    ("codebook", "fileName:codebook AND fileDescription:response AND fileDescription:stimulus"),
)
DOI = re.compile(r"10\.\d{4,9}/[A-Za-z0-9._;()/:\-]+", re.I)

class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None

def get(url):
    p = urlsplit(url)
    allowed = (p.hostname in HOSTS and p.path == "/api/search") or (
        p.hostname == "api.osf.io" and p.path.startswith("/v2/nodes/"))
    if p.scheme != "https" or not allowed or p.username or p.password or p.port:
        raise ValueError("public metadata endpoint only")
    req = Request(url, headers={"Accept": "application/json", "User-Agent": "orthography-metadata-discovery/1"})
    with build_opener(NoRedirect()).open(req, timeout=15) as response:
        if response.status != 200:
            raise ValueError("unexpected HTTP status")
        raw = response.read(2_500_001)
        if len(raw) > 2_500_000:
            raise ValueError("metadata byte bound")
        return json.loads(raw)

def search_url(host, query, start, limit=PAGE_SIZE):
    if host not in HOSTS or start < 0 or limit < 1 or limit > PAGE_SIZE:
        raise ValueError("search bounds")
    return "https://" + host + "/api/search?" + urlencode(
        {"q": query, "type": "file", "start": start, "per_page": limit, "show_entity_ids": "true"})

def public_record(item, ledgers):
    if str(item.get("type", "")).lower() != "file":
        raise ValueError("file result type")
    file_id = str(item.get("file_id", ""))
    if not re.fullmatch(r"[0-9]+", file_id):
        raise ValueError("file ID")
    name = str(item.get("name", ""))
    ext, roles = role_info(name)
    citation = str(item.get("dataset_citation", ""))[:1600]
    raw_pid = str(item.get("dataset_persistent_id", "")) + " " + citation
    dois = sorted({m.group().rstrip(".,;)").lower() for m in DOI.finditer(raw_pid)})
    md5 = str(item.get("md5", ""))
    restricted = item.get("restricted")
    return {
        "file_id": file_id,
        "name_sha256": hashlib.sha256(name.encode()).hexdigest(),
        "extension": ext,
        "role_hints": roles,
        "bytes": item.get("size_in_bytes"),
        "md5": md5 if re.fullmatch(r"[0-9a-fA-F]{32}", md5) else None,
        "dataset_citation": citation,
        "dataset_dois": dois,
        "ledger_doi_matches": [d for d in dois if any(d in x for x in ledgers)],
        "restricted": restricted if isinstance(restricted, bool) else None,
    }

def query_host(host, ledgers, fetch=get):
    queries = []
    records = {}
    stopped = None
    for label, query in QUERIES:
        entry = {"id": label, "q": query, "pages": 0, "total": None, "retrieved": 0, "complete": False}
        queries.append(entry)
        if stopped is not None:
            entry.update(status="not_attempted", reason=stopped)
            continue
        try:
            for page in range(1 if label == "control" else MAX_PAGES):
                start = page * PAGE_SIZE
                j = fetch(search_url(host, query, start, 1 if label == "control" else PAGE_SIZE))
                if j.get("status") != "OK":
                    raise ValueError("search status")
                d = j["data"]
                total = d["total_count"]
                items = d["items"]
                if not isinstance(total, int) or total < 0 or not isinstance(items, list):
                    raise ValueError("search schema")
                if entry["total"] is not None and entry["total"] != total:
                    raise ValueError("changing search count")
                entry["total"] = total
                entry["pages"] += 1
                entry["retrieved"] += len(items)
                if label == "control":
                    entry["complete"] = True  # count probe, not inventory
                    break
                if len(items) > PAGE_SIZE:
                    raise ValueError("page size")
                for item in items:
                    r = public_record(item, ledgers)
                    fid = r["file_id"]
                    if fid not in records:
                        records[fid] = dict(r, queries=[])
                    elif records[fid]["name_sha256"] != r["name_sha256"]:
                        raise ValueError("file metadata changed")
                    if label not in records[fid]["queries"]:
                        records[fid]["queries"].append(label)
                if start + len(items) >= total:
                    entry["complete"] = True
                    break
                if len(items) < PAGE_SIZE:
                    raise ValueError("incomplete page")
            entry["status"] = "ok"
        except HTTPError as exc:
            entry.update(status="http_error", http_status=exc.code)
            if exc.code in STOP:
                stopped = "provider_auth_or_rate_limit"
        except (OSError, ValueError, TypeError, KeyError) as exc:
            entry.update(status="error", error=type(exc).__name__)
    return {"host": host, "queries": queries, "files": list(records.values()),
            "unique_file_count": len(records), "all_noncontrol_queries_complete": all(
                q["complete"] for q in queries if q["id"] != "control")}

class ProviderStop:
    def __init__(self, fetch):
        self.fetch = fetch
        self.stopped = False

    def __call__(self, url):
        if self.stopped:
            raise OSError("provider stopped")
        try:
            return self.fetch(url)
        except HTTPError as exc:
            if exc.code in STOP:
                self.stopped = True
            raise

def osf_inventories(fetch=get):
    guarded = ProviderStop(fetch)
    out = []
    for node in OSF:
        row = {"node": node}
        out.append(row)
        try:
            x = guarded(f"https://api.osf.io/v2/nodes/{node}/")["data"]
            if x["id"] != node or x["attributes"].get("public") is not True:
                raise ValueError("public node identity")
            row["title"] = str(x["attributes"].get("title", ""))[:500]
            row["inventory"] = audit_osf(node, fetch=guarded)
            row["status"] = "ok"
        except HTTPError as exc:
            row.update(status="http_error", http_status=exc.code)
        except (OSError, ValueError, KeyError, TypeError) as exc:
            row.update(status="error", error=type(exc).__name__)
    return out

def main():
    root = Path(__file__).resolve().parents[2]
    names = ("history/DATA.md", "history/DATA-ARCHIVE-20261213-PRESCORE.md")
    raw = [(root / n).read_bytes() for n in names]
    ledgers = [x.decode("utf-8").lower() for x in raw]
    with ThreadPoolExecutor(max_workers=len(HOSTS)) as pool:
        results = list(pool.map(lambda host: query_host(host, ledgers), HOSTS))
    data = {
        "status": "DATASET_FILE_INDEX_METADATA_ONLY",
        "ledger_sha256": {n: hashlib.sha256(b).hexdigest() for n, b in zip(names, raw)},
        "dataverse": results,
        "linked_osf": osf_inventories(),
        "participant_payloads_downloaded": False,
        "human_outcome_values_interpreted": False,
        "protected_outcomes_read": False,
        "independent_qualified": False,
    }
    Path(sys.argv[1]).write_text(json.dumps(data, indent=2, allow_nan=False) + "\n")

if __name__ == "__main__":
    main()
