"""Inventory published cross-disciplinary archives, without downloading payloads."""
import json
import sys
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from learned_identity_source import metadata_url
from recognition_sources import audit_osf, get

SOURCES = {
    "das_kannada": ("v79km", "10.7554/eLife.108983", "https://osf.io/v79km/"),
    "antoun_shape": ("guzsf", "10.1037/xge0001979",
                     "https://osf.io/guzsf/?view_only=e39939ca98634910b459ba7e6858abd2"),
    "liu_orientation": ("vy7jn", "10.1016/j.visres.2023.108318",
                        "https://osf.io/vy7jn/?view_only=f5f55eb1c59e419380f21a463467e92a"),
    "long_drawings": ("qymjr", "10.1038/s41467-023-44529-9", "https://osf.io/qymjr/"),
    "foldnes_graphogame": ("he2tc", "10.3389/feduc.2024.1487694",
                          "https://osf.io/he2tc/?view_only=dafcfe43a19d4d00bcafd0dcca3a2549"),
}
FIGSHARE_SEARCH = "https://api.figshare.com/v2/articles/search"
QUERIES = ('"Aging and Pattern Complexity Effects on the Visual Span"',
           '"Chinese character recognition" AND :author: "Fang Xie"')

def figshare_search(query):
    if query not in QUERIES:
        raise ValueError("unregistered query")
    payload = json.dumps({"search_for": query, "page": 1, "page_size": 20}).encode()
    req = urllib.request.Request(FIGSHARE_SEARCH, data=payload, method="POST",
                                 headers={"Content-Type": "application/json",
                                          "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=20) as response:
        if response.geturl() != FIGSHARE_SEARCH:
            raise ValueError("unexpected endpoint")
        data = response.read(2_000_001)
        if len(data) > 2_000_000:
            raise ValueError("metadata size bound")
    records = json.loads(data)
    if not isinstance(records, list) or len(records) > 20:
        raise ValueError("unexpected search response")
    return [{k: row.get(k) for k in ("id", "title", "doi", "published_date", "defined_type_name")}
            for row in records]

def inspect(fetch=get, search=figshare_search):
    def one(entry):
        name, (root, doi, share) = entry
        try:
            result = audit_osf(root, fetch=lambda url: fetch(metadata_url(url, share)))
            return name, {"doi": doi, "inventory": result}
        except Exception as exc:
            return name, {"doi": doi, "exception": type(exc).__name__}
    with ThreadPoolExecutor(max_workers=3) as pool:
        sources = dict(pool.map(one, SOURCES.items()))
    searches = []
    for query in QUERIES:
        try:
            searches.append({"query": query, "public_records": search(query)})
        except Exception as exc:
            searches.append({"query": query, "exception": type(exc).__name__})
    complete = all(v.get("inventory", {}).get("complete", False) for v in sources.values())
    complete = complete and all("public_records" in s for s in searches)
    return {"status": "CROSS_DISCIPLINARY_METADATA_ONLY" if complete else "CROSS_DISCIPLINARY_METADATA_PARTIAL",
            "sources": sources, "figshare_search": searches,
            "human_outcome_values_read": False, "protected_outcomes_read": False,
            "stimuli_downloaded": False, "independent_qualified": False}

if __name__ == "__main__":
    Path(sys.argv[1]).write_text(json.dumps(inspect(), indent=2, allow_nan=False) + "\n")
