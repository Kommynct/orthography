"""E4 public metadata grammar, never download participant outcome files."""
import json,re,sys,tempfile
from collections import Counter
from pathlib import Path
from recognition_sources import get
from recognition_source_followup import download

NODE="xyz75"
PRIOR=Path(__file__).parent/"results/recognition-source/recognition-source-memory-20261212-01/source.json"
def main(out):
    prior=json.loads(PRIOR.read_text())["ngiam_whole_report"]["files"]
    allowed={m["public_file_id"]:m for m in prior if m["node"]==NODE}
    queue=[f"https://api.osf.io/v2/nodes/{NODE}/files/osfstorage/?page[size]=100"]
    found={};patterns=Counter();examples={}
    while queue:
        j=get(queue.pop())
        for f in j["data"]:
            a=f["attributes"]
            if a["kind"]!="file":raise ValueError("unexpected folder")
            id=f["links"]["download"].rstrip("/").split("/")[-1]
            if id=="download":id=f["links"]["download"].rstrip("/").split("/")[-2]
            name=a["name"]
            if id not in allowed or id in found:raise ValueError("file metadata mismatch")
            # Expose only structural file-name tokens, not individual identifiers.
            p=re.sub(r"\d+","#",name)
            tokens=p.split("_")
            safe="_".join(v if v.lower() in {"#","e#","c#","s#","sub#","participant#","dualfeature","wholereport","data","experiment#","s#.mat","#.mat","c#.mat","e#.mat"} else re.sub(r"[A-Za-z]+","X",v) for v in tokens)
            patterns[safe]+=1
            found[id]=True
        if j.get("links",{}).get("next"):queue.append(j["links"]["next"])
    if len(found)!=180 or set(found)!=set(allowed):raise ValueError("cohort metadata mismatch")
    docs={m["public_file_id"]:m for m in prior}
    with tempfile.TemporaryDirectory() as t:
        p=download(docs["gq3jp"],Path(t))
        lines=p.read_text(encoding="utf-8-sig").splitlines()
        windows=[{"line":i+1,"text":lines[i][:350]} for i in list(range(324,330))+list(range(766,788))+list(range(803,813))]
    Path(out).write_text(json.dumps({"status":"METADATA_ONLY","human_outcomes_read":False,"protected_outcomes_read":False,"files":len(found),"filename_patterns":dict(patterns),"task_selection_code":windows},indent=2)+"\n")
if __name__=="__main__":main(sys.argv[1])
