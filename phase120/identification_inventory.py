"""Bounded read-only OSF source inventory. No participant responses retained."""
import hashlib
import json
from pathlib import Path
from urllib.parse import urlparse
from urllib.request import Request, urlopen

PROJECTS = {
    "rtx5j": "10.1177/0956797620968790",
    "muhve": "10.5334/joc.144",
    "kxqyg": "10.1038/s41598-026-38243-x",
    "643b2": "S0010945223002848",
    "bx8h3": "10.1038/s41598-024-66832-1",
    "ewp68": "10.1016/j.jml.2025.104620",
}
ROOT = "https://api.osf.io/v2/"
UA = {"User-Agent": "orthography-research/1.0"}
MAX_PAGES = 30
MAX_BYTES = 2 * 1024 * 1024


def get(url):
    p = urlparse(url)
    if p.scheme != "https" or p.netloc != "api.osf.io" or not p.path.startswith("/v2/"):
        raise ValueError("unexpected OSF URL")
    with urlopen(Request(url, headers=UA), timeout=12) as response:
        final = urlparse(response.geturl())
        if final.scheme != "https" or final.netloc != "api.osf.io":
            raise ValueError("unexpected redirect")
        raw = response.read(MAX_BYTES + 1)
    if len(raw) > MAX_BYTES:
        raise ValueError("metadata page too large")
    return json.loads(raw), hashlib.sha256(raw).hexdigest()


def related(entry, key):
    link = entry.get("relationships", {}).get(key, {}).get("links", {}).get("related")
    return link.get("href") if isinstance(link, dict) else link


def inventory(project, fetch=get):
    root, digest = fetch(ROOT + "nodes/" + project + "/")
    node = root["data"]
    report = {"node": project, "title": node["attributes"]["title"],
              "license": node.get("relationships", {}).get("license", {}).get("data"),
              "node_license": node["attributes"].get("node_license"),
              "article": PROJECTS[project], "metadata_sha256": [digest],
              "nodes": [], "files": [], "unfinished": [], "errors": []}
    queue = [(ROOT + "nodes/" + project + "/files/osfstorage/", "osfstorage/", "files"),
             (related(node, "children"), "", "children")]
    seen = set()
    while queue and len(seen) < MAX_PAGES:
        url, prefix, kind = queue.pop(0)
        if not url or url in seen:
            continue
        seen.add(url)
        try:
            page, digest = fetch(url)
            report["metadata_sha256"].append(digest)
            for entry in page["data"]:
                a = entry["attributes"]
                if kind == "children":
                    path = prefix + a["title"] + "/"
                    report["nodes"].append({"id": entry["id"], "title": a["title"],
                                            "license": entry.get("relationships", {}).get("license", {}).get("data")})
                    queue.extend([(ROOT + "nodes/" + entry["id"] + "/files/osfstorage/", path + "osfstorage/", "files"),
                                  (related(entry, "children"), path, "children")])
                elif kind == "providers":
                    queue.append((related(entry, "files"), prefix + a["name"] + "/", "files"))
                else:
                    path = prefix + a["name"]
                    if a["kind"] == "folder":
                        url = related(entry, "files")
                        if not url:
                            raise ValueError("folder has no child listing")
                        queue.append((url, path + "/", "files"))
                    elif a["kind"] == "file":
                        report["files"].append({"path": path, "id": entry["id"],
                            "size": a.get("size"), "modified": a.get("date_modified"),
                            "hashes": a.get("extra", {}).get("hashes"),
                            "download": entry.get("links", {}).get("download")})
                    else:
                        raise ValueError("unknown file kind")
            next_url = page.get("links", {}).get("next")
            if next_url:
                queue.append((next_url, prefix, kind))
        except (OSError, ValueError, KeyError, TypeError) as exc:
            report["errors"].append({"url": url, "error": type(exc).__name__ + ": " + str(exc)})
    report["unfinished"] = [u for u, _, _ in queue if u and u not in seen]
    report["complete"] = not report["errors"] and not report["unfinished"]
    return report


def main():
    out = Path(".ci-output")
    out.mkdir(exist_ok=True)
    result = {}
    for project in PROJECTS:
        try:
            result[project] = inventory(project)
        except (OSError, ValueError, KeyError, TypeError) as exc:
            result[project] = {"complete": False, "error": type(exc).__name__ + ": " + str(exc)}
        (out / "identification-inventory.json").write_text(json.dumps(result, indent=2, allow_nan=False) + "\n")
        print(project, len(result[project].get("files", [])), result[project]["complete"], flush=True)
    if not any(r.get("files") for r in result.values()):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
