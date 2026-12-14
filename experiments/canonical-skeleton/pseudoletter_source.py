"""Bounded provenance for one indexed pseudoletter-learning project, metadata only."""
import hashlib
import json
import re
import sys
from pathlib import Path
from urllib.error import HTTPError

from existing_indexed_provenance import Budget, get, related, summary
from dataset_first_discovery import ProviderStop
from recognition_sources import audit_osf
from arabic_masking_schema import public_citation
from trove_file_discovery import LEDGERS, ledger_matches
from developmental_mask_source import PRIOR, PRIOR_HASH, require, sha

ROOT = Path(__file__).resolve().parents[2]
NODE = "qfdum"
FILE = "kdh2p"
FILE_HASH = "f0587a2cc5c9d55145aeb652be9d2e57cbf69112758b779638a04de12f831df8"
LEDGER_BLOBS = ("52a5b55e8fa877ccf57a879bac2b0119dd362212", "5fdbb2b9a4aca4433056507c3d22ab65e5b2b5bc")
TERMS = (NODE, FILE, "10.31234/osf.io/fr5a9", "fr5a9", "Pegado", "Pattamadilok",
         "Bertolucci", "Youssef", "Multimodal Letter-Sound Association Learning")
HINTS = ("pseudoletter", "letter-sound", "visual", "recognition", "discrimination",
         "naming", "syllable", "forced choice", "same/different", "matching")


def manifest(prior):
    require(prior["status"] == "TROVE_FILE_EXPANSION_METADATA_ONLY"
            and all(prior[k] is False for k in ("participant_payloads_downloaded",
                                                "human_outcome_values_interpreted",
                                                "protected_outcomes_read")), "prior scope")
    files = [f for f in prior["files"] if any(p["id"] == NODE for p in f["projects"])]
    require(len(files) == 1, "unique indexed file")
    f = files[0]
    require(f["id"] == FILE and f["extension"] == ".csv" and f["sha256_versions"] == [FILE_HASH],
            "exact indexed pin")
    p = next(p for p in f["projects"] if p["id"] == NODE)
    require(p["title"] == TERMS[-1] and "Pegado" in p["author_surnames"], "indexed identity")
    return f


def inspect(prior, ledgers, fetch=get, inventory_reader=audit_osf):
    manifest(prior)
    ledgers = [l.casefold() for l in ledgers]
    result = {"status": "PSEUDOLETTER_SOURCE_METADATA_ONLY", "project": NODE,
              "indexed_file": {"id": FILE, "extension": ".csv", "sha256": FILE_HASH},
              "participant_payloads_downloaded": False, "human_outcome_values_interpreted": False,
              "protected_outcomes_read": False, "independent_qualified": False,
              "choice_semantics_certified": False, "code_executed": False,
              "errors": [], "decision": "unqualified_metadata_only"}
    if ledger_matches(TERMS, ledgers):
        result.update(decision="possible_prior_exposure", metadata_requests=0)
        return result
    guard = ProviderStop(fetch)
    budget = Budget(guard)
    cache = {}

    def cached(url):
        if url not in cache:
            cache[url] = budget(url)
        return cache[url]

    try:
        node = cached("https://api.osf.io/v2/nodes/" + NODE + "/")["data"]
        require(node["id"] == NODE, "source identity")
        result["metadata"] = summary(node, ledgers)
        result["lineage"] = []
        result["citations"] = [public_citation(NODE, cached)]
        seen = {NODE}
        for key in ("parent", "root"):
            href = related(node, key)
            if not href:
                continue
            parent = cached(href).get("data")
            if parent is None or parent["id"] in seen:
                continue
            seen.add(parent["id"])
            result["lineage"].append(summary(parent, ledgers))
            result["citations"].append(public_citation(parent["id"], cached))
        authors = {n for c in result["citations"] for n in c["author_names"] if n.strip()}
        names = [n.split()[-1] for n in authors]
        result["citation_ledger_matches"] = ledger_matches(
            [*names, *(c["title"] for c in result["citations"])], ledgers)
        if (result["metadata"]["ledger_matches"] or any(p["ledger_matches"] for p in result["lineage"])
                or result["citation_ledger_matches"]):
            result["decision"] = "possible_prior_exposure"
            return result
        if "pegado" not in {n.casefold() for n in names}:
            result["decision"] = "indexed_author_unverified"
            return result
        description = str(node["attributes"].get("description") or "").casefold()
        result["public_description_hints"] = [term for term in HINTS if term in description]
        inv = inventory_reader(NODE, fetch=cached)
        require(inv["outcomes_read"] is False, "inventory scope")
        result["inventory"] = inv
        matches = [f for f in inv["files"] if f["public_file_id"] == FILE]
        result["indexed_file_verified"] = (len(matches) == 1 and matches[0]["node"] == NODE
            and matches[0]["extension"] == ".csv" and matches[0]["sha256"] == FILE_HASH
            and type(matches[0]["size"]) is int and matches[0]["size"] > 0)
        result["decision"] = ("review_public_task_methods" if inv["complete"] and
                              result["indexed_file_verified"] and not guard.stopped
                              else "incomplete_or_drift_no_payload")
    except (OSError, ValueError, KeyError, TypeError) as exc:
        result["status"] = "PSEUDOLETTER_SOURCE_METADATA_PARTIAL"
        result["errors"].append({"error": type(exc).__name__,
                                 **({"http": exc.code} if isinstance(exc, HTTPError) else {})})
    finally:
        result["metadata_requests"] = budget.calls
    return result


def main(output):
    raw = PRIOR.read_bytes()
    require(sha(raw) == PRIOR_HASH, "prior archive digest")
    ledger_raw = [(ROOT / p).read_bytes() for p in LEDGERS]
    for data, blob in zip(ledger_raw, LEDGER_BLOBS, strict=True):
        require(hashlib.sha1(b"blob " + str(len(data)).encode() + b"\0" + data).hexdigest() == blob,
                "exposure ledger pin")
    result = inspect(json.loads(raw), [v.decode("utf-8") for v in ledger_raw])
    result["prior_sha256"] = PRIOR_HASH
    result["ledger_sha256"] = {p: sha(v) for p, v in zip(LEDGERS, ledger_raw, strict=True)}
    Path(output).write_text(json.dumps(result, indent=2, allow_nan=False) + "\n")


if __name__ == "__main__":
    main(sys.argv[1])
