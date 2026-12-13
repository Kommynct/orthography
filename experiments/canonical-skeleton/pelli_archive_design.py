"""Public author-archive design inventory; never decode selected responses or MAT files."""
import hashlib
import json
import re
import sys
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path, PurePosixPath
from urllib.error import HTTPError
from urllib.parse import quote, urlsplit
from urllib.request import Request, build_opener, HTTPRedirectHandler

SOURCE = "4a248f99269341a9caf5e521d0cebd8a31e7427c"
TREE = "03f7af8ac95f85d37b67f67d8f7c1d529850daf9"
REPO = "denispelli/NoiseDiscrimination"
API = f"https://api.github.com/repos/{REPO}/git/trees/{TREE}?recursive=1"
RAW = f"https://raw.githubusercontent.com/{REPO}/{SOURCE}/"
UMN = "https://conservancy.umn.edu/server/api"
HANDLE = "11299/188967"
PMC = "https://www.ncbi.nlm.nih.gov/research/bionlp/RESTful/supplmat.cgi/bioc_xml/23267067/list"
FONTS = ("Sloan", "Pelli", "Sticks", "Checkers", "Hiragino Mincho ProN", "Songti TC", "Arouet", "VernierH", "VernierV", "Sans Forgetica", "SabbathBlack", "Kuenstler Script LT", "Animals", "Gotham Cond SSm", "Arial", "Courier", "Times", "Helvetica", "Geneva", "Monaco", "Optician Sans")
CONDITIONS = ("simpleChinese", "Katakana", "Hiragana", "Kanji", "Checkers", "Songti TC", "Sloan", "Sticks", "Animals", "Pelli", "Arouet")
FIELDS = re.compile(r"^\s*(?:\d+:\s*)?(?:o\.)?(targetFont|fontName|font|alphabet|alternatives|task|pixPerDeg|viewingDistanceCm|targetKind|targetDurationSecs|targetHeightPix|conditionName|condition)\s*(?:[:=]\s*|\s+)([^\r\n]*)$", re.I)
CONDITION = re.compile(r'^\s*(?:\d+:\s*)?condition\s+"([^"]+)"')
BLOCKED = {401, 403, 429}

class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None

def get(url, maximum, accept):
    p = urlsplit(url)
    if p.scheme != "https" or p.hostname not in {"api.github.com", "raw.githubusercontent.com", "conservancy.umn.edu", "www.ncbi.nlm.nih.gov"} or p.username or p.password or p.port:
        raise ValueError("public endpoint")
    req = Request(url, headers={"Accept": accept, "User-Agent": "orthography-source-metadata-audit/1"})
    with build_opener(NoRedirect()).open(req, timeout=20) as r:
        if r.status != 200:
            raise ValueError("status")
        data = r.read(maximum + 1)
        if len(data) > maximum:
            raise ValueError("size")
        return data

def git_blob(data):
    return hashlib.sha1(b"blob " + str(len(data)).encode() + b"\0" + data).hexdigest()

def parse_design(text):
    fields, fonts, conditions, tasks, options = set(), set(), set(), set(), set()
    for line in text.splitlines():
        m = FIELDS.match(line)
        if m:
            k, v = m.group(1).lower(), m.group(2).strip().strip("'\"")
            fields.add(k)
            if k in {"targetfont", "fontname", "font"}:
                fonts.add(v if v in FONTS else "other")
            elif k in {"conditionname", "condition"}:
                c = CONDITION.match(line)
                v = c.group(1) if c else v
                conditions.add(v if v in CONDITIONS else "other")
            elif k == "task":
                tasks.add(v.lower() if v.lower() in {"identify", "detect", "discriminate", "rate"} else "other")
            elif k == "alternatives" and re.fullmatch(r"\d{1,3}", v):
                options.add(int(v))
    return {"fields": sorted(fields), "font_classes": sorted(fonts),
            "condition_classes": sorted(conditions), "task_classes": sorted(tasks),
            "offered_count_design": sorted(options)}

def inventory(tree):
    if tree.get("sha") != TREE or tree.get("truncated") is not False:
        raise ValueError("source tree")
    files = {x["path"]: x for x in tree["tree"] if x["type"] == "blob" and x["path"].startswith("data/")}
    if len(files) != 644:
        raise ValueError("file inventory")
    pairs = [(x, files[p[:-4] + ".mat"]) for p, x in sorted(files.items()) if p.endswith(".txt") and p[:-4] + ".mat" in files]
    if len(pairs) != 229:
        raise ValueError("paired inventory")
    groups = {}
    for log, mat in pairs:
        p = PurePosixPath(log["path"])
        if p.is_absolute() or ".." in p.parts or log["size"] > 65536:
            raise ValueError("unsafe log")
        groups.setdefault(log["sha"], {"log": log, "mat_blobs": []})["mat_blobs"].append(mat["sha"])
    return groups

def one(group):
    log = group["log"]
    out = {"log_blob": log["sha"], "log_bytes": log["size"], "paired_mat_blobs": sorted(group["mat_blobs"])}
    try:
        raw = get(RAW + quote(log["path"], safe="/"), log["size"], "text/plain")
        if len(raw) != log["size"] or git_blob(raw) != log["sha"]:
            raise ValueError("blob mismatch")
        out["sha256"] = hashlib.sha256(raw).hexdigest()
        out["design"] = parse_design(raw.decode("utf-8", errors="replace"))
        out["status"] = "design_only"
    except HTTPError as exc:
        out.update(status="http_error", http_status=exc.code)
    except (ValueError, OSError) as exc:
        out.update(status="error", error=type(exc).__name__)
    return out

