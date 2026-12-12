"""Source-only exact E4 design projection with bounded public acquisition."""
import json,re,sys,tempfile,hashlib,math
from pathlib import Path
from collections import Counter,defaultdict
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from ngiam_mat import project_structs
from recognition_source_followup import download
from recognition_sources import get
from ngiam_source import PRIOR

NODE="xyz75"
DESIGN={"data":{"thisCondition","thisSession","allShapes","allColours","allItemLocationsX","allItemLocationsY"}}
NAME=re.compile(r"([0-9]+)_DualFeature_WholeReport_E4_C([123])_S([12])\.mat_[A-Za-z]+\.[A-Za-z]+$",re.I)

def file_mapping(prior):
    j=get(f"https://api.osf.io/v2/nodes/{NODE}/")["data"]["attributes"]
    if j["title"]!="Experiment 4 Data" or not j["public"]:raise ValueError("E4 source node")
    queue=[f"https://api.osf.io/v2/nodes/{NODE}/files/osfstorage/?page[size]=100"]
    found={}
    while queue:
        url=queue.pop()
        j=get(url)
        for f in j["data"]:
            a=f["attributes"]
            if a["kind"]!="file":raise ValueError("unexpected E4 folder")
            id=f["links"]["download"].rstrip("/").split("/")[-1]
            if id=="download":id=f["links"]["download"].rstrip("/").split("/")[-2]
            if id in found:raise ValueError("duplicate file")
            match=NAME.fullmatch(a["name"])
            if not match:raise ValueError("E4 filename grammar")
            found[id]=match.groups()
        n=j.get("links",{}).get("next")
        if n:queue.append(n)
    if set(found)!={m["public_file_id"] for m in prior} or len(found)!=180:raise ValueError("exact metadata files")
    readers=sorted({v[0] for v in found.values()})
    groups={s:i for i,s in enumerate(readers)}
    if len(groups)!=30:raise ValueError("30 reader groups")
    mapped=[dict(m,group=groups[found[m["public_file_id"]][0]],condition=int(found[m["public_file_id"]][1]),session=int(found[m["public_file_id"]][2])) for m in prior]
    combos=Counter((m["group"],m["condition"],m["session"]) for m in mapped)
    if len(combos)!=180 or set(combos.values())!={1}:raise ValueError("reader condition session schedule")
    return sorted(mapped,key=lambda m:(m["group"],m["condition"],m["session"]))

def audit_one(m,tmp):
    p=download(m,tmp)
    d,schemas=project_structs(p,DESIGN);d=d["data"]
    c,s=m["condition"],m["session"]
    if int(d["thisCondition"].item())!=c or int(d["thisSession"].item())!=s:raise ValueError("filename and data condition")
    dims={k:list(d[k].shape) for k in ("allShapes","allColours","allItemLocationsX","allItemLocationsY")}
    shape=d["allShapes"].shape
    if len(shape)!=2 or shape[1]!=6 or not 0<shape[0]<=300 or any(tuple(v)!=shape for v in dims.values()):
        return {"id":m["public_file_id"],"group":m["group"],"condition":c,"session":s,"status":"DESIGN_SHAPE_MISMATCH","dimensions":dims,"schema":schemas["data"]}
    trials=shape[0]
    for k,valid in (("allShapes",c!=1),("allColours",c!=2)):
        a=d[k]
        if valid:
            if not np.isfinite(a).all() or np.any((a<1)|(a>8)|(a!=np.floor(a))):raise ValueError("identity range")
            if np.any(np.diff(np.sort(a,axis=1),axis=1)==0):raise ValueError("within-trial duplicate")
        elif not np.isnan(a).all():raise ValueError("absent feature coding")
    xy=np.stack((d["allItemLocationsX"],d["allItemLocationsY"]),axis=-1)
    if not np.isfinite(xy).all():raise ValueError("nonfinite position")
    dist=np.linalg.norm(xy[:,:,None,:]-xy[:,None,:,:],axis=-1)
    off=dist[:,np.triu_indices(6,1)[0],np.triu_indices(6,1)[1]]
    if np.any(off<=0):raise ValueError("duplicate position")
    # Every shape choice is offered independently at every item; count directed denominators.
    shape_counts=np.bincount(d["allShapes"].astype(int).ravel(),minlength=9)[1:].tolist() if c!=1 else None
    return {"id":m["public_file_id"],"sha256":m["sha256"],"group":m["group"],"condition":c,"session":s,"trials":trials,"status":"VERIFIED","dimensions":dims,
            "schema":schemas["data"],"shape_counts":shape_counts,"distance_min":float(off.min()),"distance_max":float(off.max()),
            "position_min":np.min(xy,axis=(0,1)).tolist(),"position_max":np.max(xy,axis=(0,1)).tolist()}

def main(out):
    prior=json.loads(PRIOR.read_text())["ngiam_whole_report"]["files"]
    selected=[m for m in prior if m["node"]==NODE and m["extension"]==".mat"]
    result={"status":"SOURCE_DESIGN_ONLY","protected_outcomes_read":False,"human_outcomes_read":False,
            "independent_qualified":False,"reader_ids_exported":False}
    with tempfile.TemporaryDirectory() as t:
        tmp=Path(t)
        try:
            mapping=file_mapping(selected)
            with ThreadPoolExecutor(max_workers=8) as pool:
                rows=list(pool.map(lambda m:audit_one(m,tmp),mapping))
            result["files"]=rows
            result["groups"]=len({r["group"] for r in rows})
            result["dimension_histogram"]=dict(Counter(str(r["dimensions"]) for r in rows))
            if any(r["status"]!="VERIFIED" for r in rows):
                result["status"]="DESIGN_SHAPE_MISMATCH"
                Path(out).write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")
                return
            result["trials_by_condition"]={str(c):sum(r["trials"] for r in rows if r["condition"]==c) for c in (1,2,3)}
            result["shape_opportunities_by_condition"]={str(c):np.sum([r["shape_counts"] for r in rows if r["condition"]==c],axis=0).tolist() for c in (2,3)}
            result["position_range"]=[min(r["distance_min"] for r in rows),max(r["distance_max"] for r in rows)]
        except Exception as e:
            # No raw reader names or private values in logs.
            import traceback
            fr=traceback.extract_tb(e.__traceback__)[-1]
            result.update(status="FAILED",error=type(e).__name__,reason=str(e) if isinstance(e,ValueError) else None,location=[Path(fr.filename).name,fr.lineno,fr.name])
    Path(out).write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")

if __name__=="__main__":main(sys.argv[1])
