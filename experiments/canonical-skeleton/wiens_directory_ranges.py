"""Exact public ZIP directory ranges only; never request compressed member payloads."""
import collections
import hashlib
import json
import re
import struct
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path, PurePosixPath

from familiar_position_audit import ROOT, pinned_design
from familiar_family_design import require, versioned_manifest
from familiar_family_provenance import WIENS_ID, WIENS_DOI, figshare_metadata, failure
from public_recognition_discovery import NoRedirect

POSITION = ROOT / "results/recognition-task-provenance/recognition-task-provenance-20261213-position/source.json"
POSITION_BLOB = "cbeec4d4f2f650f9375431b774a154d754d56087"
EOCD = struct.Struct("<4s4H2IH")
LOCATOR = struct.Struct("<4sIQI")
END64 = struct.Struct("<4sQ2H2I4Q")
ENTRY = struct.Struct("<4s6H3I5H2I")
MAX_DIR = 8_000_000
MAX_ENTRIES = 40_000
MAX_CANDIDATES = 4000
ALLOWED_IDS = {61809187, 61809217, 61809229}
CODE_EXT = {".py", ".psyexp", ".m", ".r", ".js", ".ipynb", ".es2", ".es3"}
DATA_EXT = {".csv", ".tsv", ".txt", ".log", ".xlsx", ".mat", ".json", ".sav", ".rds"}
EEG_EXT = {".bdf", ".edf", ".fif", ".set", ".fdt", ".vhdr", ".vmrk", ".eeg", ".cnt", ".bvef"}


def allowed(url):
    p = urllib.parse.urlsplit(url)
    h = p.hostname or ""
    return (p.scheme == "https" and not p.username and not p.password and not p.fragment
            and p.port in (None, 443)
            and (h in {"figshare.com", "amazonaws.com"} or h.endswith((".figshare.com", ".amazonaws.com"))))


class RangeReader:
    def __init__(self, file_id, size, opener=None, *, max_requests=4,
                 byte_budget=MAX_DIR + 98, expected_etag_sha256=None):
        require(file_id in ALLOWED_IDS and type(size) is int and size >= EOCD.size, "archive ID and size")
        self.url = "https://api.figshare.com/v2/file/download/" + str(file_id)
        self.size = size
        self.opener = opener or urllib.request.build_opener(NoRedirect)
        self.etag = None
        self.max_requests = max_requests
        self.byte_budget = byte_budget
        self.expected_etag_sha256 = expected_etag_sha256
        self.requests = []
        self.bytes_requested = 0
        self.bytes_read = 0

    def __call__(self, offset, length):
        require(type(offset) is int and type(length) is int and 0 <= offset
                and 0 < length <= MAX_DIR and offset + length <= self.size, "range bound")
        require(len(self.requests) < self.max_requests and self.bytes_requested + length <= self.byte_budget, "transfer budget")
        end = offset + length - 1
        headers = {"Range": f"bytes={offset}-{end}", "Accept-Encoding": "identity",
                   "User-Agent": "orthography-public-directory-audit/1"}
        if self.etag:
            headers["If-Match"] = self.etag
        url = self.url
        self.requests.append({"offset": offset, "length": length})
        self.bytes_requested += length
        for _ in range(4):
            require(allowed(url), "range redirect scope")
            req = urllib.request.Request(url, headers=headers)
            try:
                with self.opener.open(req, timeout=30) as response:
                    require(allowed(response.geturl()), "range response host")
                    require(response.status == 206, "server did not honor exact range")
                    require(response.headers.get("Content-Range") == f"bytes {offset}-{end}/{self.size}",
                            "content-range mismatch")
                    require(response.headers.get("Content-Encoding", "identity").lower() == "identity",
                            "encoded range unsupported")
                    cl = response.headers.get("Content-Length")
                    require(cl is None or cl == str(length), "content length mismatch")
                    etag = response.headers.get("ETag")
                    require(isinstance(etag, str) and re.fullmatch(r'"[^"\r\n]{1,200}"', etag) is not None,
                            "strong ETag absent")
                    require(self.etag is None or self.etag == etag, "archive ETag changed")
                    require(self.expected_etag_sha256 is None or
                            hashlib.sha256(etag.encode()).hexdigest() == self.expected_etag_sha256,
                            "archive ETag pin")
                    self.etag = etag
                    self.url = response.geturl()
                    raw = response.read(length + 1)
                    self.bytes_read += len(raw)
                    require(len(raw) == length, "range length mismatch")
                    return raw
            except urllib.error.HTTPError as exc:
                if exc.code not in {301, 302, 303, 307, 308}:
                    raise
                loc = exc.headers.get("Location")
                exc.close()
                require(bool(loc), "redirect missing location")
                url = urllib.parse.urljoin(url, loc)
        raise ValueError("redirect bound")


