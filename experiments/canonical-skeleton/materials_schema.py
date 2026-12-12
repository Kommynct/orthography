"""Inspect original materials and array metadata, never behavioral values."""
import hashlib
import io
import json
import re
import sys
import tempfile
import zipfile
from collections import Counter
from pathlib import Path, PurePosixPath
from scipy.io import whosmat
from PIL import Image
from orthography_materials_audit import retrieve, SCHMALZ

FUMPERED_SIZE=10392984
FUMPERED_SHA="043924c17e13265c93d466947abea5eab6eecc601edc128d00d754c56105ec9b"
SCHMALZ_SIZE=SCHMALZ["size"]
# Published author readmes accompany the datasets; extract task/schema statements only.
SCHEMA=re.compile(r"\b(?:column|row|matrix|matrices|dimension|variable|trial|participant|subject|response|choice|target|stimulus|stimuli|file|filename|image|order|class|transformation|block|match|correct|data|experiment|presentation|key|code)\b",re.I)
RESULT=re.compile(r"\b(?:mean|accuracy|performance|percentage|percent|p-value|correlation|significant|result|averag|excluded|median|bias|standard deviation)\b",re.I)
GENERIC=re.compile(r"^(?:[a-zA-Z0-9][a-zA-Z0-9_. -]{0,79})$")

def path_id(q):
    return hashlib.sha256(q.encode()).hexdigest()

def readme_lines(b):
    s=b.decode("utf-8-sig",errors="replace")
    out=[]
    for n,l in enumerate(s.splitlines(),1):
        l=l.strip()
        if not l or len(l)>600 or not SCHEMA.search(l) or RESULT.search(l):
            continue
        # Never include lines that might contain personal identifiers or response dumps.
        if re.search(r"@|(?:[0-9][\s,;]+){8,}[0-9]|https?://",l):continue
        out.append({"line":n,"text":l[:500]})
    return out[:100]

def image_meta(b):
    with Image.open(io.BytesIO(b)) as im:
        if im.width*im.height>20_000_000:raise ValueError("image bound")
        return {"sha256":hashlib.sha256(b).hexdigest(),"dimensions":list(im.size),"mode":im.mode,"format":im.format}

def font_metadata(b):
    if len(b)>2_000_000 or not b.startswith(b"{\\rtf"):raise ValueError("rtf bound")
    # Read RTF font-table tokens and control words only, never body transcription.
    start=b.find(b"{\\fonttbl")
    fonts=[]
    if start>=0:
        depth=0
        end=start
        for i,v in enumerate(b[start:],start):
            if v==123:depth+=1
            elif v==125:
                depth-=1
                if depth==0:
                    end=i+1
                    break
        table=b[start:end]
        for match in re.finditer(rb"\\f([0-9]+)\b[^;{}]{0,500};",table):
            x=match.group(0)
            name=re.sub(rb"\\[a-zA-Z]+-?[0-9]*\s?",b"",x).strip(b"; \r\n")
            if re.fullmatch(rb"[A-Za-z0-9_. -]{1,80}",name):
                fonts.append({"number":int(match.group(1)),"name":name.decode("ascii")})
    return {"fonts":fonts,"font_switch_counts":dict(Counter(x.decode() for x in re.findall(rb"\\f[0-9]+\b",b))),"embedded_picture_controls":len(re.findall(rb"\\pict\b",b)),"sha256":hashlib.sha256(b).hexdigest()}

def members(z):
    files=[x for x in z.infolist() if not x.is_dir()]
    if len(files)>1000 or sum(x.file_size for x in files)>150_000_000:raise ValueError("directory bound")
    for m in files:
        q=PurePosixPath(m.filename.replace("\\","/"))
        if q.is_absolute() or ".." in q.parts:raise ValueError("path")
        yield m,q

def fumpered(path):
    out={"assets":[],"documents":[],"arrays":[]}
    with zipfile.ZipFile(path) as z:
        for m,q in members(z):
            ext=q.suffix.lower()
            # Entire archive is an author-provided generic dataset, not a
            # collection of person-named files. Keep only bounded generic names.
            name=str(q) if all(GENERIC.fullmatch(s) for s in q.parts) and not re.search(r"@|participant[_ -]?\d|subject[_ -]?\d",str(q),re.I) else None
            common={"path_id":path_id(m.filename),"name":name,"bytes":m.file_size}
            if ext in (".tif",".png"):
                if m.file_size>3_000_000:raise ValueError("image member bound")
                out["assets"].append({**common,**image_meta(z.read(m))})
            elif ext==".mat":
                if m.file_size>15_000_000:raise ValueError("mat header bound")
                # whosmat lists top-level names/shapes/types, never loads arrays.
                raw=z.read(m)
                out["arrays"].append({**common,"sha256":hashlib.sha256(raw).hexdigest(),
                    "variables":[{"name":n,"shape":list(s),"type":t} for n,s,t in whosmat(io.BytesIO(raw))]})
            elif ext==".txt":
                if m.file_size>100_000:raise ValueError("documentation bound")
                raw=z.read(m)
                out["documents"].append({**common,"sha256":hashlib.sha256(raw).hexdigest(),
                                         "schema_lines":readme_lines(raw)})
    return out

def schmalz(path):
    out={"image_assets":[],"rtf_font_metadata":[],"audio_members_read":0}
    with zipfile.ZipFile(path) as z:
        for m,q in members(z):
            ext=q.suffix.lower()
            if "__MACOSX" in q.parts or q.name.startswith("._"):continue
            if ext==".jpg":
                if m.file_size>5_000_000:raise ValueError("image bound")
                out["image_assets"].append({"path_id":path_id(m.filename),**image_meta(z.read(m))})
            elif ext==".rtf":
                if m.file_size>2_000_000:raise ValueError("rtf bound")
                try:r=font_metadata(z.read(m))
                except ValueError:r={"exception":"ValueError"}
                out["rtf_font_metadata"].append({"path_id":path_id(m.filename),**r})
    return out

def main(dest):
    out={"status":"SOURCE_ASSETS_AND_SCHEMA_ONLY","human_outcome_values_read":False,"protected_outcomes_read":False,"independent_qualified":False}
    with tempfile.TemporaryDirectory() as t:
        root=Path(t)
        for name,fn,url,size,sha in [
            ("fumpered",fumpered,"https://zenodo.org/records/2540802/files/GettingFumpered_zenodo.zip?download=1",FUMPERED_SIZE,FUMPERED_SHA),
            ("schmalz",schmalz,"https://osf.io/download/"+SCHMALZ["id"]+"/",SCHMALZ_SIZE,SCHMALZ["sha256"])]:
            p=root/(name+".zip")
            try:
                retrieve(url,p,size,"sha256",sha)
                out[name]=fn(p)
            except Exception as e:out[name]={"exception":type(e).__name__}
    Path(dest).write_text(json.dumps(out,indent=2,allow_nan=False)+"\n")
if __name__=="__main__":main(sys.argv[1])
