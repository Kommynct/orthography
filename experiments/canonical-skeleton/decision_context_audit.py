"""Decision and contextual source metadata / design projection only."""
import hashlib, json, re, tempfile, zipfile, urllib.request, urllib.parse
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict
from pathlib import Path, PurePosixPath
import numpy as np
from scipy.io import loadmat
from human_ambiguity_source_audit import INV,YEON_MODELS,YEON_RAW
from rtnet_source_audit import download
from rtnet_density_source_diagnostics import WSE

def fetch(url,limit=4000000):
    u=urllib.parse.urlparse(url)
    if u.scheme!="https" or u.hostname not in {"api.osf.io","www.ebi.ac.uk","api.crossref.org"}:
        raise ValueError("source metadata URL not allowlisted")
    req=urllib.request.Request(url,headers={"User-Agent":"orthography-public-source/1.0","Accept":"application/json,application/xml"})
    with urllib.request.urlopen(req,timeout=30) as f:
        raw=f.read(limit+1)
    if len(raw)>limit: raise ValueError("source bound")
    return raw

def jget(url):
    return json.loads(fetch(url))

def schema(a,depth=0):
    # Never convert any numerical leaf, string leaf or response value.
    if depth>8: return {"depth_limit":True}
    a=np.asarray(a)
    d={"shape":list(a.shape),"dtype":str(a.dtype) if not a.dtype.names else "struct"}
    if a.dtype.names:
        d["fields"]={}
        for name in a.dtype.names:
            d["fields"][name]=schema(a[name],depth+1)
    elif a.dtype.kind=="O":
        # Struct wrappers and cells: record only unique layout patterns.
        shapes=Counter()
        if a.size>100000: raise ValueError("cell bound")
        for v in a.flat:
            t=schema(v,depth+1)
            shapes[json.dumps(t,sort_keys=True)]+=1
        d["cell_layouts"]=[{"schema":json.loads(k),"count":n} for k,n in sorted(shapes.items())]
    return d

def paper(doi):
    q=urllib.parse.urlencode({"query":'DOI:"'+doi+'"',"format":"json"})
    a=jget("https://www.ebi.ac.uk/europepmc/webservices/rest/search?"+q)
    matches=[v for v in a.get("resultList",{}).get("result",[]) if v.get("doi","").lower()==doi]
    if len(matches)!=1 or not re.fullmatch(r"PMC\d+",matches[0].get("pmcid","")):
        return {"status":"full_text_not_unique"}
    pmc=matches[0]["pmcid"]
    url=f"https://www.ebi.ac.uk/europepmc/webservices/rest/{pmc}/fullTextXML"
    raw=fetch(url,10000000); root=ET.fromstring(raw)
    # Source method titles and compact design snippets, no reported results.
    out={"url":url,"sha256":hashlib.sha256(raw).hexdigest(),"method_sections":[]}
    for sec in root.findall(".//sec"):
        title=sec.findtext("title","")
        if re.search(r"methods|participants|stimuli|procedure|experimental design|experiment [1234]|task|apparatus",title,re.I):
            items=[]
            for para in sec.findall("./p"):
                s=" ".join("".join(para.itertext()).split())
                for sentence in re.split(r"(?<=[.!?])\s+(?=[A-Z])",s):
                    if len(sentence)<=360 and re.search(r"\b(stimuli|response|symbols|alternatives|choice|guess|cue|trial|confidence|correct|display|visual angle|duration|font|letter|spacing|mask|participants)\b",sentence,re.I):
                        items.append(sentence)
            if items: out["method_sections"].append({"title":title,"design_sentences":items[:20]})
    return out

def manifest():
    data=json.loads(INV.read_text()); out={}
    for run in data["runs"]:
        for x in run["records"]:
            if x.get("root")=="d2b9v" and x.get("kind")=="file":
                ident=(x.get("download_url") or "").rstrip("/").split("/")[-1]
                if ident in YEON_MODELS|YEON_RAW: out[ident]=x
    if set(out)!=YEON_MODELS|YEON_RAW: raise ValueError("decision manifest incomplete")
    return out

def osf_files(node):
    # Bounded traversal of the four experiment folders. Preserve directory names
    # only for code/experiment folders; raw participant file names stay private.
    root=f"https://api.osf.io/v2/nodes/{node}/files/osfstorage/?page[size]=100"
    stack=[(root,())]; visited=set(); folders=[]; files=[]; cap=80
    while stack and len(visited)<cap:
        url,parents=stack.pop()
        if url in visited: continue
        visited.add(url); page=jget(url)
        for item in page.get("data",[]):
            a=item["attributes"]; name=a["name"]; kind=a["kind"]
            if kind=="folder":
                link=item.get("relationships",{}).get("files",{}).get("links",{}).get("related",{})
                href=link.get("href") if isinstance(link,dict) else link
                if not isinstance(href,str): raise ValueError("folder listing unavailable")
                parents2=parents+(name,)
                folders.append({"folder":"/".join(parents2)})
                stack.append((href,parents2))
            elif kind=="file":
                ext=PurePosixPath(name).suffix.lower()
                h=a.get("extra",{}).get("hashes",{})
                download_url=item.get("links",{}).get("download","")
                # Code and documentation filenames are source artifacts, not raw subjects.
                safe_name=name if ext in (".m",".py",".r",".txt",".md",".pdf",".docx") and not re.search(r"subject|participant|results_s|raw",name,re.I) else None
                ident=urllib.parse.urlparse(download_url).path.rstrip("/").split("/")[-1]
                files.append({"folder":"/".join(parents),"code_name":safe_name,"extension":ext,"bytes":a.get("size"),
                              "sha256":h.get("sha256"),"download_id":ident if re.fullmatch(r"[a-z0-9]{5,24}",ident) else None})
        nxt=page.get("links",{}).get("next")
        if isinstance(nxt,str) and nxt: stack.append((nxt,parents))
    return {"pages":len(visited),"complete":not stack,"folders":folders,"files":files}

