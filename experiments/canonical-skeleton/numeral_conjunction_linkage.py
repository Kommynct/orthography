"""Source documentation and MAT variable metadata; no human arrays loaded."""
import csv
import hashlib
import io
import json
import re
import sys
import tempfile
import zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path, PurePosixPath

from scipy.io import whosmat
from numeral_conjunction_schema import acquire,require,static_lines,zip_directory,FIG_ID,FIG_SIZE,FIG_MD5
from peto_source_schema import error

ROOT=Path(__file__).parent
PRIOR=ROOT/"results/numeral-conjunction-schema/numeral-conjunction-schema-20261212-02/source.json"
PRIOR_BLOB="322edec738ff33230fd6b78f1bbfb3cb10e1b81f"
PRIOR_SHA="7a9fbceb932812772c79162e9abf2d4dd0460170b563aac020e23475b8bbf2a4"
ZIP_SHA="f52ce139bdade092ae67fe69d34994580d5f2aa0f3044c954201d862ccd3940e"
CODE_NAMES={"s_DataOrganisation.m","s_LoadDataScript.m","s_StimArray.m","s_Dots2Mat.m",
            "s_AustralianBaseAnalysis.m","s_TaiwanBaseAnalysis.m","s_VariableDataLoad.m"}
HEADER_ID="ah48u"
HEADER_SHA="6a084be0d61597b97051a8c5692c9b8cdc3709c0256c8ddb94dfb191028407f0"
MAT_IDS={"fbrkm","qbemf","612d9960af610c0060dfdcb7","6jpmr"}
K_CODE={"mixedGLM_on_Choice.m","RLmodel_compare_Exps_fig_4.m","RL_MixedChannel.m","RLDVmodel.m"}
K_DOC={"README_DATA.txt","README.txt"}
DOC_RE=re.compile(r"(?i)\b(?:data|file|variable|column|row|matrix|array|dimension|trial|choice|response|correct|feedback|subject|participant|orientation|color|colour|stimulus|training|experiment|block|day|session|test|transfer)\b")
CODE_RE=re.compile(r"(?i)(?:stim|target|choice|resp|corr|contrast|noise|trial|condition|Data\.|\.mat|imread|reshape|readtable|csvread|textscan|fopen|load\(|save\(|readmatrix|fread|font|wheel|dots|thai|chinese|arabic|categor|threshold|select|accuracy|subj|partici|orient|color|colour|feedback|learning|block|reward|nTrial)")
IDENT=re.compile(r"[A-Za-z_][A-Za-z0-9_.-]{0,100}")
FILE_REF=re.compile(r"['\"]([A-Za-z][A-Za-z0-9_ -]{0,70}\.(?:mat|png|jpg|jpeg|bmp|tif|ttf|otf|csv))['\"]",re.I)
GEOMETRY_RE=re.compile(r"(?i)(stim|array|dot|font|numeral|number)")

def digest(raw):
    return hashlib.sha256(raw).hexdigest()

def manifest():
    raw=PRIOR.read_bytes()
    require(digest(raw)==PRIOR_SHA and hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()==PRIOR_BLOB,"prior pin")
    j=json.loads(raw)
    require(j["status"]=="NUMERAL_CONJUNCTION_SCHEMA_ONLY" and not j["human_outcome_values_read"] and not j["protected_outcomes_read"] and not j["stimuli_decoded"],"prior status")
    inv=j["inventory"]
    require(inv["complete"] and inv["prior_verified"]==206 and inv["file_count"]==340 and not inv["errors"] and not inv["prior_mismatches"],"prior inventory")
    files=inv["files"]
    selected=[f for f in files if f.get("source_name") in CODE_NAMES or f["public_file_id"] in MAT_IDS|{HEADER_ID}]
    require(len(selected)==12 and {f.get("source_name") for f in selected if f["extension"]==".m"}==CODE_NAMES and {f["public_file_id"] for f in selected if f["extension"]==".mat"}==MAT_IDS,"source membership")
    require(all(type(f["size"]) is int and 0<f["size"]<2_000_000 and re.fullmatch(r"[a-f0-9]{64}",f["sha256"] or "") for f in selected),"source bounds")
    require(j["karami_zip"]["sha256"]==ZIP_SHA and j["karami_zip"]["members_opened"]==0 and j["karami_zip"]["file_count"]==59,"zip pin")
    return selected,j["karami_zip"]

def exact_header(raw):
    stop=re.search(rb"\r\n|\r|\n",raw[:65537])
    require(stop is not None,"CSV header")
    line=raw[:stop.start()]
    require(digest(line)==HEADER_SHA,"CSV header pin")
    fields=next(csv.reader([line.decode("utf-8-sig")],strict=True))
    require(len(fields)==26 and len(set(fields))==26,"CSV width")
    return {"fields":[v if IDENT.fullmatch(v) else None for v in fields],"header_sha256":HEADER_SHA,
            "participant_rows_interpreted":0}

def mat_metadata(raw):
    require(0<len(raw)<=2_000_000,"MAT byte bound")
    items=whosmat(io.BytesIO(raw),appendmat=False)
    require(len(items)<=200 and all(len(shape)<=8 for _,shape,_ in items),"MAT schema bound")
    return [{"name":name if IDENT.fullmatch(name) and not re.search(r"(?i)(participant|subject|reader|subj)_?\d+",name) else None,
             "shape":[int(n) for n in shape],"class":cls} for name,shape,cls in items]