def pelli():
    groups = inventory(json.loads(get(API, 2_000_000, "application/vnd.github+json")))
    records = []
    keys = sorted(groups)
    with ThreadPoolExecutor(max_workers=4) as pool:
        for i in range(0, len(keys), 4):
            block = list(pool.map(one, (groups[k] for k in keys[i:i+4])))
            records.extend(block)
            if any(r.get("http_status") in BLOCKED for r in block):
                break
    font_counts, condition_counts, task_counts, field_counts = Counter(), Counter(), Counter(), Counter()
    for row in records:
        if row["status"] == "design_only":
            for counts, key in ((font_counts, "font_classes"), (condition_counts, "condition_classes"), (task_counts, "task_classes"), (field_counts, "fields")):
                counts.update(row["design"][key])
    return {"source": SOURCE, "tree": TREE, "paired_paths": 229, "unique_log_blobs": len(groups),
            "records": records, "complete": len(records) == len(groups) and all(r["status"] == "design_only" for r in records),
            "font_log_counts": dict(font_counts), "condition_log_counts": dict(condition_counts),
            "task_log_counts": dict(task_counts), "field_log_counts": dict(field_counts),
            "mat_payloads_downloaded": False}

def metadata(url, maximum=262144):
    return json.loads(get(url, maximum, "application/hal+json, application/json"))

def page_rows(obj, key):
    rows = obj.get("_embedded", {}).get(key, [])
    page = obj.get("page", {})
    if obj.get("_links", {}).get("next") or page.get("totalPages", 1) > 1 or page.get("totalElements", len(rows)) != len(rows):
        raise ValueError("incomplete metadata page")
    return rows

def umn():
    url = UMN + "/pid/find?id=" + quote(HANDLE, safe="")
    try:
        item = metadata(url)
    except HTTPError as exc:
        if exc.code != 302:
            raise
        loc = exc.headers.get("Location", "")
        if not re.fullmatch(re.escape(UMN) + r"/core/items/[a-f0-9-]{36}", loc):
            raise ValueError("unverified PID redirect")
        item = metadata(loc)
    uid = item.get("uuid") or item.get("id")
    if item.get("handle") != HANDLE or item.get("withdrawn") is not False or item.get("discoverable") is not True or not re.fullmatch(r"[a-f0-9-]{36}", uid or ""):
        raise ValueError("unverified public item")
    bundles = page_rows(metadata(f"{UMN}/core/items/{uid}/bundles"), "bundles")
    if len(bundles) > 8:
        raise ValueError("bundle bound")
    result = []
    for b in bundles:
        name = b.get("name")
        if name not in {"ORIGINAL", "SUPPLEMENTAL"}:
            continue
        bid = b.get("uuid") or b.get("id")
        if not re.fullmatch(r"[a-f0-9-]{36}", bid or ""):
            raise ValueError("bundle identity")
        bits = page_rows(metadata(f"{UMN}/core/bundles/{bid}/bitstreams"), "bitstreams")
        if len(bits) > 100:
            raise ValueError("bitstream bound")
        result.append({"bundle": name, "files": [{"id": x.get("uuid") or x.get("id"), "extension": Path(x.get("name", "")).suffix.lower(), "bytes": x.get("sizeBytes"), "name_sha256": hashlib.sha256(x.get("name", "").encode()).hexdigest()} for x in bits]})
    return {"handle": HANDLE, "item_uuid": uid, "bundles": result, "bitstream_payloads_downloaded": False}

def pmc():
    raw = get(PMC, 65536, "application/xml, text/plain")
    # LIST is documented to return file-name metadata only. Do not serialize body.
    text = raw.decode("utf-8", errors="replace")
    names = sorted(set(re.findall(r"\b[A-Za-z0-9_.-]{1,160}\.(?:pdf|html|csv|xlsx?|txt|zip|mat|json|xml|tsv)\b", text, re.I)))
    return {"listed_filename_tokens": names, "body_sha256": hashlib.sha256(raw).hexdigest(), "bytes": len(raw), "supplement_payloads_downloaded": False, "inventory_completeness_certified": False}

def bounded(f):
    try:
        return {"status": "ok", "result": f()}
    except HTTPError as exc:
        return {"status": "http_error", "http_status": exc.code}
    except (ValueError, OSError, KeyError, TypeError) as exc:
        return {"status": "error", "error": type(exc).__name__}

def main():
    out = {"status": "PUBLIC_AUTHOR_ARCHIVE_DESIGN_ONLY",
           "pelli": bounded(pelli), "umn": bounded(umn), "pmc": bounded(pmc),
           "human_outcome_values_interpreted": False, "participant_identifiers_exported": False,
           "protected_outcomes_read": False, "independent_qualified": False}
    Path(sys.argv[1]).write_text(json.dumps(out, indent=2, allow_nan=False) + "\n")

if __name__ == "__main__":
    main()
