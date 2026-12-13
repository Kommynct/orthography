"""Pinned schema-only follow-up, no selected response values or EEG downloads."""
import codecs
import hashlib
import json
import re
import sys
import tempfile
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

from familiar_family_provenance import WIENS_ID, WIENS_DOI, figshare_metadata, failure
from learned_identity_schema import csv_schema, masked
from new_recognition_schema import download
from peto_source_schema import workbook_structure
from public_recognition_discovery import ENDPOINTS, NoRedirect, fetch, safe_url
from recognition_sources import role_info

ROOT = Path(__file__).parent
PRIOR = ROOT / "results/recognition-task-provenance/recognition-task-provenance-20261213-familiar/source.json"
BLOB = "78f1fb4dffe6edc3d1cf224a6e630924d24498a5"
EXPECTED = {"wa5bn": (".txt",16260356), "af25n": (".txt",244781),
            "v94zf": (".txt",751066), "zgst7": (".txt",870025),
            "6dpja": (".txt",265066), "gvx2q": (".xlsx",29107)}
MAX_TOTAL = 19_000_000
FIELD = re.compile(r"^[ \t]*([A-Za-z][A-Za-z0-9_. ]{0,100}):[ \t]*")
FRAME = re.compile(r"^\s*\*{3,}\s*(?:Header|LogFrame)\s+(?:Start|End)\s*\*{3,}\s*$", re.I)
SEMANTIC = re.compile(r"resp|answer|choice|target|stim|letter|word|trial|position|font|text|corr|duration|subject|participant|block|level|condition|display|key|item|flank|eccentric", re.I)


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def manifest():
    raw = PRIOR.read_bytes()
    require(hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest() == BLOB, "prior blob")
    j = json.loads(raw)
    require(j["status"] == "FAMILIAR_FAMILY_METADATA_ONLY" and not j["human_outcome_values_read"]
            and not j["protected_outcomes_read"] and not j["stimuli_downloaded"], "prior status")
    files = []
    for name, total in (("scaltritti", 28), ("frey", 1)):
        inv = j["sources"][name]["inventory"]
        require(inv["complete"] and not inv["errors"] and not inv["outcomes_read"]
                and inv["file_count"] == len(inv["files"]) == total, "complete inventory")
        for m in inv["files"]:
            ident = m["public_file_id"]
            if ident not in EXPECTED:
                continue
            require((m["extension"], m["size"]) == EXPECTED[ident]
                    and re.fullmatch(r"[0-9a-f]{64}", m["sha256"] or "")
                    and m["node"] in {"bwufe", "gn7zx", "kxqyg"}, "source pin")
            files.append(dict(m, source=name))
    require(len(files) == len(EXPECTED) and {m["public_file_id"] for m in files} == set(EXPECTED)
            and sum(m["size"] for m in files) <= MAX_TOTAL, "exact selected files")
    return files


def text_schema(raw):
    # Strictly decode only the known text payload; do not interpret field values.
    if raw.startswith((codecs.BOM_UTF16_LE, codecs.BOM_UTF16_BE)):
        encoding = "utf-16"
    elif raw.startswith(codecs.BOM_UTF8):
        encoding = "utf-8-sig"
    else:
        # E-Prime often emits UTF-16LE without a BOM.
        probe = raw[:512]
        encoding = "utf-16-le" if probe[1::2].count(0) > len(probe) / 4 else "utf-8"
    content = raw.decode(encoding)
    lines = content.splitlines()
    require(bool(lines), "empty text")
    fields = set()
    frames = 0
    # Frame markers and field names only; values are never captured or parsed.
    for line in lines:
        if FRAME.fullmatch(line):
            frames += 1
        m = FIELD.match(line)
        if m and SEMANTIC.search(m.group(1)):
            name = masked(m.group(1))
            if name is not None:
                fields.add(name)
        require(len(fields) <= 2000, "field count bound")
    result = {"encoding": encoding, "physical_lines": len(lines),
              "frame_markers": frames, "masked_field_names": sorted(fields),
              "participant_data_rows_interpreted": 0}
    if not frames:
        # The existing CSV helper accesses only the first record and counts separators.
        try:
            parsed, _ = csv_schema(content.encode("utf-8"))
            result["table"] = parsed
        except (UnicodeError, ValueError) as exc:
            result["table_error"] = type(exc).__name__
    require(frames > 0 or "table" in result, "unrecognized text schema")
    return result


