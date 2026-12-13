"""Resolve known source identities and project only authorized design columns."""
import collections
import csv
import hashlib
import io
import json
import re
import sys
import tempfile
import zipfile
from pathlib import Path

from familiar_family_provenance import WIENS_DOI, WIENS_ID, figshare_metadata, failure
from familiar_family_schema import text_schema
from learned_identity_schema import csv_schema, task_schema, masked
from new_recognition_schema import download
from recognition_sources import get, role_info

ROOT = Path(__file__).parent
PINS = {
    "results/recognition-task-provenance/recognition-task-provenance-20261213-schema/source.json":
        "2fdf116e6a2a2e29d83217bf39b6cfdf4c7dda08",
    "results/new-recognition-schema/new-recognition-schema-20261213-01/source.json":
        "d166843d2c791d926d3d0f718f783b51335517c8",
}
TABLE_IDS = {"af25n", "v94zf", "zgst7", "6dpja", "fsdcp"}
SAFE_HEADER = re.compile(r"[A-Za-z_][A-Za-z0-9_. ()/-]{0,119}")
LOG_NAMES = re.compile(r"logfiles?|behavio[u]?ral|psychopy|experiment.?code|task.?code", re.I)
EEG_NAMES = re.compile(r"eeg|bids|brainvision|electrode|ica|erp", re.I)
MAX_DOWNLOAD = 16_000_000
MAX_COMBINED = 24_000_000


def require(ok, label):
    if not ok:
        raise ValueError(label)


def pinned(path):
    raw = (ROOT / path).read_bytes()
    require(hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest() == PINS[path],
            "prior blob")
    j = json.loads(raw)
    require(not j["human_outcome_values_read"] and not j["protected_outcomes_read"], "prior exposure")
    return j


def prior():
    a, b = [pinned(path) for path in PINS]
    require(a["wiens"]["article"]["doi"] == WIENS_DOI + ".v1"
            and a["wiens"]["article"]["version"] == 1
            and a["wiens"]["article"]["id"] == WIENS_ID
            and a["wiens"]["registration"][0]["id"] == WIENS_DOI
            and a["wiens"]["registration"][0]["url"] == a["wiens"]["doi_head"]["redirect"], "version evidence")
    files = [dict(m, header=m["table"]) for m in a["files"] if m["id"] in TABLE_IDS]
    files += [dict(m, source="burt", header=m) for m in b["osf"] if m["id"] in TABLE_IDS]
    require({m["id"] for m in files} == TABLE_IDS and len(files) == len(TABLE_IDS), "table membership")
    require(sum(m["size"] for m in files) < 4_000_000, "table size bound")
    return a["wiens"], files


def project(raw, m):
    require(hashlib.sha256(raw).hexdigest() == m["sha256"] and len(raw) == m["size"], "file pin")
    summary, _ = csv_schema(raw)
    h = m["header"]
    require(all(summary[k] == h[k] for k in ("header_sha256", "columns", "physical_record_count", "delimiter")), "header parity")
    delimiter = "," if h["delimiter"] == repr(",") else "\t" if h["delimiter"] == repr("\t") else None
    require(delimiter is not None, "known delimiter")
    reader = csv.reader(io.StringIO(raw.decode("utf-8-sig"), newline=""), delimiter=delimiter, strict=True)
    names = next(reader)
    require(len(names) == len(set(names)), "unique fields")
    normalized = {re.sub(r"[^a-z0-9]", "", name.lower()): i for i, name in enumerate(names)}
    require(len(normalized) == len(names), "unique normalized fields")
    # Select known design fields only. Never index response/correctness/RT or demographics.
    aliases = {"subject": ("subject", "participant", "participantid", "subjectid", "subj", "subjid"),
               "trial": ("trial", "trialno", "trialnumber", "trialnum"),
               "target": ("targetword", "target"), "position": ("targetposition",),
               "context": ("sentence",), "item": ("wordid", "itemid", "item"),
               "experiment": ("experimentname", "experiment")}
    ix = {}
    for key, options in aliases.items():
        match = [normalized[name] for name in options if name in normalized]
        if len(match) == 1:
            ix[key] = match[0]
    result = {"id": m["id"], "source": m["source"], "sha256": m["sha256"],
              "headers": [name if SAFE_HEADER.fullmatch(name) else None for name in names],
              "design_fields": {key: names[i] for key, i in ix.items()},
              "outcome_columns_indexed": 0, "row_count": 0}
    keys = collections.Counter()
    subjects = set()
    targets = set()
    positions = set()
    contexts = set()
    for row in reader:
        require(len(row) == len(names), "row width")
        result["row_count"] += 1
        if "subject" in ix:
            subjects.add(row[ix["subject"]])
        if "target" in ix:
            targets.add(row[ix["target"]])
        if "position" in ix:
            positions.add(row[ix["position"]])
        if "context" in ix:
            contexts.add(row[ix["context"]])
        if all(key in ix for key in ("subject", "trial", "target")):
            keys[tuple(row[ix[key]] for key in ("subject", "trial", "target"))] += 1
    require(result["row_count"] + 1 == h["physical_record_count"], "physical row parity")
    result.update({"distinct_subject_codes": len(subjects) if "subject" in ix else None,
                   "distinct_target_values": len(targets) if "target" in ix else None,
                   "distinct_target_positions": len(positions) if "position" in ix else None,
                   "distinct_contexts": len(contexts) if "context" in ix else None,
                   "distinct_subject_trial_target_keys": len(keys) if keys else None})
    # Raw subject/target/context values remain private scratch state.
    return result, keys


