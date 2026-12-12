"""Join original public stimulus basenames to already-certified image hashes."""
import hashlib
import json
import re
import sys
import tempfile
import zipfile
from pathlib import Path
from materials_schema import FUMPERED_SIZE, FUMPERED_SHA, members, path_id
from orthography_materials_audit import retrieve

ROOT=Path(__file__).parent
SCHEMA=ROOT/"results/materials-schema/materials-schema-20261212-01/source.json"
BLOB="347a9c973000cb6008477509f7898c4cea7e095a"
URL="https://zenodo.org/records/2540802/files/GettingFumpered_zenodo.zip?download=1"

def image_key(name):
    # Only original stimulus image members, never participant filenames.
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_. ()-]{0,100}\.(?:png|tif)",name,re.I):
        return None
    if re.search(r"participant|subject|reader|response|session",name,re.I):
        return None
    return {"name":name,"numeric_tokens":[int(x) for x in re.findall(r"\d+",Path(name).stem)]}

def inspect(path,source):
    expected={x["path_id"]:x for x in source["assets"]}
    docs={x["path_id"]:x for x in source["documents"]}
    images=[]
    design_columns=[]
    with zipfile.ZipFile(path) as z:
        for m,q in members(z):
            pid=path_id(m.filename)
            if pid in expected:
                meta=expected[pid]
                if m.file_size!=meta["bytes"]:raise ValueError("image size mismatch")
                key=image_key(q.name)
                if key is None:
                    images.append({"path_id":pid,"format":meta["format"],"name_unresolved":True})
                else:
                    images.append({"path_id":pid,"format":meta["format"],"sha256":meta["sha256"],**key})
            elif pid in docs:
                raw=z.read(m)
                if hashlib.sha256(raw).hexdigest()!=docs[pid]["sha256"]:raise ValueError("document mismatch")
                # Exact experiment design column declarations only. No values
                # are read from any behavioral array.
                cols=[]
                for line in raw.decode("utf-8-sig",errors="replace").splitlines():
                    if re.match(r"^\s*%\s*allSubjs\(:,[0-9:]+,:\)\s*=",line):
                        if len(line)<240 and re.fullmatch(r"[\w\s%(),:=/().-]+",line):
                            cols.append(line.strip())
                design_columns.append({"path_id":pid,"columns":cols})
    if len(images)!=128 or {a["path_id"] for a in images}!=set(expected):
        raise ValueError("asset coverage")
    return {"status":"SOURCE_MAPPING_ONLY","image_members":images,
            "design_column_declarations":design_columns,"behavioral_arrays_opened":0,
            "protected_outcomes_read":False,"independent_qualified":False}

def main(dest):
    raw=SCHEMA.read_bytes()
    if hashlib.sha1(f"blob {len(raw)}\0".encode()+raw).hexdigest()!=BLOB:
        raise ValueError("source schema mismatch")
    j=json.loads(raw)
    if j["human_outcome_values_read"] or j["protected_outcomes_read"]:
        raise ValueError("source status")
    with tempfile.TemporaryDirectory() as t:
        path=Path(t)/"source.zip"
        retrieve(URL,path,FUMPERED_SIZE,"sha256",FUMPERED_SHA)
        out=inspect(path,j["fumpered"])
    Path(dest).write_text(json.dumps(out,indent=2,allow_nan=False)+"\n")
if __name__=="__main__":main(sys.argv[1])