def decision(root):
    result={"source_manifest_verified":True,"participant_response_values_interpreted":False,"fit_admitted":False}
    specs=manifest(); models=[]; raw=Counter()
    for i,(ident,x) in enumerate(sorted(specs.items())):
        fp,prov=download(root,f"decision_{i}",ident,x["size"],x["hashes"]["sha256"])
        top="data" if ident in YEON_MODELS else "p"
        mat=loadmat(fp,variable_names=[top],struct_as_record=True,squeeze_me=False)
        if top not in mat: raise ValueError("locked MAT root missing")
        t=schema(mat[top])
        if ident in YEON_MODELS: models.append({"download_id":ident,"source":prov,"schema":t})
        else: raw[json.dumps(t,sort_keys=True)]+=1
    result["modeling_files"]=models
    result["raw_schema_groups"]=[{"schema":json.loads(k),"files":n} for k,n in sorted(raw.items())]
    result["raw_files"]=sum(raw.values())
    try: result["paper"]=paper("10.1038/s41467-020-17661-z")
    except Exception as e: result["paper"]={"status":"FAILED","exception_type":type(e).__name__}
    try:
        inv=osf_files("d2b9v")
        code=[]; counts=Counter()
        for f in inv["files"]:
            counts[(f["folder"],f["extension"])]+=1
            # Download only verified small MATLAB source code and READMEs.
            if f["code_name"] and (f["extension"]==".m" or f["code_name"].lower().startswith("readme")) and f["download_id"] and f["sha256"] and isinstance(f["bytes"],int) and 0<f["bytes"]<=250000:
                fp,pr=download(root,"source_code_"+str(len(code)),f["download_id"],f["bytes"],f["sha256"])
                lines=fp.read_bytes().decode("utf-8",errors="replace").splitlines()
                # No executable code or response data imported. Inspect only author code.
                pat=r"response|guess|correct|trial|stim|cue|option|choice|alternative|confiden|dataForModeling|save\(|load\("
                hits=[{"line":i+1,"code":s[:240]} for i,s in enumerate(lines) if re.search(pat,s,re.I)]
                code.append({"folder":f["folder"],"name":f["code_name"],"provenance":pr,"relevant_lines":hits[:55]})
                if len(code)>=18: break
        result["public_tree"]={"pages":inv["pages"],"complete":inv["complete"],"folders":inv["folders"],
                               "file_counts":[{"folder":k[0],"extension":k[1],"count":n} for k,n in sorted(counts.items())],
                               "file_count":len(inv["files"]),"code":code}
    except Exception as e: result["public_tree"]={"status":"FAILED","exception_type":type(e).__name__}
    return result

MARKER=re.compile(r"^RAW DATA for (Word|NonWord|Single) trials$",re.I)
CONTEXT=re.compile(r"^\s*(?P<spacing>[+-]?\d+(?:\.\d+)?)\s+Word\s+(?P<version>[12])\s+(?P<side>[A-Za-z]+)\s+(?P<stim>[A-Za-z]{4})\s+\S+\s+(?P<index>\d+)(?:\s+\S+)?\s*$")
SINGLE=re.compile(r"^\s*Word\s+(?P<version>[12])\s+(?P<side>[A-Za-z]+)\s+(?P<stim>[A-Za-z])\s+\S+\s+(?P<index>\d+)(?:\s+\S+)?\s*$")

def source_table(code):
    m=re.search(r"char\s+Word\s*\[\s*96\s*\]\s*\[\s*5\s*\]\s*=\s*\{(.*?)\};",code,re.S)
    if not m: raise ValueError("source word table not found")
    letters=re.findall(r"'([A-Z])'",m.group(1))
    if len(letters)!=480: raise ValueError("source word table size")
    return ["".join(letters[i:i+5]) for i in range(0,480,5)]

def candidate_words(base,v,condition):
    t=base[2+v]
    if condition=="word": return {base[:2]+t+base[4]}
    if condition=="nonword": return {base[4]+base[0]+t+base[1],base[4]+base[1]+t+base[0]}
    if condition=="single": return {t}
    raise ValueError("condition")