def versioned_manifest(evidence, getter=figshare_metadata):
    j = getter("https://api.figshare.com/v2/articles/" + str(WIENS_ID))
    pin = evidence["article"]
    require(j.get("id") == pin["id"] == WIENS_ID and j.get("version") == pin["version"] == 1
            and str(j.get("doi", "")).lower() == pin["doi"] == WIENS_DOI + ".v1"
            and j.get("title") == pin["title"] and (j.get("license") or {}).get("name") == pin["license"],
            "exact previously observed version")
    files = j.get("files")
    require(isinstance(files, list) and len(files) <= 1200, "manifest bound")
    result = []
    for f in files:
        name = f.get("name", "")
        ext, roles = role_info(name)
        tags = sorted(set(roles + [x for x in ("log", "eeg", "psychopy", "code", "script", "experiment", "behaviour", "behavior", "readme", "stimuli") if x in name.lower()]))
        size = f.get("size")
        ident = f.get("id")
        md5 = f.get("computed_md5")
        eligible = (bool(LOG_NAMES.search(name)) and not EEG_NAMES.search(name)
                    and ext in {".zip", ".csv", ".tsv", ".txt", ".py", ".psyexp"}
                    and type(size) is int and 0 < size <= MAX_DOWNLOAD and type(ident) is int
                    and isinstance(md5, str) and bool(re.fullmatch(r"[a-f0-9]{32}", md5))
                    and not f.get("is_link_only"))
        result.append({"id": ident, "size": size, "extension": ext, "role_hints": tags,
                       "computed_md5": md5, "supplied_md5": f.get("supplied_md5"),
                       "eligible_schema_probe": eligible})
    return result


def schema_of_file(raw, ext):
    if ext == ".psyexp":
        # Report static components only, no code execution.
        return task_schema(raw)
    if ext in (".csv", ".tsv", ".txt", ".log"):
        return text_schema(raw)
    if ext == ".py":
        # Lexical identifier hints only, no source lines, code execution or literal values.
        text = raw.decode("utf-8-sig")
        names = {masked(w) for w in re.findall(r"[A-Za-z_][A-Za-z0-9_]{0,100}", text)}
        return {"schema_identifiers": sorted(v for v in names if v and re.search(r"resp|key|stim|letter|digit|target|trial|font|position|condition", v))[:250],
                "code_executed": False}
    raise ValueError("unsupported static schema")


