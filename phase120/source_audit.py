"""Inspect exact behavioral source bytes. No participant rows are published."""
import collections
import csv
import hashlib
import io
import json
import re
import struct
from pathlib import Path
from urllib.parse import urlparse
from urllib.request import Request, urlopen
import xml.etree.ElementTree as ET
import zipfile

ROOT = Path(__file__).resolve().parent
M = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
RESPONSE = re.compile(r"response|correct|accuracy|readaloud|phonem|transcri|pronunc|error|score|stimulus|stimuli|counterbalanc|condition|font|glyph|letter|exposure|duration|trial|session|block|eccentric|spacing", re.I)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def acquire(item):
    u = urlparse(item["url"])
    if u.scheme != "https" or u.netloc != "osf.io" or not u.path.startswith("/download/"):
        raise ValueError("unexpected source URL")
    n = item["bytes"]
    if not 0 < n <= 16 * 1024 * 1024:
        raise ValueError("source size outside reviewed bound")
    with urlopen(Request(item["url"], headers={"User-Agent": "orthography-research/1.0"}), timeout=30) as r:
        if urlparse(r.geturl()).scheme != "https":
            raise ValueError("insecure source redirect")
        raw = r.read(n + 1)
    if len(raw) != n or sha(raw) != item["sha256"]:
        raise ValueError("source size or SHA256 mismatch")
    return raw


def csv_schema(raw):
    for encoding in ("utf-8-sig", "cp1252"):
        try:
            text = raw.decode(encoding)
            break
        except UnicodeDecodeError:
            continue
    stream = io.StringIO(text, newline="")
    reader = csv.reader(stream, strict=True)
    headers = next(reader)
    if len(headers) != len(set(headers)) or any(not h.strip() for h in headers):
        raise ValueError("ambiguous CSV header")
    columns = [collections.Counter() for _ in headers]
    n = 0
    for row in reader:
        if len(row) != len(headers):
            raise ValueError("ragged CSV at row " + str(n + 2))
        n += 1
        for c, v in zip(columns, row):
            c[v] += 1
    return {"encoding": encoding, "rows": n, "columns": [
        {"header": h, "distinct_values": len(c), "empty": c.get("", 0),
         "missing_token_count": sum(c.get(v, 0) for v in ("NA", "NaN", "N/A"))}
        for h, c in zip(headers, columns)]}


def dimensions(raw):
    if raw.startswith(b"\x89PNG\r\n\x1a\n") and len(raw) >= 24:
        return list(struct.unpack(">II", raw[16:24]))
    if raw[:6] in (b"GIF87a", b"GIF89a") and len(raw) >= 10:
        return list(struct.unpack("<HH", raw[6:10]))
    if raw[:2] == b"BM" and len(raw) >= 26:
        d = struct.unpack_from("<I", raw, 14)[0]
        if d == 12:
            return list(struct.unpack_from("<HH", raw, 18))
        if d >= 40:
            w, h = struct.unpack_from("<ii", raw, 18)
            return [w, abs(h)]
    return None


def archive(raw, hash_members):
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        infos = [i for i in z.infolist() if not i.is_dir()]
        if len(infos) > 20000 or sum(i.file_size for i in infos) > 128 * 1024 * 1024:
            raise ValueError("archive exceeds bounded inspection")
        if len({i.filename for i in infos}) != len(infos):
            raise ValueError("duplicate archive member")
        out = []
        for i in infos:
            v = {"path": i.filename, "bytes": i.file_size, "crc32": f"{i.CRC:08x}"}
            if hash_members:
                b = z.read(i)
                v["sha256"] = sha(b)
                d = dimensions(b)
                if d is not None:
                    v["raster_dimensions_px"] = d
            out.append(v)
        return {"members": out, "total_uncompressed_bytes": sum(i.file_size for i in infos)}


def workbook_schema(raw):
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        root = ET.fromstring(z.read("xl/workbook.xml"))
        sheets = [{"name": e.get("name"), "sheet_id": e.get("sheetId")} for e in root.iter(M+"sheet")]
        strings = []
        if "xl/sharedStrings.xml" in z.namelist():
            strings = ["".join(t.text or "" for t in s.iter(M+"t"))
                       for s in ET.fromstring(z.read("xl/sharedStrings.xml")).iter(M+"si")]
        result = []
        for path in sorted(p for p in z.namelist() if re.fullmatch(r"xl/worksheets/sheet[0-9]+\.xml", p)):
            tree = ET.fromstring(z.read(path))
            rows = list(tree.iter(M+"row"))
            dim = tree.find(M+"dimension")
            headers = []
            # Only expose plausible header cells matching reviewed semantics, never raw rows.
            if rows:
                for c in rows[0].iter(M+"c"):
                    value = c.findtext(M+"v")
                    if c.get("t") == "s" and value is not None:
                        value = strings[int(value)]
                    elif c.get("t") == "inlineStr":
                        value = "".join(t.text or "" for t in c.iter(M+"t"))
                    else:
                        continue
                    if value and len(value) <= 100 and RESPONSE.search(value):
                        headers.append({"cell": c.get("r"), "header": value})
            result.append({"path": path, "row_count": len(rows),
                           "extent": dim.get("ref") if dim is not None else None,
                           "semantic_header_candidates": headers})
        media = [p for p in z.namelist() if p.startswith("xl/media/")]
        return {"sheets": sheets, "worksheets": result, "embedded_media": [
            {"path": p, "sha256": sha(z.read(p)), "raster_dimensions_px": dimensions(z.read(p))}
            for p in media]}


def inspect(raw, item):
    path = item["path"]
    suffix = Path(path).suffix.lower()
    if suffix == ".csv":
        return csv_schema(raw)
    if suffix == ".zip":
        return archive(raw, item["project"] == "rtx5j")
    if suffix == ".xlsx":
        return workbook_schema(raw)
    if suffix == ".docx":
        with zipfile.ZipFile(io.BytesIO(raw)) as z:
            p = ET.fromstring(z.read("word/document.xml"))
            paragraphs = ["".join(t.text or "" for t in e.iter(W+"t")) for e in p.iter(W+"p")]
        return {"paragraphs": [s for s in paragraphs if RESPONSE.search(s)][:100]}
    text = raw.decode("utf-8-sig", errors="replace")
    if suffix in (".r", ".rmd"):
        return {"line_count": len(text.splitlines()), "semantic_source_lines": [
            [n, s[:500]] for n, s in enumerate(text.splitlines(), 1)
            if RESPONSE.search(s)][:180]}
    if suffix in (".txt", ".rtf"):
        return {"dictionary": text[:8000]}
    raise ValueError("unexpected selected file type")


def main():
    out = Path(".ci-output")
    out.mkdir(exist_ok=True)
    manifest = json.loads((ROOT / "selected_sources.json").read_text())
    results = []
    for item in manifest["sources"]:
        record = dict(item)
        try:
            raw = acquire(item)
            record["verified"] = True
            record["inspection"] = inspect(raw, item)
        except (OSError, ValueError, KeyError, UnicodeError, csv.Error, zipfile.BadZipFile, ET.ParseError) as exc:
            record["error"] = f"{type(exc).__name__}: {exc}"
        results.append(record)
        (out / "source-audit.json").write_text(json.dumps(results, ensure_ascii=False, indent=2, allow_nan=False)+"\n")
        print(item["project"], item["path"], record.get("error", "verified"), flush=True)
    if not all(r.get("verified") and "inspection" in r for r in results):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
