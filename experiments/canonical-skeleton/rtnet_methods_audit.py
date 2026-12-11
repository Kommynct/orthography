"""Public published RTNet methods only: exact inclusion-rule source inspection."""
from html.parser import HTMLParser
import hashlib
import json
from pathlib import Path
import re
import urllib.request
import urllib.parse

URL="https://pmc.ncbi.nlm.nih.gov/articles/PMC12261928/"

class Paper(HTMLParser):
    def __init__(self):
        super().__init__()
        self.paragraphs=[]
        self.part=None
        self.links=[]
        self.link=None
    def handle_starttag(self,tag,attrs):
        d=dict(attrs)
        if tag=="p" and self.part is None: self.part=[]
        if tag=="a":
            self.link=[d.get("href",""),[]]
    def handle_data(self,data):
        if self.part is not None: self.part.append(data)
        if self.link is not None: self.link[1].append(data)
    def handle_endtag(self,tag):
        if tag=="p" and self.part is not None:
            self.paragraphs.append(" ".join("".join(self.part).split()))
            self.part=None
        if tag=="a" and self.link is not None:
            href,label=self.link
            self.links.append((href," ".join("".join(label).split())))
            self.link=None

def get():
    req=urllib.request.Request(URL,headers={"User-Agent":"orthography-public-source/1.0"})
    with urllib.request.urlopen(req,timeout=30) as f:
        raw=f.read(1500001)
        final=f.geturl()
    if len(raw)>1500000 or urllib.parse.urlparse(final).netloc!="pmc.ncbi.nlm.nih.gov":
        raise ValueError("unexpected public PMC payload")
    return raw,final

def select(paper):
    paragraphs=paper.paragraphs
    # Extract the specific exclusion paragraph only; the exact operational
    # rule is essential before any human outcome can be opened.
    inclusion=[x for x in paragraphs if re.search(r"excluded subjects who did not follow|exclusion of subjects with floor or ceiling",x,re.I)]
    if len(inclusion)!=1:
        raise ValueError("published exclusion paragraph missing or ambiguous")
    # Store only sentences needed to establish the preregistered rules and
    # resulting analyzed sample, not unrelated analyses or article text.
    sent=re.split(r"(?<=[.!?])\s+(?=[A-Z])",inclusion[0])
    selected=[x for x in sent if re.search(r"exclu|remov|ceiling|floor|speed/accuracy|resulted|remaining|subjects \(out of|preregister",x,re.I)]
    if not selected or sum(len(x) for x in selected)>1800:
        raise ValueError("exclusion text outside inspection bound")
    print("PUBLISHED_EXCLUSION_METHOD",json.dumps(selected,ensure_ascii=True),flush=True)
    prereg=[{"href":urllib.parse.urljoin(URL,h),"anchor":t} for h,t in paper.links
            if ("osf.io" in h or "aspredicted.org" in h) and h.startswith(("https://","http://"))]
    relevant=[]
    for x in paragraphs:
        if re.search(r"84\s*×\s*84|6\.06|uniform noise|960 trials|presented twice",x,re.I):
            # Nonverbatim numeric/method markers, enough to audit geometry.
            nums=re.findall(r"\b\d+(?:\.\d+)?\s*(?:×\s*\d+|pixels?|degrees?|°|cm|ms|Hz|trials|s\b)",x)
            relevant.append({"numbers_and_units":nums[:30],
                "uniform_noise":bool(re.search("uniform noise",x,re.I)),
                "normalized":bool(re.search("normalized",x,re.I)),
                "repeat_twice":bool(re.search("presented twice",x,re.I)),
                "central_padding":bool(re.search("pad|center|centre",x,re.I))})
    return {"method_paragraph_sha256":hashlib.sha256(inclusion[0].encode()).hexdigest(),
            "operational_rule_inspection":selected,"public_preregistration_links":prereg,
            "display_method_markers":relevant}

def main(out):
    raw,final=get()
    parser=Paper()
    parser.feed(raw.decode("utf-8",errors="replace"))
    report={"status":"RTNET_PUBLISHED_METHODS_ONLY","url":URL,"final_url":final,
            "sha256":hashlib.sha256(raw).hexdigest(),"bytes":len(raw),
            "participant_outcomes_accessed":False,"protected_outcomes_read":False,
            "alphabet_synthesis_paused":True,**select(parser)}
    Path(out).write_text(json.dumps(report,indent=2)+"\n")
    print("RESULT_SHA256",hashlib.sha256(Path(out).read_bytes()).hexdigest())

if __name__=="__main__":
    import sys
    main(sys.argv[1])
