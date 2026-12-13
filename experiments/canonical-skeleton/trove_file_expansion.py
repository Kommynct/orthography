"""Expand verified file-index searches, with a bounded archive metadata audit."""
import hashlib
import json
import re
import sys
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import urlencode

from trove_file_discovery import ENDPOINT, FILE_TYPE, LEDGERS, get, parse_page, ledger_matches
from dataset_first_discovery import get as osf_get
from recognition_sources import file_meta, role_info

PRIOR = "experiments/canonical-skeleton/results/recognition-task-provenance/recognition-task-provenance-20261213-trove/source.json"
PRIOR_SHA256 = "48d0303ec822d38742971a742dffab003c453a0dfce97c21095074d1eaa394ab"
QUERIES = (
    ("masking_complete", "masking | tachistoscope | backwardmask", 100),
    ("choice_complete", "4afc | 6afc | 8afc | 10afc | confusion", 100),
    ("artificial", 'falsefont* | pseudofont* | pseudoletter* | novelletter* | artificialscript* | "novel symbols" | "artificial alphabet"', 60),
    ("native_east", "katakana | hiragana | hangul | jamo | hanzi | kanji | sinogram* | kana", 60),
    ("native_other", "kannada | tamil | bengali | telugu | malayalam | gujarati | arabic | thai | ethiopic | armenian | georgian | tibetan", 60),
    ("recognition_protocol", 'visualspan | partialreport | wholereport | "partial report" | "whole report" | "letter report" | "symbol report"', 60),
    ("explicit_response", "(response* | choice* | answer* | rawdata | trial*) + (glyph* | symbol* | optotype* | character*)", 60),
    ("degradation", "(mask* | crowding | flanker* | noise | blur*) + (letter* | glyph* | symbol* | character* | optotype*)", 60),
    ("unfamiliar_family", "fractal* | ideograph* | logograph* | optotype* | falsefont* | nonletter* | dingbat*", 60),
    ("codebook_rare", "(codebook | codebooks | dictionary | schema | task | experiment) + (optotype* | glyph* | symbol* | kana | hangul | arabic)", 60),
)
NODES = ("6n4ua", "sqn6x", "8w2nm", "dbj3e", "p39qc", "3ntx4")
STOP = {401, 403, 429}

def query_url(terms, size):
    if not 1 <= size <= 100:
        raise ValueError("page size")
    return ENDPOINT + "?" + urlencode({
        "cardSearchFilter[resourceType]": FILE_TYPE,
        "cardSearchText[fileName,filePath]": terms,
        "page[size]": size,
        "acceptMediatype": "application/vnd.api+json",
    })

def search(ledgers, prior, fetch=get):
    old = {f["id"]: f for f in prior["files"]}
    files, queries = {}, []
    stop = False
    for label, terms, size in QUERIES:
        q = {"id": label, "terms": terms, "limit": size}
        queries.append(q)
        if stop:
            q["status"] = "not_attempted"
            continue
        try:
            total, rows = parse_page(fetch(query_url(terms, size)), ledgers, limit=size)
            ids = [r["id"] for r in rows]
            if len(ids) != len(set(ids)):
                raise ValueError("duplicate page identities")
            q.update(status="ok", total=total, retrieved=len(rows),
                     complete=isinstance(total, int) and total == len(rows),
                     new_file_ids=len(set(ids) - old.keys()))
            for r in rows:
                fid = r["id"]
                if fid not in files:
                    files[fid] = dict(r, queries=[], previously_indexed=fid in old)
                elif files[fid]["name_sha256"] != r["name_sha256"]:
                    raise ValueError("changing file identity")
                files[fid]["queries"].append(label)
        except HTTPError as exc:
            q.update(status="http_error", http_status=exc.code)
            stop = exc.code in STOP
        except (OSError, ValueError, TypeError, KeyError) as exc:
            q.update(status="error", error=type(exc).__name__)
    projects = {p["id"] for f in files.values() for p in f["projects"]}
    old_projects = {p["id"] for f in prior["files"] for p in f["projects"]}
    return {"queries": queries, "files": list(files.values()),
            "unique_files": len(files), "new_files": len(files.keys() - old.keys()),
            "unique_project_ids": len(projects), "new_project_ids": len(projects - old_projects)}

def inspect_nodes(ledgers, fetch=osf_get):
    out = []
    stop = False
    for node in NODES:
        r = {"node": node}
        out.append(r)
        if stop:
            r["status"] = "not_attempted"
            continue
        if ledger_matches([node], ledgers):
            r["status"] = "ledger_match_no_request"
            continue
        base = "https://api.osf.io/v2/nodes/" + node + "/"
        try:
            doc = fetch(base)["data"]
            a = doc["attributes"]
            if doc["id"] != node or a.get("public") is not True:
                raise ValueError("public node identity")
            title = str(a.get("title", ""))[:500]
            r.update(title=title, category=a.get("category"),
                     description_sha256=hashlib.sha256(str(a.get("description","")).encode()).hexdigest(),
                     title_ledger_matches=ledger_matches([title], ledgers))
            if r["title_ledger_matches"]:
                r["status"] = "title_match_no_inventory"
                continue
            child = fetch(base + "children/?page[size]=100")
            r["public_children"] = [
                {"id": c["id"], "title": str(c["attributes"].get("title",""))[:500]}
                for c in child["data"] if c["attributes"].get("public") is True
                and re.fullmatch(r"[a-z0-9]{5,24}", c["id"])]
            r["children_complete"] = not bool(child.get("links", {}).get("next"))
            storage = fetch(base + "files/osfstorage/?page[size]=100")
            r["files"] = [file_meta(f, node, []) for f in storage["data"]
                          if f["attributes"].get("kind") == "file"]
            r["folders"] = [role_info(f["attributes"].get("name",""))[1]
                            for f in storage["data"] if f["attributes"].get("kind") == "folder"]
            r["root_page_complete"] = not bool(storage.get("links", {}).get("next"))
            r["recursive_inventory_complete"] = (r["root_page_complete"]
                and r["children_complete"] and not r["folders"] and not r["public_children"])
            r["status"] = "ok"
        except HTTPError as exc:
            r.update(status="http_error", http_status=exc.code)
            stop = exc.code in STOP
        except (OSError, ValueError, TypeError, KeyError) as exc:
            r.update(status="error", error=type(exc).__name__)
    return out

def main():
    root = Path(__file__).resolve().parents[2]
    raw = [(root / name).read_bytes() for name in LEDGERS]
    ledgers = [r.decode("utf-8").casefold() for r in raw]
    previous = (root / PRIOR).read_bytes()
    if hashlib.sha256(previous).hexdigest() != PRIOR_SHA256:
        raise ValueError("previous source report hash")
    prior = json.loads(previous)
    if prior["status"] != "TROVE_FILE_INDEX_METADATA_ONLY" or prior["human_outcome_values_interpreted"]:
        raise ValueError("prior source report")
    result = search(ledgers, prior)
    result["candidate_nodes"] = inspect_nodes(ledgers)
    result.update(status="TROVE_FILE_EXPANSION_METADATA_ONLY", previous_sha256=PRIOR_SHA256,
                  ledger_sha256={name: hashlib.sha256(r).hexdigest() for name, r in zip(LEDGERS, raw)},
                  participant_payloads_downloaded=False, human_outcome_values_interpreted=False,
                  protected_outcomes_read=False, independent_qualified=False)
    Path(sys.argv[1]).write_text(json.dumps(result, indent=2, allow_nan=False) + "\n")

if __name__ == "__main__":
    main()
