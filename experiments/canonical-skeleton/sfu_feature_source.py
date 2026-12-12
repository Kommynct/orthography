"""Bounded public source-only audit; never parse participant rows."""
import csv
import hashlib
import json
import sys
import urllib.request
import urllib.error
import urllib.parse
from html.parser import HTMLParser
from pathlib import Path

COMMIT = "7cb7bddb74da859080513997ba552caeb9a709f6"
PREFIX = "FeedbackDeservesMoreAttention/Data and Analysis of FB2 and 3/"
FILES = [
    (PREFIX + "FB2data.txt", 3216972, "9ac1d7dae80c5eb5457e60c594ff70fa4383ff12"),
    (PREFIX + "FB3data.txt", 2255467, "e84962065c9d63a05e69901a7f860a4e9002d98c"),
    (PREFIX + "Archive/SubjectTableAllCombinedcsv.csv", 53413987, "6d1b14b4fb6936719faa0f74898524f6bf9232ef"),
]
ITEMS = (12716, 12715, 12719, 11827, 12718, 21376)

def request(url):
    return urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "orthography-public-source-audit/1"}), timeout=30)

def header_only(line):
    if len(line) > 65536 or not line.endswith(b"\n"):
        raise ValueError("header boundary")
    fields = next(csv.reader([line.decode("utf-8-sig").rstrip("\r\n")]))
    if not fields or len(fields) != len(set(fields)):
        raise ValueError("empty or duplicate header")
    return fields

def file_audit(path, size, blob):
    url = f"https://raw.githubusercontent.com/SFU-Cognitive-Science-Lab/Public/{COMMIT}/{urllib.parse.quote(path)}"
    sha = hashlib.sha256()
    git = hashlib.sha1(f"blob {size}\0".encode())
    with request(url) as f:
        header = f.readline(65537)
        fields = header_only(header)
        sha.update(header)
        git.update(header)
        n = len(header)
        while True:
            chunk = f.read(1 << 20)
            if not chunk:
                break
            n += len(chunk)
            if n > size:
                raise ValueError("size exceeds pinned git tree")
            sha.update(chunk)
            git.update(chunk)
    if n != size or git.hexdigest() != blob:
        raise ValueError("source blob mismatch")
    return {"path": path, "url": url, "bytes": n, "sha256": sha.hexdigest(), "git_blob": blob,
            "header": fields, "response_field": "Response" in fields,
            "correct_response_field": "CorrectResponse" in fields,
            "feature_fields": [x for x in fields if x.lower().startswith(("feature", "location", "stimulus"))],
            "fixation_fields": [x for x in fields if "fix" in x.lower() or "gaze" in x.lower() or "duration" in x.lower()],
            "parsed_outcome_rows": 0}

class Metadata(HTMLParser):
    def __init__(self, base):
        super().__init__()
        self.base = base
        self.links = set()
        self.title = []
        self.in_title = False
    def handle_starttag(self, tag, attrs):
        d = dict(attrs)
        if tag == "title":
            self.in_title = True
        if tag == "a" and "href" in d:
            u = urllib.parse.urljoin(self.base, d["href"])
            p = urllib.parse.urlsplit(u)
            if p.scheme == "https" and p.hostname == "summit.sfu.ca" and (
                "/media/" in p.path or "/file/" in p.path or "/sites/default/files/" in p.path or
                p.path.lower().endswith((".zip", ".csv", ".mat", ".txt", ".xlsx", ".sav", ".png", ".jpg"))
            ):
                self.links.add(u)
    def handle_endtag(self, tag):
        if tag == "title":
            self.in_title = False
    def handle_data(self, data):
        if self.in_title:
            self.title.append(data)

def summit_audit(item):
    url = f"https://summit.sfu.ca/item/{item}"
    try:
        with request(url) as f:
            final = f.geturl()
            typ = f.headers.get_content_type()
            if typ != "text/html":
                return {"item": item, "status": f.status, "final": final, "content_type": typ, "files_opened": 0}
            b = f.read(2 * 1024 * 1024 + 1)
            if len(b) > 2 * 1024 * 1024:
                raise ValueError("metadata page exceeds bound")
        p = Metadata(final)
        p.feed(b.decode("utf-8", errors="replace"))
        return {"item": item, "status": 200, "final": final, "title": "".join(p.title).strip(),
                "file_links": sorted(p.links), "files_opened": 0}
    except (OSError, ValueError) as e:
        return {"item": item, "status": getattr(e, "code", None), "error": str(e), "files_opened": 0}

def main(out):
    result = {"schema": 1, "status": "SOURCE_ONLY", "public_repo": "SFU-Cognitive-Science-Lab/Public",
              "pinned_commit": COMMIT, "files": [], "summit": [], "protected_access": False,
              "participant_outcome_rows_parsed": 0, "independent_witness": False}
    for path, size, blob in FILES:
        try:
            result["files"].append(file_audit(path, size, blob))
        except (OSError, ValueError, csv.Error) as e:
            result["files"].append({"path": path, "error": str(e), "parsed_outcome_rows": 0})
    for item in ITEMS:
        result["summit"].append(summit_audit(item))
    Path(out).write_text(json.dumps(result, indent=2) + "\n")

if __name__ == "__main__":
    main(sys.argv[1])
