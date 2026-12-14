"""Bounded source/schema inspection of exact Arabic and masking candidates."""
import hashlib
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path, PurePosixPath
from urllib.error import HTTPError

from dataset_first_discovery import ProviderStop
from existing_indexed_provenance import Budget, get
from learned_identity_schema import csv_schema, masked
from familiar_family_schema import text_schema
from new_recognition_schema import download
from recognition_sources import audit_osf, file_meta
from trove_file_discovery import LEDGERS, ledger_matches

PRIOR = "experiments/canonical-skeleton/results/recognition-task-provenance/recognition-task-provenance-20261213-existing/source.json"
PRIOR_HASH = "eb15e150f962d7b6326dabd5cfa2c6d83a668325916d287e048a86ede9260946"
RSVP = "s9n2d"
WSE = "x6gb8"
MASKING = "6n4ua"
RSVP_CODE = {"rg9hs", "baim7", "c3d49", "cz8vx"}
RSVP_TABLE = {"yptmq", "baim7", "c3d49", "cz8vx"}
MASKING_FILES = {"a5u4f": "documentation", "qsp8r": "csv_header", "mkcsp": "eprime_header"}
CODE_EXTENSIONS = {".py", ".m", ".r", ".rmd", ".pcl", ".sce", ".sps", ".do",
                   ".sas", ".exp", ".psyscript", ".osexp", ".opensesame", ".psyexp",
                   ".js", ".txt"}
TABLE_EXTENSIONS = {".csv", ".tsv", ".txt", ".dat", ".log"}
SAFE_FORMATS = CODE_EXTENSIONS | TABLE_EXTENSIONS | {
    ".xls", ".xlsx", ".doc", ".docx", ".pdf", ".mat", ".rds", ".rdata", ".sav",
    ".zip", ".png", ".bmp", ".jpg", ".jpeg", ".edat", ".edat2", ".es2",
    ".psydat", ".psy", ".pkl", ".jasp", ".eprime", ".ods", ".json"}
SEMANTICS = re.compile(
    r"response|resp|choice|target|stimulus|stimuli|letter|character|font|stream|"
    r"trial|participant|subject|accuracy|correct|key|answer|write|save|"
    r"output|print|csv|table|eccentric|duration|mask|position|left|right|"
    r"arabic|english|report|orientation|shape|color|colour|binary|same|different",
    re.I)
TASK_WORDS = set(("letter letters arabic english digit digits symbol symbols "
                  "shape shapes orientation contrast mask masking interference "
                  "target response responses correct accuracy participant subject "
                  "experiment trial trials data raw analysis practice "
                  "font stream streams left right report key keyboard "
                  "script presentation timing duration condition").split())

def require(ok, reason):
    if not ok:
        raise ValueError(reason)

def extension(name):
    e = PurePosixPath(name).suffix.casefold()
    return e if e in SAFE_FORMATS else "other"

def file_hints(name):
    return sorted(set(re.findall(r"[a-z]+", name.casefold())) & TASK_WORDS)

def prior_inventory(prior, node):
    matches = [r for r in prior["nodes"] if r["id"] == node]
    require(len(matches) == 1, "source node pin")
    inv = matches[0]["inventory"]
    require(not inv["outcomes_read"], "prior outcomes")
    return {f["public_file_id"]: f for f in inv["files"]}

def verify_file(record, original):
    require(record["size"] == original["size"] and record["sha256"] == original["sha256"],
            "original size and digest")
    require(re.fullmatch(r"[0-9a-f]{64}", record["sha256"] or "") is not None,
            "original SHA256")
    return record

def public_citation(node, fetch):
    base = "https://api.osf.io/v2/nodes/" + node + "/"
    n = fetch(base)["data"]
    a = n["attributes"]
    require(n["id"] == node and a["public"] is True, "public node")
    out = {"id": node, "title": str(a.get("title", ""))[:500],
           "node_license": a.get("node_license"), "author_names": []}
    rel = n.get("relationships", {}).get("bibliographic_contributors", {}).get("links", {}).get("related")
    href = rel.get("href") if isinstance(rel, dict) else rel
    if isinstance(href, str) and href.startswith(base + "bibliographic_contributors/"):
        j = fetch(href)
        out["author_names"] = [
            str(row.get("embeds", {}).get("users", {}).get("data", {}).get("attributes", {}).get("full_name", ""))[:120]
            for row in j.get("data", [])[:30]]
    return out

