"""Public RTNet design/preregistration source inspection. No trial records."""
import hashlib
import json
from pathlib import Path
import re
import urllib.request
import urllib.parse
from rtnet_methods_audit import Paper,get,URL

def request(url,limit=2500000):
    req=urllib.request.Request(url,headers={"User-Agent":"orthography-public-source/1.0"})
    with urllib.request.urlopen(req,timeout=20) as f:
        raw=f.read(limit+1)
        final=f.geturl()
    if len(raw)>limit: raise ValueError("source size bound exceeded")
    return raw,final

def strings(obj):
    if isinstance(obj,str): yield obj
    elif isinstance(obj,list):
        for x in obj: yield from strings(x)
    elif isinstance(obj,dict):
        for x in obj.values(): yield from strings(x)

def prereg():
    url="https://api.osf.io/v2/registrations/kmraq/"
    try:
        raw,final=request(url)
        node=json.loads(raw)["data"]
        if node["id"]!="kmraq" or node["attributes"].get("public") is not True:
            return {"url":url,"status":"not verified public"}
        attrs=node["attributes"]
        relevant=[]
        for key in ("registration_responses","registered_meta","description"):
            for text in strings(attrs.get(key)):
                if re.search(r"exclu|floor|ceiling|3\.7|accuracy.{0,30}(?:below|above|chance)",text,re.I):
                    text=" ".join(text.split())
                    if len(text)<=2000 and text not in relevant: relevant.append(text)
        return {"url":url,"final_url":final,"sha256":hashlib.sha256(raw).hexdigest(),
                "title":attrs.get("title"),"registered":attrs.get("date_registered"),
                "relevant_public_prereg_text":relevant[:12],
                "attributes_available":sorted(attrs)}
    except (OSError,ValueError,KeyError) as e:
        return {"url":url,"status":"unavailable","error":str(e)[:150]}

def main(out):
    raw,final=get()
    parser=Paper();parser.feed(raw.decode("utf-8",errors="replace"))
    # Source-only targeted method sentences; retain only design facts.
    keywords=re.compile(r"screen|monitor|viewing distance|refresh rate|6\.06|84\s*×\s*84|uniform noise|normalized|digits? between 1 and 8|presented twice|speed focus|accuracy focus",re.I)
    items=[]
    for para in parser.paragraphs:
        if re.search(r"84\s*×\s*84|6\.06|presented twice|digit between 1 and 8|viewing distance|monitor",para,re.I):
            for s in re.split(r"(?<=[.!?])\s+(?=[A-Z])",para):
                if keywords.search(s) and len(s)<550 and s not in items:
                    items.append(s)
    d={"status":"RTNET_DESIGN_SOURCE_ONLY","participant_outcomes_accessed":False,
       "protected_outcomes_read":False,"url":URL,"sha256":hashlib.sha256(raw).hexdigest(),
       "display_and_noise_method_inspection":items[:14],"preregistration":prereg()}
    Path(out).write_text(json.dumps(d,indent=2)+"\n")
    print("RESULT_SHA256",hashlib.sha256(Path(out).read_bytes()).hexdigest())

if __name__=="__main__":
    import sys
    main(sys.argv[1])
