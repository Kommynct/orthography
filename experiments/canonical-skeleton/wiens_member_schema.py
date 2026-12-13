"""Select only task code and original log headers from pinned ZIP directories."""
import ast
import collections
import hashlib
import json
import re
import struct
import sys
import zlib
from pathlib import Path, PurePosixPath

from familiar_family_provenance import WIENS_ID, WIENS_DOI, figshare_metadata, failure
from familiar_family_design import ROOT, require, versioned_manifest
from familiar_position_audit import pinned_design
from familiar_family_schema import text_schema
from learned_identity_schema import csv_schema, masked
from wiens_directory_ranges import RangeReader, parse_directory, expand_zip64

PRIOR = ROOT / "results/recognition-task-provenance/recognition-task-provenance-20261213-directory/source.json"
BLOB = "77269802aa9c8ef14a89fbf4d5ad59136a29a880"
ARCHIVES = {61809217, 61809229}
LOCAL = struct.Struct("<4s5H3I2H")
MAX_MEMBER = 500_000
MAX_CODE = 12
MAX_LOG = 4
MAX_TRANSFER = 5_000_000
MAX_REQUESTS = 60
FONT_EXT = {".ttf", ".otf"}
LOG_EXT = {".tsv", ".csv", ".txt", ".log"}
BLOCK = re.compile(r"(?:^|[ /_.-])(?:eeg|bids|ica|erp|brainvision|analysis|analyses|statistics|results|figures|plots|derivatives|site-packages|\\.git)(?:$|[ /_.-])", re.I)
TASK = re.compile(r"(?:psychopy|stimuli|stimulus|task|experiment|presentation|paradigm|run[ _-]?exp)", re.I)
LOG = re.compile(r"(?:^|[ /_.-])(?:logfiles?|log[ _-]?files?|logs|behavio[u]?ral?|responses?)(?:$|[ /_.-])", re.I)
SAFE_BASENAME = re.compile(r"[A-Za-z][A-Za-z0-9_. -]{0,100}")
STATIC_ATTRS = {"font", "height", "size", "units", "pos", "color", "colorSpace", "contrast",
                "wrapWidth", "text", "image", "keyList", "allowedKeys", "correctAns",
                "duration", "startVal", "stopVal", "fullscr", "monitor", "screen",
                "waitBlanking", "opacity", "interpolate", "ori", "alignText", "anchorHoriz"}
GEOMETRY_NAME = re.compile(r"^(?:font(?:name|size|height|file)?|letter(?:size|height|width|spacing)|stim(?:ulus)?(?:duration|size|height|width|spacing)|eccentricity|distance|viewingdistance|screen(?:width|height|size)|fixation(?:duration|size)|responsekeys|allowedkeys|keylist|targetkeys|letters|digits|alphabet|stimuli)$", re.I)


def load_prior():
    raw = PRIOR.read_bytes()
    require(hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest() == BLOB, "prior directory pin")
    j = json.loads(raw)
    require(j["status"] == "WIENS_DIRECTORY_RANGES_ONLY" and not j["errors"]
            and not j["member_payloads_requested"] and not j["full_archives_downloaded"]
            and not j["human_outcome_values_read"] and not j["protected_outcomes_read"], "prior scope")
    assert len(j["archives"]) == 3
    entries = {a["id"]: a for a in j["archives"] if a["id"] in ARCHIVES}
    require(set(entries) == ARCHIVES and all(a["directory"]["candidate_listing_complete"] for a in entries.values()), "archive membership")
    return entries


def role(name, record):
    # Directory strings are private scratch state. Explicit task/log role only;
    # no size-based role inference or member transfer from EEG/analysis folders.
    normalized = name.replace("\\", "/")
    path = PurePosixPath(normalized)
    if path.is_absolute() or ".." in path.parts or BLOCK.search(normalized) or "eeg_hint" in record["role_hints"]:
        return None
    ext = record["extension"]
    if ext in FONT_EXT:
        return "font_metadata"
    if ext in {".py", ".psyexp"} and TASK.search(normalized):
        return "task"
    if ext in LOG_EXT and LOG.search(normalized):
        return "log"
    return None