def rsvp_inventory(prior, fetch):
    pins = prior_inventory(prior, RSVP)
    require(len(pins) == 12, "RSVP inventory size")
    citation = public_citation(RSVP, fetch)
    j = fetch("https://api.osf.io/v2/nodes/" + RSVP + "/files/osfstorage/?page[size]=100")
    require(not j.get("links", {}).get("next"), "root page completeness")
    result = {}
    for row in j["data"]:
        a = row["attributes"]
        require(a["kind"] == "file", "unexpected folder")
        m = file_meta(row, RSVP, [])
        ident = m["public_file_id"]
        require(ident in pins and ident not in result, "exact prior file set")
        verify_file(m, pins[ident])
        name = a["name"]
        m.update(format=extension(name), filename_hints=file_hints(name),
                 filename_sha256=hashlib.sha256(name.encode()).hexdigest())
        result[ident] = m
    require(result.keys() == pins.keys(), "exact file completeness")
    return citation, result

def static_probe(raw):
    require(len(raw) <= 200_000 and b"\0" not in raw, "bounded plain source")
    text = raw.decode("utf-8-sig")
    # Never execute source or emit raw lines, string values, or paths.
    words = set()
    for t in re.findall(r"[A-Za-z_][A-Za-z0-9_]{0,80}", text):
        if SEMANTICS.search(t):
            m = masked(t)
            if m is not None:
                words.add(m)
    return {"semantic_identifiers": sorted(words)[:250], "source_lines": len(text.splitlines()),
            "code_executed": False, "participant_data_rows_interpreted": 0}

def rsvp_plan(files):
    plan = []
    for ident, f in files.items():
        fmt = f["format"]
        hints = set(f["filename_hints"])
        if ident in RSVP_CODE and fmt in CODE_EXTENSIONS and (
            ident == "rg9hs" or ("analysis" in hints and fmt not in {".txt", ".exp"})):
            plan.append((f, "static_source"))
        elif ident in RSVP_TABLE and fmt in TABLE_EXTENSIONS:
            plan.append((f, "csv_header"))
    return plan

def examine_file(m, mode, folder):
    ident = m["public_file_id"]
    require(re.fullmatch(r"[a-z0-9]{5,24}", ident) is not None
            and 0 < m["size"] <= 500_000, "exact bounded file")
    raw = download("https://osf.io/download/" + ident + "/", folder / ident, m["size"])
    require(len(raw) == m["size"] and hashlib.sha256(raw).hexdigest() == m["sha256"],
            "original source parity")
    if mode in {"static_source", "documentation"}:
        projection = static_probe(raw)
    elif mode == "csv_header":
        projection, _ = csv_schema(raw)
        require(projection["recognized_header_fields"] >= 2, "header semantics unverified")
    elif mode == "eprime_header":
        projection = text_schema(raw)
    else:
        raise ValueError("unknown projection")
    return {"id": ident, "source": m["node"], "size": m["size"], "sha256": m["sha256"],
            "mode": mode, **projection}