def directory_location(read, size):
    tail = read(size - EOCD.size, EOCD.size)
    magic, disk, cd_disk, disk_count, count, length, offset, comment = EOCD.unpack(tail)
    require(magic == b"PK\x05\x06" and comment == 0, "EOCD absent or ZIP comment unsupported")
    require(disk == cd_disk == 0 and disk_count == count, "multidisk archive unsupported")
    end = size - EOCD.size
    zip64 = (count == 0xffff or length == 0xffffffff or offset == 0xffffffff
             or offset + length != end)
    if zip64:
        loc = end - LOCATOR.size
        sig, record_disk, record_offset, disks = LOCATOR.unpack(read(loc, LOCATOR.size))
        require(sig == b"PK\x06\x07" and record_disk == 0 and disks == 1
                and record_offset + END64.size <= loc, "ZIP64 locator")
        sig, record_size, _, _, d1, d2, n1, n2, size64, offset64 = END64.unpack(read(record_offset, END64.size))
        require(sig == b"PK\x06\x06" and record_size >= 44 and record_offset + 12 + record_size == loc
                and d1 == d2 == 0 and n1 == n2, "ZIP64 end record")
        require(count in (0xffff, n2) and length in (0xffffffff, size64)
                and offset in (0xffffffff, offset64), "ZIP64 legacy parity")
        count, length, offset, end = n2, size64, offset64, record_offset
    require(0 < count <= MAX_ENTRIES and ENTRY.size * count <= length <= MAX_DIR
            and 0 <= offset and offset + length == end, "central directory bounds")
    return offset, length, count, zip64


def expand_zip64(extra, unpacked, compressed, offset, disk):
    fields = ((unpacked, 0xffffffff, "<Q"), (compressed, 0xffffffff, "<Q"),
              (offset, 0xffffffff, "<Q"), (disk, 0xffff, "<I"))
    if not any(value == sentinel for value, sentinel, _ in fields):
        return unpacked, compressed, offset, disk
    pos = 0
    payload = None
    while pos < len(extra):
        require(pos + 4 <= len(extra), "truncated ZIP extra")
        tag, n = struct.unpack_from("<HH", extra, pos)
        pos += 4
        require(pos + n <= len(extra), "truncated ZIP extra payload")
        if tag == 1:
            require(payload is None, "duplicate ZIP64 extra")
            payload = extra[pos:pos + n]
        pos += n
    require(payload is not None, "missing ZIP64 extra")
    out, pos = [], 0
    for value, sentinel, fmt in fields:
        if value == sentinel:
            n = struct.calcsize(fmt)
            require(pos + n <= len(payload), "truncated ZIP64 value")
            value, = struct.unpack_from(fmt, payload, pos)
            pos += n
        out.append(value)
    return tuple(out)


def roles(name):
    path = PurePosixPath(name.replace("\\", "/"))
    ext = path.suffix.lower()
    ext = ext if re.fullmatch(r"\.[a-z0-9]{1,12}", ext) else "other"
    low = name.lower()
    tags = set()
    if ext in EEG_EXT or re.search(r"(?:^|[ /_.-])(?:eeg|bids|ica|erp|brainvision)(?:$|[ /_.-])", low):
        tags.add("eeg_hint")
    if ext in CODE_EXT:
        tags.add("code_extension")
    if ext in DATA_EXT:
        tags.add("table_or_log_extension")
    if re.search(r"(?:behavio[u]?r|logfiles?|response|psychopy|stimuli|stimulus|readme|task|trial)", low):
        tags.add("behavior_or_task_path_hint")
    if re.search(r"(?:result|analysis|model|statistic|figure|plot)", low):
        tags.add("analysis_path_hint")
    return ext, sorted(tags)


