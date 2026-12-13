"""Direct identification studies: exact public registration lookup, no outcome files."""
import hashlib
import json
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

from public_recognition_discovery import (
    ENDPOINTS, LEDGERS, ROOT, DOI, NoRedirect, fetch, osf_record, safe_url, normalize,
)
from non_latin_provenance import search_exact

STUDIES = (
    ("hussaindeen", "Discrimination of paediatric acuity test optotypes by 6-year-old children",
     ("10.1111/opo.13167",), "paediatric acuity test optotypes"),
    ("coates", "Quantifying crowded and uncrowded letter recognition",
     (), "Quantifying crowded and uncrowded letter recognition"),
)
CROSSREF = "https://api.crossref.org/works/"


def crossref_fetch(doi):
    if doi not in {d for _, _, ds, _ in STUDIES for d in ds}:
        raise ValueError("unregistered DOI")
    url = CROSSREF + urllib.parse.quote(doi, safe="/.")
    req = urllib.request.Request(url, headers={"Accept": "application/json",
                                               "User-Agent": "orthography-public-registration-audit/1"})
    with urllib.request.build_opener(NoRedirect).open(req, timeout=20) as res:
        if res.status != 200 or res.geturl() != url:
            raise ValueError("unexpected registration endpoint")
        raw = res.read(2_000_001)
    if len(raw) > 2_000_000:
        raise ValueError("registration size bound")
    return json.loads(raw)


def relations(doi, getter=crossref_fetch):
    msg = getter(doi)["message"]
    if msg.get("DOI", "").casefold() != doi:
        raise ValueError("article DOI mismatch")
    rows = []
    for kind, items in msg.get("relation", {}).items():
        if kind not in {"is-supplemented-by", "has-part", "has-related-material",
                        "is-documented-by", "is-referenced-by"}:
            continue
        if not isinstance(items, list) or len(items) > 100:
            raise ValueError("relation bound")
        for item in items:
            ident = item.get("id", "")
            id_type = item.get("id-type", "")
            if id_type == "doi" and DOI.fullmatch(ident):
                rows.append({"relation": kind, "doi": ident.casefold()})
            elif id_type in {"uri", "url"} and (url := safe_url(ident)):
                rows.append({"relation": kind, "url": url})
    return {"article_doi": doi, "relations": rows}


def osf_title(title, fetcher=fetch):
    # Exact study-title fragment, not a broad repeated topic search.
    url = ENDPOINTS["osf"] + "?" + urllib.parse.urlencode({
        "filter[title][icontains]": title, "filter[public]": "true",
        "page[size]": 50, "page": 1,
        "fields[nodes]": "title,public,category,date_modified",
    })
    j = fetcher(url)
    data = j["data"]
    if not isinstance(data, list) or len(data) > 50:
        raise ValueError("OSF record bound")
    return {"query": title, "records": [r for row in data if (r := osf_record(row)) is not None],
            "bounded": bool(j.get("links", {}).get("next"))}


def attempted(fn):
    try:
        return fn()
    except urllib.error.HTTPError as exc:
        return {"http": exc.code}
    except (OSError, ValueError, KeyError, TypeError) as exc:
        return {"exception": type(exc).__name__}


def inspect(fetcher=fetch, crossref=crossref_fetch):
    ledgers = {p: (ROOT / p).read_bytes() for p in LEDGERS}
    text = normalize("\n".join(b.decode("utf-8") for b in ledgers.values()))
    out = {"status": "DIRECT_IDENTIFICATION_REGISTRATION_ONLY",
           "ledger_sha256": {p: hashlib.sha256(b).hexdigest() for p, b in ledgers.items()},
           "studies": [], "human_outcome_values_read": False,
           "protected_outcomes_read": False, "stimuli_downloaded": False,
           "independent_qualified": False}
    limited = set()
    for name, title, dois, fragment in STUDIES:
        row = {"study": name, "title": title, "dois": list(dois),
               "ledger_mentions": [x for x in (name, *dois) if normalize(x) in text]}
        if "datacite" not in limited:
            row["datacite"] = search_exact(title, dois, fetcher)
            if any(q.get("http") == 429 for q in row["datacite"]):
                limited.add("datacite")
        else:
            row["datacite"] = {"status": "not_attempted_after_rate_limit"}
        if "osf" not in limited:
            row["osf"] = attempted(lambda: osf_title(fragment, fetcher))
            if row["osf"].get("http") == 429:
                limited.add("osf")
        else:
            row["osf"] = {"status": "not_attempted_after_rate_limit"}
        row["crossref"] = [attempted(lambda doi=doi: relations(doi, crossref)) for doi in dois]
        out["studies"].append(row)
    return out


if __name__ == "__main__":
    Path(sys.argv[1]).write_text(json.dumps(inspect(), ensure_ascii=False,
                                           indent=2, allow_nan=False) + "\n")