def inspect(prior, ledgers, fetch=get, probe=examine_file):
    guard = ProviderStop(fetch)
    result = {"rsvp": {}, "wse": {}, "masking": {}, "schemas": [], "errors": []}
    plan = []
    # Existing sealed/retired sources are never part of this request.
    for nid in (RSVP, WSE, MASKING):
        require(not ledger_matches([nid], ledgers), "source ID exposure match")
    try:
        citation, files = rsvp_inventory(prior, Budget(guard))
        result["rsvp"] = {"citation": citation, "files": list(files.values()), "complete": True}
        # Exact author/DOI provenance is reported, not assumed from the task title.
        authors = citation["author_names"]
        terms = ["10.1037/xlm0000540", citation["title"]] + [
            x.split()[-1] for x in authors if x.strip()]
        matches = ledger_matches(terms, ledgers)
        result["rsvp"]["citation_ledger_matches"] = matches
        if not matches:
            plan.extend(rsvp_plan(files))
    except (OSError, ValueError, KeyError, TypeError) as exc:
        result["rsvp"]["error"] = type(exc).__name__
        if isinstance(exc, HTTPError):
            result["rsvp"]["http_status"] = exc.code

    # This is a direct archive explicitly linked by the published methods, not a new search.
    if not guard.stopped:
        try:
            wse = public_citation(WSE, Budget(guard))
            result["wse"] = {"citation": wse}
            terms = [wse["title"], "10.3389/fpsyg.2022.915666"] + [
                x.split()[-1] for x in wse["author_names"] if x.strip()]
            result["wse"]["citation_ledger_matches"] = ledger_matches(terms, ledgers)
            if not result["wse"]["citation_ledger_matches"]:
                result["wse"]["inventory"] = audit_osf(WSE, fetch=Budget(guard))
        except (OSError, ValueError, KeyError, TypeError) as exc:
            result["wse"]["error"] = type(exc).__name__
            if isinstance(exc, HTTPError):
                result["wse"]["http_status"] = exc.code

    # Three exact already-inventoried files; no need for a complete second inventory.
    mask = prior_inventory(prior, MASKING)
    require(MASKING_FILES.keys() <= mask.keys(), "masking file pins")
    if not guard.stopped:
        try:
            citation = public_citation(MASKING, Budget(guard))
            result["masking"] = {"citation": citation}
            terms = [citation["title"]] + [
                x.split()[-1] for x in citation["author_names"] if x.strip()]
            result["masking"]["citation_ledger_matches"] = ledger_matches(terms, ledgers)
            if not result["masking"]["citation_ledger_matches"]:
                plan.extend((mask[ident], mode) for ident, mode in MASKING_FILES.items())
        except (OSError, ValueError, KeyError, TypeError) as exc:
            result["masking"]["error"] = type(exc).__name__
            if isinstance(exc, HTTPError):
                result["masking"]["http_status"] = exc.code

    require(len(plan) <= 8 and sum(m["size"] for m, _ in plan) <= 1_600_000, "total source bound")
    result["planned_files"] = [{"id": m["public_file_id"], "mode": mode} for m, mode in plan]
    if not guard.stopped:
        with tempfile.TemporaryDirectory() as tmp:
            for m, mode in plan:
                try:
                    result["schemas"].append(probe(m, mode, Path(tmp)))
                except (OSError, ValueError, KeyError, TypeError, subprocess.CalledProcessError) as exc:
                    result["errors"].append({"id": m["public_file_id"], "error": type(exc).__name__})
                    # Curl's failure status need not distinguish access denial from other HTTP errors.
                    if isinstance(exc, subprocess.CalledProcessError):
                        result["download_stop"] = "provider_or_transfer_failure"
                        break
    return result

def main():
    root = Path(__file__).resolve().parents[2]
    raw = [(root / name).read_bytes() for name in LEDGERS]
    previous = (root / PRIOR).read_bytes()
    require(hashlib.sha256(previous).hexdigest() == PRIOR_HASH, "prior report digest")
    prior = json.loads(previous)
    require(prior["status"] == "EXISTING_INDEXED_SOURCE_PROVENANCE_ONLY"
            and not prior["human_outcome_values_interpreted"]
            and not prior["protected_outcomes_read"], "prior exposure")
    result = inspect(prior, [x.decode("utf-8").casefold() for x in raw])
    result.update(status="ARABIC_MASKING_SOURCE_SCHEMA_ONLY",
                  prior_sha256=PRIOR_HASH,
                  ledger_sha256={n: hashlib.sha256(x).hexdigest() for n,x in zip(LEDGERS,raw)},
                  participant_outcomes_interpreted=False, protected_outcomes_read=False,
                  independent_qualified=False)
    Path(sys.argv[1]).write_text(json.dumps(result, indent=2, allow_nan=False) + "\n")

if __name__ == "__main__":
    main()
