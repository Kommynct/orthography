"""Source-only RTNet audit. Never decode participant rows or notebook outputs."""
import csv
import hashlib
import json
import pathlib
import re
import subprocess
import tempfile
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
import zipfile
import numpy as np
from scipy.io import loadmat, whosmat

SPECS = {
    "behavior": ("9k7aq", 4070306, "f19fa98c0db433a5762cf8014d524ffd44b7ee36b80584cdcaa4f5244932f451"),
    "images": ("h6gr7", 56891868, "ffed41a9d869c1a316c8114c04bca87e01c40e3d16c790493e6ac2db8584dbcd"),
    "codebook": ("nm8uk", 14160, "02874d5c244d696d0e062a89c93d6a1710b1597c5e1701614c8031d1c4d4423b"),
}
HEADER = "difficulty sat image_index subject stim response confidence correct resp_rt conf_rt repeat mnist_index".split()

def download(root, name, ident, limit, exact=None):
    path = root / name
    subprocess.run(["curl", "--fail", "--silent", "--show-error", "--location",
                    "--proto", "=https", "--proto-redir", "=https", "--max-time", "90",
                    "--max-filesize", str(limit), "--output", str(path),
                    f"https://osf.io/download/{ident}/"], check=True)
    with path.open("rb") as f:
        sha = hashlib.file_digest(f, "sha256").hexdigest()
    if exact is not None and (path.stat().st_size != limit or sha != exact):
        raise ValueError("source size/hash mismatch: " + name)
    return path, {"bytes": path.stat().st_size, "sha256": sha}

def describe(a):
    result = {"shape": list(a.shape), "dtype": str(a.dtype)}
    if a.dtype.kind in "biufc" and a.size:
        if a.dtype.kind == "c":
            raise ValueError("unexpected complex image array")
        finite = bool(np.isfinite(a).all())
        result["finite"] = finite
        if not finite:
            raise ValueError("nonfinite MAT array")
        result.update(min=float(a.min()), max=float(a.max()), mean=float(a.mean()),
                      std=float(a.std()))
        if a.size <= 2000:
            result["unique_values"] = np.unique(a).tolist()[:100]
        # Discover image axes by size, never assume MATLAB orientation.
        for axis, size in enumerate(a.shape):
            if size in (120, 240, 480):
                items = np.moveaxis(a, axis, 0)
                hashes = [hashlib.sha256(np.ascontiguousarray(x).tobytes()).hexdigest()
                          for x in items]
                result.setdefault("possible_image_axes", []).append(
                    {"axis": axis, "n": size, "unique": len(set(hashes)),
                     "ordered_hash_digest": hashlib.sha256("".join(hashes).encode()).hexdigest()})
    elif a.dtype.kind == "O":
        result["cell_layout"] = [{"shape": list(np.shape(x)), "dtype": str(np.asarray(x).dtype)}
                                 for x in a.flat][:32]
    elif a.dtype.names:
        result["struct_fields"] = list(a.dtype.names)
    return result

def codebook(path):
    with zipfile.ZipFile(path) as z:
        if z.getinfo("word/document.xml").file_size > 100000:
            raise ValueError("codebook too large")
        root = ET.fromstring(z.read("word/document.xml"))
    ns = {"w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main"}
    return ["".join(t.text or "" for t in p.findall(".//w:t", ns))
            for p in root.findall(".//w:p", ns)]

def public_get(url, limit=3000000):
    with urllib.request.urlopen(url, timeout=20) as f:
        b = f.read(limit + 1)
    if len(b) > limit:
        raise ValueError("public source exceeds bound")
    return b

def methods():
    # Public Europe PMC exact DOI lookup; only Methods text, no response rows.
    q = urllib.parse.urlencode({"query": 'DOI:"10.1038/s41562-024-01914-8"', "format": "json"})
    hits = json.loads(public_get("https://www.ebi.ac.uk/europepmc/webservices/rest/search?" + q))
    matches = [x for x in hits.get("resultList", {}).get("result", [])
               if x.get("doi", "").lower() == "10.1038/s41562-024-01914-8"]
    if len(matches) != 1 or not re.fullmatch(r"PMC\d+", matches[0].get("pmcid", "")):
        return {"status": "public full-text identifier not uniquely verified"}
    pmc = matches[0]["pmcid"]
    url = f"https://www.ebi.ac.uk/europepmc/webservices/rest/{pmc}/fullTextXML"
    raw = public_get(url)
    root = ET.fromstring(raw)
    selected = []
    for sec in root.findall(".//sec"):
        title = "".join(sec.findtext("title", "")).strip()
        if re.search(r"method|participant|stimuli|stimulus|procedure|apparatus|exclusion|experimental design", title, re.I):
            paras = [" ".join("".join(x.itertext()).split()) for x in sec.findall("./p")]
            if paras:
                selected.append({"title": title, "paragraphs": paras})
    return {"url": url, "sha256": hashlib.sha256(raw).hexdigest(),
            "methods": selected}

def main(output):
    result = {"status": "RTNET_SOURCE_ONLY", "development_only": True,
              "participant_rows_decoded": False, "protected_outcomes_read": False,
              "alphabet_synthesis_paused": True, "sources": {}}
    with tempfile.TemporaryDirectory() as tmp:
        root = pathlib.Path(tmp)
        paths = {}
        for name, (ident, size, sha) in SPECS.items():
            paths[name], result["sources"][name] = download(root, name, ident, size, sha)
        with paths["behavior"].open(encoding="utf-8-sig", newline="") as f:
            h = next(csv.reader([f.readline(8192)]))
        if h != HEADER:
            raise ValueError("unexpected behavior header")
        result["csv_header"] = h
        result["codebook"] = codebook(paths["codebook"])
        result["mat_headers"] = whosmat(paths["images"])
        arrays = loadmat(paths["images"])
        result["mat_arrays"] = {k: describe(v) for k, v in arrays.items() if not k.startswith("__")}
        # Author public code (only source cells, never saved outputs).
        notes = {}
        for name, ident in (("README", "ufjg7"), ("RTNet", "yj23t"),
                            ("Anytime_Prediction", "snbgk"), ("train", "s4chx")):
            try:
                f, prov = download(root, name, ident, 1500000)
                raw = f.read_text(encoding="utf-8-sig")
                if name == "README":
                    notes[name] = {**prov, "text": raw[:6000]}
                else:
                    nb = json.loads(raw)
                    src = ["".join(cell.get("source", [])) for cell in nb.get("cells", [])
                           if cell.get("cell_type") == "code"]
                    pattern = r"experiment_images|loadmat|image_index|mnist_index|difficulty|exclude|subject|resize|padding|noise"
                    notes[name] = {**prov, "relevant_code_cells": [s[:4000] for s in src
                                                                  if re.search(pattern, s, re.I)][:16]}
            except (OSError, subprocess.SubprocessError, ValueError) as exc:
                notes[name] = {"status": "unavailable", "error": str(exc)[:200]}
        result["author_code"] = notes
        try:
            result["paper"] = methods()
        except (OSError, ValueError, ET.ParseError) as exc:
            result["paper"] = {"status": "unavailable", "error": str(exc)[:200]}
    pathlib.Path(output).write_text(json.dumps(result, indent=2) + "\n")
    print("SOURCE_ONLY", json.dumps({"mat_headers": result["mat_headers"],
          "mat_arrays": result["mat_arrays"], "paper_status": result["paper"].get("status", "retrieved")}))
    print("RESULT_SHA256", hashlib.sha256(pathlib.Path(output).read_bytes()).hexdigest())

if __name__ == "__main__":
    import sys
    main(sys.argv[1])