def code_linkage(raw,name):
    require(len(raw)<=100_000,"program byte bound")
    source=raw.decode("utf-8-sig")
    lines=source.splitlines()
    extracted=[]
    for no,line,labels in static_lines(source):
        stripped=line.strip()
        if not stripped or len(stripped)>400:continue
        if name not in {"s_StimArray.m","s_Dots2Mat.m","s_DataOrganisation.m"} and not CODE_RE.search(stripped):continue
        # Never reproduce literal numeric result vectors, long constants, or arbitrary paths/strings.
        if len(re.findall(r"(?<![A-Za-z_])\d+(?:\.\d+)?",stripped))>12:continue
        if not re.fullmatch(r"[\w\s.,:;=+\-*/\\()\[\]{}<>&|~^!?@]*",stripped):continue
        refs=[v for v in FILE_REF.findall(lines[no-1]) if GEOMETRY_RE.search(v)]
        extracted.append({"line":no,"expression":stripped,"geometry_file_literals":refs,"command_labels":labels})
        if len(extracted)>=100:break
    return {"line_count":len(lines),"selected_static_expressions":extracted,"source_executed":False,
            "note":"Comments, most literals and long numeric arrays removed; not executable source."}

def documentation(raw):
    require(len(raw)<=10000,"documentation bound")
    text=raw.decode("utf-8-sig")
    lines=[]
    for no,line in enumerate(text.splitlines(),1):
        if len(line)>400 or not DOC_RE.search(line) or re.search(r"(?:[A-Za-z]:[\\/]|/home/|/Users/|@)",line):
            continue
        # Documentation only; no rows of numeric records.
        if re.fullmatch(r"[\d\s,;.\-+eE]+",line):continue
        lines.append({"line":no,"documentation":line.strip()})
        if len(lines)>=100:break
    return {"line_count":len(text.splitlines()),"schema_documentation":lines}

def garrett_one(f,root):
    ident=f["public_file_id"]
    meta={k:f[k] for k in ("public_file_id","extension","size","sha256")}
    if f.get("source_name"):meta["source_name"]=f["source_name"]
    try:
        raw=acquire(f"https://osf.io/download/{ident}/",root/ident,f["size"],sha256=f["sha256"])
        if f["extension"]==".mat":return dict(meta,variables=mat_metadata(raw),array_values_read=False),None
        if f["extension"]==".csv":return dict(meta,**exact_header(raw)),None
        return dict(meta,**code_linkage(raw,f["source_name"])),None
    except Exception as exc:return None,error(ident,exc)

def karami(path,prior):
    require(zip_directory(path)["members"]==prior["members"],"zip directory pin")
    result=[]; errors=[]
    with zipfile.ZipFile(path) as z:
        selected=[m for m in z.infolist() if not m.is_dir() and
                  (PurePosixPath(m.filename).suffix.lower()==".mat" or PurePosixPath(m.filename).name in K_CODE|K_DOC)]
        require(len(selected)==26 and sum(m.file_size for m in selected)<2_000_000,"zip source membership")
        for m in selected:
            name=PurePosixPath(m.filename).name
            ident=digest(m.filename.encode())
            try:
                # Bytes used for a header or explicitly identified author documentation/program only.
                raw=z.read(m)
                meta={"path_sha256":ident,"bytes":len(raw),"sha256":digest(raw)}
                if name.lower().endswith(".mat"):
                    meta.update(variables=mat_metadata(raw),array_values_read=False)
                elif name in K_DOC:meta.update(source_name=name,**documentation(raw))
                else:meta.update(source_name=name,**code_linkage(raw,name))
                result.append(meta)
            except Exception as exc:errors.append({"path_sha256":ident,"exception":type(exc).__name__})
    return {"members":result,"errors":errors,"expected_members":26,"data_workbooks_opened":0,"array_values_read":False}

def inspect():
    report={"status":"NUMERAL_CONJUNCTION_LINKAGE_PARTIAL","prior_blob":PRIOR_BLOB,
            "human_outcome_values_read":False,"protected_outcomes_read":False,"stimuli_decoded":False,
            "independent_qualified":False,"garrett":[],"errors":[]}
    try:
        selected,prior=manifest()
        with tempfile.TemporaryDirectory() as t,ThreadPoolExecutor(max_workers=4) as pool:
            root=Path(t)
            for val,err in pool.map(lambda m:garrett_one(m,root),selected):
                if err:report["errors"].append(err)
                else:report["garrett"].append(val)
            try:
                p=root/"karami.zip"
                acquire(f"https://api.figshare.com/v2/file/download/{FIG_ID}",p,FIG_SIZE,sha256=ZIP_SHA,md5=FIG_MD5)
                report["karami"]=karami(p,prior)
            except Exception as exc:
                report["errors"].append(dict(error(str(FIG_ID),exc),source="karami"))
        k=report.get("karami",{})
        if len(report["garrett"])==12 and not report["errors"] and len(k.get("members",[]))==26 and not k.get("errors"):
            report["status"]="NUMERAL_CONJUNCTION_LINKAGE_ONLY"
    except Exception as exc:report["exception"]=type(exc).__name__
    return report

if __name__=="__main__":
    Path(sys.argv[1]).write_text(json.dumps(inspect(),indent=2,allow_nan=False)+"\n")