def parse_directory(read, size, visit=None):
    start, length, count, zip64 = directory_location(read, size)
    raw = read(start, length)
    require(len(raw) == length, "directory length")
    i = 0
    extensions, role_counts = collections.Counter(), collections.Counter()
    candidates = []
    seen = set()
    candidate_count = 0
    for _ in range(count):
        require(i + ENTRY.size <= len(raw), "truncated directory entry")
        sig, _, _, flags, method, _, _, crc, compressed, unpacked, fn, en, cn, disk, _, _, offset = ENTRY.unpack_from(raw, i)
        i += ENTRY.size
        require(sig == b"PK\x01\x02" and fn > 0 and i + fn + en + cn <= len(raw), "directory entry bounds")
        namebytes = raw[i:i + fn]
        name = namebytes.decode("utf-8" if flags & 0x800 else "cp437")
        extra = raw[i + fn:i + fn + en]
        i += fn + en + cn
        unpacked, compressed, offset, disk = expand_zip64(extra, unpacked, compressed, offset, disk)
        require(disk == 0 and offset + 30 + compressed <= start, "member extent outside payload region")
        ident = hashlib.sha256(namebytes).hexdigest()
        require(ident not in seen, "duplicate member name")
        seen.add(ident)
        if name.endswith("/"):
            continue
        ext, tags = roles(name)
        extensions[ext] += 1
        role_counts.update(tags)
        record = {"path_sha256": ident, "extension": ext, "role_hints": tags,
                  "local_header_offset": offset, "compressed_size": compressed,
                  "uncompressed_size": unpacked, "crc32": f"{crc:08x}",
                  "compression_method": method, "flags": flags}
        if visit is not None:
            visit(name, record)
        if not ({"code_extension", "table_or_log_extension", "behavior_or_task_path_hint"} & set(tags)):
            continue
        candidate_count += 1
        if len(candidates) < MAX_CANDIDATES:
            candidates.append(record)
    require(i == len(raw), "unparsed directory bytes")
    return {"zip64": zip64, "entry_count": count, "directory_offset": start, "directory_size": length,
            "directory_sha256": hashlib.sha256(raw).hexdigest(), "extensions": dict(extensions),
            "role_counts": dict(role_counts), "candidate_count": candidate_count,
            "candidate_listing_complete": candidate_count == len(candidates), "candidates": candidates}


def inspect():
    raw = POSITION.read_bytes()
    require(hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest() == POSITION_BLOB, "position pin")
    pos = json.loads(raw)
    require(pos["status"] == "FAMILIAR_POSITION_AND_ROLE_ONLY" and not pos["errors"]
            and not pos["human_outcome_values_read"] and not pos["protected_outcomes_read"]
            and not pos["wiens"]["small_archive_downloaded"] and pos["wiens"]["large_archive_downloads"] == 0,
            "prior scope")
    evidence, old, _ = pinned_design()
    current = figshare_metadata("https://api.figshare.com/v2/articles/" + str(WIENS_ID))
    inv = versioned_manifest(evidence, lambda _: current)
    pins = {f["id"]: f for f in old["files"]}
    names = {f["id"]: f for f in pos["wiens"]["files"]}
    require(set(pins) == set(names) == {f["id"] for f in inv} == ALLOWED_IDS and len(inv) == 3,
            "archive manifest membership")
    require(all(f["name"] == names[f["id"]]["filename"] and not f.get("is_link_only") for f in current["files"]),
            "publisher filename pin")
    result = {"status": "WIENS_DIRECTORY_RANGES_ONLY", "doi": WIENS_DOI + ".v1",
              "prior_position_blob": POSITION_BLOB, "archives": [], "errors": [],
              "member_payloads_requested": False, "full_archives_downloaded": False,
              "full_archive_hash_verified": False, "human_outcome_values_read": False,
              "protected_outcomes_read": False, "independent_qualified": False}
    for f in sorted(inv, key=lambda x: x["id"]):
        ident, size = f["id"], f["size"]
        require(all(f[k] == pins[ident][k] for k in ("size", "extension", "computed_md5", "supplied_md5")),
                "publisher file pin")
        reader = RangeReader(ident, size)
        record = {"id": ident, "filename": names[ident]["filename"], "size": size,
                  "publisher_md5": f["computed_md5"]}
        try:
            record["directory"] = parse_directory(reader, size)
        except Exception as exc:
            # Never emit exception text or signed URLs from the network.
            record["error"] = failure(exc)
            if isinstance(exc, ValueError) and re.fullmatch(r"[A-Za-z0-9 -]{1,100}", str(exc)):
                record["error"]["check"] = str(exc)
            result["errors"].append({"id": ident, **record["error"]})
        record.update({"requests": reader.requests, "bytes_requested": reader.bytes_requested,
                       "bytes_read": reader.bytes_read,
                       "etag_sha256": hashlib.sha256(reader.etag.encode()).hexdigest() if reader.etag else None})
        result["archives"].append(record)
    return result


if __name__ == "__main__":
    Path(sys.argv[1]).write_text(json.dumps(inspect(), indent=2, allow_nan=False) + "\n")
