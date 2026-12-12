"""Bounded archive directory audit. Never extract behavioral members."""
import hashlib
import json
import re
import subprocess
import sys
import tempfile
import urllib.request
import zipfile
from collections import Counter
from pathlib import Path, PurePosixPath

SCHMALZ = {"id": "rn63k", "size": 45899873,
           "sha256": "26d3030109379ba144bad8fc19818b2d445edaa77b0167a60ccc28337a229728"}
FUMPERED = {"record": 2540802, "name": "GettingFumpered_zenodo.zip",
            "md5": "0deb4d0f183e1df7896bbeab7107ff03"}
SOURCE_EXT = {".ttf", ".otf", ".woff", ".woff2", ".m", ".py", ".r", ".js",
              ".psyexp", ".pcl", ".sce", ".exp", ".txt", ".csv", ".xlsx",
              ".png", ".jpg", ".jpeg", ".bmp", ".tif", ".svg", ".pdf", ".mat",
              ".sav", ".rtf", ".docx", ".zip", ".wav", ".mp3"}
PRIVATE_ROLE = re.compile(r"participant|subject|recording|response|raw|session|results?|behavio[u]?r|data", re.I)
DESIGN_ROLE = re.compile(r"stim|font|material|script|design|instruction|experiment|task|codebook|readme|mapping|item", re.I)

def directory(path):
    out = []
    with zipfile.ZipFile(path) as z:
        entries = [e for e in z.infolist() if not e.is_dir()]
        if len(entries) > 20000 or sum(e.file_size for e in entries) > 500_000_000:
            raise ValueError("directory bound")
        counts = Counter()
        for e in entries:
            q = PurePosixPath(e.filename.replace("\\", "/"))
            if q.is_absolute() or ".." in q.parts:
                raise ValueError("unsafe member path")
            ext = q.suffix.lower()
            counts[ext] += 1
            # Never publish raw participant filenames. Identify only plausible
            # source members by their hashed paths and nonpersonal role.
            role = "restricted" if PRIVATE_ROLE.search(str(q)) else (
                "design_candidate" if DESIGN_ROLE.search(str(q)) else "unclassified")
            if ext in SOURCE_EXT:
                item = {"path_sha256": hashlib.sha256(e.filename.encode()).hexdigest(),
                        "extension": ext, "size": e.file_size, "role": role}
                if role == "design_candidate" and ext in {".ttf", ".otf", ".woff", ".woff2"}:
                    if re.fullmatch(r"[A-Za-z0-9_. -]{1,80}", q.name):
                        item["font_filename"] = q.name
                out.append(item)
        return {"entries": len(entries), "extensions": dict(counts),
                "uncompressed_size": sum(e.file_size for e in entries),
                "source_candidates": out, "members_opened": False}

def retrieve(url, path, size, algorithm, digest):
    if not 0 < size <= 60_000_000:
        raise ValueError("download bound")
    subprocess.run(["curl", "--fail", "--silent", "--show-error", "--location",
        "--proto", "=https", "--proto-redir", "=https", "--max-time", "120",
        "--max-filesize", str(size), "--output", str(path), url],
        check=True, capture_output=True)
    with path.open("rb") as f:
        actual = hashlib.file_digest(f, algorithm).hexdigest()
    if actual != digest or path.stat().st_size != size:
        raise ValueError("archive integrity")
    return hashlib.sha256(path.read_bytes()).hexdigest()

def schmalz(root):
    m = SCHMALZ
    p = root / "schmalz.zip"
    sha = retrieve("https://osf.io/download/" + m["id"] + "/", p,
                   m["size"], "sha256", m["sha256"])
    return {"source": m, "sha256": sha, **directory(p)}

def fumpered(root):
    m = FUMPERED
    base = "https://zenodo.org/api/records/" + str(m["record"])
    req = urllib.request.Request(base, headers={"User-Agent": "orthography-source-audit/1",
                                                "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=30) as f:
        raw = f.read(2_000_001)
    if len(raw) > 2_000_000:
        raise ValueError("metadata bound")
    j = json.loads(raw)
    files = [f for f in j["files"] if f["key"] == m["name"]]
    if len(files) != 1 or files[0]["checksum"] != "md5:" + m["md5"]:
        raise ValueError("source metadata mismatch")
    p = root / "fumpered.zip"
    size = files[0]["size"]
    url = "https://zenodo.org/records/2540802/files/GettingFumpered_zenodo.zip?download=1"
    sha = retrieve(url, p, size, "md5", m["md5"])
    return {"source": m, "size": size, "sha256": sha, **directory(p)}

def main(dest):
    out = {"status": "SOURCE_DIRECTORY_ONLY", "human_outcome_values_read": False,
           "protected_outcomes_read": False, "independent_qualified": False}
    with tempfile.TemporaryDirectory() as t:
        for name, fn in (("schmalz", schmalz), ("fumpered", fumpered)):
            try:
                out[name] = fn(Path(t))
            except Exception as exc:
                out[name] = {"exception": type(exc).__name__}
    Path(dest).write_text(json.dumps(out, indent=2, allow_nan=False) + "\n")

if __name__ == "__main__":
    main(sys.argv[1])