def project(raw,table):
    blocks=[]; cur=None
    for line in raw.decode("latin1").splitlines():
        s=line.strip(); marker=MARKER.fullmatch(s)
        if marker:
            cur={"condition":marker[1].lower(),"rows":[],"unrecognized_nonempty_lines":0,
                 "header_seen":False,"terminated":False}; blocks.append(cur); continue
        if cur is None or cur["terminated"] or not s: continue
        if not cur["header_seen"]:
            if "Correct" in s and "Word#" in s and "Response" in s: cur["header_seen"]=True
            else: cur["unrecognized_nonempty_lines"]+=1
            continue
        pattern=SINGLE if cur["condition"]=="single" else CONTEXT
        m=pattern.fullmatch(line)
        if not m:
            # Keep scanning after unknown lines; don't truncate a block silently.
            cur["unrecognized_nonempty_lines"]+=1
            continue
        # Only named design groups. Response and correctness are never captured.
        d=m.groupdict(); i=int(d["index"]); v=int(d["version"])-1
        stim=d["stim"].upper()
        ok=0<=i<96 and stim in candidate_words(table[i],v,cur["condition"])
        cur["rows"].append({"index":i,"version":v,"side":d["side"].lower(),"spacing":float(d["spacing"]) if "spacing" in d else None,
                            "target":stim[2] if len(stim)==4 else stim,"matched":ok})
    return blocks

def contextual(root):
    code,p=download(root,"wse_code",*WSE["stimulus_code"])
    arc,q=download(root,"wse_archive",*WSE["included_archive"])
    text=code.read_bytes().decode("latin1")
    table=source_table(text)
    result={"source":{"code":p,"archive":q},"participant_response_values_interpreted":False,"fit_admitted":False,
            "source_word_table_size":len(table),"table_sha256":hashlib.sha256("".join(table).encode()).hexdigest(),
            "target_identity_inventory":sorted(set("".join(w[2:4] for w in table)))}
    totals=Counter(); count_hist=Counter(); sides=Counter(); spacing=Counter(); parent=defaultdict(Counter); bad_hist=Counter(); versions=Counter()
    targets=Counter(); matched=Counter(); index_base=Counter(); condition_cells=Counter()
    with zipfile.ZipFile(arc) as z:
        members=[v for v in z.infolist() if not v.is_dir() and PurePosixPath(v.filename).suffix.lower()==".txt"]
        if len(members)!=128 or sum(v.file_size for v in members)>5000000: raise ValueError("source ZIP inventory")
        for m in members:
            rel=PurePosixPath(m.filename)
            if rel.is_absolute() or ".." in rel.parts or m.file_size>100000: raise ValueError("ZIP member")
            for b in project(z.read(m),table):
                c=b["condition"]; rows=b["rows"]
                parent[str(rel.parent)][c]+=1
                totals[c+"_sections"]+=1
                totals[c+"_rows"]+=len(rows)
                totals[c+"_headers"]+=int(b["header_seen"])
                bad_hist[(c,b["unrecognized_nonempty_lines"])]+=1
                count_hist[(c,len(rows))]+=1
                cells=Counter()
                for r in rows:
                    sides[r["side"]]+=1; spacing[(c,str(r["spacing"]))]+=1
                    versions[(c,r["version"])]+=1; targets[(c,r["target"])]+=1
                    matched[(c,"match" if r["matched"] else "mismatch")]+=1
                    i=r["index"]
                    index_base[(c,"zero_based_range" if 0<=i<96 else "out_of_range")]+=1
                    cells[(r["spacing"],r["version"],r["side"])]+=1
                for n in cells.values(): condition_cells[(c,n)]+=1
    def hist(c): return [{"key":list(k) if isinstance(k,tuple) else k,"count":v} for k,v in sorted(c.items())]
    result.update(counts=dict(totals),row_counts_per_section=hist(count_hist),unrecognized_nonempty_per_section=hist(bad_hist),
                  sides=dict(sides),spacing_histogram=hist(spacing),versions=hist(versions),target_counts=hist(targets),
                  table_matches=hist(matched),index_range=hist(index_base),cell_rep_counts=hist(condition_cells),
                  candidate_parent_groups=len(parent),parent_condition_patterns=hist(Counter(tuple(sorted(v.items())) for v in parent.values())))
    # Source methods / metadata, no participant records.
    try:
        meta=jget("https://api.osf.io/v2/nodes/d4yue/")["data"]["attributes"]
        result["project"]={"title":meta.get("title"),"description":str(meta.get("description",""))[:1500]}
    except Exception as e: result["project"]={"status":"FAILED","exception_type":type(e).__name__}
    result["schedule_certified"]=False
    return result

def main(output):
    result={"status":"DECISION_CONTEXT_SOURCE_ONLY","protected_outcomes_read":False,
            "alphabet_synthesis_paused":True,"independent_qualified":False,"sources":{}}
    with tempfile.TemporaryDirectory() as d:
        for n,fn in (("decision",decision),("context",contextual)):
            root=Path(d)/n; root.mkdir()
            try: result["sources"][n]=fn(root)
            except Exception as e: result["sources"][n]={"status":"FAILED","exception_type":type(e).__name__}
    Path(output).write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")

if __name__=="__main__":
    import sys
    main(sys.argv[1])
