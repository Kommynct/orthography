"""Bounded certification of public memory sources; never read response records."""
import hashlib, json, re, sys, tempfile, zipfile
from pathlib import Path, PurePosixPath
from collections import Counter
from recognition_source_followup import download, metadata_zip

PRIOR = Path(__file__).parent / "results/recognition-source/recognition-source-memory-20261212-01/source.json"
SOURCES = {
    "ngiam_whole_report": {"g8vu4", "h83sq", "sepqu", "eb6yh", "gq3jp", "tfbj7", "7wkgr"},
    "li_vcs": {"qeaw6"},
    "saito_memory": {"7xsfg", "am8t9"},
}
# Source identifiers fixed before fetching. No individual outcome member opened.
STIMULI = {"7wkgr", "qeaw6"}
DOC_ZIP = "am8t9"
SCHEMA = re.compile(r"\b(?:response|resp|trial|shape|stimuli|stimulus|target|probe|choice|feature|location|position|correct|order|angle|report|data|wheel)\w*\b", re.I)

def schema_text(s):
    # Report source field names and compact source-line references; not data values.
    fields = Counter(re.findall(r"\b[A-Za-z_]\w*\.([A-Za-z_]\w*)\b", s))
    matches = [(i, SCHEMA.findall(line)) for i, line in enumerate(s.splitlines(), 1)]
    return {"line_count": len(s.splitlines()), "fields": dict(sorted(fields.items())),
            "schema_terms": [{"line": i, "terms": sorted(set(t.lower() for t in ts))} for i, ts in matches if ts][:180]}

def inspect_zip(path, ident):
    res = metadata_zip(path)
    res["stimuli"] = []
    res["documents"] = []
    with zipfile.ZipFile(path) as z:
        for m in z.infolist():
            q = PurePosixPath(m.filename)
            ext = q.suffix.lower()
            if m.is_dir() or m.file_size > 2_000_000:
                continue
            if ident in STIMULI and ext in {".png", ".jpg", ".jpeg", ".bmp", ".gif", ".tif", ".tiff"}:
                b = z.read(m)
                res["stimuli"].append({"path": m.filename, "bytes": len(b), "sha256": hashlib.sha256(b).hexdigest()})
            if ident == DOC_ZIP and ext in {".md", ".txt"} and re.search(r"readme|dictionary|codebook|description", q.name, re.I):
                res["documents"].append({"path": q.name, **schema_text(z.read(m).decode("utf-8-sig"))})
    res["members_opened"] = bool(res["stimuli"] or res["documents"])
    return res

def main(out):
    prior = json.loads(PRIOR.read_text())
    result = {"status": "SOURCE_SCHEMA_ONLY", "human_outcomes_read": False,
              "protected_outcomes_read": False, "independent_qualified": False, "sources": {}}
    with tempfile.TemporaryDirectory() as tmp:
        for name, ids in SOURCES.items():
            records = []
            for ident in sorted(ids):
                entries = [f for f in prior[name]["files"] if f["public_file_id"] == ident]
                try:
                    if len(entries) != 1:
                        raise ValueError("unique file")
                    m = entries[0]
                    path = download(m, Path(tmp))
                    record = {"id": ident, "bytes": m["size"], "sha256": m["sha256"], "verified": True}
                    if m["extension"] == ".zip":
                        record.update(inspect_zip(path, ident))
                    elif m["extension"] in {".m", ".md"}:
                        record.update(schema_text(path.read_text(encoding="utf-8-sig")))
                    else:
                        raise ValueError("unexpected source type")
                    records.append(record)
                except Exception as exc:
                    records.append({"id": ident, "exception": type(exc).__name__})
            result["sources"][name] = records
    Path(out).write_text(json.dumps(result, indent=2, allow_nan=False) + "\n")

if __name__ == "__main__":
    main(sys.argv[1])
