"""Resolve existing indexed archive candidates using public metadata only."""
import hashlib
import json
import re
import sys
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import urlsplit
from urllib.request import Request, build_opener

from dataset_first_discovery import NoRedirect, ProviderStop
from recognition_sources import audit_osf
from trove_file_discovery import LEDGERS, ledger_matches

PRIOR = "experiments/canonical-skeleton/results/recognition-task-provenance/recognition-task-provenance-20261213-troveexpand/source.json"
PRIOR_HASH = "7b4a2abfb169ba91b27bf8c5b064a7537826d0a439df0bcb3ab6803ac5d75bb9"
NODES = ("s9n2d", "cpqh6", "pcvxe", "6n4ua", "3ntx4", "dbj3e")
MAX_REQUESTS = 18

def get(url):
    u = urlsplit(url)
    if (u.scheme != "https" or u.netloc != "api.osf.io"
        or not re.fullmatch(r"/v2/(nodes|files)/[A-Za-z0-9_./-]+", u.path)
        or ".." in u.path or any(x in u.path.split("/") for x in ("download", "versions"))
        or u.fragment):
        raise ValueError("public OSF metadata endpoint only")
    req = Request(url, headers={"Accept": "application/json",
                                "User-Agent": "orthography-metadata-audit/1"})
    with build_opener(NoRedirect()).open(req, timeout=15) as response:
        raw = response.read(5_000_001)
        if len(raw) > 5_000_000:
            raise ValueError("metadata size bound")
        return json.loads(raw)

class Budget:
    def __init__(self, fetch):
        self.fetch = fetch
        self.calls = 0

    def __call__(self, url):
        if self.calls >= MAX_REQUESTS:
            raise OSError("metadata request bound")
        self.calls += 1
        return self.fetch(url)

def summary(node, ledgers):
    a = node["attributes"]
    nid = node["id"]
    if not re.fullmatch(r"[a-z0-9]{5,24}", nid) or a.get("public") is not True:
        raise ValueError("unverified public node")
    title = str(a.get("title", ""))[:500]
    terms = [nid] + ([title] if len(title) >= 16 else [])
    return {"id": nid, "title": title, "category": a.get("category"),
            "description_sha256": hashlib.sha256(str(a.get("description","")).encode()).hexdigest(),
            "ledger_matches": ledger_matches(terms, ledgers)}

def related(node, key):
    link = node.get("relationships", {}).get(key, {}).get("links", {}).get("related")
    href = link.get("href") if isinstance(link, dict) else link
    if not isinstance(href, str):
        return None
    u = urlsplit(href)
    if (u.scheme != "https" or u.netloc != "api.osf.io" or u.fragment
        or not re.fullmatch(r"/v2/nodes/[a-z0-9]{5,24}/(?:(?:parent|root)/)?", u.path)):
        raise ValueError("unverified lineage endpoint")
    return href

def inspect(prior, ledgers, fetch=get):
    indexed = {p["id"]: p for f in prior["files"] for p in f["projects"]}
    if not set(NODES) <= indexed.keys():
        raise ValueError("unindexed candidate")
    out = []
    guarded = ProviderStop(fetch)
    for nid in NODES:
        r = {"id": nid, "indexed_title": indexed[nid]["title"]}
        out.append(r)
        if guarded.stopped:
            r["status"] = "not_attempted_provider_stopped"
            continue
        if ledger_matches([nid], ledgers):
            r["status"] = "ledger_id_match"
            continue
        budget = Budget(guarded)
        try:
            node = budget("https://api.osf.io/v2/nodes/" + nid + "/")["data"]
            if node["id"] != nid:
                raise ValueError("node identity")
            r["metadata"] = summary(node, ledgers)
            lineage = []
            seen = set()
            for key in ("parent", "root"):
                href = related(node, key)
                if not href or href in seen:
                    continue
                seen.add(href)
                parent = budget(href).get("data")
                if parent is not None:
                    lineage.append(summary(parent, ledgers))
            r["lineage"] = lineage
            if r["metadata"]["ledger_matches"] or any(p["ledger_matches"] for p in lineage):
                r["status"] = "possible_ledger_match_no_inventory"
                continue
            inv = audit_osf(nid, fetch=budget)
            r["inventory"] = inv
            r["status"] = "ok" if inv["complete"] else "partial"
            prior_files = {f["id"]: f for f in prior["files"]
                           if any(p["id"] == nid for p in f["projects"])}
            current = {f["public_file_id"]: f for f in inv["files"] if f["public_file_id"]}
            shared = prior_files.keys() & current.keys()
            r["indexed_file_checks"] = {
                "indexed": len(prior_files), "found": len(shared),
                "sha256_matches": sum(current[f]["sha256"] in prior_files[f]["sha256_versions"]
                                      for f in shared),
                "sha256_unmatched_or_missing": sum(current[f]["sha256"] not in prior_files[f]["sha256_versions"]
                                                   for f in shared),
            }
        except HTTPError as exc:
            r.update(status="http_error", http_status=exc.code)
        except (OSError, ValueError, KeyError, TypeError) as exc:
            r.update(status="error", error=type(exc).__name__)
        finally:
            r["metadata_requests"] = budget.calls
    return out

def main():
    root = Path(__file__).resolve().parents[2]
    raw = [(root / name).read_bytes() for name in LEDGERS]
    ledger = [r.decode("utf-8").casefold() for r in raw]
    previous = (root / PRIOR).read_bytes()
    if hashlib.sha256(previous).hexdigest() != PRIOR_HASH:
        raise ValueError("prior manifest hash")
    prior = json.loads(previous)
    if (prior["status"] != "TROVE_FILE_EXPANSION_METADATA_ONLY"
        or prior["human_outcome_values_interpreted"] or prior["protected_outcomes_read"]):
        raise ValueError("invalid prior provenance")
    result = {"status": "EXISTING_INDEXED_SOURCE_PROVENANCE_ONLY",
              "prior_sha256": PRIOR_HASH,
              "ledger_sha256": {n: hashlib.sha256(r).hexdigest() for n,r in zip(LEDGERS,raw)},
              "nodes": inspect(prior, ledger),
              "participant_payloads_downloaded": False,
              "human_outcome_values_interpreted": False, "protected_outcomes_read": False,
              "independent_qualified": False}
    Path(sys.argv[1]).write_text(json.dumps(result, indent=2, allow_nan=False) + "\n")

if __name__ == "__main__":
    main()
