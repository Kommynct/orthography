"""Source-only WSE grammar and public candidate metadata. No response interpretation."""
import json,re,tempfile,zipfile
from pathlib import Path,PurePosixPath
from collections import Counter
from decision_context_audit import MARKER,CONTEXT,SINGLE,jget
from rtnet_density_source_diagnostics import WSE
from rtnet_source_audit import download

PREFIX=re.compile(r"^\s*(?P<spacing>[+-]?\d+(?:\.\d+)?\s+)?Word\s+[12]\s+(?:Left|Right)\b",re.I)

def grammar(raw):
    blocks=[];cur=None
    for line in raw.decode("latin1").splitlines():
        s=line.strip();m=MARKER.fullmatch(s)
        if m:
            cur={"condition":m[1].lower(),"header":False,"matches":0,"prefixes":[]};blocks.append(cur);continue
        if cur is None or not s: continue
        if "Correct" in s and "Word#" in s and "Response" in s:
            cur["header"]=True;continue
        pat=SINGLE if cur["condition"]=="single" else CONTEXT
        if pat.fullmatch(line):cur["matches"]+=1;continue
        p=PREFIX.match(line)
        if p:
            # Only structural token counts and source design prefix; no raw line,
            # suffix values, participant identifiers, or response/correctness stats.
            cur["prefixes"].append((cur["matches"],p["spacing"] is not None,len(line[p.end():].split())))
    return blocks

def wse(root):
    c,cp=download(root,"code",*WSE["stimulus_code"])
    a,ap=download(root,"archive",*WSE["included_archive"])
    code=c.read_bytes().decode("latin1")
    formats=[]
    for i,line in enumerate(code.splitlines(),1):
        if re.search(r'printf\s*\(|RAW DATA|Word#|Correct|Response',line,re.I):
            # Public C source only; not raw logs.
            formats.append({"line":i,"source":line[:240]})
    total=Counter();prefix=Counter()
    with zipfile.ZipFile(a) as z:
        items=[m for m in z.infolist() if not m.is_dir() and PurePosixPath(m.filename).suffix.lower()==".txt"]
        if len(items)!=128 or sum(m.file_size for m in items)>5000000:raise ValueError("archive inventory")
        for m in items:
            p=PurePosixPath(m.filename)
            if p.is_absolute() or ".." in p.parts or m.file_size>100000:raise ValueError("archive member")
            for b in grammar(z.read(m)):
                c=b["condition"];total[(c,"blocks")]+=1
                total[(c,"header_missing")]+=not b["header"]
                total[(c,"blocks_with_unmatched_prefix")]+=bool(b["prefixes"])
                for n,sp,tokens in b["prefixes"]:
                    where="before_first" if n==0 else ("after_last" if n==b["matches"] else "between")
                    prefix[(c,where,sp,tokens)]+=1
    return {"source":{"code":cp,"archive":ap},"counts":[{"condition":c,"kind":k,"count":n} for (c,k),n in sorted(total.items())],
      "unmatched_prefix_shapes":[{"condition":c,"position":w,"has_spacing":s,"suffix_tokens":t,"count":n} for (c,w,s,t),n in sorted(prefix.items())],
      "public_c_format_source":formats,"raw_response_values_interpreted":False,"admission_changed":False}

def inventory(node):
    # No download of any data file, no participant file/folder names exported.
    start=f"https://api.osf.io/v2/nodes/{node}/files/osfstorage/?page[size]=100"
    todo=[start];seen=set();counts=Counter();items=[];folders=0
    while todo and len(seen)<24:
        url=todo.pop()
        if url in seen:continue
        seen.add(url);j=jget(url)
        for v in j.get("data",[]):
            a=v["attributes"];kind=a["kind"]
            if kind=="folder":
                folders+=1
                link=v.get("relationships",{}).get("files",{}).get("links",{}).get("related",{})
                href=link.get("href") if isinstance(link,dict) else link
                if not isinstance(href,str):raise ValueError("folder href")
                todo.append(href);continue
            if kind!="file":continue
            name=a.get("name","");ext=PurePosixPath(name).suffix.lower()
            counts[ext]+=1
            roles=[k for k in ("stimuli","stimulus","materials","readme","codebook","recognition","categorization","analysis","experiment","data") if k in name.lower()]
            h=a.get("extra",{}).get("hashes",{})
            ident=v.get("links",{}).get("download","").rstrip("/").split("/")[-1]
            # File metadata only, no filename or outcome. IDs limited to publicly indexed objects.
            if len(items)<200 and re.fullmatch(r"[a-z0-9]{5,24}",ident):
                items.append({"extension":ext,"size":a.get("size"),"sha256":h.get("sha256"),"public_file_id":ident,"name_role_hints":roles})
        nxt=j.get("links",{}).get("next")
        if isinstance(nxt,str) and nxt:todo.append(nxt)
    return {"public_root":node,"pages":len(seen),"complete":not todo,"folders":folders,"extensions":dict(counts),"file_metadata":items,"file_bodies_read":False}

