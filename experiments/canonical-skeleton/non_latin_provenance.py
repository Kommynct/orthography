"""Exact Matsuda publication and public data-registration metadata only."""
import hashlib
import json
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from html.parser import HTMLParser
from pathlib import Path

from public_recognition_discovery import (
    ENDPOINTS, LEDGERS, ROOT, NoRedirect, datacite_record, fetch, safe_url,
)

ARTICLE = "https://www.jstage.jst.go.jp/article/psycholres1954/13/3/13_3_139/_article"
PREDECESSOR = "https://doi.org/10.4992/jjpsy.40.109"
TITLE = "Visual Recognition of Quantized Kata-Kana Letters"
TERMS = re.compile(r"matsuda|kata.?kana|obonai|kaiho|hiragana|\bkana\b|13_3_139|10\.4992/jjpsy\.40\.109", re.I)
META = {"citation_title", "citation_author", "citation_doi", "citation_journal_title",
        "citation_publication_date", "citation_date", "citation_volume",
        "citation_issue", "citation_firstpage", "citation_lastpage"}
MAX_HTML = 2_000_000


def article_url(url):
    p = urllib.parse.urlsplit(url)
    return (p.scheme == "https" and p.netloc in
            {"www.jstage.jst.go.jp", "jstage.jst.go.jp"} and
            p.path.startswith("/article/") and
            "/_article" in p.path and not p.fragment and
            not p.username and not p.password)


class Metadata(HTMLParser):
    def __init__(self, base):
        super().__init__(convert_charrefs=True)
        self.base = base
        self.fields = {}
        self.links = []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "meta":
            k = (a.get("name") or "").lower()
            if k in META and a.get("content"):
                self.fields.setdefault(k, []).append(a["content"][:500])
        if tag not in {"a", "link"}:
            return
        href = a.get("href")
        if not href:
            return
        hint = " ".join(a.get(k) or "" for k in
                        ("rel", "class", "id", "title", "href")).lower()
        if not any(t in hint for t in
                   ("supplement", "license", "dataset", "research-data", "supplementary", "electronic_appendix")):
            return
        url = safe_url(urllib.parse.urljoin(self.base, href))
        if url and len(self.links) < 40:
            self.links.append({"url": url, "kind": "license" if "license" in hint else "possible_supplement_or_data"})
        # Never handle or export body text, tables, images, abstract, or PDF.


def metadata(url):
    if not article_url(url):
        raise ValueError("only public article landing pages")
    req = urllib.request.Request(url, headers={"Accept": "text/html",
                                               "User-Agent": "orthography-source-metadata/1"})
    with urllib.request.build_opener(NoRedirect).open(req, timeout=20) as res:
        if res.geturl() != url or res.status != 200:
            raise ValueError("unexpected endpoint")
        if res.headers.get_content_type() not in {"text/html", "application/xhtml+xml"}:
            raise ValueError("not a landing page")
        b = res.read(MAX_HTML + 1)
    if len(b) > MAX_HTML:
        raise ValueError("metadata size bound")
    p = Metadata(url)
    p.feed(b.decode("utf-8", errors="replace"))
    if not p.fields.get("citation_title"):
        raise ValueError("missing citation metadata")
    return {"url": url, "metadata": p.fields, "possible_links": p.links,
            "landing_sha256": hashlib.sha256(b).hexdigest()}


def predecessor_url():
    req = urllib.request.Request(PREDECESSOR, method="HEAD")
    try:
        with urllib.request.build_opener(NoRedirect).open(req, timeout=15):
            raise ValueError("expected DOI redirect")
    except urllib.error.HTTPError as exc:
        if exc.code not in {301, 302, 303, 307, 308}:
            raise
        url = urllib.parse.urljoin(PREDECESSOR, exc.headers.get("Location", ""))
        if not article_url(url):
            raise ValueError("DOI does not identify a permitted landing page")
        return url


def search_exact(title, dois, fetcher=fetch):
    # Reuse the existing bounded DataCite public metadata endpoint and parser.
    # Exact title and related-identifier values only; no broad search.
    queries = ['titles.title:"' + title + '"']
    for doi in sorted(set(dois)):
        if re.fullmatch(r"10\.\d{4,9}/[a-zA-Z0-9._/()-]+", doi):
            queries.append('relatedIdentifiers.relatedIdentifier:"' + doi + '"')
    results = []
    for query in queries:
        params = {"query": query, "page[size]": 50, "page[number]": 1,
                  "fields[dois]": "titles,types,url,publicationYear,relatedIdentifiers"}
        url = ENDPOINTS["datacite"] + "?" + urllib.parse.urlencode(params)
        try:
            j = fetcher(url)
            rows = j.get("data")
            if not isinstance(rows, list) or len(rows) > 50:
                raise ValueError("metadata collection")
            records = [v for row in rows if (v := datacite_record(row)) is not None]
            results.append({"query": query, "records": records,
                            "bounded": bool(j.get("links", {}).get("next")),
                            "reported_total": j.get("meta", {}).get("total")})
        except urllib.error.HTTPError as exc:
            results.append({"query": query, "http": exc.code})
            if exc.code == 429:
                break
        except Exception as exc:
            results.append({"query": query, "exception": type(exc).__name__})
    return results


def inspect(landing=metadata, redirect=predecessor_url, fetcher=fetch):
    ledger = {}
    for path in LEDGERS:
        b = (ROOT / path).read_bytes()
        # Only line numbers and matched terms, not any existing outcome cells.
        ledger[path] = {"sha256": hashlib.sha256(b).hexdigest(),
                        "matches": [{"line": i, "terms": sorted(set(x.lower() for x in TERMS.findall(line)))}
                                    for i, line in enumerate(b.decode("utf-8").splitlines(), 1)
                                    if TERMS.search(line)],
                        "hebrew_archive_previously_listed": b"643b2" in b}
    publications = {}
    for key in ("matsuda", "predecessor"):
        try:
            publications[key] = landing(ARTICLE if key == "matsuda" else redirect())
        except Exception as exc:
            publications[key] = {"exception": type(exc).__name__,
                                 **({"http": exc.code} if isinstance(exc, urllib.error.HTTPError) else {})}
    dois = ["10.4992/jjpsy.40.109"]
    for p in publications.values():
        dois.extend(p.get("metadata", {}).get("citation_doi", []))
    searches = search_exact(TITLE, dois, fetcher)
    return {"status": "NON_LATIN_PUBLICATION_METADATA_ONLY", "ledgers": ledger,
            "publications": publications, "exact_registration_searches": searches,
            "hebrew_reacquisition": False, "human_outcome_values_read": False,
            "protected_outcomes_read": False, "pdf_downloaded": False,
            "stimuli_downloaded": False, "independent_qualified": False}


if __name__ == "__main__":
    Path(sys.argv[1]).write_text(json.dumps(inspect(), ensure_ascii=False, indent=2,
                                           allow_nan=False) + "\n")
