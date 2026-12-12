"""Project only recorded design fields, never response values or direct participant identifiers."""
import csv
import hashlib
import itertools
import json
import re
import sys
import tempfile
import zipfile
from collections import Counter, defaultdict
from pathlib import Path
from defusedxml import ElementTree as ET
from recognition_source_followup import download
from recognition_sources import get
from new_learning_schema import NS

ROOT=Path(__file__).parent
PRIOR=ROOT/"results/new-learning-sources/new-learning-sources-20261212-01/source.json"
SCHEMA=ROOT/"results/new-learning-schema/new-learning-schema-20261212-01/source.json"
TREE="https://api.github.com/repos/wobc/things-mooney/git/trees/6ba507b76983f691de3070cd5e1d5dd39736b35d?recursive=1"
TREE_SHA="6ba507b76983f691de3070cd5e1d5dd39736b35d"
FIELDS=("subject","designmatrix_ID","trial_number","run","condition","filename","image")
CONDITIONS=("pre-disambiguation","gray","post-disambiguation")
CSV_IDS=("6825b5b690a9c618c6c4c4a4","waekr","625hv","vxjsf","jsnz9","6825b5c8387cb98952eae367","x9zah","67qac")
HEADER_HINTS={
    "participant","participants","participant id","subject","subjects","subject id","subj","id",
    "trial","trial number","trial type","run","block","session","stimulus","stimuli","stimulus id","image",
    "response","correct response","button","choice","category","condition","group","accuracy","correct",
    "reaction time","rt","mean","median","sd","sem","se","standard error","standard deviation",
    "anova","f","p","df","t","effect","contrast","hierarchy","superordinate","subordinate","feedback",
    "training","test","learning","behavioral data","behavioural data","behavioral results","behavioural results"
}

def read_pinned(path,sha):
    raw=path.read_bytes()
    actual=hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()
    if actual!=sha:raise ValueError("source archive drift")
    return json.loads(raw)

def asset_index(tree):
    if tree["truncated"] or tree["sha"]!=TREE_SHA:raise ValueError("asset tree provenance")
    assets={}
    for item in tree["tree"]:
        if item["type"]!="blob":continue
        m=re.fullmatch(r"stim/(gray|mooney)/([^/]+)_\1\.jpg",item["path"])
        if m:
            kind,key=m.groups()
            if (kind,key) in assets or not re.fullmatch(r"[0-9a-f]{40}",item["sha"]):
                raise ValueError("asset identity")
            assets[kind,key]=item["sha"]
    gray={key for kind,key in assets if kind=="gray"}
    mooney={key for kind,key in assets if kind=="mooney"}
    if len(gray)!=1854 or gray!=mooney:raise ValueError("paired asset inventory")
    return assets

def link(condition,filename,image,assets):
    if condition not in CONDITIONS:return "condition"
    kind="gray" if condition=="gray" else "mooney"
    expected=image+"_"+kind+".jpg"
    if filename not in ("stim/"+expected,"stim/"+kind+"/"+expected):
        return "filename"
    if (kind,image) not in assets:return "asset"
    return "matched"

def number(x):
    if not re.fullmatch(r"[0-9]+(?:\.0+)?",x):return None
    return int(x.split(".")[0])

def project(p,assets):
    keys=set()
    groups=defaultdict(list)
    readers=set()
    counts=Counter()
    coverage=Counter()
    with p.open(encoding="utf-8-sig",newline="") as f:
        rows=csv.reader(f,strict=True)
        header=next(rows)
        if len(header)!=len(set(header)) or not set(FIELDS)<=set(header):
            raise ValueError("design header")
        ix=[header.index(k) for k in FIELDS]
        for row in rows:
            if len(row)!=len(header):raise ValueError("CSV row length")
            subject,design,trial,run,cond,filename,image=tuple(row[i] for i in ix)
            counts["recorded_rows"]+=1
            counts["duplicate_design_keys"]+=int((subject,design,trial,run,cond,filename,image) in keys)
            keys.add((subject,design,trial,run,cond,filename,image))
            if subject:readers.add(subject)
            else:counts["blank_subject_group"]+=1
            coverage[cond if cond in CONDITIONS else "other"]+=1
            status=link(cond,filename,image,assets)
            counts["link_"+status]+=1
            if subject and image:groups[subject,image].append((cond,number(run),number(trial),status))
    pairs=Counter()
    for rows in groups.values():
        c=Counter(x[0] for x in rows)
        if len(rows)!=3 or any(c[k]!=1 for k in CONDITIONS):
            pairs["incomplete_or_repeated"]+=1
            continue
        pairs["one_each_condition"]+=1
        seq=[next(x for x in rows if x[0]==k) for k in CONDITIONS]
        if all(x[3]=="matched" for x in seq):
            pairs["all_assets_matched"]+=1
        if any(x[1] is None or x[2] is None for x in seq):
            pairs["order_unresolved"]+=1
        elif (seq[0][1],seq[0][2])<(seq[1][1],seq[1][2])<(seq[2][1],seq[2][2]):
            pairs["ordered_pre_gray_post"]+=1
        else:pairs["order_mismatch"]+=1
    return {"counts":dict(counts),"condition_counts":dict(coverage),"file_local_reader_groups":len(readers),
            "subject_image_groups":len(groups),"triplet_checks":dict(pairs)},keys

