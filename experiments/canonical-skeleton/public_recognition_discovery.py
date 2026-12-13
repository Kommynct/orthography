"""Bounded public archive discovery; never request participant or stimulus files."""
import hashlib
import json
import re
import sys
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2]
LEDGERS=("history/DATA.md","history/DATA-ARCHIVE-20261213-PRESCORE.md")
ENDPOINTS={"datacite":"https://api.datacite.org/dois","osf":"https://api.osf.io/v2/nodes/"}
PAGE_SIZE=50
MAX_PAGES=2
TITLE_PHRASES=(
    "visual span","letter identification","character identification","letter confusion",
    "character confusion","symbol identification","shape identification",
    "letter recognition","letter naming","artificial orthography","artificial alphabet",
    "symbol learning","novel symbols","unfamiliar symbols","grapheme learning",
    "visual attention span","absolute identification","multi-alternative identification",
    "letter-like shapes","汉字识别","视觉广度","视知觉","한글 글자 인식","시각 폭",
    "文字知覚","仮名文字","identification de lettres","reconocimiento de letras",
    "Buchstabenerkennung","распознавание букв")
DESCRIPTION_QUERIES=(
    '("trigram" AND ("identification" OR "report") AND ("character" OR "letter"))',
    '("confusion matrix" AND ("human observers" OR "participants") AND ("letter" OR "character" OR "symbol" OR "shape"))',
    '("perceptual learning" AND ("identification" OR "multi-alternative") AND ("shape" OR "texture" OR "symbol"))',
    '("visual crowding" AND ("symbol" OR "letter" OR "character") AND ("response" OR "identification"))',
    '("dyslexia" AND ("letter identification" OR "character report" OR "visual attention span"))',
    '(("artificial script" OR "unfamiliar alphabet" OR "novel orthography") AND ("recognition" OR "identification"))',
    '("second language" AND ("character recognition" OR "letter identification") AND ("confusion" OR "choice"))')
OSF_TITLES=TITLE_PHRASES[:19]
DATA_TYPES='types.resourceTypeGeneral:(Dataset OR Collection OR Other OR Software OR StudyRegistration OR InteractiveResource OR Text)'
DOI=re.compile(r"^10\.\d{4,9}/[^\s<>]+$",re.I)
OSF_ID=re.compile(r"^[a-z0-9]{5,24}$")
XIE_SHARES=("https://leicester.figshare.com/s/8d820fa0eaccf82b29f0",
            "https://leicester.figshare.com/s/61d7083416c7ef42a849")

def requests():
    for p in TITLE_PHRASES:
        yield "datacite","title:"+p,f'titles.title:"{p}" AND {DATA_TYPES}'
    for i,q in enumerate(DESCRIPTION_QUERIES):
        yield "datacite",f"description:{i+1}",f'descriptions.description:{q} AND {DATA_TYPES}'
    for p in OSF_TITLES:
        yield "osf","title:"+p,p

def request_url(provider,query,page):
    if provider not in ENDPOINTS or not 1<=page<=MAX_PAGES:
        raise ValueError("request scope")
    if (provider,query) not in {(p,q) for p,_,q in requests()}:
        raise ValueError("unregistered search")
    if provider=="datacite":
        params={"query":query,"page[size]":PAGE_SIZE,"page[number]":page,
                "sort":"relevance","fields[dois]":"titles,types,url,publicationYear,relatedIdentifiers"}
    else:
        params={"filter[title][icontains]":query,"filter[public]":"true","page[size]":PAGE_SIZE,
                "page":page,"fields[nodes]":"title,public,category,date_modified"}
    return ENDPOINTS[provider]+"?"+urllib.parse.urlencode(params)

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,req,fp,code,msg,headers,newurl):
        return None

