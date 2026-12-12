"""Record wheel metadata and hashes before any model-runtime installation."""
import hashlib
import json
import sys
import zipfile
from email.parser import BytesParser
from pathlib import Path

def metadata(z):
    m=[x for x in z.namelist() if x.count("/")==1 and x.endswith(".dist-info/METADATA")]
    if len(m)!=1:raise ValueError("wheel root metadata")
    return BytesParser().parsebytes(z.read(m[0]))

def lock(wheel_dir,out_dir):
    out=[];lines=[]
    for p in sorted(Path(wheel_dir).glob("*.whl")):
        with zipfile.ZipFile(p) as z:
            d=metadata(z)
        with p.open("rb") as f:sha=hashlib.file_digest(f,"sha256").hexdigest()
        out.append({"name":d["Name"],"version":d["Version"],"filename":p.name,"sha256":sha,"size":p.stat().st_size,
                    "requires_dist":d.get_all("Requires-Dist",[])})
        lines.append(f"{d['Name']}=={d['Version']} --hash=sha256:{sha}")
    names={x["name"].lower().replace("_","-"):x["version"] for x in out}
    if len(names)!=len(out) or names.get("torch")!="2.8.0+cpu" or names.get("safetensors")!="0.6.2":
        raise ValueError("wheel set")
    for k,v in {"numpy":"2.3.5","pillow":"12.3.0","scipy":"1.17.0","networkx":"3.6.1"}.items():
        if names.get(k)!=v:raise ValueError("pinned scientific dependency")
    p=Path(out_dir)
    (p/"runtime.lock").write_text("\n".join(lines)+"\n")
    (p/"wheels.json").write_text(json.dumps(out,indent=2)+"\n")
if __name__=="__main__":lock(sys.argv[1],sys.argv[2])