def zip_schema(path):
    with zipfile.ZipFile(path) as z:
        members = [m for m in z.infolist() if not m.is_dir()]
        require(len(members) <= 2000 and sum(m.file_size for m in members) <= 80_000_000, "archive bound")
        counts = collections.Counter()
        selected = []
        for m in members:
            p = Path(m.filename)
            require(not p.is_absolute() and ".." not in p.parts, "archive path")
            counts[p.suffix.lower()] += 1
            if EEG_NAMES.search(m.filename):
                # Never open EEG or combined EEG-associated members.
                continue
            if p.suffix.lower() in {".csv", ".tsv", ".txt", ".log", ".py", ".psyexp"} and 0 < m.file_size <= 2_000_000:
                selected.append(m)
        # Deterministic two samples per extension; no outcome-dependent sampling.
        samples = []
        for ext in sorted({Path(m.filename).suffix.lower() for m in selected}):
            for m in sorted((v for v in selected if Path(v.filename).suffix.lower() == ext), key=lambda v: v.filename)[:2]:
                entry = {"member_path_sha256": hashlib.sha256(m.filename.encode()).hexdigest(), "extension": ext,
                         "size": m.file_size}
                try:
                    raw = z.read(m)
                    entry.update({"sha256": hashlib.sha256(raw).hexdigest(), "schema": schema_of_file(raw, ext)})
                except Exception as exc:
                    entry.update(failure(exc))
                samples.append(entry)
        return {"member_count": len(members), "extensions": dict(counts), "samples": samples}


def wiens(evidence, root):
    files = versioned_manifest(evidence)
    result = {"doi": WIENS_DOI + ".v1", "files": files, "file_count": len(files),
              "schema_probes": [], "eeg_downloaded": False}
    # Only unambiguous role-named behavioral/task files within frozen transfer caps.
    # Source identity and per-file MD5 come from the exact versioned manifest.
    total = 0
    for m in sorted((v for v in files if v["eligible_schema_probe"]), key=lambda v: v["id"]):
        if total + m["size"] > MAX_COMBINED or len(result["schema_probes"]) >= 5:
            continue
        total += m["size"]
        entry = {"id": m["id"]}
        try:
            p = root / str(m["id"])
            raw = download("https://api.figshare.com/v2/file/download/" + str(m["id"]), p, m["size"])
            require(len(raw) == m["size"] and hashlib.md5(raw).hexdigest() == m["computed_md5"], "provider file pin")
            entry.update({"sha256": hashlib.sha256(raw).hexdigest(), "size": len(raw),
                          "schema": zip_schema(p) if m["extension"] == ".zip" else schema_of_file(raw, m["extension"])})
        except Exception as exc:
            entry.update(failure(exc))
        result["schema_probes"].append(entry)
    return result


def inspect():
    evidence, files = prior()
    out = {"status": "FAMILIAR_DESIGN_AND_SCHEMA_ONLY", "tables": [], "errors": [],
           "design_key_overlap": [], "human_outcome_values_read": False,
           "protected_outcomes_read": False, "independent_qualified": False}
    keys = {}
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        for m in files:
            try:
                raw = download("https://osf.io/download/" + m["id"] + "/", root / m["id"], m["size"])
                report, k = project(raw, m)
                out["tables"].append(report)
                if k and m["source"] == "scaltritti":
                    keys[m["id"]] = k
            except Exception as exc:
                out["errors"].append({"id": m["id"], **failure(exc)})
        for i, left in enumerate(sorted(keys)):
            for right in sorted(keys)[i+1:]:
                out["design_key_overlap"].append({"left": left, "right": right,
                    "shared_multiplicity": sum((keys[left] & keys[right]).values()),
                    "left_rows": sum(keys[left].values()), "right_rows": sum(keys[right].values())})
        try:
            out["wiens"] = wiens(evidence, root)
        except Exception as exc:
            out["wiens"] = failure(exc)
    out["project_titles"] = {}
    for node in ("gqstj", "bwufe", "gn7zx", "6ej8g"):
        try:
            j = get("https://api.osf.io/v2/nodes/" + node + "/")["data"]
            require(j["id"] == node and j["attributes"]["public"], "public node")
            out["project_titles"][node] = str(j["attributes"].get("title", ""))[:500]
        except Exception as exc:
            out["project_titles"][node] = failure(exc)
    return out


if __name__ == "__main__":
    Path(sys.argv[1]).write_text(json.dumps(inspect(), ensure_ascii=False, indent=2, allow_nan=False) + "\n")
