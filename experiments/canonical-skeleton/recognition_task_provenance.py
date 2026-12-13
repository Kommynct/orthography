"""Resolve task and publication provenance of the one promising pinned archive; no trial downloads."""
import hashlib,json,sys,re
from pathlib import Path
from recognition_sources import get,file_meta

NODE="6ej8g"
ROOT=Path(__file__).parent
PRIOR=ROOT/"results/new-recognition-schema/new-recognition-schema-20261213-01/source.json"
BLOB="d166843d2c791d926d3d0f718f783b51335517c8"
BASE="https://api.osf.io/v2/nodes/"+NODE+"/"
TASKS=("partial","global","whole","report","visual","span","reading","spelling","lexical","decision","letter","digit","symbol","word","matching","comparison","recognition","task","trial","summary","participants","questionnaire","phonological","raven","memory","control","single","identification","attention","raw","data","score","vas")

def require(ok,msg):
    if not ok:raise ValueError(msg)

def manifest():
    raw=PRIOR.read_bytes()
    require(hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()==BLOB,"prior blob")
    j=json.loads(raw)
    require(j["status"]=="NEW_RECOGNITION_SCHEMA_ONLY" and not j["human_outcome_values_read"] and not j["protected_outcomes_read"],"source only")
    require(len(j["osf"])==8 and all(x["participant_data_rows_interpreted"]==0 for x in j["osf"]),"prior files")
    return {x["id"]:x for x in j["osf"]}

def inspect(fetch=get):
    old=manifest()
    n=fetch(BASE)["data"]
    a=n["attributes"]
    require(n["id"]==NODE and a["public"] is True,"public project")
    # Only public research metadata, not participant records or contributor profile fields.
    out={"status":"TASK_PROVENANCE_ONLY","prior_blob":BLOB,"title":str(a.get("title",""))[:500],
         "description":str(a.get("description",""))[:4000],
         "tags":[str(v)[:100] for v in a.get("tags",[])[:30]],
         "files":[],"publication_links":[],"human_outcome_values_read":False,"protected_outcomes_read":False,
         "independent_qualified":False}
    rel=n.get("relationships",{}).get("bibliographic_contributors",{}).get("links",{}).get("related",{})
    url=rel.get("href") if isinstance(rel,dict) else rel
    if isinstance(url,str) and url.startswith(BASE+"bibliographic_contributors/"):
        c=fetch(url)
        out["public_author_names"]=[str(x.get("embeds",{}).get("users",{}).get("data",{}).get("attributes",{}).get("full_name",""))[:100] for x in c.get("data",[])[:20]]
    else:out["public_author_names"]=[]
    # Bound requests to original public project and one file page. No download links followed.
    j=fetch(BASE+"files/osfstorage/?page[size]=100")
    require(not j.get("links",{}).get("next"),"file page completeness")
    for v in j["data"]:
        m=file_meta(v,NODE,[])
        i=m["public_file_id"]
        require(i in old and m["size"]==old[i]["size"] and m["sha256"]==old[i]["sha256"],"same file")
        name=v["attributes"]["name"]
        tokens=re.findall(r"[a-z]+",re.sub(r"([a-z])([A-Z])",r"\1 \2",name).lower())
        out["files"].append({"id":i,"name_sha256":hashlib.sha256(name.encode()).hexdigest(),"task_hints":[w for w in tokens if w in TASKS]})
    require(set(x["id"] for x in out["files"])==set(old) and len(out["files"])==8,"file completeness")
    return out

if __name__=="__main__":
    Path(sys.argv[1]).write_text(json.dumps(inspect(),indent=2,allow_nan=False)+"\n")
