"""Pinned source-only follow-up. Never decode trial outcome cells or protected data."""
import csv
import hashlib
import json
import re
import sys
import tempfile
import urllib.request
import zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path, PurePosixPath

from recognition_sources import audit_osf
from recognition_source_followup import download, csv_header

ROOT = Path(__file__).parent
INVENTORY = ROOT / "results/greeble-prescore/greeble-prescore-20261212-01/source.json"
DOCS = {"397td", "9ed5j", "v4aer"}
MATERIALS = {"3kjcu", "5hwr4"}
TEXT = {".txt", ".md", ".r", ".m", ".py", ".js", ".psyexp", ".xml"}
ASSETS = {".png", ".jpg", ".jpeg", ".bmp", ".gif", ".tif", ".tiff", ".svg", ".wav", ".mp3", ".ogg", ".ttf", ".otf"}
RELEVANT = re.compile(r"response|choice|target|foil|distractor|stimulus|stimuli|image|file|read[._]|trial|correct|accuracy|name|key|phase|delay|block|transcri|font", re.I)

def archive_materials(path):
    with zipfile.ZipFile(path) as z:
        entries = [m for m in z.infolist() if not m.is_dir() and "__MACOSX" not in PurePosixPath(m.filename).parts]
        if len(entries) > 4000 or sum(m.file_size for m in entries) > 100_000_000:
            raise ValueError("archive bound")
        out = []
        for m in entries:
            q = PurePosixPath(m.filename)
            if q.is_absolute() or ".." in q.parts:
                raise ValueError("archive path")
            ext = q.suffix.lower()
            record = {"extension": ext, "size": m.file_size}
            if ext in ASSETS and m.file_size <= 15_000_000:
                record.update(path=str(q), sha256=hashlib.sha256(z.read(m)).hexdigest())
            elif ext in TEXT and not re.search(r"data|result|participant|subject|output|transcri", str(q), re.I) and m.file_size <= 200_000:
                raw = z.read(m).decode("utf-8-sig", errors="replace")
                record.update(path=str(q), sha256=hashlib.sha256(z.read(m)).hexdigest(),
                              relevant_lines=[l[:400] for l in raw.splitlines() if RELEVANT.search(l)][:100])
            out.append(record)
        return out

def inspect(m):
    ident = m["public_file_id"]
    out = {"id": ident, "sha256": m["sha256"], "size": m["size"]}
    try:
        with tempfile.TemporaryDirectory() as t:
            root = Path(t)
            if m["extension"] == ".csv":
                out["header"] = csv_header(m, root)
                out["participant_rows_interpreted"] = 0
            elif ident in DOCS:
                p = download(m, root)
                s = p.read_text(encoding="utf-8-sig")
                if len(s) > 100_000:
                    raise ValueError("documentation bound")
                out["documentation"] = [l[:600] for l in s.splitlines() if RELEVANT.search(l)][:150]
            elif ident in MATERIALS:
                out["archive"] = archive_materials(download(m, root))
            else:
                raise ValueError("unapproved file")
    except Exception as e:
        out["exception"] = type(e).__name__
    return out

def shapecomp():
    url = "https://zenodo.org/api/records/4892335"
    req = urllib.request.Request(url, headers={"User-Agent": "orthography-public-source-audit/1", "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=30) as f:
        raw = f.read(2_000_001)
    if len(raw) > 2_000_000:
        raise ValueError("metadata bound")
    j = json.loads(raw)
    return {"id": j.get("id"), "doi": j.get("doi"), "metadata_sha256": hashlib.sha256(raw).hexdigest(),
            "files": [{k: x.get(k) for k in ("key","size","checksum")} for x in j.get("files", [])]}

def guarded(fn):
    try:
        return fn()
    except Exception as e:
        return {"exception": type(e).__name__}

def main(output):
    j = json.loads(INVENTORY.read_text())
    assert j["status"] == "SOURCE_METADATA_ONLY" and not j["human_outcomes_read"]
    out = {"status":"SOURCE_SCHEMA_ONLY", "independent_qualified":False,
           "protected_outcomes_read":False, "human_outcome_values_read":False}
    with ThreadPoolExecutor(max_workers=4) as pool:
        for key in ("jacoby_face","ong_referent"):
            out[key] = list(pool.map(inspect, j[key]["files"]))
        extra = {"seyll_child":"a2893", "schmalz":"muhve", "janini":"8s3vy", "category_reconstruction":"2xr54", "dense_sparse_script":"g74vp"}
        vals = pool.map(lambda root: guarded(lambda: audit_osf(root)), extra.values())
        out["new_inventory"] = dict(zip(extra, vals))
    out["shapecomp"] = guarded(shapecomp)
    Path(output).write_text(json.dumps(out, indent=2, allow_nan=False)+"\n")

if __name__ == "__main__":
    main(sys.argv[1])
