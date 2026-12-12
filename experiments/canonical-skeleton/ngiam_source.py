"""Ngiam E4 source and MAT schema audit. Never load response arrays."""
import json,re,sys,tempfile,zipfile,hashlib,io
from pathlib import Path
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from scipy.io import whosmat
from PIL import Image
from recognition_source_followup import download
from recognition_sources import get

ROOT=Path(__file__).parent
PRIOR=ROOT/"results/recognition-source/recognition-source-memory-20261212-01/source.json"
DOCS=("g8vu4","gq3jp","tfbj7","h83sq")
FIELDS=re.compile(r"allShape|allColour|allItemLocation|allResponseOrder|nShapes|nTrials|setSize|randperm|randsample|shapeResponse|shapeIndex|shapeTextures|shapeFile|shapeSet|stimulusSet|responseShape|response.*(rect|position)|DrawTexture|GetMouse|save\(|imread|E4_|nSetSizes|thisCondition|thisSession|conditionOrder|responseOrder|memoryDuration|delayDuration|itemSize|viewDist|ppd|itemEccentricity",re.I)

def windows(source):
    lines=source.splitlines();selected=set()
    for i,s in enumerate(lines):
        if FIELDS.search(s):selected.update(range(max(0,i-2),min(len(lines),i+3)))
    return [{"line":i+1,"text":lines[i][:450]} for i in sorted(selected) if len(lines[i])<1000]

def schema_one(m,tmp):
    try:
        path=download(m,tmp)
        desc=whosmat(path)
        fields=[{"name":k,"shape":list(s),"class":t} for k,s,t in desc if re.fullmatch(r"[A-Za-z_]\w{0,99}",k)]
        return {"id":m["public_file_id"],"sha256":m["sha256"],"variables":fields,"outcomes_read":False}
    except Exception as e:
        return {"id":m["public_file_id"],"exception":type(e).__name__,"outcomes_read":False}

def main(out):
    prior=json.loads(PRIOR.read_text())["ngiam_whole_report"]
    files={m["public_file_id"]:m for m in prior["files"]}
    result={"status":"SOURCE_SCHEMA_ONLY","protected_outcomes_read":False,"human_outcomes_read":False,"independent_qualified":False,"nodes":{},"docs":{},"assets":[]}
    for node in prior["nodes"]:
        try:
            j=get(f"https://api.osf.io/v2/nodes/{node}/")["data"]["attributes"]
            result["nodes"][node]={"title":j["title"],"public":j["public"]}
        except Exception as e:result["nodes"][node]={"exception":type(e).__name__}
    with tempfile.TemporaryDirectory() as d:
        tmp=Path(d)
        for id in DOCS:
            path=download(files[id],tmp);s=path.read_text(encoding="utf-8-sig")
            result["docs"][id]={"sha256":files[id]["sha256"],"lines":len(s.splitlines()),"windows":windows(s)}
        with zipfile.ZipFile(download(files["7wkgr"],tmp)) as z:
            for m in z.infolist():
                if not re.fullmatch(r"E4_(?:resizedStim|outlines)/E4_(?:outline_)?[1-8]\.png",m.filename):continue
                b=z.read(m)
                with Image.open(io.BytesIO(b)) as im:
                    result["assets"].append({"path":m.filename,"size":list(im.size),"mode":im.mode,"sha256":hashlib.sha256(b).hexdigest()})
        if len(result["assets"])!=16:raise ValueError("E4 assets")
        # Only the previously inventoried 30-file child; verify title before touching it.
        node="r6pg4"
        title=result["nodes"][node].get("title","")
        candidates=[m for m in files.values() if m["node"]==node and m["extension"]==".mat"]
        if len(candidates)==30 and re.search(r"(?:experiment|exp\.?|e)\s*4\b",title,re.I) and result["nodes"][node].get("public"):
            with ThreadPoolExecutor(max_workers=4) as pool:
                result["mat_schemas"]=list(pool.map(lambda m:schema_one(m,tmp),candidates))
        else:result["mat_schemas"]=[];result["mat_hold_reason"]="E4 node title or exact count not certified"
    Path(out).write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")
if __name__=="__main__":main(sys.argv[1])