def children(node):
    # Public metadata only. Child storage inspected separately from parent.
    todo=[node];seen=set();out=[]
    while todo and len(seen)<12:
        n=todo.pop(0)
        if n in seen:continue
        seen.add(n)
        page=f"https://api.osf.io/v2/nodes/{n}/children/?page[size]=100"
        pages=0
        while page and pages<8:
            j=jget(page);pages+=1
            for v in j.get("data",[]):
                ident=v.get("id","");a=v.get("attributes",{})
                if not re.fullmatch(r"[a-z0-9]{5,24}",ident) or a.get("public") is not True:continue
                out.append({"id":ident,"parent":n,"title":a.get("title"),"storage":inventory(ident)})
                todo.append(ident)
            page=j.get("links",{}).get("next")
        if page:raise ValueError("child pagination bound")
    return {"nodes":out,"complete":not todo,"outcomes_read":False}

def comay_sources(root,meta):
    # Only the pinned README and author R source, never CSV/RDA response data.
    code=[]
    for item in meta["file_metadata"]:
        if item["extension"] not in (".md",".r"):continue
        ident=item["public_file_id"];size=item["size"];sha=item["sha256"]
        if not isinstance(size,int) or not 0<size<=100000 or not isinstance(sha,str):raise ValueError("source manifest")
        fp,prov=download(root,"comay_"+ident,ident,size,sha)
        txt=fp.read_bytes().decode("utf-8",errors="strict")
        if item["extension"]==".md" and ident=="u3xsn":
            # README is documentation; omit any literal summary statistics.
            lines=[{"line":i,"text":l[:400]} for i,l in enumerate(txt.splitlines(),1)
                   if not re.search(r"\b(p\s*[=<]|mean\s*=|accuracy\s*=|[0-9]+\.[0-9]+%)",l,re.I)]
        else:
            lines=[{"line":i,"text":l[:300]} for i,l in enumerate(txt.splitlines(),1)
                   if re.search(r"response|choice|trial|stim|confidence|correct|condition|decision|alternative|read\\.csv|read_csv|load\\(",l,re.I)]
        code.append({"id":ident,"provenance":prov,"extension":item["extension"],"source_lines":lines[:60]})
    return {"source_files":code,"response_files_opened":False,"fit_admitted":False}

def main(output):
    obj={"status":"SOURCE_ONLY_GRAMMAR_AND_CANDIDATE_METADATA","protected_outcomes_read":False,"human_outcomes_read":False,"independent_qualified":False}
    with tempfile.TemporaryDirectory() as t:
        try:
            obj["wse"]=wse(Path(t))
            from wse_admission import load
            _,_,obj["wse_admission"]=load(Path(t))
        except Exception as e:obj["wse"]={"status":"FAILED","exception_type":type(e).__name__}
    for name,node in (("seyll_content","a2893"),("comay","d5qyp")):
        try:obj[name]=inventory(node)
        except Exception as e:obj[name]={"status":"FAILED","exception_type":type(e).__name__}
    try:obj["seyll_children"]=children("a2893")
    except Exception as e:obj["seyll_children"]={"status":"FAILED","exception_type":type(e).__name__}
    with tempfile.TemporaryDirectory() as t:
        try:obj["comay_sources"]=comay_sources(Path(t),obj["comay"])
        except Exception as e:obj["comay_sources"]={"status":"FAILED","exception_type":type(e).__name__}
    Path(output).write_text(json.dumps(obj,indent=2,allow_nan=False)+"\n")

if __name__=="__main__":
    import sys
    main(sys.argv[1])
