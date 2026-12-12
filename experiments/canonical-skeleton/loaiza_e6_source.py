"""Exact published E6 source and design projection; never decode outcomes."""
import csv
import hashlib
import json
import re
import struct
import sys
import tempfile
import zipfile
from collections import Counter
from pathlib import Path, PurePosixPath
from loaiza_design_audit import design_rows, MISSING
from recognition_source_followup import download

ROOT=Path(__file__).parent
PRIOR=ROOT/"results/recognition-source/recognition-source-20261212-05/source.json"
E6_ZIP="b26tw"
E6_JSON="pgtye"
E6_DATA="z7nc8"
# Names from original source audit; no historical E4 or validation stimuli substituted.
TARGETS=("test_1targ","test_2lure","test_3new","resp_order","resp_options",
         "recall_targ","recall_lure","recall_new","study_shapes","study_colors","test_col",
         "lure_neighbor","lure_cued1","retroCueItem","retroCueCond","testedShape",
         "currShapes","shapeIndex","static/abst_","static/conc_","setSize",
         "nTestTrials","nCalbTrials","nTestOptions","presRateEnc","warningRT",
         "response_action","this.data.response","task_response","shapeList","shapeIDs",
         "imageSize","imgSize","shapeSize","drawImage","canvas","stimulus")
ID_PNG=re.compile(r"^(abst|conc)_(\d+)\.png$",re.I)

def code_windows(text):
    lines=text.splitlines()
    out={"cue_assignment_exact":[{"line":i+1,"source":lines[i]} for i in range(3365,min(3445,len(lines))) if len(lines[i])<600]}
    for token in TARGETS:
        hits=[i for i,line in enumerate(lines) if token.lower() in line.lower()]
        # Stable bounded windows across the source, with original line numbers.
        # Retain all if modest; otherwise first/last/evenly spaced.
        if len(hits)>12:
            hits=[hits[round(j*(len(hits)-1)/11)] for j in range(12)]
        selected=set()
        for i in hits:
            selected.update(range(max(0,i-2),min(len(lines),i+3)))
        snippets=[]
        for i in sorted(selected):
            s=lines[i]
            if len(s)>600:
                # Don't archive inline asset payloads or minified libraries.
                continue
            if "base64" in s or "data:image" in s or "http://" in s or "https://" in s:continue
            snippets.append({"line":i+1,"source":s})
        if snippets:out[token]=snippets
    return out

def inspect_zip(p):
    out={}
    with zipfile.ZipFile(p) as z:
        members=[m for m in z.infolist() if not m.is_dir()]
        if len(members)>2000 or sum(m.file_size for m in members)>100_000_000:raise ValueError("archive limit")
        paths=set();images=[];source=[]
        for m in members:
            q=PurePosixPath(m.filename)
            if q.is_absolute() or ".." in q.parts or m.filename in paths:raise ValueError("unsafe archive member")
            paths.add(m.filename)
            match=ID_PNG.fullmatch(q.name)
            if match:
                b=z.read(m)
                if b[:8]!=b"\x89PNG\r\n\x1a\n" or b[12:16]!=b"IHDR":raise ValueError("invalid image")
                w,h,depth,ctype=struct.unpack(">IIBB",b[16:26])
                images.append({"condition":match[1].lower(),"number":int(match[2]),"path":m.filename,
                               "sha256":hashlib.sha256(b).hexdigest(),"width":w,"height":h,"depth":depth,"color_type":ctype})
            if q.name=="script.js" and "lib" not in q.parts:
                if m.file_size>5_000_000:raise ValueError("script bound")
                b=z.read(m);s=b.decode("utf-8-sig")
                source.append({"path":m.filename,"sha256":hashlib.sha256(b).hexdigest(),"lines":len(s.splitlines()),"windows":code_windows(s)})
        if len(source)!=1:raise ValueError("missing or ambiguous E6 script")
        for cond in ("abst","conc"):
            a=[i for i in images if i["condition"]==cond]
            nums=[i["number"] for i in a]
            out[cond]={"files":len(a),"unique_indices":len(set(nums)),"min":min(nums) if nums else None,
                       "max":max(nums) if nums else None,"examples":sorted(nums)[:20],
                       "unique_pixels":len({i["sha256"] for i in a}),"dimensions":{str(k):v for k,v in Counter((i["width"],i["height"],i["depth"],i["color_type"]) for i in a).items()}}
        out.update(source=source,images=images,entries=len(members))
        return out