def inspect_file(m, root):
    ident = m["public_file_id"]
    p = root / ident
    raw = download("https://osf.io/download/" + ident + "/", p, m["size"])
    require(len(raw) == m["size"] and hashlib.sha256(raw).hexdigest() == m["sha256"], "original source hash/size")
    result = {"source": m["source"], "id": ident, "size": m["size"], "sha256": m["sha256"],
              "extension": m["extension"]}
    result.update(text_schema(raw) if m["extension"] == ".txt" else workbook_structure(p))
    return result


def doi_head():
    url = "https://doi.org/" + WIENS_DOI
    req = urllib.request.Request(url, method="HEAD")
    try:
        with urllib.request.build_opener(NoRedirect).open(req, timeout=20) as res:
            return {"http": res.status, "redirect": None, "body_read": False}
    except urllib.error.HTTPError as exc:
        location = exc.headers.get("Location")
        return {"http": exc.code,
                "redirect": safe_url(urllib.parse.urljoin(url, location)) if location else None,
                "body_read": False}


def wiens_diagnostic(getter=figshare_metadata, head=doi_head, fetcher=fetch):
    out = {"exact_doi": WIENS_DOI, "eeg_downloaded": False, "files": []}
    try:
        out["doi_head"] = head()
    except Exception as exc:
        out["doi_head"] = failure(exc)
    try:
        params = {"query": 'doi:"' + WIENS_DOI + '"', "page[size]": 10, "page[number]": 1,
                  "fields[dois]": "titles,url,types,relatedIdentifiers"}
        j = fetcher(ENDPOINTS["datacite"] + "?" + urllib.parse.urlencode(params))
        out["registration"] = [{"id": row.get("id"), "url": safe_url(row.get("attributes", {}).get("url")),
                                "titles": [str(v.get("title", ""))[:300] for v in row.get("attributes", {}).get("titles", [])[:3]]}
                               for row in j.get("data", [])[:10]]
    except Exception as exc:
        out["registration_error"] = failure(exc)
    try:
        j = getter("https://api.figshare.com/v2/articles/" + str(WIENS_ID))
        out["article"] = {"id": j.get("id"), "doi": j.get("doi"), "version": j.get("version"),
                          "title": str(j.get("title", ""))[:500], "license": (j.get("license") or {}).get("name")}
        match = (j.get("id") == WIENS_ID and str(j.get("doi", "")).lower() == WIENS_DOI)
        out["exact_doi_match"] = match
        if match:
            rows = j.get("files", [])
            require(isinstance(rows, list) and len(rows) <= 1200, "file metadata bound")
            for f in rows:
                name = f.get("name", "")
                ext, roles = role_info(name)
                tags = set(roles)
                for term in ("log", "eeg", "psychopy", "code", "script", "experiment", "behavior", "behaviour", "readme", "stimuli"):
                    if term in name.lower():
                        tags.add(term)
                out["files"].append({"id": f.get("id"), "size": f.get("size"), "extension": ext,
                                     "role_hints": sorted(tags), "computed_md5": f.get("computed_md5"),
                                     "supplied_md5": f.get("supplied_md5"), "is_link_only": f.get("is_link_only")})
            out["file_count"] = len(out["files"])
    except Exception as exc:
        out["article_error"] = failure(exc)
    return out


def inspect():
    files = manifest()
    result = {"status": "FAMILIAR_SCHEMA_ONLY", "prior_blob": BLOB,
              "files": [], "errors": [], "human_outcome_values_read": False,
              "protected_outcomes_read": False, "stimuli_downloaded": False,
              "independent_qualified": False}
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        for m in files:
            try:
                result["files"].append(inspect_file(m, root))
            except Exception as exc:
                result["errors"].append({"id": m["public_file_id"], **failure(exc)})
    result["wiens"] = wiens_diagnostic()
    if result["errors"] or not result["wiens"].get("exact_doi_match", False):
        result["status"] = "FAMILIAR_SCHEMA_PARTIAL"
    return result


if __name__ == "__main__":
    Path(sys.argv[1]).write_text(json.dumps(inspect(), ensure_ascii=False, indent=2, allow_nan=False) + "\n")