def fetch(url):
    p=urllib.parse.urlsplit(url)
    if f"{p.scheme}://{p.netloc}{p.path}" not in ENDPOINTS.values() or p.fragment:
        raise ValueError("metadata endpoint only")
    req=urllib.request.Request(url,headers={"Accept":"application/json",
                               "User-Agent":"orthography-public-metadata-discovery/1"})
    with urllib.request.build_opener(NoRedirect).open(req,timeout=15) as res:
        if res.geturl()!=url or res.status!=200:
            raise ValueError("unexpected metadata response")
        raw=res.read(5_000_001)
    if len(raw)>5_000_000:
        raise ValueError("metadata size bound")
    return json.loads(raw)

def normalize(s):
    return " ".join(unicodedata.normalize("NFKC",s).casefold().split())

def safe_url(s):
    if not isinstance(s,str) or len(s)>1000:
        return None
    p=urllib.parse.urlsplit(s)
    if p.scheme not in {"https","http"} or not p.netloc or p.username or p.password:
        return None
    # Landing URLs only. Never retain access tokens or arbitrary query strings.
    return urllib.parse.urlunsplit((p.scheme,p.netloc,p.path,"",""))

def valid_title(s):
    return isinstance(s,str) and 0<len(s)<=1000

def datacite_record(row):
    ident=row.get("id","")
    a=row.get("attributes",{})
    if not isinstance(ident,str) or not DOI.fullmatch(ident):
        return None
    titles=[v["title"] for v in a.get("titles",[]) if isinstance(v,dict) and valid_title(v.get("title"))]
    if not titles:
        return None
    related=[]
    for r in a.get("relatedIdentifiers",[]):
        x=r.get("relatedIdentifier","")
        if r.get("relatedIdentifierType")=="DOI" and isinstance(x,str) and DOI.fullmatch(x):
            related.append({"doi":x.lower(),"relation":str(r.get("relationType",""))[:80]})
    return {"id":"doi:"+ident.lower(),"title":titles[0],"other_titles":titles[1:5],
            "doi":ident.lower(),"url":safe_url(a.get("url")),
            "type":str(a.get("types",{}).get("resourceTypeGeneral",""))[:80],
            "year":a.get("publicationYear"),"related_dois":related[:50]}

def osf_record(row):
    ident=row.get("id","")
    a=row.get("attributes",{})
    title=a.get("title")
    if not isinstance(ident,str) or not OSF_ID.fullmatch(ident) or a.get("public") is not True or not valid_title(title):
        return None
    return {"id":"osf:"+ident,"title":title,"url":f"https://osf.io/{ident}/",
            "type":str(a.get("category",""))[:80],"modified":str(a.get("date_modified",""))[:80]}

def annotate(record,ledger_text):
    markers=[]
    for x in [record.get("doi"),*(r["doi"] for r in record.get("related_dois",[]))]:
        if x and x.casefold() in ledger_text:
            markers.append("doi:"+x)
    url=record.get("url") or ""
    for candidate in (url, "https://doi.org/"+record["doi"] if record.get("doi") else ""):
        if candidate and candidate.casefold() in ledger_text:
            markers.append("url:"+candidate)
    if record["id"].startswith("osf:"):
        ident=record["id"].split(":",1)[1]
        if re.search(r"(?<![a-z0-9])"+re.escape(ident)+r"(?![a-z0-9])",ledger_text):
            markers.append("osf:"+ident)
    title=normalize(record["title"])
    if len(title)>=24 and title in ledger_text:
        markers.append("exact_title")
    record["ledger_matches"]=sorted(set(markers))
    # A lexical hint only, never discard or declare an unmarked record independent.
    record["machine_recognition_hint"]=bool(re.search(r"(?i)\b(?:ocr|deep learning|convolutional|neural network|machine learning|handwriting dataset|object detection|computer vision)\b",record["title"]))
    return record