def design_check(p,images):
    # Independent structural checks at every plausible source convention, do not select a convention by outcomes.
    valid={c:{i["number"] for i in images if i["condition"]==c} for c in ("abst","conc")}
    checks=Counter();pairs=Counter();group=Counter();ids=Counter();cue=Counter();set_size=Counter()
    family_ids={"abst":set(),"conc":set()};cue_mapping=Counter()
    for r in design_rows(p):
        if r["block"]!="test":continue
        group[r["ID"]]+=1
        cond={"abstract":"abst","concrete":"conc"}[r["ltmCond"]]
        n=int(r["setSize"])
        if not 2<=n<=9:raise ValueError("unexpected set size")
        offer=tuple(int(r[k]) for k in ("test_1targ","test_2lure","test_3new"))
        all_study=[r.get(f"study_shapes{i}","") for i in range(1,11)]
        study=[int(x) for x in all_study[:n] if x not in MISSING]
        tail=[int(x) for x in all_study[n:] if x not in MISSING]
        checks["rows"]+=1
        checks["distinct_three"]+=len(set(offer))==3
        checks["first_n_complete"]+=len(study)==n
        checks["first_n_distinct"]+=len(set(study))==n
        checks["target_in_first_n"]+=offer[0] in study
        checks["lure_in_first_n"]+=offer[1] in study
        checks["new_not_in_first_n"]+=offer[2] not in study
        checks["new_in_tail"]+=offer[2] in tail
        checks["new_last_study_array"]+=bool(tail and offer[2]==tail[-1])
        checks["cue0_target"]+=bool(study and offer[0]==study[0])
        for shift in (0,1,-1):
            checks[f"offers_all_in_png_id_plus_{shift}"]+=all(x+shift in valid[cond] for x in offer)
        family_ids[cond].update(offer)
        for j in (1,2):pairs[(cond,offer[0],offer[j])]+=1
        cue[r["retroCueCond"]]+=1;set_size[n]+=1
        a,b,prev=(int(r[k]) for k in ("retroCueItem1","retroCueItem2","lure_cued1"))
        ti,li=study.index(offer[0]),study.index(offer[1])
        cue_mapping[(r["retroCueCond"],a==-1,b==-1,0<=a<n,0<=b<n,a==ti,b==ti,a==li,b==li,prev)]+=1
    return {"checks":dict(checks),"readers":len(group),"test_rows_per_reader_hist":dict(Counter(group.values())),
            "shape_id_ranges":{k:{"count":len(s),"min":min(s),"max":max(s)} for k,s in family_ids.items()},
            "family_specific_directed_pairs":len(pairs),"pair_offer_count_hist":dict(Counter(pairs.values())),
            "cue_counts":dict(cue),"set_size_counts":dict(set_size),"cue_mapping_joint":[{"cue":k[0],"a_missing":k[1],"b_missing":k[2],"a_valid":k[3],"b_valid":k[4],"a_target":k[5],"b_target":k[6],"a_lure":k[7],"b_lure":k[8],"previous_lure_label":k[9],"count":v} for k,v in sorted(cue_mapping.items())],"outcome_values_projected":False}

def main(output):
    old=json.loads(PRIOR.read_text())
    files={m["public_file_id"]:m for m in old["paths"]["files"]}
    required={E6_ZIP:"03_ExperimentMaterials/Experiments/E6/refreshingltm_fullexp_switching.zip",
              E6_JSON:"03_ExperimentMaterials/Experiments/E6/SwitchLTM_v9.0_fullExp-TurnOnOff-ForcedQuitting.json",
              E6_DATA:"04_Data&Analysis/data/E6/data_preprocessed_anon.csv"}
    for k,v in required.items():
        if files[k]["path"]!=v:raise ValueError("exact E6 file path")
    result={"status":"E6_SOURCE_ONLY","protected_outcomes_read":False,"outcome_values_read":False,"independent_qualified":False}
    with tempfile.TemporaryDirectory() as t:
        root=Path(t)
        archive=download(files[E6_ZIP],root)
        audited=inspect_zip(archive)
        imgs=audited.pop("images")
        src=audited.pop("source")
        d=Path(output).parent
        for name,value in (("e6-image-manifest.json",imgs),("e6-source-windows.json",src)):
            fp=d/name;fp.write_text(json.dumps(value,indent=2,allow_nan=False)+"\n")
        result["archive"]={"metadata":files[E6_ZIP],**audited,"image_manifest_sha256":hashlib.sha256((d/"e6-image-manifest.json").read_bytes()).hexdigest(),
                           "source_windows_sha256":hashlib.sha256((d/"e6-source-windows.json").read_bytes()).hexdigest()}
        result["design"]=design_check(download(files[E6_DATA],root),imgs)
        result["author_json_metadata"]=files[E6_JSON]
        result["author_json_hash_verified"]=bool(download(files[E6_JSON],root))
    Path(output).write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")

if __name__=="__main__":main(sys.argv[1])
