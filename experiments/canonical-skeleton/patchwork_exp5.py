"""Resolve previously skipped Patchwork Experiment 5 nested workbook schemas only."""
import hashlib
import json
import re
import sys
import tempfile
from collections import Counter
from pathlib import Path

from patchwork_source import REPO,COMMIT,TREE,DATA,STIM,fetch_blob,git,tree,workbook

EXP_DATA="94f92de22e0c703b47c1b84224eaadbca6996d4d"
EXP_STIM="f828e12bfb62086c054a70fc373fd2d4ccdfa63c"
BOOKS={
    "Patch":("1 Patch/Patch.xlsx","c3a86feb68f75faaaad6d2c50cedbaf699d1e17c",86237),
    "Segment":("2 Segment/Segment.xlsx","f65f4e211ea9f2219800a62b3db0bb748bba6e72",79426),
    "Size":("3 Size/Size.xlsx","ab2fb0c7395e38981cd8f1c987de7c8ade08fa9b",86991),
    "Colour":("4 Colour/Colour.xlsx","f38799d771f5e33c9a1d68c50ac2cdf7da9939df",76340)
}
def require(ok,msg):
    if not ok:raise ValueError(msg)

def stimulus_inventory(entries):
    by_condition={k:[] for k in BOOKS}
    groups=Counter()
    paths=set()
    for x in entries:
        require(x["type"]=="blob" and x["mode"]=="100644","nonregular stimulus")
        p=x["path"]
        match=re.fullmatch(r"(Patch|Segment|Size|Colour)/(Train|Test)/Category ([1-5])/([0-9]+)\.png",p)
        require(match is not None and re.fullmatch(r"[0-9a-f]{40}",x["sha"]) and p not in paths,"stimulus path/blob")
        paths.add(p)
        c,phase,cat,index=match.groups()
        groups[c,phase,cat]+=1
        by_condition[c].append((p,x["sha"]))
    require(len(paths)==2300,"stimulus count")
    for c in BOOKS:
        for phase,n in (("Train",100),("Test",15)):
            for cat in range(1,6):
                prefix=f"{c}/{phase}/Category {cat}/"
                require(groups[c,phase,str(cat)]==n and all(prefix+str(j)+".png" in paths for j in range(n)),"stimulus index set")
    return {c:{"count":len(v),"groups":{phase:{str(cat):groups[c,phase,str(cat)] for cat in range(1,6)} for phase in ("Train","Test")},
               "manifest_sha256":hashlib.sha256(json.dumps(sorted(v),separators=(",",":")).encode()).hexdigest()}
            for c,v in by_condition.items()}

def audit(root):
    require(git("-C",str(root),"rev-parse","FETCH_HEAD").decode().strip()==COMMIT,"commit")
    require(git("-C",str(root),"rev-parse","FETCH_HEAD^{tree}").decode().strip()==TREE,"root tree")
    for sub,expected in (("Data",DATA),("Stimuli",STIM),("Data/Experiment 5",EXP_DATA),("Stimuli/Experiment 5",EXP_STIM)):
        require(git("-C",str(root),"rev-parse",f"FETCH_HEAD:human_experiments/{sub}").decode().strip()==expected,"source subtree")
    data={x["path"]:x for x in tree(root,EXP_DATA,True)}
    require(set(data)=={x[0] for x in BOOKS.values()},"exact workbook inventory")
    inventory=stimulus_inventory(tree(root,EXP_STIM,True))
    result={"status":"SOURCE_SCHEMA_ONLY","human_outcome_values_read":False,"protected_outcomes_read":False,
            "independent_qualified":False,"repo":REPO,"commit":COMMIT,"data_tree":EXP_DATA,"stimulus_tree":EXP_STIM,
            "conditions":{}}
    for condition,(path,blob,size) in BOOKS.items():
        require(data[path]["sha"]==blob and data[path]["type"]=="blob","workbook blob")
        raw=fetch_blob("human_experiments/Data/Experiment 5/"+path,data[path])
        require(len(raw)==size,"workbook size")
        result["conditions"][condition]={"workbook_blob":blob,"workbook_sha256":hashlib.sha256(raw).hexdigest(),
             "sheets":workbook(raw),"stimuli":inventory[condition]}
    return result

def main(dest):
    try:
        with tempfile.TemporaryDirectory() as t:
            git("-C",t,"init","--quiet")
            git("-C",t,"-c","protocol.version=2","fetch","--quiet","--depth=1","--filter=blob:none",
                f"https://github.com/{REPO}.git",COMMIT)
            result=audit(Path(t))
    except Exception as e:
        result={"status":"FAILED_SOURCE_SCHEMA","exception":type(e).__name__,"error":str(e)[:160],
                "human_outcome_values_read":False,"protected_outcomes_read":False,"independent_qualified":False}
    Path(dest).write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")
if __name__=="__main__":main(sys.argv[1])
