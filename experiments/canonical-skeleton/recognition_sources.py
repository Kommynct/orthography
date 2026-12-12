"""Bounded public metadata audit; no participant data downloads."""
import json, re, sys, urllib.request, urllib.error, urllib.parse
from collections import Counter
from pathlib import Path, PurePosixPath

OSF = {"peto":"kb9qc", "loaiza":"a5wbv", "shechter":"643b2", "orthographic_feature":"p4q9u", "kamble":"bx8h3"}
GITHUB = "holger-m/Trial-and-error-learning-modeling-scripts"
ALLOWED = {"api.osf.io","api.github.com"}
SAFE_EXT = {".png",".svg",".jpg",".jpeg",".bmp",".gif",".tif",".tiff",".mat",".csv",".tsv",".xlsx",".sav",".rda",".rdata",".zip",".json",".js",".html",".m",".py",".r",".md",".txt",".pdf",".eprime",".es2",".es3",".edat2",".edat3",".psyexp",".ipynb",".7z",".gz",".webp",".jasp"}
ROLES = ("stimuli","stimulus","materials","readme","codebook","recognition","practice","training","categorization","analysis","experiment","data","raw","task","symbol","response","behavior","behaviour","shape","trial","design","script")

def get(url):
    p=urllib.parse.urlparse(url)
    if p.scheme!="https" or p.netloc not in ALLOWED:
        raise ValueError("unexpected public endpoint")
    req=urllib.request.Request(url,headers={"User-Agent":"orthography-public-source-audit/1","Accept":"application/json"})
    with urllib.request.urlopen(req,timeout=20) as r:
        actual=urllib.parse.urlparse(r.geturl())
        if actual.scheme!="https" or actual.netloc not in ALLOWED:
            raise ValueError("unexpected redirect")
        b=r.read(8_000_001)
        if len(b)>8_000_000:raise ValueError("metadata size bound")
        return json.loads(b)

def role_info(name):
    p=PurePosixPath(name);ext=p.suffix.lower()
    return (ext if ext in SAFE_EXT else "other", [r for r in ROLES if r in name.lower()])

def file_meta(v, node, folder_roles):
    a=v["attributes"];ext,roles=role_info(a.get("name",""))
    h=a.get("extra",{}).get("hashes",{})
    parts=urllib.parse.urlparse(v.get("links",{}).get("download","")).path.strip("/").split("/")
    ident=parts[-2] if len(parts)>=2 and parts[-1]=="download" else parts[-1]
    if not re.fullmatch(r"[a-z0-9]{5,24}",ident) or ident=="download":ident=None
    return {"node":node,"extension":ext,"size":a.get("size"),"sha256":h.get("sha256"),"public_file_id":ident,"role_hints":sorted(set(roles+folder_roles))}

def next_page(j):
    n=j.get("links",{}).get("next")
    return n if isinstance(n,str) else None

def audit_osf(root, fetch=get):
    queue=[("children",root,f"https://api.osf.io/v2/nodes/{root}/children/?page[size]=100",[]),
           ("storage",root,f"https://api.osf.io/v2/nodes/{root}/files/osfstorage/?page[size]=100",[])]
    seen=set(); nodes={root}; counts=Counter(); files=[]; errors=[]
    while queue and len(seen)<32:
        kind,node,url,roles=queue.pop(0)
        if url in seen:continue
        seen.add(url)
        try:j=fetch(url)
        except urllib.error.HTTPError as e:
            errors.append({"node":node,"kind":kind,"http":e.code});continue
        except (OSError,ValueError,KeyError) as e:
            errors.append({"node":node,"kind":kind,"exception":type(e).__name__});continue
        for v in j.get("data",[]):
            a=v.get("attributes",{})
            if kind=="children":
                n=v.get("id","")
                if not re.fullmatch(r"[a-z0-9]{5,24}",n) or not a.get("public") or n in nodes:continue
                nodes.add(n)
                queue.extend([("children",n,f"https://api.osf.io/v2/nodes/{n}/children/?page[size]=100",[]),
                              ("storage",n,f"https://api.osf.io/v2/nodes/{n}/files/osfstorage/?page[size]=100",[])])
            elif a.get("kind")=="folder":
                link=v.get("relationships",{}).get("files",{}).get("links",{}).get("related",{})
                href=link.get("href") if isinstance(link,dict) else link
                if not isinstance(href,str):
                    errors.append({"node":node,"kind":"folder","exception":"MissingLink"});continue
                _,r=role_info(a.get("name",""))
                queue.append(("storage",node,href,sorted(set(roles+r))))
            elif a.get("kind")=="file":
                m=file_meta(v,node,roles); counts[m["extension"]]+=1
                if len(files)<1200:files.append(m)
        nxt=next_page(j)
        if nxt:queue.append((kind,node,nxt,roles))
    return {"root":root,"pages":len(seen),"nodes":sorted(nodes),"extensions":dict(counts),"files":files,"file_count":sum(counts.values()),"complete":not queue and not errors and sum(counts.values())==len(files),"errors":errors,"outcomes_read":False}

def audit_github(repo,fetch=get):
    prefix="https://api.github.com/repos/"+repo
    r=fetch(prefix); branch=r["default_branch"]
    commit=fetch(prefix+"/commits/"+urllib.parse.quote(branch,safe=""))["sha"]
    if not re.fullmatch(r"[0-9a-f]{40}",commit):raise ValueError("bad commit")
    t=fetch(prefix+"/git/trees/"+commit+"?recursive=1")
    counts=Counter();source=[];files=[]
    for item in t.get("tree",[]):
        if item.get("type")!="blob":continue
        path=item["path"];ext,roles=role_info(path);counts[ext]+=1
        m={"extension":ext,"size":item.get("size"),"git_blob":item.get("sha"),"role_hints":roles}
        if len(files)<1200:files.append(m)
        if ext in {".m",".py",".r",".md",".js",".html",".psyexp"} and len(source)<100:
            source.append(dict(m,path=path))
    return {"repository":repo,"commit":commit,"extensions":dict(counts),"file_count":sum(counts.values()),"files":files,"source_paths":source,"complete":not t.get("truncated") and sum(counts.values())==len(files),"outcomes_read":False}

def main(output):
    result={"status":"SOURCE_METADATA_ONLY","protected_outcomes_read":False,"human_outcomes_read":False,"independent_qualified":False}
    for name,node in OSF.items():
        try: result[name]=audit_osf(node)
        except Exception as e:result[name]={"error":type(e).__name__,"outcomes_read":False}
    try:result["mohr"]=audit_github(GITHUB)
    except urllib.error.HTTPError as e:result["mohr"]={"http":e.code,"outcomes_read":False}
    except Exception as e:result["mohr"]={"error":type(e).__name__,"outcomes_read":False}
    Path(output).write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")

if __name__=="__main__":main(sys.argv[1])
