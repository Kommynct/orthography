"""Read-only public OSF metadata inventory, without fetching response payloads.

Only the explicitly named public OSF node is queried, with bounded time,
response size, depth and count. The result is NOT a human evidence evaluation.
"""
from __future__ import annotations

import json
import urllib.parse
import urllib.request

ALLOWED_HOST = "api.osf.io"
SOURCE_NODE = "85h6e"
MAX_RESPONSE_BYTES = 2_000_000


def _fetch_json(url: str, *, timeout: int = 8) -> dict:
    parsed = urllib.parse.urlparse(url)
    if parsed.scheme != "https" or parsed.netloc != ALLOWED_HOST:
        raise ValueError("unapproved source metadata host")
    if not parsed.path.startswith(f"/v2/nodes/{SOURCE_NODE}/files/"):
        raise ValueError("unapproved source metadata API path")
    request = urllib.request.Request(url, headers={
        "User-Agent": "Orthography-Safe-Metadata-Audit/1.0",
        "Accept": "application/vnd.api+json"})
    with urllib.request.urlopen(request, timeout=timeout) as reply:
        # Refuse a redirect to a download provider or arbitrary host.
        redirect = urllib.parse.urlparse(reply.url)
        if redirect.netloc != ALLOWED_HOST or redirect.scheme != "https":
            raise ValueError("metadata request redirected outside allowlist")
        payload = reply.read(MAX_RESPONSE_BYTES+1)
        if len(payload) > MAX_RESPONSE_BYTES:
            raise ValueError("metadata response exceeded byte cap")
    data = json.loads(payload)
    if not isinstance(data, dict) or not isinstance(data.get("data"), list):
        raise ValueError("unexpected OSF metadata response schema")
    return data


def inventory(*, max_requests: int = 8, max_entries: int = 160,
              getter=None) -> dict:
    """Inventory ONLY names, sizes and kinds. Never read file download URLs."""
    if not 1 <= max_requests <= 12 or not 1 <= max_entries <= 250:
        raise ValueError("invalid bounded metadata limits")
    fetch = getter or _fetch_json
    initial = f"https://{ALLOWED_HOST}/v2/nodes/{SOURCE_NODE}/files/"
    # Probe both standard node listing and provider folder metadata endpoint.
    provider = initial + "osfstorage/"
    pending = [initial, provider]
    queued = {initial, provider}
    seen = set()
    entries = []
    failures = []
    requests = 0
    truncated = False
    while pending and requests < max_requests and len(entries) < max_entries:
        url = pending.pop(0)
        if url in seen:
            continue
        seen.add(url)
        requests += 1
        try:
            payload = fetch(url)
        except (ValueError, OSError, TimeoutError, json.JSONDecodeError) as exc:
            failures.append({"path": urllib.parse.urlparse(url).path,
                             "error_type": type(exc).__name__,
                             "detail": str(exc)[:180]})
            continue
        for obj in payload["data"]:
            if len(entries) >= max_entries:
                truncated = True
                break
            if not isinstance(obj, dict):
                continue
            attrs = obj.get("attributes") or {}
            name, kind = attrs.get("name"), attrs.get("kind")
            if not isinstance(name, str) or kind not in ("file", "folder"):
                continue
            size = attrs.get("size")
            entries.append({"name": name[:240], "kind": kind,
                            "size": size if type(size) is int else None,
                            "parent_api_path": urllib.parse.urlparse(url).path})
            if kind == "folder":
                link = (obj.get("relationships") or {}).get("files",{})
                link = (link.get("links") or {}).get("related")
                if isinstance(link, dict):
                    link = link.get("href")
                if isinstance(link, str):
                    target = urllib.parse.urlparse(link)
                    if (target.scheme == "https" and target.netloc == ALLOWED_HOST
                            and target.path.startswith(
                                f"/v2/nodes/{SOURCE_NODE}/files/")
                            and link not in queued):
                        pending.append(link)
                        queued.add(link)
        pagination = (payload.get("links") or {}).get("next")
        if isinstance(pagination, str):
            target = urllib.parse.urlparse(pagination)
            if (target.scheme == "https" and target.netloc == ALLOWED_HOST
                    and target.path.startswith(f"/v2/nodes/{SOURCE_NODE}/files/")
                    and pagination not in queued):
                pending.append(pagination)
                queued.add(pagination)
    return {
        "source": f"https://osf.io/{SOURCE_NODE}/files/osfstorage",
        "status": ("metadata_listed" if entries else "metadata_unavailable"),
        "source_data_downloaded": False,
        "human_outcomes_examined": False,
        "not_research_qualification": True,
        "requests": requests, "entries": entries,
        "failures": failures,
        "truncated": truncated or bool(pending)}


if __name__ == "__main__":
    print(json.dumps(inventory(), sort_keys=True))