def query_one(provider,label,query,fetcher):
    rows={}
    stats={"provider":provider,"label":label,"query":query,"pages":0,"total_reported":None,
           "status":"complete","ids":[],"discarded_metadata_records":0}
    for page in range(1,MAX_PAGES+1):
        try:
            j=fetcher(request_url(provider,query,page))
            data=j.get("data")
            if not isinstance(data,list) or len(data)>PAGE_SIZE:
                raise ValueError("unexpected record collection")
            stats["pages"]+=1
            total=j.get("meta",{}).get("total")
            if type(total) is int and total>=0:
                stats["total_reported"]=total
            parser=datacite_record if provider=="datacite" else osf_record
            for item in data:
                parsed=parser(item)
                if parsed is None:
                    stats["discarded_metadata_records"]+=1
                else:
                    rows[parsed["id"]]=parsed
            more=bool(j.get("links",{}).get("next"))
            if type(total) is int:
                more=more or page*PAGE_SIZE<total
            if not data or not more:
                break
            if page==MAX_PAGES:
                stats["status"]="bounded"
        except urllib.error.HTTPError as e:
            stats["status"]="error"
            stats["http"]=e.code
            break
        except Exception as e:
            stats["status"]="error"
            stats["exception"]=type(e).__name__
            break
    stats["ids"]=list(rows)
    return stats,rows

def head_probe(url):
    if url not in XIE_SHARES:
        raise ValueError("unregistered published share")
    req=urllib.request.Request(url,method="HEAD",headers={"User-Agent":"orthography-public-metadata-discovery/1"})
    try:
        with urllib.request.build_opener(NoRedirect).open(req,timeout=15) as res:
            return {"http":res.status,"content_type":res.headers.get("Content-Type","")[:150],
                    "followed":False,"body_read":False}
    except urllib.error.HTTPError as e:
        loc=urllib.parse.urlsplit(urllib.parse.urljoin(url,e.headers.get("Location",""))) if e.headers.get("Location") else None
        return {"http":e.code,"content_type":e.headers.get("Content-Type","")[:150],
                "redirect_host":loc.hostname if loc else None,
                "redirect_kind":("article" if loc.path.startswith("/articles/") else
                                 "share" if loc.path.startswith("/s/") else
                                 "file" if "/files/" in loc.path or "/download" in loc.path else "other") if loc else None,
                "followed":False,"body_read":False}
    except Exception as e:
        return {"exception":type(e).__name__,"followed":False,"body_read":False}

def inspect(fetcher=fetch,head=head_probe):
    ledger_raw=[(ROOT/p).read_bytes() for p in LEDGERS]
    ledger_text=normalize("\n".join(b.decode("utf-8") for b in ledger_raw))
    result={"status":"PUBLIC_DISCOVERY_METADATA_ONLY","ledger_sha256":{p:hashlib.sha256(b).hexdigest() for p,b in zip(LEDGERS,ledger_raw)},
            "query_results":[],"records":[],"human_outcome_values_read":False,"protected_outcomes_read":False,
            "stimuli_downloaded":False,"independent_qualified":False}
    records={}
    limited=set()
    for provider,label,q in requests():
        if provider in limited:
            result["query_results"].append({"provider":provider,"label":label,"query":q,
                                             "status":"not_attempted_after_rate_limit","pages":0,"ids":[]})
            continue
        stats,found=query_one(provider,label,q,fetcher)
        if stats.get("http")==429:
            limited.add(provider)
        result["query_results"].append(stats)
        records.update(found)
    result["records"]=[annotate(records[k],ledger_text) for k in sorted(records)]
    result["xie_published_share_head"]=[{"url":u,**head(u)} for u in XIE_SHARES]
    result["unique_records"]=len(records)
    result["known_ledger_matches"]=sum(bool(r["ledger_matches"]) for r in result["records"])
    if any(q["status"]!="complete" for q in result["query_results"]):
        result["status"]="PUBLIC_DISCOVERY_METADATA_BOUNDED_OR_PARTIAL"
    return result

if __name__=="__main__":
    Path(sys.argv[1]).write_text(json.dumps(inspect(),ensure_ascii=False,indent=2,allow_nan=False)+"\n")