def fetch_member(read, record, start):
    o = record["local_header_offset"]
    c = record["compressed_size"]
    n = record["uncompressed_size"]
    require(0 < n <= MAX_MEMBER and 0 < c <= MAX_MEMBER
            and record["compression_method"] in {0, 8} and not (record["flags"] & 0x2041), "member bounds or encoding")
    require(o + LOCAL.size + c <= start, "member extent")
    sig, _, flags, method, _, _, crc, comp, size, fn, en = LOCAL.unpack(read(o, LOCAL.size))
    require(sig == b"PK\x03\x04" and flags == record["flags"]
            and method == record["compression_method"] and 0 < fn <= 1024 and en <= 4096,
            "local header parity")
    require(o + LOCAL.size + fn + en + c <= start, "member extent")
    # Name/extra metadata first, then exact selected compressed payload.
    header = read(o + LOCAL.size, fn + en)
    require(hashlib.sha256(header[:fn]).hexdigest() == record["path_sha256"], "member name parity")
    if not flags & 8:
        size, comp, _, _ = expand_zip64(header[fn:], size, comp, 0, 0)
        require(size == n and comp == c and f"{crc:08x}" == record["crc32"], "local size or CRC parity")
    raw = read(o + LOCAL.size + fn + en, c)
    if method == 8:
        dec = zlib.decompressobj(-15)
        body = dec.decompress(raw, n + 1)
        require(dec.eof and not dec.unconsumed_tail and not dec.unused_data, "deflate boundary")
    else:
        body = raw
    require(len(body) == n and f"{zlib.crc32(body):08x}" == record["crc32"], "member CRC or size parity")
    return body


def literal(node):
    # Restrict retained values to bounded geometry/response constants;
    # never run source code or arbitrary expressions.
    try:
        x = ast.literal_eval(node)
    except (ValueError, SyntaxError, TypeError):
        return None
    def safe(v):
        if type(v) in (int, float, bool):
            return abs(v) <= 1_000_000
        if isinstance(v, str):
            return len(v) <= 100 and re.fullmatch(r"[A-Za-z0-9_. +-]*", v) is not None
        if isinstance(v, (tuple, list)):
            return len(v) <= 64 and all(safe(q) for q in v)
        return False
    return x if safe(x) else None


def code_schema(raw, ext):
    if ext == ".psyexp":
        from learned_identity_schema import task_schema
        return task_schema(raw)
    tree = ast.parse(raw)
    names = set()
    calls, assignments, imports = [], [], set()
    for n in ast.walk(tree):
        if isinstance(n, ast.Name):
            if re.search(r"resp|key|stim|letter|digit|target|trial|font|position|condition", n.id, re.I):
                names.add(n.id)
        elif isinstance(n, ast.ImportFrom) and n.module and (n.module.startswith("psychopy") or n.module.startswith("pygame")):
            imports.add(n.module)
        elif isinstance(n, ast.Import):
            imports.update(a.name for a in n.names if a.name.startswith(("psychopy", "pygame")))
        elif isinstance(n, ast.Call):
            name = n.func.attr if isinstance(n.func, ast.Attribute) else n.func.id if isinstance(n.func, ast.Name) else ""
            if name in {"TextStim", "ImageStim", "Window", "Keyboard", "getKeys", "waitKeys", "Monitor", "setFont", "setText",
                        "setHeight", "setSize", "setPos", "setUnits", "addData", "wait"}:
                settings = {}
                for k in n.keywords:
                    if k.arg in STATIC_ATTRS and k.arg not in {"text", "image", "correctAns"}:
                        v = literal(k.value)
                        settings[k.arg] = v if v is not None else "dynamic"
                # Literal response field names in experiment.addData() only.
                if name == "addData" and n.args:
                    key = literal(n.args[0])
                    if isinstance(key, str) and re.search(r"resp|key|stim|letter|digit|target|trial|font|position|condition|correct|answer", key, re.I):
                        settings["field_name"] = key
                calls.append({"line": n.lineno, "call": name, "settings": settings})
        elif isinstance(n, ast.Assign):
            for t in n.targets:
                if isinstance(t, ast.Name) and GEOMETRY_NAME.fullmatch(t.id):
                    v = literal(n.value)
                    assignments.append({"line": n.lineno, "field": t.id, "value": v if v is not None else "dynamic"})
    require(len(calls) <= 500 and len(assignments) <= 500, "static code bound")
    return {"psychophysics_imports": sorted(imports), "identifiers": sorted(names)[:200],
            "static_calls": calls, "static_assignments": assignments, "code_executed": False}