def workbook_structure(p):
    with zipfile.ZipFile(p) as z:
        infos=z.infolist()
        if len(infos)>128 or sum(i.file_size for i in infos)>8_000_000:raise ValueError("workbook bounds")
        shared=[]
        if "xl/sharedStrings.xml" in z.namelist():
            with z.open("xl/sharedStrings.xml") as f:
                for _,n in ET.iterparse(f,events=("end",)):
                    if n.tag==NS+"si":
                        shared.append("".join(x.text or "" for x in n.iter(NS+"t")))
                        n.clear()
        sheets=[]
        for member in sorted(n for n in z.namelist() if re.fullmatch(r"xl/worksheets/sheet[0-9]+\.xml",n)):
            leading=[]
            with z.open(member) as f:
                for _,row in ET.iterparse(f,events=("end",)):
                    if row.tag!=NS+"row":continue
                    if len(leading)==20:break
                    cells=[]
                    for cell in row.findall(NS+"c"):
                        typ=cell.get("t","n")
                        field=None
                        if typ=="s":
                            field=shared[int(cell.findtext(NS+"v"))]
                        elif typ=="inlineStr":
                            field="".join(x.text or "" for x in cell.iter(NS+"t"))
                        hint=None if field is None else re.sub(r"[_-]+"," ",field.strip().lower())
                        cells.append({"column":re.sub(r"[0-9]+$","",cell.get("r","")),
                                      "type":typ,"schema_hint":hint if hint in HEADER_HINTS else None,
                                      "formula":cell.find(NS+"f") is not None})
                    leading.append({"row":row.get("r"),"cells":cells})
                    row.clear()
            sheets.append({"member":member,"leading_row_structure":leading})
        return {"sheets":sheets,"numeric_values_interpreted":0,"unrecognized_text_exported":False}

def audit(fetch=download,tree_fetch=get):
    result={"status":"SOURCE_DESIGN_ONLY","human_outcome_values_read":False,
            "protected_outcomes_read":False,"independent_qualified":False}
    prior=read_pinned(PRIOR,"b86736bd087f15186aebc8c49d06546791a93057")
    schema=read_pinned(SCHEMA,"5ffd0c128caa0b0c3d0d4a492ba9d857291d9798")
    if prior["human_outcomes_read"] or schema["human_outcome_values_read"]:raise ValueError("prior status")
    with tempfile.TemporaryDirectory() as t:
        t=Path(t)
        try:
            m=prior["sources"]["frank_hierarchical_shapes"]["files"][0]
            result["frank"]={"file_id":m["public_file_id"],"sha256":m["sha256"],**workbook_structure(fetch(m,t))}
        except Exception as e:result["frank"]={"exception":type(e).__name__}
        try:
            assets=asset_index(tree_fetch(TREE))
            result["mooney"]={"asset_tree":TREE_SHA,"paired_concepts":len(assets)//2,
                             "asset_bytes_verified":False,"files":[],"cross_file_design_overlap":[]}
            mooney=result["mooney"]
            keys={}
            manifest={m["public_file_id"]:m for m in prior["sources"]["things_mooney_trials"]["files"]}
            schemas={m["public_file_id"]:m for m in schema["sources"]["things_mooney_trials"]["files"]}
            for ident in CSV_IDS:
                entry={"file_id":ident}
                mooney["files"].append(entry)
                try:
                    m=manifest[ident]
                    if m["sha256"]!=schemas[ident]["sha256"] or not set(FIELDS)<=set(schemas[ident]["header_labels"]):
                        raise ValueError("schema provenance")
                    entry["sha256"]=m["sha256"]
                    summary,keyset=project(fetch(m,t),assets)
                    entry.update(summary)
                    keys[ident]=keyset
                except Exception as e:entry["exception"]=type(e).__name__
            for (a,ka),(b,kb) in itertools.combinations(keys.items(),2):
                mooney["cross_file_design_overlap"].append({"a":a,"b":b,"shared_design_keys":len(ka&kb),
                                                           "a_only":len(ka-kb),"b_only":len(kb-ka)})
            mooney["all_files_projected"]=len(keys)==len(CSV_IDS)
            mooney["note"]="Overlap of recorded design fields only; subject tokens may be reused across exports; outcomes and independence not certified."
        except Exception as e:
            result.setdefault("mooney",{})["exception"]=type(e).__name__
    return result

if __name__=="__main__":
    try:result=audit()
    except Exception as e:result={"status":"FAILED_SOURCE_DESIGN","exception":type(e).__name__,"human_outcome_values_read":False,"protected_outcomes_read":False,"independent_qualified":False}
    Path(sys.argv[1]).write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")