def log_schema(raw):
    # First-record inspection only; existing helper does not parse trial values.
    try:
        j, fields = csv_schema(raw)
        j["semantic_fields"] = sorted(x for x in fields if masked(x) is not None and SAFE_BASENAME.fullmatch(x))
        return j
    except (ValueError, UnicodeError):
        return text_schema(raw)


def probe(archive, reader):
    members = []
    def visit(name, record):
        r = role(name, record)
        if r:
            p = PurePosixPath(name.replace("\\", "/"))
            members.append((name, r, record, p.suffix.lower()))
    directory = parse_directory(reader, archive["size"], visit)
    require(directory == archive["directory"], "exact directory replay")
    require(hashlib.sha256(reader.etag.encode()).hexdigest() == archive["etag_sha256"], "ETag replay")
    out = {"id": archive["id"], "directory_replayed": True, "directory_sha256": directory["directory_sha256"],
           "candidate_roles": dict(collections.Counter(r for _, r, _, _ in members)),
           "font_metadata": [], "eligible_members": [], "probes": [], "errors": []}
    selections = []
    # Freeze deterministic role/size selection without inspecting content.
    for name, r, m, ext in members:
        if r == "font_metadata":
            basename = PurePosixPath(name.replace("\\", "/")).name
            out["font_metadata"].append({**m, "basename": basename if SAFE_BASENAME.fullmatch(basename) else None})
        elif (0 < m["uncompressed_size"] <= MAX_MEMBER and 0 < m["compressed_size"] <= MAX_MEMBER
              and m["compression_method"] in {0, 8} and not m["flags"] & 0x2041):
            selections.append((name, r, m, ext))
            out["eligible_members"].append({**m, "role": r})
    # Code ordered by explicit filename hints, then metadata path hash.
    # Log representatives: at most one file per parent directory, up to four.
    chosen = []
    tasks = sorted((v for v in selections if v[1] == "task"),
                   key=lambda v: (not bool(TASK.search(PurePosixPath(v[0]).name)), v[2]["path_sha256"]))
    chosen.extend(tasks[:MAX_CODE])
    seen_parents = set()
    for v in sorted((v for v in selections if v[1] == "log"), key=lambda x: x[2]["path_sha256"]):
        parent = str(PurePosixPath(v[0]).parent)
        if parent in seen_parents:
            continue
        chosen.append(v)
        seen_parents.add(parent)
        if len(seen_parents) == MAX_LOG:
            break
    for _, r, m, ext in chosen:
        entry = {"path_sha256": m["path_sha256"], "role": r, "extension": ext}
        try:
            body = fetch_member(reader, m, directory["directory_offset"])
            entry.update({"sha256": hashlib.sha256(body).hexdigest(), "bytes": len(body), "crc_verified": True,
                          "schema": code_schema(body, ext) if r == "task" else log_schema(body)})
        except Exception as exc:
            entry["error"] = failure(exc)
            out["errors"].append({"path_sha256": m["path_sha256"], **entry["error"]})
        out["probes"].append(entry)
    return out


def inspect():
    entries = load_prior()
    evidence, old, _ = pinned_design()
    current = figshare_metadata("https://api.figshare.com/v2/articles/" + str(WIENS_ID))
    inv = {f["id"]: f for f in versioned_manifest(evidence, lambda _: current)}
    out = {"status": "WIENS_SELECTED_MEMBER_SCHEMA_ONLY", "prior_blob": BLOB,
           "doi": WIENS_DOI + ".v1", "archives": [], "errors": [], "full_archives_downloaded": False,
           "full_archive_hash_verified": False, "eeg_payloads_requested": False,
           "human_outcome_values_read": False, "protected_outcomes_read": False, "independent_qualified": False}
    for ident, a in sorted(entries.items()):
        require(inv[ident]["size"] == a["size"] and inv[ident]["computed_md5"] == a["publisher_md5"],
                "versioned file pin")
        reader = RangeReader(ident, a["size"], max_requests=MAX_REQUESTS, byte_budget=MAX_TRANSFER,
                             expected_etag_sha256=a["etag_sha256"])
        try:
            report = probe(a, reader)
        except Exception as exc:
            report = {"id": ident, "error": failure(exc)}
            out["errors"].append(report.copy())
        report.update({"bytes_requested": reader.bytes_requested, "bytes_read": reader.bytes_read,
                       "range_requests": len(reader.requests)})
        out["archives"].append(report)
    return out


if __name__ == "__main__":
    Path(sys.argv[1]).write_text(json.dumps(inspect(), indent=2, allow_nan=False) + "\n")
